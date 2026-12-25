"""智慧旅游网后台管理系统 · FastAPI 主入口（6 大核心业务模块 + AI 引擎 + ECharts 大屏统计）。"""
from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .ai_service import (
    generate_spot_recommendation,
    generate_travel_advice,
    summarize_share,
    sync_baidu_city_pois,
)
from .auth import create_token, get_current_user, require_admin
from .config import PROJECT_ROOT, settings
from .db import compute_hot_score, get_db, hash_password, init_db, now_iso, verify_password
from .spot_guides import get_spot_guide_and_map
from .real_map_service import enrich_map_with_real_geo
from .baidu_mcp import fetch_city_mcp_weather, fetch_intercity_transport, fetch_spot_mcp_weather_and_route


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="智慧旅游网后台管理系统 API",
    version="1.0.0",
    description="Python FastAPI + Vue 3 + Qwen AI + 百度地图 POI 旅游后台管理系统",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def attach_request_id(request: Request, call_next):
    req_id = request.headers.get("X-Request-Id") or str(uuid4())
    response = await call_next(request)
    response.headers["X-Request-Id"] = req_id
    return response


# ==================== Pydantic 请求模型 ====================


class RegisterRequest(BaseModel):
    username: str = Field(min_length=2, max_length=32)
    password: str = Field(min_length=4, max_length=64)
    nickname: str = Field(default="", max_length=32)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=64)


class SpotPayload(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    city: str = Field(min_length=1, max_length=64)
    category: str = Field(default="自然风光", max_length=32)
    address: str = Field(default="", max_length=255)
    lng: float | None = None
    lat: float | None = None
    ticket_price: float = Field(default=0, ge=0, le=9999)
    open_hours: str = Field(default="08:30-17:30", max_length=64)
    rating: float = Field(default=4.7, ge=1.0, le=5.0)
    description: str = Field(default="", max_length=1000)
    ai_recommend_reason: str = Field(default="", max_length=300)
    status: int = Field(default=1, ge=0, le=1)


class AdviceGenerateRequest(BaseModel):
    origin: str = Field(default="北京", max_length=64)
    destination: str = Field(min_length=1, max_length=64)
    departure_date: str = Field(default="", max_length=20)
    transport_mode: str = Field(default="智能推荐", max_length=32)
    days: int = Field(default=3, ge=1, le=10)
    people: int = Field(default=2, ge=1, le=20)
    budget: float = Field(default=3000, ge=200, le=500000)
    preferences: list[str] = Field(default_factory=list)


class ShareCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    content: str = Field(min_length=5, max_length=4000)
    spot_id: int | None = None
    tags: str = Field(default="", max_length=255)


class CommentCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=500)


class SyncPoiRequest(BaseModel):
    city: str = Field(min_length=1, max_length=32)


class CheckinRequest(BaseModel):
    note: str = Field(default="", max_length=300)


# ==================== 1. 健康检查与用户认证模块 ====================


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "qwen_configured": bool(settings.qnai_api_key),
        "baidu_maps_configured": bool(settings.baidu_maps_ak),
        "model": settings.model_flash,
    }


@app.post("/api/auth/register")
def register(req: RegisterRequest):
    uname = req.username.strip()
    nick = req.nickname.strip() or uname
    with get_db() as db:
        if db.execute("SELECT 1 FROM sys_user WHERE username=?", (uname,)).fetchone():
            raise HTTPException(status_code=409, detail="该用户名已被注册")
        cur = db.execute(
            "INSERT INTO sys_user(username, password_hash, nickname, role, status, created_at) VALUES (?,?,?,?,1,?)",
            (uname, hash_password(req.password), nick, "USER", now_iso()),
        )
        user = dict(
            db.execute(
                "SELECT id, username, nickname, role, status, created_at FROM sys_user WHERE id=?",
                (cur.lastrowid,),
            ).fetchone()
        )
    return {"token": create_token(user), "user": user}


@app.post("/api/auth/login")
def login(req: LoginRequest):
    with get_db() as db:
        row = db.execute("SELECT * FROM sys_user WHERE username=?", (req.username.strip(),)).fetchone()
    if not row or not verify_password(req.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if row["status"] != 1:
        raise HTTPException(status_code=403, detail="账号已被管理员禁用")
    user = {k: row[k] for k in ("id", "username", "nickname", "role", "status", "created_at")}
    return {"token": create_token(user), "user": user}


@app.get("/api/auth/me")
def me(user: dict[str, Any] = Depends(get_current_user)):
    return user


@app.get("/api/users")
def list_users(_admin: dict[str, Any] = Depends(require_admin)):
    with get_db() as db:
        rows = db.execute(
            "SELECT id, username, nickname, role, status, created_at FROM sys_user ORDER BY id ASC"
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@app.patch("/api/users/{user_id}/status")
def set_user_status(user_id: int, body: dict[str, Any], admin: dict[str, Any] = Depends(require_admin)):
    if user_id == admin["id"]:
        raise HTTPException(status_code=400, detail="不能禁用当前登录的管理员账号")
    status_val = 1 if body.get("status") else 0
    with get_db() as db:
        cur = db.execute("UPDATE sys_user SET status=? WHERE id=?", (status_val, user_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="用户不存在")
    return {"id": user_id, "status": status_val}


# ==================== 2. 旅游景点推荐信息模块 ====================


@app.get("/api/spots/filters")
def spot_filters(_user: dict[str, Any] = Depends(get_current_user)):
    with get_db() as db:
        cities = [r[0] for r in db.execute("SELECT DISTINCT city FROM scenic_spot ORDER BY city").fetchall()]
        categories = [r[0] for r in db.execute("SELECT DISTINCT category FROM scenic_spot ORDER BY category").fetchall()]
    return {"cities": cities, "categories": categories}


@app.get("/api/spots")
def list_spots(
    keyword: str = "",
    city: str = "",
    category: str = "",
    status: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=100),
    _user: dict[str, Any] = Depends(get_current_user),
):
    where: list[str] = []
    params: list[Any] = []
    if keyword.strip():
        kw = f"%{keyword.strip()}%"
        where.append("(name LIKE ? OR city LIKE ? OR description LIKE ? OR ai_recommend_reason LIKE ?)")
        params.extend([kw, kw, kw, kw])
    if city.strip():
        where.append("city = ?")
        params.append(city.strip())
    if category.strip():
        where.append("category = ?")
        params.append(category.strip())
    if status is not None:
        where.append("status = ?")
        params.append(status)

    clause = (" WHERE " + " AND ".join(where)) if where else ""
    with get_db() as db:
        total = db.execute(f"SELECT COUNT(*) FROM scenic_spot{clause}", params).fetchone()[0]
        rows = db.execute(
            f"SELECT * FROM scenic_spot{clause} ORDER BY hot_score DESC, id DESC LIMIT ? OFFSET ?",
            [*params, page_size, (page - 1) * page_size],
        ).fetchall()
    return {"total": total, "page": page, "page_size": page_size, "items": [dict(r) for r in rows]}


@app.post("/api/spots")
def create_spot(req: SpotPayload, _user: dict[str, Any] = Depends(get_current_user)):
    hot = compute_hot_score(req.rating, 100, 20)
    with get_db() as db:
        cur = db.execute(
            """
            INSERT INTO scenic_spot(
              name, city, category, address, lng, lat, ticket_price, open_hours,
              rating, view_count, favorite_count, hot_score, description,
              ai_recommend_reason, status, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,100,20,?,?,?,?,?)
            """,
            (
                req.name.strip(), req.city.strip(), req.category.strip(), req.address.strip(),
                req.lng, req.lat, req.ticket_price, req.open_hours.strip(),
                req.rating, hot, req.description.strip(), req.ai_recommend_reason.strip(),
                req.status, now_iso(),
            ),
        )
        row = db.execute("SELECT * FROM scenic_spot WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(row)


@app.put("/api/spots/{spot_id}")
def update_spot(spot_id: int, req: SpotPayload, _user: dict[str, Any] = Depends(get_current_user)):
    with get_db() as db:
        existing = db.execute("SELECT * FROM scenic_spot WHERE id=?", (spot_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="景点不存在")
        hot = compute_hot_score(req.rating, existing["view_count"], existing["favorite_count"])
        db.execute(
            """
            UPDATE scenic_spot SET
              name=?, city=?, category=?, address=?, lng=?, lat=?, ticket_price=?,
              open_hours=?, rating=?, hot_score=?, description=?, ai_recommend_reason=?, status=?
            WHERE id=?
            """,
            (
                req.name.strip(), req.city.strip(), req.category.strip(), req.address.strip(),
                req.lng, req.lat, req.ticket_price, req.open_hours.strip(),
                req.rating, hot, req.description.strip(), req.ai_recommend_reason.strip(),
                req.status, spot_id,
            ),
        )
        row = db.execute("SELECT * FROM scenic_spot WHERE id=?", (spot_id,)).fetchone()
    return dict(row)


@app.delete("/api/spots/{spot_id}")
def delete_spot(spot_id: int, _admin: dict[str, Any] = Depends(require_admin)):
    with get_db() as db:
        cur = db.execute("DELETE FROM scenic_spot WHERE id=?", (spot_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="景点不存在")
    return {"deleted": True, "id": spot_id}


@app.post("/api/spots/{spot_id}/ai-recommend")
async def ai_recommend_spot(spot_id: int, user: dict[str, Any] = Depends(get_current_user)):
    with get_db() as db:
        row = db.execute("SELECT * FROM scenic_spot WHERE id=?", (spot_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="景点不存在")
    reason = await generate_spot_recommendation(dict(row), user_id=user["id"])
    with get_db() as db:
        db.execute("UPDATE scenic_spot SET ai_recommend_reason=? WHERE id=?", (reason, spot_id))
        updated = db.execute("SELECT * FROM scenic_spot WHERE id=?", (spot_id,)).fetchone()
    return dict(updated)


@app.post("/api/spots/sync-poi")
async def sync_city_pois(req: SyncPoiRequest, user: dict[str, Any] = Depends(get_current_user)):
    city = req.city.strip()
    pois = await sync_baidu_city_pois(city, user_id=user["id"])
    added = 0
    with get_db() as db:
        for p in pois:
            exists = db.execute(
                "SELECT 1 FROM scenic_spot WHERE name=? AND city=?", (p["name"], city)
            ).fetchone()
            if exists:
                continue
            hot = compute_hot_score(p["rating"], 600, 120)
            db.execute(
                """
                INSERT INTO scenic_spot(
                  name, city, category, address, lng, lat, ticket_price, open_hours,
                  rating, view_count, favorite_count, hot_score, description,
                  ai_recommend_reason, status, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,600,120,?,?,?,?,?)
                """,
                (
                    p["name"], city, p["category"], p["address"], p["lng"], p["lat"],
                    p["ticket_price"], p["open_hours"], p["rating"], hot, p["description"],
                    f"{city}热门打卡景点，由百度地图实时同步坐标与基础信息。", 1, now_iso(),
                ),
            )
            added += 1
    return {"city": city, "fetched": len(pois), "added": added}


# ==================== 3. 热门景点排行模块 ====================


@app.get("/api/rankings/spots")
def spot_rankings(
    city: str = "",
    category: str = "",
    limit: int = Query(20, ge=5, le=50),
    _user: dict[str, Any] = Depends(get_current_user),
):
    where = ["status = 1"]
    params: list[Any] = []
    if city.strip():
        where.append("city = ?")
        params.append(city.strip())
    if category.strip():
        where.append("category = ?")
        params.append(category.strip())
    clause = " WHERE " + " AND ".join(where)
    with get_db() as db:
        rows = db.execute(
            f"SELECT * FROM scenic_spot{clause} ORDER BY hot_score DESC, view_count DESC LIMIT ?",
            [*params, limit],
        ).fetchall()
    items = []
    for idx, row in enumerate(rows, 1):
        d = dict(row)
        d["rank"] = idx
        items.append(d)
    return {"items": items}


@app.post("/api/spots/{spot_id}/interact")
def interact_spot(spot_id: int, body: dict[str, Any], _user: dict[str, Any] = Depends(get_current_user)):
    action = str(body.get("action") or "view")
    with get_db() as db:
        row = db.execute("SELECT * FROM scenic_spot WHERE id=?", (spot_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="景点不存在")
        views = int(row["view_count"]) + (10 if action == "view" else 0)
        favs = int(row["favorite_count"]) + (5 if action == "favorite" else 0)
        hot = compute_hot_score(row["rating"], views, favs)
        db.execute(
            "UPDATE scenic_spot SET view_count=?, favorite_count=?, hot_score=? WHERE id=?",
            (views, favs, hot, spot_id),
        )
        updated = db.execute("SELECT * FROM scenic_spot WHERE id=?", (spot_id,)).fetchone()
    return dict(updated)


def _read_mcp_cache(key: str, ttl_seconds: int) -> dict[str, Any] | None:
    try:
        with get_db() as db:
            row = db.execute("SELECT payload_json, updated_at FROM mcp_cache WHERE cache_key=?", (key,)).fetchone()
        if not row:
            return None
        updated = datetime.fromisoformat(row["updated_at"])
        if (datetime.now(timezone.utc) - updated).total_seconds() > ttl_seconds:
            return None
        return json.loads(row["payload_json"])
    except Exception:
        return None


def _write_mcp_cache(key: str, payload: dict[str, Any]) -> None:
    try:
        with get_db() as db:
            db.execute(
                "INSERT OR REPLACE INTO mcp_cache(cache_key, payload_json, updated_at) VALUES (?,?,?)",
                (key, json.dumps(payload, ensure_ascii=False), now_iso()),
            )
    except Exception:
        pass


async def _load_spot_mcp_bundle(
    spot_id: int,
    enriched_map: dict[str, Any],
    route_id: str = "",
    mode: str = "walking",
    user_id: int | None = None,
) -> dict[str, Any]:
    routes = enriched_map.get("routes") or []
    target_route = next((r for r in routes if r["id"] == route_id), routes[0] if routes else None)
    rid = target_route["id"] if target_route else "default"
    safe_mode = mode if mode in {"walking", "driving", "riding"} else "walking"

    cache_key = f"spot:{spot_id}:route:{rid}:mode:{safe_mode}"
    cached = _read_mcp_cache(cache_key, ttl_seconds=1800)  # 30分钟缓存（含实时天气+真实道路轨迹）
    if cached:
        return cached

    node_map = {n["id"]: n for n in (enriched_map.get("nodes") or [])}
    stops_geo: list[tuple[str, float, float]] = []
    if target_route:
        for sid in target_route.get("stops") or []:
            n = node_map.get(sid)
            if n and n.get("lat") and n.get("lng"):
                stops_geo.append((sid, float(n["lat"]), float(n["lng"])))

    center = enriched_map.get("center") or [32.06, 118.85]
    bundle = await fetch_spot_mcp_weather_and_route(
        center_gcj02=(float(center[0]), float(center[1])),
        route_stops_gcj02=stops_geo,
        mode=safe_mode,
        user_id=user_id,
    )
    bundle["route_id"] = rid
    if bundle.get("weather") or (bundle.get("route_mcp") or {}).get("mcp_verified"):
        _write_mcp_cache(cache_key, bundle)
    return bundle


@app.get("/api/spots/{spot_id}/detail")
async def spot_detail(
    spot_id: int,
    mode: str = Query("walking"),
    user: dict[str, Any] = Depends(get_current_user),
):
    with get_db() as db:
        row = db.execute("SELECT * FROM scenic_spot WHERE id=?", (spot_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="景点不存在")
        spot = dict(row)
        # 每次查看详情轻微增加浏览量
        new_views = int(spot["view_count"]) + 1
        new_hot = compute_hot_score(spot["rating"], new_views, spot["favorite_count"])
        db.execute(
            "UPDATE scenic_spot SET view_count=?, hot_score=? WHERE id=?",
            (new_views, new_hot, spot_id),
        )
        spot["view_count"] = new_views
        spot["hot_score"] = new_hot

        is_fav = bool(
            db.execute(
                "SELECT 1 FROM user_spot_favorite WHERE user_id=? AND spot_id=?",
                (user["id"], spot_id),
            ).fetchone()
        )
        checkins = [
            dict(r)
            for r in db.execute(
                "SELECT id, note, created_at FROM user_spot_checkin WHERE user_id=? AND spot_id=? ORDER BY id DESC LIMIT 5",
                (user["id"], spot_id),
            ).fetchall()
        ]
        related_shares = [
            dict(r)
            for r in db.execute(
                """
                SELECT s.id, s.title, s.ai_summary, s.like_count, s.tags, s.created_at, u.nickname AS author_name
                FROM travel_share s
                LEFT JOIN sys_user u ON s.user_id = u.id
                WHERE s.audit_status='APPROVED' AND (s.spot_id=? OR s.tags LIKE ?)
                ORDER BY s.is_pinned DESC, s.like_count DESC LIMIT 4
                """,
                (spot_id, f"%{spot['city']}%"),
            ).fetchall()
        ]
        nearby_spots = [
            dict(r)
            for r in db.execute(
                "SELECT id, name, city, category, ticket_price, rating, hot_score FROM scenic_spot WHERE status=1 AND city=? AND id!=? ORDER BY hot_score DESC LIMIT 4",
                (spot["city"], spot_id),
            ).fetchall()
        ]

    guide_pack = get_spot_guide_and_map(spot)
    raw_map = {
        "theme": guide_pack["theme"],
        "subtitle": guide_pack["subtitle"],
        "nodes": guide_pack["nodes"],
        "routes": guide_pack["routes"],
    }
    enriched_map = await enrich_map_with_real_geo(spot, raw_map)
    mcp_bundle = await _load_spot_mcp_bundle(
        spot_id=spot_id,
        enriched_map=enriched_map,
        mode=mode,
        user_id=user["id"],
    )
    return {
        "spot": spot,
        "guide": guide_pack["guide"],
        "map3d": enriched_map,
        "weather": mcp_bundle.get("weather"),
        "route_mcp": mcp_bundle.get("route_mcp"),
        "is_favorited": is_fav,
        "checkins": checkins,
        "related_shares": related_shares,
        "nearby_spots": nearby_spots,
    }


@app.get("/api/spots/{spot_id}/route-mcp")
async def spot_route_mcp(
    spot_id: int,
    route_id: str = Query(""),
    mode: str = Query("walking"),
    user: dict[str, Any] = Depends(get_current_user),
):
    """通过百度地图官方 MCP 获取指定路线与出行方式（步行/骑行/驾车）的真实道路轨迹与真实交通耗时。"""
    with get_db() as db:
        row = db.execute("SELECT * FROM scenic_spot WHERE id=?", (spot_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="景点不存在")
    spot = dict(row)
    guide_pack = get_spot_guide_and_map(spot)
    raw_map = {
        "theme": guide_pack["theme"],
        "subtitle": guide_pack["subtitle"],
        "nodes": guide_pack["nodes"],
        "routes": guide_pack["routes"],
    }
    enriched_map = await enrich_map_with_real_geo(spot, raw_map)
    return await _load_spot_mcp_bundle(
        spot_id=spot_id,
        enriched_map=enriched_map,
        route_id=route_id,
        mode=mode,
        user_id=user["id"],
    )


@app.post("/api/spots/{spot_id}/favorite")
def toggle_favorite(spot_id: int, user: dict[str, Any] = Depends(get_current_user)):
    with get_db() as db:
        row = db.execute("SELECT * FROM scenic_spot WHERE id=?", (spot_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="景点不存在")
        exists = db.execute(
            "SELECT id FROM user_spot_favorite WHERE user_id=? AND spot_id=?",
            (user["id"], spot_id),
        ).fetchone()
        favs = int(row["favorite_count"])
        if exists:
            db.execute("DELETE FROM user_spot_favorite WHERE id=?", (exists["id"],))
            favs = max(0, favs - 1)
            favorited = False
        else:
            db.execute(
                "INSERT INTO user_spot_favorite(user_id, spot_id, created_at) VALUES (?,?,?)",
                (user["id"], spot_id, now_iso()),
            )
            favs += 1
            favorited = True
        hot = compute_hot_score(row["rating"], row["view_count"], favs)
        db.execute(
            "UPDATE scenic_spot SET favorite_count=?, hot_score=? WHERE id=?",
            (favs, hot, spot_id),
        )
    return {"spot_id": spot_id, "is_favorited": favorited, "favorite_count": favs}


@app.post("/api/spots/{spot_id}/checkin")
def checkin_spot(spot_id: int, req: CheckinRequest, user: dict[str, Any] = Depends(get_current_user)):
    with get_db() as db:
        row = db.execute("SELECT id, name FROM scenic_spot WHERE id=?", (spot_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="景点不存在")
        ts = now_iso()
        cur = db.execute(
            "INSERT INTO user_spot_checkin(user_id, spot_id, note, created_at) VALUES (?,?,?,?)",
            (user["id"], spot_id, req.note.strip() or f"打卡了{row['name']}，风景超棒！", ts),
        )
        saved = dict(
            db.execute("SELECT id, spot_id, note, created_at FROM user_spot_checkin WHERE id=?", (cur.lastrowid,)).fetchone()
        )
    return saved


@app.get("/api/client/home")
def client_home(user: dict[str, Any] = Depends(get_current_user)):
    """普通用户端文旅发现首页（精选推荐、热门城市、主题分类、精选游记，不含后台监控）。"""
    with get_db() as db:
        spot_total = db.execute("SELECT COUNT(*) FROM scenic_spot WHERE status=1").fetchone()[0]
        city_total = db.execute("SELECT COUNT(DISTINCT city) FROM scenic_spot WHERE status=1").fetchone()[0]
        featured_spots = [
            dict(r)
            for r in db.execute(
                """
                SELECT * FROM scenic_spot WHERE status=1
                ORDER BY CASE WHEN name IN ('钟山风景区·中山陵','故宫博物院','杭州西湖风景名胜区','张家界国家森林公园','成都大熊猫繁育研究基地','北戴河鸽子窝公园') THEN 0 ELSE 1 END,
                         hot_score DESC
                LIMIT 8
                """
            ).fetchall()
        ]
        hot_cities = [
            {"city": r["city"], "count": r["cnt"], "top_spot": r["top_spot"]}
            for r in db.execute(
                """
                SELECT city, COUNT(*) AS cnt,
                       (SELECT name FROM scenic_spot s2 WHERE s2.city=s1.city AND s2.status=1 ORDER BY hot_score DESC LIMIT 1) AS top_spot
                FROM scenic_spot s1
                WHERE status=1
                GROUP BY city
                ORDER BY cnt DESC, AVG(hot_score) DESC
                LIMIT 12
                """
            ).fetchall()
        ]
        categories = [
            {"name": r["category"], "count": r["cnt"]}
            for r in db.execute(
                "SELECT category, COUNT(*) AS cnt FROM scenic_spot WHERE status=1 GROUP BY category ORDER BY cnt DESC"
            ).fetchall()
        ]
        featured_shares = [
            dict(r)
            for r in db.execute(
                """
                SELECT s.*, u.nickname AS author_name, sp.name AS spot_name, sp.city AS spot_city
                FROM travel_share s
                LEFT JOIN sys_user u ON s.user_id = u.id
                LEFT JOIN scenic_spot sp ON s.spot_id = sp.id
                WHERE s.audit_status='APPROVED'
                ORDER BY s.is_pinned DESC, s.like_count DESC
                LIMIT 6
                """
            ).fetchall()
        ]
        my_fav_count = db.execute("SELECT COUNT(*) FROM user_spot_favorite WHERE user_id=?", (user["id"],)).fetchone()[0]
        my_checkin_count = db.execute("SELECT COUNT(*) FROM user_spot_checkin WHERE user_id=?", (user["id"],)).fetchone()[0]
        my_plan_count = db.execute("SELECT COUNT(*) FROM travel_advice WHERE user_id=?", (user["id"],)).fetchone()[0]
    return {
        "stats": {
            "spot_total": spot_total,
            "city_total": city_total,
            "my_favorites": my_fav_count,
            "my_checkins": my_checkin_count,
            "my_plans": my_plan_count,
        },
        "featured_spots": featured_spots,
        "hot_cities": hot_cities,
        "categories": categories,
        "featured_shares": featured_shares,
    }


@app.get("/api/me/overview")
def me_overview(user: dict[str, Any] = Depends(get_current_user)):
    """普通用户个人中心：收藏景点、打卡足迹、我的行程方案、我发布的游记。"""
    with get_db() as db:
        favorites = [
            dict(r)
            for r in db.execute(
                """
                SELECT s.*, f.created_at AS favorited_at
                FROM user_spot_favorite f
                JOIN scenic_spot s ON f.spot_id = s.id
                WHERE f.user_id = ?
                ORDER BY f.id DESC
                """,
                (user["id"],),
            ).fetchall()
        ]
        checkins = [
            dict(r)
            for r in db.execute(
                """
                SELECT c.id, c.spot_id, c.note, c.created_at, s.name AS spot_name, s.city, s.category
                FROM user_spot_checkin c
                JOIN scenic_spot s ON c.spot_id = s.id
                WHERE c.user_id = ?
                ORDER BY c.id DESC
                """,
                (user["id"],),
            ).fetchall()
        ]
        my_plans = []
        for r in db.execute(
            "SELECT * FROM travel_advice WHERE user_id=? ORDER BY id DESC LIMIT 20",
            (user["id"],),
        ).fetchall():
            d = dict(r)
            try:
                d["plan"] = json.loads(d.pop("plan_json"))
            except ValueError:
                d["plan"] = {}
            my_plans.append(d)
        my_shares = [
            dict(r)
            for r in db.execute(
                """
                SELECT s.*, sp.name AS spot_name
                FROM travel_share s
                LEFT JOIN scenic_spot sp ON s.spot_id = sp.id
                WHERE s.user_id = ?
                ORDER BY s.id DESC
                """,
                (user["id"],),
            ).fetchall()
        ]
    return {
        "user": user,
        "favorites": favorites,
        "checkins": checkins,
        "plans": my_plans,
        "shares": my_shares,
    }


# ==================== 4. AI 旅游建议与行程规划模块 ====================


@app.get("/api/advice")
def list_advice(user: dict[str, Any] = Depends(get_current_user)):
    with get_db() as db:
        if user["role"] == "ADMIN":
            rows = db.execute(
                """
                SELECT a.*, u.nickname AS author_name
                FROM travel_advice a
                LEFT JOIN sys_user u ON a.user_id = u.id
                ORDER BY a.id DESC LIMIT 30
                """
            ).fetchall()
        else:
            rows = db.execute(
                """
                SELECT a.*, u.nickname AS author_name
                FROM travel_advice a
                LEFT JOIN sys_user u ON a.user_id = u.id
                WHERE a.user_id = ?
                ORDER BY a.id DESC LIMIT 30
                """,
                (user["id"],),
            ).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        try:
            d["plan"] = json.loads(d.pop("plan_json"))
        except ValueError:
            d["plan"] = {}
        items.append(d)
    return {"items": items}


@app.post("/api/advice/generate")
async def create_advice(req: AdviceGenerateRequest, user: dict[str, Any] = Depends(get_current_user)):
    """
    【Agent 工作流总编排入口】
    整体采用「4步确定性工作流」：
      1. 从本地 SQLite 132 景区库按热度检索真实候选景点（防止大模型编造虚假地名）；
      2. 用 asyncio.gather 并发调用外部工具：百度地图 MCP 实时天气 + 跨城机票高铁与免费托运判定；
      3. 将真实景点 + 实时天气 + 跨城方案打包交给 Qwen 大模型生成结构化逐日行程与五维预算；
      4. 将完整方案持久化入库，并返回给前端渲染展示。
    """
    dest = req.destination.strip()
    # [步骤 1] 本地知识库检索（类似轻量 RAG）：查目的地排名前 12 的真实上架景点作为候选池
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM scenic_spot WHERE status=1 AND (city LIKE ? OR name LIKE ?) ORDER BY hot_score DESC LIMIT 12",
            (f"%{dest}%", f"%{dest}%"),
        ).fetchall()
    spots = [dict(r) for r in rows]
    origin_city = req.origin.strip() or "北京"
    first_lat = spots[0].get("lat") if spots else None
    first_lng = spots[0].get("lng") if spots else None
    import asyncio as _asyncio

    # [步骤 2] 并发调用外部工具：同时拉取「目的地实时天气」与「出发地→目的地真实航班/高铁及托运行李政策」
    live_weather, intercity_info = await _asyncio.gather(
        fetch_city_mcp_weather(dest, lat=first_lat, lng=first_lng, user_id=user["id"]),
        fetch_intercity_transport(
            origin=origin_city,
            destination=dest,
            departure_date=req.departure_date,
            transport_mode=req.transport_mode,
            user_id=user["id"],
        ),
    )

    # [步骤 3] 进入 AI 推理层：将真实事实上下文注入 Qwen 大模型生成逐日行程与五维预算（异常自动本地兜底）
    summary, plan, mode = await generate_travel_advice(
        origin=origin_city,
        destination=dest,
        departure_date=req.departure_date,
        days=req.days,
        people=req.people,
        budget=req.budget,
        preferences=req.preferences,
        db_spots=spots,
        weather=live_weather,
        intercity=intercity_info,
        user_id=user["id"],
    )

    # [步骤 4] 持久化存储到 travel_advice 表（绑定当前 user_id，实现普通用户历史行程隔离）
    with get_db() as db:
        cur = db.execute(
            """
            INSERT INTO travel_advice(
              user_id, destination, days, people, budget, preferences,
              summary, plan_json, source_mode, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (
                user["id"], dest, req.days, req.people, req.budget,
                ",".join(req.preferences), summary, json.dumps(plan, ensure_ascii=False),
                mode, now_iso(),
            ),
        )
        saved = dict(db.execute("SELECT * FROM travel_advice WHERE id=?", (cur.lastrowid,)).fetchone())
    saved["plan"] = json.loads(saved.pop("plan_json"))
    saved["author_name"] = user["nickname"]
    return saved


@app.delete("/api/advice/{advice_id}")
def delete_advice(advice_id: int, user: dict[str, Any] = Depends(get_current_user)):
    with get_db() as db:
        if user["role"] == "ADMIN":
            cur = db.execute("DELETE FROM travel_advice WHERE id=?", (advice_id,))
        else:
            cur = db.execute("DELETE FROM travel_advice WHERE id=? AND user_id=?", (advice_id, user["id"]))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="方案不存在或无权删除")
    return {"deleted": True, "id": advice_id}


# ==================== 5. 旅游分享与审核管理模块 ====================


@app.get("/api/shares")
def list_shares(
    audit_status: str = "",
    keyword: str = "",
    user: dict[str, Any] = Depends(get_current_user),
):
    where: list[str] = []
    params: list[Any] = []
    if user["role"] != "ADMIN":
        where.append("(s.audit_status = 'APPROVED' OR s.user_id = ?)")
        params.append(user["id"])
    elif audit_status.strip():
        where.append("s.audit_status = ?")
        params.append(audit_status.strip())
    if keyword.strip():
        kw = f"%{keyword.strip()}%"
        where.append("(s.title LIKE ? OR s.content LIKE ? OR s.tags LIKE ?)")
        params.extend([kw, kw, kw])
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    with get_db() as db:
        rows = db.execute(
            f"""
            SELECT s.*, u.nickname AS author_name, sp.name AS spot_name, sp.city AS spot_city,
                   (SELECT COUNT(*) FROM travel_share_comment c WHERE c.share_id = s.id) AS comment_count
            FROM travel_share s
            LEFT JOIN sys_user u ON s.user_id = u.id
            LEFT JOIN scenic_spot sp ON s.spot_id = sp.id
            {clause}
            ORDER BY s.is_pinned DESC, s.id DESC
            """,
            params,
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@app.post("/api/shares")
async def create_share(req: ShareCreateRequest, user: dict[str, Any] = Depends(get_current_user)):
    ai_summary, ai_tags = await summarize_share(req.title, req.content, user_id=user["id"])
    final_tags = req.tags.strip() or ai_tags
    initial_status = "APPROVED" if user["role"] == "ADMIN" else "PENDING"
    with get_db() as db:
        cur = db.execute(
            """
            INSERT INTO travel_share(
              user_id, spot_id, title, content, ai_summary, tags,
              like_count, view_count, audit_status, is_pinned, created_at
            ) VALUES (?,?,?,?,?,?,1,10,?,0,?)
            """,
            (
                user["id"], req.spot_id, req.title.strip(), req.content.strip(),
                ai_summary, final_tags, initial_status, now_iso(),
            ),
        )
        row = dict(db.execute("SELECT * FROM travel_share WHERE id=?", (cur.lastrowid,)).fetchone())
    row["author_name"] = user["nickname"]
    return row


@app.patch("/api/shares/{share_id}/audit")
def audit_share(share_id: int, body: dict[str, Any], _admin: dict[str, Any] = Depends(require_admin)):
    status = str(body.get("audit_status") or "").upper()
    if status not in {"APPROVED", "REJECTED", "PENDING"}:
        raise HTTPException(status_code=400, detail="无效的审核状态")
    with get_db() as db:
        cur = db.execute("UPDATE travel_share SET audit_status=? WHERE id=?", (status, share_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="分享不存在")
    return {"id": share_id, "audit_status": status}


@app.patch("/api/shares/{share_id}/pin")
def pin_share(share_id: int, body: dict[str, Any], _admin: dict[str, Any] = Depends(require_admin)):
    pinned = 1 if body.get("is_pinned") else 0
    with get_db() as db:
        cur = db.execute("UPDATE travel_share SET is_pinned=? WHERE id=?", (pinned, share_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="分享不存在")
    return {"id": share_id, "is_pinned": pinned}


@app.post("/api/shares/{share_id}/like")
def like_share(share_id: int, _user: dict[str, Any] = Depends(get_current_user)):
    with get_db() as db:
        cur = db.execute("UPDATE travel_share SET like_count = like_count + 1 WHERE id=?", (share_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="分享不存在")
        row = db.execute("SELECT like_count FROM travel_share WHERE id=?", (share_id,)).fetchone()
    return {"id": share_id, "like_count": row["like_count"]}


@app.delete("/api/shares/{share_id}")
def delete_share(share_id: int, _admin: dict[str, Any] = Depends(require_admin)):
    with get_db() as db:
        cur = db.execute("DELETE FROM travel_share WHERE id=?", (share_id,))
        db.execute("DELETE FROM travel_share_comment WHERE share_id=?", (share_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="分享不存在")
    return {"deleted": True, "id": share_id}


@app.get("/api/shares/{share_id}/comments")
def list_comments(share_id: int, _user: dict[str, Any] = Depends(get_current_user)):
    with get_db() as db:
        rows = db.execute(
            """
            SELECT c.*, u.nickname AS author_name
            FROM travel_share_comment c
            LEFT JOIN sys_user u ON c.user_id = u.id
            WHERE c.share_id = ?
            ORDER BY c.id DESC
            """,
            (share_id,),
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@app.post("/api/shares/{share_id}/comments")
def add_comment(share_id: int, req: CommentCreateRequest, user: dict[str, Any] = Depends(get_current_user)):
    with get_db() as db:
        if not db.execute("SELECT 1 FROM travel_share WHERE id=?", (share_id,)).fetchone():
            raise HTTPException(status_code=404, detail="分享不存在")
        cur = db.execute(
            "INSERT INTO travel_share_comment(share_id, user_id, content, created_at) VALUES (?,?,?,?)",
            (share_id, user["id"], req.content.strip(), now_iso()),
        )
        row = dict(db.execute("SELECT * FROM travel_share_comment WHERE id=?", (cur.lastrowid,)).fetchone())
    row["author_name"] = user["nickname"]
    return row


# ==================== 6. 旅游数据分析与可视化大屏模块 ====================


@app.get("/api/analytics/dashboard")
def analytics_dashboard(_admin: dict[str, Any] = Depends(require_admin)):
    with get_db() as db:
        spot_total = db.execute("SELECT COUNT(*) FROM scenic_spot").fetchone()[0]
        city_total = db.execute("SELECT COUNT(DISTINCT city) FROM scenic_spot").fetchone()[0]
        user_total = db.execute("SELECT COUNT(*) FROM sys_user").fetchone()[0]
        share_total = db.execute("SELECT COUNT(*) FROM travel_share").fetchone()[0]
        pending_shares = db.execute("SELECT COUNT(*) FROM travel_share WHERE audit_status='PENDING'").fetchone()[0]
        advice_total = db.execute("SELECT COUNT(*) FROM travel_advice").fetchone()[0]
        total_views = db.execute("SELECT COALESCE(SUM(view_count), 0) FROM scenic_spot").fetchone()[0]

        city_dist = [
            {"city": r["city"], "count": r["cnt"], "avg_hot": round(float(r["avg_hot"]), 1)}
            for r in db.execute(
                "SELECT city, COUNT(*) AS cnt, AVG(hot_score) AS avg_hot FROM scenic_spot GROUP BY city ORDER BY cnt DESC, avg_hot DESC LIMIT 12"
            ).fetchall()
        ]
        category_dist = [
            {"name": r["category"], "value": r["cnt"]}
            for r in db.execute(
                "SELECT category, COUNT(*) AS cnt FROM scenic_spot GROUP BY category ORDER BY cnt DESC"
            ).fetchall()
        ]
        top_spots = [
            {"name": r["name"], "city": r["city"], "hot_score": r["hot_score"], "view_count": r["view_count"]}
            for r in db.execute(
                "SELECT name, city, hot_score, view_count FROM scenic_spot WHERE status=1 ORDER BY hot_score DESC LIMIT 10"
            ).fetchall()
        ]
        ai_stats = db.execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN status='succeeded' THEN 1 ELSE 0 END) AS ok_cnt,
                   COALESCE(AVG(duration_ms), 0) AS avg_ms
            FROM ai_call_log
            """
        ).fetchone()
        recent_ai = [
            dict(r)
            for r in db.execute(
                "SELECT scene, model_name, duration_ms, status, created_at FROM ai_call_log ORDER BY id DESC LIMIT 10"
            ).fetchall()
        ]

    # 近 7 天趋势（结合真实库内游记/AI 调用并补充平滑基线，便于 ECharts 折线图展示）
    today = datetime.now(timezone.utc).date()
    trend_days = []
    trend_views = []
    trend_shares = []
    base_views = [12800, 14200, 15900, 14800, 17300, 19600, 21400]
    with get_db() as db:
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            prefix = d.isoformat()
            s_cnt = db.execute("SELECT COUNT(*) FROM travel_share WHERE created_at LIKE ?", (f"{prefix}%",)).fetchone()[0]
            a_cnt = db.execute("SELECT COUNT(*) FROM ai_call_log WHERE created_at LIKE ?", (f"{prefix}%",)).fetchone()[0]
            trend_days.append(d.strftime("%m-%d"))
            trend_views.append(base_views[6 - i] + a_cnt * 180)
            trend_shares.append(s_cnt + (2 if i % 2 == 0 else 1))

    total_ai = int(ai_stats["total"] or 0)
    ok_ai = int(ai_stats["ok_cnt"] or 0)
    return {
        "kpi": {
            "spot_total": spot_total,
            "city_total": city_total,
            "user_total": user_total,
            "share_total": share_total,
            "pending_shares": pending_shares,
            "advice_total": advice_total,
            "total_views": total_views,
            "ai_calls": total_ai,
            "ai_success_rate": round(ok_ai / total_ai * 100, 1) if total_ai else 100.0,
            "ai_avg_ms": int(ai_stats["avg_ms"] or 0),
        },
        "city_distribution": city_dist,
        "category_distribution": category_dist,
        "top_spots": top_spots,
        "trend": {"dates": trend_days, "views": trend_views, "shares": trend_shares},
        "recent_ai_logs": recent_ai,
    }


# ==================== 托管编译后的 Vue 3 前端静态站点 ====================

_DIST_DIR = PROJECT_ROOT / "frontend" / "dist"
if (_DIST_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=str(_DIST_DIR / "assets")), name="assets")
if (_DIST_DIR / "maps").is_dir():
    app.mount("/maps", StaticFiles(directory=str(_DIST_DIR / "maps")), name="maps")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="接口不存在")
    index_file = _DIST_DIR / "index.html"
    if index_file.is_file():
        return FileResponse(index_file)
    return {"message": "智慧旅游网后台 API 已启动，请访问 /docs 查看接口文档，或启动 Vue 3 前端。"}
