"""AI 旅游智能引擎：复用 Qwen (qwen3.7-flash 非思考极速模式) 与百度地图 POI 检索，并具备全离线安全兜底。"""
from __future__ import annotations

import json
import re
import time
from typing import Any

import httpx

from .config import settings
from .db import get_db, now_iso


def _log_ai_call(user_id: int | None, scene: str, model_name: str, started: float, status: str) -> None:
    """【可观测性审计】记录每一次 AI 调用的场景、模型、耗时(ms)与状态，写入 ai_call_log 供管理员大屏监控。"""
    ms = int((time.monotonic() - started) * 1000)
    try:
        with get_db() as db:
            db.execute(
                "INSERT INTO ai_call_log(user_id, scene, model_name, duration_ms, status, created_at) VALUES (?,?,?,?,?,?)",
                (user_id, scene, model_name, ms, status, now_iso()),
            )
    except Exception:
        pass


async def _qwen_chat(system: str, user: str, *, max_tokens: int = 800) -> str | None:
    """
    【大模型统一底层封装】
    调用兼容 OpenAI Chat Completions 格式的 Qwen 千问接口（默认 qwen/qwen3.7-flash）。
    - enable_thinking=False：关闭深度思考以换取 1~2 秒极速响应；
    - trust_env=False：禁止继承系统代理环境变量，防止 Windows 下 TLS 握手中断；
    - 正则过滤 <think> 标签：防止部分模型偶发输出思维链污染 JSON 解析。
    """
    if not settings.qnai_api_key:
        return None
    payload = {
        "model": settings.model_flash,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.5,
        "stream": False,
        "enable_thinking": False,
    }
    try:
        async with httpx.AsyncClient(timeout=25.0, trust_env=False) as client:
            resp = await client.post(
                f"{settings.qnai_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.qnai_api_key}"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"].get("content", "")
            return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    except Exception:
        return None


async def generate_spot_recommendation(spot: dict[str, Any], user_id: int | None = None) -> str:
    started = time.monotonic()
    prompt = (
        f"请为景点「{spot['name']}」（位于{spot['city']}，类型：{spot['category']}，门票：{spot['ticket_price']}元，"
        f"简介：{spot['description']}）写一句精炼有吸引力的旅行推荐语（35-65字，含实用游览小贴士）。只输出推荐语本身。"
    )
    reply = await _qwen_chat("你是资深旅游编辑，语言简洁真诚，不夸大。", prompt, max_tokens=160)
    if reply:
        _log_ai_call(user_id, "RECOMMEND", settings.model_flash, started, "succeeded")
        return reply[:160]
    _log_ai_call(user_id, "RECOMMEND", "local_rule", started, "fallback")
    price_tip = "免费开放" if float(spot.get("ticket_price") or 0) <= 0 else f"参考门票¥{spot['ticket_price']}"
    return f"{spot['city']}{spot['category']}代表景点（{price_tip}），建议错峰游览并预留2-3小时深度打卡。"


async def summarize_share(title: str, content: str, user_id: int | None = None) -> tuple[str, str]:
    started = time.monotonic()
    reply = await _qwen_chat(
        "你是旅游社区编辑。只返回严格 JSON：{\"summary\":\"30-60字摘要\",\"tags\":[\"标签1\",\"标签2\",\"标签3\"]}，不要 Markdown。",
        f"标题：{title}\n正文：{content[:1500]}",
        max_tokens=220,
    )
    if reply:
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", reply, flags=re.S).strip()
        try:
            parsed = json.loads(cleaned)
            summary = str(parsed.get("summary") or "").strip()[:160]
            tags = ",".join(str(t).strip()[:16] for t in (parsed.get("tags") or [])[:5] if str(t).strip())
            if summary:
                _log_ai_call(user_id, "SHARE_SUMMARY", settings.model_flash, started, "succeeded")
                return summary, tags
        except Exception:
            pass
    _log_ai_call(user_id, "SHARE_SUMMARY", "local_rule", started, "fallback")
    return (content.strip()[:70] + ("…" if len(content.strip()) > 70 else "")), "旅游分享,攻略"


def _budget_breakdown(budget: float, days: int, people: int) -> dict[str, Any]:
    """【确定性预算引擎】不让大模型自由心算金额（防止算术幻觉），按文旅经典五维比例精确拆分预算。"""
    total = max(200.0, float(budget))
    return {
        "total": round(total, 2),
        "per_day": round(total / max(1, days), 2),
        "per_person": round(total / max(1, people), 2),
        "allocation": {
            "住宿": round(total * 0.35, 2),
            "餐饮": round(total * 0.25, 2),
            "往返大交通": round(total * 0.20, 2),
            "市内交通": round(total * 0.15, 2),
            "门票及备用": round(total * 0.05, 2),
        },
    }


async def generate_travel_advice(
    *,
    origin: str = "北京",
    destination: str,
    departure_date: str = "",
    days: int,
    people: int,
    budget: float,
    preferences: list[str],
    db_spots: list[dict[str, Any]],
    weather: dict[str, Any] | None = None,
    intercity: dict[str, Any] | None = None,
    user_id: int | None = None,
) -> tuple[str, dict[str, Any], str]:
    """
    【核心旅行规划 Agent 推理函数】
    输入：出发地/目的地/天数/人数/预算/偏好 + 已核验的真实候选景点 + 百度 MCP 实时天气 + 跨城航班/高铁方案。
    输出：(行程总结摘要, 完整结构化 plan 字典, 生成模式标记 'AI_QWEN' 或 'LOCAL_PLANNER')。
    """
    started = time.monotonic()
    # 1. 先用确定性算法算好五维预算（住宿35%/餐饮25%/大交通20%/市内15%/门票5%）
    budget_info = _budget_breakdown(budget, days, people)
    # 2. 精简本地数据库查出的真实候选景点字段，控制 Prompt Token 长度同时锚定真实景点名
    spot_briefs = [
        {"name": s["name"], "category": s["category"], "ticket_price": s["ticket_price"], "open_hours": s["open_hours"]}
        for s in db_spots[:12]
    ]
    # 3. 构造 System Prompt：强约束 JSON 输出 Schema，明确要求“不编造不存在的虚假地名”
    system = (
        "你是专业智慧旅游规划 Agent。请严格返回 JSON 对象（不要 Markdown 代码块），格式：\n"
        '{"summary":"一句话行程亮点(30-70字)","days":[{"day":1,"theme":"主题","stops":[{"time":"09:00","name":"景点名","stay":"2小时","tip":"游玩建议"}],"transport":"当日交通建议","food":"美食推荐"}],'
        '"tips":["避坑或实用建议1","建议2","建议3"]}\n'
        "如果候选景点列表非空，请优先编排其中的真实景点，不编造不存在的虚假地名。"
    )
    # 4. 构造 User Prompt：将用户需求 + 本地真实景点 + 实时天气 + 跨城交通统一打包为 JSON 喂给大模型
    user_prompt = json.dumps(
        {
            "origin": origin,
            "destination": destination,
            "departure_date": departure_date,
            "days": days,
            "people": people,
            "budget_cny": budget,
            "preferences": preferences,
            "verified_spots": spot_briefs,
            "live_weather": weather or {},
            "intercity_options": (intercity or {}).get("options", [])[:4],
        },
        ensure_ascii=False,
    )
    # 5. 发起大模型推理，清洗可能残留的 ```json 围栏并校验 days 结构完整性
    reply = await _qwen_chat(system, user_prompt, max_tokens=1600)
    if reply:
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", reply, flags=re.S).strip()
        try:
            parsed = json.loads(cleaned)
            if isinstance(parsed, dict) and isinstance(parsed.get("days"), list) and parsed["days"]:
                summary = str(parsed.get("summary") or f"{destination}{days}日精品行程方案").strip()[:200]
                plan = {
                    "origin": origin,
                    "destination": destination,
                    "departure_date": (intercity or {}).get("departure_date") or departure_date,
                    "days": parsed["days"],
                    "tips": parsed.get("tips") or ["建议热门场馆提前线上实名预约。", "合理安排午休，避免高强度赶路。"],
                    "budget": budget_info,
                    "weather": weather,
                    "intercity": intercity,
                }
                _log_ai_call(user_id, "ADVICE", settings.model_flash, started, "succeeded")
                return summary, plan, "AI_QWEN"
        except Exception:
            pass

    # 6. 【容错降级兜底】若模型超时、未配置 Key 或 JSON 解析失败，无缝切回本地规则规划器，保证 100% 出方案
    _log_ai_call(user_id, "ADVICE", "local_planner", started, "fallback")
    per_day = max(1, min(3, (len(db_spots) + days - 1) // max(1, days))) if db_spots else 2
    plan_days = []
    for d in range(days):
        chunk = db_spots[d * per_day : (d + 1) * per_day]
        stops = []
        times = ["09:00", "13:30", "17:30"]
        if chunk:
            for idx, s in enumerate(chunk):
                stops.append(
                    {
                        "time": times[idx % len(times)],
                        "name": s["name"],
                        "stay": "2.5小时",
                        "tip": s.get("ai_recommend_reason") or s.get("description", "")[:50],
                    }
                )
        else:
            stops = [
                {"time": "09:30", "name": f"{destination}核心地标景区", "stay": "3小时", "tip": "上午光线佳、游客相对较少。"},
                {"time": "14:30", "name": f"{destination}历史文化/美食街区", "stay": "2.5小时", "tip": "品尝当地特色小吃并打卡夜景。"},
            ]
        plan_days.append(
            {
                "day": d + 1,
                "theme": f"{destination}第{d + 1}天 · {' / '.join(preferences[:2]) if preferences else '经典深度游'}",
                "stops": stops,
                "transport": "优先地铁/景区直通车，跨区景点可结合网约车节省时间。",
                "food": f"{destination}本地老字号与夜市特色小吃",
            }
        )
    summary = f"为你定制的{destination}{days}天{people}人游方案（预算¥{int(budget)}），优先串联高评分热门景点并做好体力缓冲。"
    plan = {
        "origin": origin,
        "destination": destination,
        "departure_date": (intercity or {}).get("departure_date") or departure_date,
        "days": plan_days,
        "tips": [
            "热门博物馆与核心景区建议提前3-7天在官方小程序预约。",
            "旺季住宿建议选在地铁换乘站附近，大幅减少通勤时间。",
            "行程已按每日2-3个核心站点控制节奏，兼顾体验与休息。",
        ],
        "budget": budget_info,
        "weather": weather,
        "intercity": intercity,
    }
    return summary, plan, "LOCAL_PLANNER"


async def sync_baidu_city_pois(city: str, user_id: int | None = None) -> list[dict[str, Any]]:
    """调用百度地图 Web Place API 实时检索任意国内城市热门旅游景点。"""
    started = time.monotonic()
    if not settings.baidu_maps_ak:
        _log_ai_call(user_id, "POI_SYNC", "baidu_maps", started, "no_ak")
        return []
    try:
        async with httpx.AsyncClient(timeout=12.0, trust_env=False) as client:
            resp = await client.get(
                "https://api.map.baidu.com/place/v2/search",
                params={
                    "query": "旅游景点",
                    "region": city,
                    "city_limit": "true",
                    "output": "json",
                    "scope": "2",
                    "page_size": 10,
                    "ak": settings.baidu_maps_ak,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("status") != 0:
                _log_ai_call(user_id, "POI_SYNC", "baidu_maps", started, "api_error")
                return []
            results = []
            for item in data.get("results") or []:
                name = str(item.get("name") or "").strip()
                loc = item.get("location") or {}
                if not name or "lng" not in loc or "lat" not in loc:
                    continue
                detail = item.get("detail_info") or {}
                rating_raw = detail.get("overall_rating")
                try:
                    rating = max(4.0, min(5.0, float(rating_raw))) if rating_raw else 4.6
                except ValueError:
                    rating = 4.6
                price_raw = detail.get("price")
                try:
                    price = max(0.0, float(price_raw)) if price_raw else 0.0
                except ValueError:
                    price = 0.0
                tag = str(detail.get("tag") or "")
                category = "自然风光" if any(k in tag + name for k in ("山", "湖", "海", "公园", "湿地")) else "人文历史"
                results.append(
                    {
                        "name": name[:120],
                        "city": city,
                        "category": category,
                        "address": str(item.get("address") or f"{city}市")[:200],
                        "lng": float(loc["lng"]),
                        "lat": float(loc["lat"]),
                        "ticket_price": price,
                        "open_hours": "08:30-17:30",
                        "rating": round(rating, 1),
                        "description": f"来自百度地图实时同步的{city}热门景点（{tag or '旅游景区'}）。",
                    }
                )
            _log_ai_call(user_id, "POI_SYNC", "baidu_maps", started, "succeeded")
            return results
    except Exception:
        _log_ai_call(user_id, "POI_SYNC", "baidu_maps", started, "failed")
        return []
