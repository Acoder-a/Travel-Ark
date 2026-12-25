"""百度地图官方 MCP 客户端（Streamable HTTP）：实时天气、真实道路轨迹与真实交通耗时。"""
from __future__ import annotations

import asyncio
from datetime import timedelta
import json
import logging
import math
import re
import time
from typing import Any
from urllib.parse import urlencode

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from .config import settings
from .db import get_db, now_iso

logger = logging.getLogger(__name__)


class _RedactAkFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return "ak=" not in record.getMessage().lower()


for _lname in ("httpx", "httpcore", "mcp.client.streamable_http"):
    _lg = logging.getLogger(_lname)
    if not any(isinstance(f, _RedactAkFilter) for f in _lg.filters):
        _lg.addFilter(_RedactAkFilter())


def gcj02_to_bd09(gg_lng: float, gg_lat: float) -> tuple[float, float]:
    """GCJ-02（高德/国测局）转 BD-09（百度 MCP 所需坐标系）。"""
    x_pi = math.pi * 3000.0 / 180.0
    z = math.sqrt(gg_lng * gg_lng + gg_lat * gg_lat) + 0.00002 * math.sin(gg_lat * x_pi)
    theta = math.atan2(gg_lat, gg_lng) + 0.000003 * math.cos(gg_lng * x_pi)
    bd_lng = z * math.cos(theta) + 0.0065
    bd_lat = z * math.sin(theta) + 0.006
    return round(bd_lng, 6), round(bd_lat, 6)


def bd09_to_gcj02(bd_lng: float, bd_lat: float) -> tuple[float, float]:
    """BD-09（百度返回）转 GCJ-02（与高德实景底图完全对齐）。"""
    x_pi = math.pi * 3000.0 / 180.0
    x = bd_lng - 0.0065
    y = bd_lat - 0.006
    z = math.sqrt(x * x + y * y) - 0.00002 * math.sin(y * x_pi)
    theta = math.atan2(y, x) - 0.000003 * math.cos(x * x_pi)
    gg_lng = z * math.cos(theta)
    gg_lat = z * math.sin(theta)
    return round(gg_lng, 6), round(gg_lat, 6)


def _log_mcp_call(user_id: int | None, scene: str, started: float, status: str) -> None:
    ms = int((time.monotonic() - started) * 1000)
    try:
        with get_db() as db:
            db.execute(
                "INSERT INTO ai_call_log(user_id, scene, model_name, duration_ms, status, created_at) VALUES (?,?,?,?,?,?)",
                (user_id, scene, "baidu_maps_mcp", ms, status, now_iso()),
            )
    except Exception:
        pass


def _extract_mcp_json(result: Any) -> dict[str, Any] | None:
    structured = getattr(result, "structuredContent", None)
    if isinstance(structured, dict):
        return structured
    for block in getattr(result, "content", None) or []:
        text = getattr(block, "text", None)
        if isinstance(text, str):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return parsed
            except (ValueError, TypeError):
                continue
    return None


def _no_proxy_client_factory(
    headers: dict[str, str] | None = None,
    timeout: httpx.Timeout | None = None,
    auth: httpx.Auth | None = None,
) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers=headers,
        timeout=timeout or httpx.Timeout(20.0, read=25.0),
        auth=auth,
        trust_env=False,
    )


async def call_baidu_mcp_tools(
    calls: list[tuple[str, dict[str, Any]]],
    *,
    user_id: int | None = None,
    scene: str = "MCP_MAP",
) -> list[dict[str, Any] | None]:
    """
    【百度地图官方 MCP 统一调用器（工具层核心）】
    通过官方 Python `mcp` SDK 的 Streamable HTTP 协议连接 https://mcp.map.baidu.com/mcp，
    并在“单次会话（ClientSession）”中用 asyncio.gather 并发调用多个远程 MCP 工具
    （如 map_weather、map_directions、map_geocode），大幅降低重复握手耗时。
    """
    if not settings.baidu_maps_ak or not calls:
        return [None] * len(calls)

    started = time.monotonic()
    url = "https://mcp.map.baidu.com/mcp?" + urlencode({"ak": settings.baidu_maps_ak})
    outputs: list[dict[str, Any] | None] = [None] * len(calls)

    try:
        # 建立 Streamable HTTP 长连接（_no_proxy_client_factory 强制 trust_env=False 绕开本地代理 TLS 问题）
        async with streamablehttp_client(
            url,
            timeout=timedelta(seconds=18),
            sse_read_timeout=timedelta(seconds=25),
            httpx_client_factory=_no_proxy_client_factory,
        ) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                # MCP 协议标准握手初始化
                await session.initialize()

                async def _run_one(idx: int, tool_name: str, args: dict[str, Any]) -> None:
                    try:
                        # 远程调用百度 MCP 工具（tool_name 即 "map_directions" / "map_weather" / "map_geocode"）
                        res = await session.call_tool(tool_name, args)
                        parsed = _extract_mcp_json(res)
                        if isinstance(parsed, dict) and parsed.get("status", 0) in (0, "0"):
                            outputs[idx] = parsed
                    except Exception:
                        outputs[idx] = None

                # 在同一个 MCP 会话内并发派发全部工具调用请求
                await asyncio.gather(*(_run_one(i, name, args) for i, (name, args) in enumerate(calls)))

        ok_any = any(o is not None for o in outputs)
        _log_mcp_call(user_id, scene, started, "succeeded" if ok_any else "empty")
        return outputs
    except Exception as exc:
        logger.warning("Baidu Maps MCP call failed: %s", exc)
        _log_mcp_call(user_id, scene, started, "failed")
        return outputs


def _parse_direction_route(raw: dict[str, Any]) -> dict[str, Any] | None:
    routes = (raw.get("result") or {}).get("routes") or []
    if not routes or not isinstance(routes[0], dict):
        return None
    route = routes[0]
    try:
        distance_m = float(route.get("distance", 0))
        duration_s = float(route.get("duration", 0))
    except (TypeError, ValueError):
        return None

    coords_gcj02: list[list[float]] = []
    instructions: list[str] = []

    def walk(steps: Any) -> None:
        if isinstance(steps, list):
            for st in steps:
                walk(st)
        elif isinstance(steps, dict):
            inst = re.sub(r"<[^>]+>", "", str(steps.get("instruction") or steps.get("instructions") or "")).strip()
            if inst:
                instructions.append(inst[:120])
            path = steps.get("path")
            if isinstance(path, str) and path:
                for pair in path.split(";"):
                    parts = pair.split(",")
                    if len(parts) != 2:
                        continue
                    try:
                        bd_lng, bd_lat = float(parts[0]), float(parts[1])
                        if -180 <= bd_lng <= 180 and -90 <= bd_lat <= 90:
                            glng, glat = bd09_to_gcj02(bd_lng, bd_lat)
                            # Leaflet 使用 [lat, lng]
                            if not coords_gcj02 or (
                                abs(coords_gcj02[-1][0] - glat) > 1e-6 or abs(coords_gcj02[-1][1] - glng) > 1e-6
                            ):
                                coords_gcj02.append([glat, glng])
                    except ValueError:
                        continue
            for key in ("steps", "sub_steps", "schemes"):
                if key in steps:
                    walk(steps[key])

    walk(route.get("steps") or [])
    # 轨迹过密时适度抽稀，保持平滑且减小 JSON 体积
    if len(coords_gcj02) > 90:
        step_n = max(1, len(coords_gcj02) // 80)
        coords_gcj02 = coords_gcj02[::step_n] + [coords_gcj02[-1]]

    return {
        "distance_m": round(distance_m),
        "duration_s": round(duration_s),
        "duration_min": max(1, round(duration_s / 60.0)),
        "path": coords_gcj02,
        "instructions": instructions[:6],
    }


def _parse_weather(raw: dict[str, Any]) -> dict[str, Any] | None:
    result = raw.get("result") or {}
    if not isinstance(result, dict):
        return None
    now = result.get("now") or {}
    loc = result.get("location") or {}
    forecasts_raw = result.get("forecasts") or []
    if not now and not forecasts_raw:
        return None
    forecasts = []
    for f in forecasts_raw[:4]:
        if not isinstance(f, dict):
            continue
        forecasts.append(
            {
                "date": str(f.get("date") or ""),
                "week": str(f.get("week") or ""),
                "text_day": str(f.get("text_day") or ""),
                "text_night": str(f.get("text_night") or ""),
                "low": f.get("low"),
                "high": f.get("high"),
                "wc_day": str(f.get("wc_day") or ""),
            }
        )
    return {
        "city": str(loc.get("city") or loc.get("name") or ""),
        "district": str(loc.get("name") or ""),
        "temp": now.get("temp"),
        "feels_like": now.get("feels_like"),
        "text": str(now.get("text") or ""),
        "rh": now.get("rh"),
        "wind_class": str(now.get("wind_class") or ""),
        "wind_dir": str(now.get("wind_dir") or ""),
        "uptime": str(now.get("uptime") or ""),
        "forecasts": forecasts,
        "source": "百度地图 MCP",
    }


async def fetch_spot_mcp_weather_and_route(
    *,
    center_gcj02: tuple[float, float],
    route_stops_gcj02: list[tuple[str, float, float]],
    mode: str = "walking",
    user_id: int | None = None,
) -> dict[str, Any]:
    """一次 MCP 会话同时获取：景区实时天气 + 路线各相邻站点的真实道路轨迹与真实交通耗时。"""
    c_lat, c_lng = center_gcj02
    c_bd_lng, c_bd_lat = gcj02_to_bd09(c_lng, c_lat)

    # 百度 map_weather 传经度在前 "lng,lat"；map_directions 传纬度在前 "lat,lng"
    calls: list[tuple[str, dict[str, Any]]] = [
        ("map_weather", {"location": f"{c_bd_lng},{c_bd_lat}", "data_type": "all"}),
    ]
    leg_pairs: list[tuple[str, str]] = []
    for i in range(len(route_stops_gcj02) - 1):
        id_a, lat_a, lng_a = route_stops_gcj02[i]
        id_b, lat_b, lng_b = route_stops_gcj02[i + 1]
        bd_lng_a, bd_lat_a = gcj02_to_bd09(lng_a, lat_a)
        bd_lng_b, bd_lat_b = gcj02_to_bd09(lng_b, lat_b)
        calls.append(
            (
                "map_directions",
                {
                    "origin": f"{bd_lat_a},{bd_lng_a}",
                    "destination": f"{bd_lat_b},{bd_lng_b}",
                    "model": mode,
                },
            )
        )
        leg_pairs.append((id_a, id_b))

    results = await call_baidu_mcp_tools(calls, user_id=user_id, scene="MCP_ROUTE_WEATHER")
    weather = _parse_weather(results[0]) if results and results[0] else None

    legs: list[dict[str, Any]] = []
    full_path: list[list[float]] = []
    total_dist_m = 0
    total_dur_s = 0

    for idx, (id_a, id_b) in enumerate(leg_pairs):
        raw = results[idx + 1] if idx + 1 < len(results) else None
        parsed = _parse_direction_route(raw) if raw else None
        if parsed and parsed["path"]:
            total_dist_m += parsed["distance_m"]
            total_dur_s += parsed["duration_s"]
            legs.append(
                {
                    "from_id": id_a,
                    "to_id": id_b,
                    "distance_m": parsed["distance_m"],
                    "duration_s": parsed["duration_s"],
                    "duration_min": parsed["duration_min"],
                    "mode": mode,
                    "path": parsed["path"],
                    "instructions": parsed["instructions"],
                    "source": "百度地图 MCP",
                }
            )
            full_path.extend(parsed["path"])

    return {
        "weather": weather,
        "route_mcp": {
            "mode": mode,
            "total_distance_m": total_dist_m,
            "total_duration_s": total_dur_s,
            "total_duration_min": max(1, round(total_dur_s / 60.0)) if total_dur_s else 0,
            "path": full_path,
            "legs": legs,
            "mcp_verified": bool(legs),
        },
    }


async def fetch_city_mcp_weather(city: str, lat: float | None = None, lng: float | None = None, user_id: int | None = None) -> dict[str, Any] | None:
    """获取目标城市实时天气（供 AI 行程规划结合真实天气给出穿衣与避雨建议）。"""
    if not settings.baidu_maps_ak:
        return None
    if lat is not None and lng is not None:
        bd_lng, bd_lat = gcj02_to_bd09(float(lng), float(lat))
        res = await call_baidu_mcp_tools(
            [("map_weather", {"location": f"{bd_lng},{bd_lat}", "data_type": "all"})],
            user_id=user_id,
            scene="MCP_WEATHER",
        )
        return _parse_weather(res[0]) if res and res[0] else None

    # 若无经纬度则先 map_geocode 再查天气
    geo_res = await call_baidu_mcp_tools(
        [("map_geocode", {"address": city})],
        user_id=user_id,
        scene="MCP_GEOCODE",
    )
    loc = ((geo_res[0] or {}).get("result") or {}).get("location") if geo_res and geo_res[0] else None
    if not isinstance(loc, dict) or "lng" not in loc or "lat" not in loc:
        return None
    w_res = await call_baidu_mcp_tools(
        [("map_weather", {"location": f"{loc['lng']},{loc['lat']}", "data_type": "all"})],
        user_id=user_id,
        scene="MCP_WEATHER",
    )
    return _parse_weather(w_res[0]) if w_res and w_res[0] else None


# 国内主要航司免费托运行李规则参考（经济舱常规票价；特价裸票以航司出票页为准）
_FULL_SERVICE_AIRLINES = (
    "中国国航", "国航", "CA", "东方航空", "东航", "MU", "南方航空", "南航", "CZ",
    "海南航空", "海航", "HU", "四川航空", "川航", "3U", "深圳航空", "深航", "ZH",
    "厦门航空", "厦航", "MF", "山东航空", "山航", "SC", "吉祥航空", "HO",
    "上海航空", "FM", "重庆航空", "OQ", "西藏航空", "TV", "长龙航空", "GJ",
    "华夏航空", "G5", "昆明航空", "KY", "奥凯航空", "BK", "成都航空", "EU",
)
_LOW_COST_AIRLINES = (
    "春秋航空", "春秋", "9C", "九元航空", "九元", "AQ", "中国联合航空", "中联航", "KN",
    "西部航空", "PN", "祥鹏航空", "8L", "乌鲁木齐航空", "UQ", "首都航空", "JD",
    "天津航空", "GS", "北部湾航空", "GX", "长安航空", "9H", "金鹏航空", "Y8",
)


def _evaluate_baggage_policy(mode: str, airline_or_name: str) -> dict[str, Any]:
    """
    【规则引擎：免费托运行李判定】
    根据承运类型与航司名称/二字代码自动给出前端托运标签：
      - 高铁/动车 -> 免费行李 20kg；
      - 低成本/廉航（春秋/九元/中联航/西部/祥鹏/首都等）-> 橙色预警「通常无免费托运」；
      - 全服务航司（国航/东航/南航/海航/川航/深航/厦航等）-> 绿色标注「含免费托运 20kg」。
    """
    if mode == "train":
        return {
            "free_checked": True,
            "badge": "免费行李 20kg",
            "detail": "高铁/动车每位成人可免费携带 20kg 行李（长宽高之和 ≤ 130cm），无需额外托运费。",
        }
    if mode == "flight":
        txt = airline_or_name.upper()
        for kw in _LOW_COST_AIRLINES:
            if kw.upper() in txt:
                return {
                    "free_checked": False,
                    "badge": "廉航·通常无免费托运",
                    "detail": "低成本航空特价舱一般不含免费托运行李额（仅含 5-7kg 手提），建议提前在航司 App 购买托运额更省钱。",
                }
        for kw in _FULL_SERVICE_AIRLINES:
            if kw.upper() in txt:
                return {
                    "free_checked": True,
                    "badge": "含免费托运 20kg",
                    "detail": "全服务航司标准经济舱通常含 20kg 免费托运行李 + 5-8kg 手提行李（部分超低价基础经济舱除外，下单请核对）。",
                }
        return {
            "free_checked": True,
            "badge": "以出票舱位托运额为准",
            "detail": "普通全服务航班大多含 20kg 免费托运，廉航或特价裸票可能不含托运，购票时请注意舱位行李说明。",
        }
    return {
        "free_checked": True,
        "badge": "常规随身行李",
        "detail": "常规客运可免费随身携带标准行李。",
    }


def _extract_intercity_segments(steps: Any) -> list[dict[str, Any]]:
    segments: list[dict[str, Any]] = []

    def walk(val: Any) -> None:
        if isinstance(val, list):
            for item in val:
                walk(item)
        elif isinstance(val, dict):
            veh = val.get("vehicle_info")
            if isinstance(veh, dict):
                detail = veh.get("detail") if isinstance(veh.get("detail"), dict) else {}
                vtype = veh.get("type")
                kind = {1: "train", 2: "flight", 3: "bus", 4: "driving", 5: "walking", 6: "coach"}.get(vtype, "transit")
                if kind in {"train", "flight", "coach"}:
                    start_info = detail.get("start_info") if isinstance(detail.get("start_info"), dict) else {}
                    end_info = detail.get("end_info") if isinstance(detail.get("end_info"), dict) else {}
                    name = str(detail.get("name") or "").strip()
                    airlines = str(detail.get("airlines") or "").strip()
                    dep_station = str(detail.get("departure_station") or detail.get("on_station") or "").strip()
                    arr_station = str(detail.get("arrive_station") or detail.get("off_station") or "").strip()
                    dep_time = str(start_info.get("start_time") or detail.get("departure_time") or "").strip()
                    arr_time = str(end_info.get("end_time") or detail.get("arrive_time") or "").strip()
                    price_val = None
                    if detail.get("price") is not None:
                        try:
                            p = float(detail["price"])
                            if math.isfinite(p) and p >= 0:
                                price_val = round(p)
                        except (TypeError, ValueError):
                            pass
                    seg = {
                        "mode": kind,
                        "name": name,
                        "airlines": airlines,
                        "departure_station": dep_station,
                        "arrive_station": arr_station,
                        "departure_time": dep_time,
                        "arrive_time": arr_time,
                        "price": price_val,
                        "baggage": _evaluate_baggage_policy(kind, f"{airlines} {name}"),
                    }
                    if seg not in segments:
                        segments.append(seg)
            for key in ("schemes", "sub_steps", "steps"):
                if key in val:
                    walk(val[key])

    walk(steps)
    return segments


async def fetch_intercity_transport(
    *,
    origin: str,
    destination: str,
    departure_date: str = "",
    transport_mode: str = "智能推荐",
    user_id: int | None = None,
) -> dict[str, Any] | None:
    """结合百度地图 MCP 地理编码 + 百度跨城交通 API，获取真实航班/高铁方案与免费托运行李政策。"""
    origin_c = origin.strip()
    dest_c = destination.strip()
    if not origin_c or not dest_c or origin_c == dest_c or not settings.baidu_maps_ak:
        return None

    from datetime import date as _date

    try:
        dep_dt = _date.fromisoformat(departure_date) if departure_date else (_date.today() + timedelta(days=1))
    except ValueError:
        dep_dt = _date.today() + timedelta(days=1)
    dep_iso = dep_dt.isoformat()
    dep_compact = dep_dt.strftime("%Y%m%d")

    # 1. 单次百度地图 MCP 会话解析出发地与目的地坐标（超时则自动降级到百度地理编码 API 兜底）
    geo_res = await call_baidu_mcp_tools(
        [
            ("map_geocode", {"address": origin_c}),
            ("map_geocode", {"address": dest_c}),
        ],
        user_id=user_id,
        scene="MCP_INTERCITY_GEO",
    )
    loc_o = ((geo_res[0] or {}).get("result") or {}).get("location") if geo_res and geo_res[0] else None
    loc_d = ((geo_res[1] or {}).get("result") or {}).get("location") if geo_res and len(geo_res) > 1 and geo_res[1] else None

    async def _rest_geocode(addr: str) -> dict[str, Any] | None:
        try:
            async with httpx.AsyncClient(timeout=10.0, trust_env=False) as client:
                r = await client.get(
                    "https://api.map.baidu.com/geocoding/v3/",
                    params={"address": addr, "output": "json", "ak": settings.baidu_maps_ak},
                )
                d = r.json()
                if d.get("status") == 0:
                    return (d.get("result") or {}).get("location")
        except Exception:
            return None
        return None

    if not isinstance(loc_o, dict):
        loc_o = await _rest_geocode(origin_c)
    if not isinstance(loc_d, dict):
        loc_d = await _rest_geocode(dest_c)
    if not isinstance(loc_o, dict) or not isinstance(loc_d, dict):
        return None

    started = time.monotonic()

    async def _query_transit(trans_type: int) -> list[dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=18.0, trust_env=False) as client:
                resp = await client.get(
                    "https://api.map.baidu.com/direction/v2/transit",
                    params={
                        "origin": f"{loc_o['lat']},{loc_o['lng']}",
                        "destination": f"{loc_d['lat']},{loc_d['lng']}",
                        "coord_type": "bd09ll",
                        "output": "json",
                        "page_size": 8,
                        "departure_date": dep_compact,
                        "tactics_intercity": 2,
                        "trans_type_intercity": trans_type,  # 0 火车优先, 1 飞机优先
                        "ak": settings.baidu_maps_ak,
                    },
                )
                resp.raise_for_status()
                raw = resp.json()
        except Exception:
            return []
        if raw.get("status") not in (0, "0"):
            return []

        opts: list[dict[str, Any]] = []
        for route in (raw.get("result") or {}).get("routes") or []:
            if not isinstance(route, dict):
                continue
            segs = _extract_intercity_segments(route.get("steps") or [])
            if not segs:
                continue
            main_seg = next((s for s in segs if s["mode"] in {"flight", "train"}), segs[0])
            try:
                dur_s = float(route.get("duration", 0))
                dist_m = float(route.get("distance", 0))
            except (TypeError, ValueError):
                continue
            price = None
            if route.get("price") is not None:
                try:
                    p = float(route["price"])
                    if math.isfinite(p) and p >= 0:
                        price = round(p)
                except (TypeError, ValueError):
                    pass
            if price is None and main_seg.get("price") is not None:
                price = main_seg["price"]

            opts.append(
                {
                    "mode": main_seg["mode"],
                    "mode_label": "飞机" if main_seg["mode"] == "flight" else ("高铁/火车" if main_seg["mode"] == "train" else "城际客运"),
                    "code": main_seg["name"] or "直达班次",
                    "carrier": main_seg["airlines"] or ("中国铁路" if main_seg["mode"] == "train" else "国内航司"),
                    "departure_station": main_seg["departure_station"] or origin_c,
                    "arrive_station": main_seg["arrive_station"] or dest_c,
                    "departure_time": main_seg["departure_time"],
                    "arrive_time": main_seg["arrive_time"],
                    "duration_min": max(1, round(dur_s / 60.0)),
                    "distance_km": round(dist_m / 1000.0),
                    "price": price,
                    "baggage": main_seg["baggage"],
                }
            )
        return opts

    # 智能推荐时同时查火车(0)和飞机(1)，方便对比机票与高铁票！
    if transport_mode == "飞机优先":
        flight_opts = await _query_transit(1)
        train_opts = []
    elif transport_mode == "高铁/火车":
        train_opts = await _query_transit(0)
        flight_opts = []
    else:
        train_opts, flight_opts = await asyncio.gather(_query_transit(0), _query_transit(1))

    # 去重合并并按票价/耗时排序，优先保留飞机和高铁代表方案
    seen_keys: set[tuple[str, str]] = set()
    merged: list[dict[str, Any]] = []
    for item in [*flight_opts[:4], *train_opts[:4]]:
        k = (item["mode"], item["code"])
        if k in seen_keys:
            continue
        seen_keys.add(k)
        merged.append(item)

    _log_mcp_call(user_id, "MCP_INTERCITY", started, "succeeded" if merged else "empty")
    return {
        "origin": origin_c,
        "destination": dest_c,
        "departure_date": dep_iso,
        "transport_mode": transport_mode,
        "options": merged[:6],
        "baggage_guide": "提示：国航/东航/南航/海航/川航/深航/厦航/山航/吉祥等全服务航司标准经济舱通常含 20kg 免费托运；春秋/九元/中联航/西部/祥鹏等廉航特价票通常不含免费托运；高铁/动车默认免费携带 20kg 行李。",
        "source": "百度地图 MCP + 跨城交通",
    }
