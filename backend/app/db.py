"""数据库初始化、连接管理与种子数据注入（默认 SQLite 零配置运行，表结构 100% 兼容 MySQL 8.0）。"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import sqlite3
from typing import Any

from .config import settings
from .seed_spots import SEED_SHARES, SEED_SPOTS


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return f"pbkdf2${salt}${dk}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt, expected = stored.split("$", 2)
        if scheme != "pbkdf2":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
        return hmac.compare_digest(actual, expected)
    except ValueError:
        return False


def compute_hot_score(rating: float, view_count: int, favorite_count: int) -> float:
    return round(float(rating) * 20.0 + int(view_count) * 0.015 + int(favorite_count) * 0.05, 2)


@contextmanager
def get_db():
    conn = sqlite3.connect(settings.db_path, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS sys_user (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              username TEXT NOT NULL UNIQUE,
              password_hash TEXT NOT NULL,
              nickname TEXT NOT NULL,
              role TEXT NOT NULL DEFAULT 'USER',
              status INTEGER NOT NULL DEFAULT 1,
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS scenic_spot (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              name TEXT NOT NULL,
              city TEXT NOT NULL,
              category TEXT NOT NULL,
              address TEXT NOT NULL DEFAULT '',
              lng REAL,
              lat REAL,
              ticket_price REAL NOT NULL DEFAULT 0,
              open_hours TEXT NOT NULL DEFAULT '08:30-17:30',
              rating REAL NOT NULL DEFAULT 4.5,
              view_count INTEGER NOT NULL DEFAULT 0,
              favorite_count INTEGER NOT NULL DEFAULT 0,
              hot_score REAL NOT NULL DEFAULT 90.0,
              cover_url TEXT NOT NULL DEFAULT '',
              description TEXT NOT NULL DEFAULT '',
              ai_recommend_reason TEXT NOT NULL DEFAULT '',
              status INTEGER NOT NULL DEFAULT 1,
              created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_spot_city_cat ON scenic_spot(city, category);
            CREATE INDEX IF NOT EXISTS idx_spot_hot ON scenic_spot(hot_score DESC);

            CREATE TABLE IF NOT EXISTS travel_advice (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER NOT NULL,
              destination TEXT NOT NULL,
              days INTEGER NOT NULL DEFAULT 3,
              people INTEGER NOT NULL DEFAULT 2,
              budget REAL NOT NULL DEFAULT 3000,
              preferences TEXT NOT NULL DEFAULT '',
              summary TEXT NOT NULL DEFAULT '',
              plan_json TEXT NOT NULL,
              source_mode TEXT NOT NULL DEFAULT 'AI_QWEN',
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS travel_share (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER NOT NULL,
              spot_id INTEGER,
              title TEXT NOT NULL,
              content TEXT NOT NULL,
              ai_summary TEXT NOT NULL DEFAULT '',
              tags TEXT NOT NULL DEFAULT '',
              images_json TEXT NOT NULL DEFAULT '[]',
              like_count INTEGER NOT NULL DEFAULT 0,
              view_count INTEGER NOT NULL DEFAULT 0,
              audit_status TEXT NOT NULL DEFAULT 'PENDING',
              is_pinned INTEGER NOT NULL DEFAULT 0,
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS travel_share_comment (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              share_id INTEGER NOT NULL,
              user_id INTEGER NOT NULL,
              content TEXT NOT NULL,
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ai_call_log (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER,
              scene TEXT NOT NULL,
              model_name TEXT NOT NULL,
              duration_ms INTEGER NOT NULL DEFAULT 0,
              status TEXT NOT NULL DEFAULT 'succeeded',
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS user_spot_favorite (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER NOT NULL,
              spot_id INTEGER NOT NULL,
              created_at TEXT NOT NULL,
              UNIQUE(user_id, spot_id)
            );

            CREATE TABLE IF NOT EXISTS user_spot_checkin (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER NOT NULL,
              spot_id INTEGER NOT NULL,
              note TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS spot_real_pois (
              spot_id INTEGER PRIMARY KEY,
              pois_json TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS mcp_cache (
              cache_key TEXT PRIMARY KEY,
              payload_json TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );
            """
        )

        # 1. 初始化默认管理员与演示用户
        if db.execute("SELECT COUNT(*) FROM sys_user").fetchone()[0] == 0:
            ts = now_iso()
            db.execute(
                "INSERT INTO sys_user(username, password_hash, nickname, role, status, created_at) VALUES (?,?,?,?,1,?)",
                ("admin", hash_password("admin123"), "系统管理员", "ADMIN", ts),
            )
            db.execute(
                "INSERT INTO sys_user(username, password_hash, nickname, role, status, created_at) VALUES (?,?,?,?,1,?)",
                ("traveler", hash_password("123456"), "爱旅行的小明", "USER", ts),
            )

        # 2. 初始化/增量补充 110+ 全国热门景点（按 name+city 去重，保留已有数据）
        existing_pairs = {
            (r["name"], r["city"])
            for r in db.execute("SELECT name, city FROM scenic_spot").fetchall()
        }
        ts = now_iso()
        for item in SEED_SPOTS:
            if (item["name"], item["city"]) in existing_pairs:
                continue
            hot = compute_hot_score(item["rating"], item["view_count"], item["favorite_count"])
            db.execute(
                """
                INSERT INTO scenic_spot(
                  name, city, category, address, lng, lat, ticket_price, open_hours,
                  rating, view_count, favorite_count, hot_score, description,
                  ai_recommend_reason, status, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?)
                """,
                (
                    item["name"], item["city"], item["category"], item["address"],
                    item["lng"], item["lat"], item["ticket_price"], item["open_hours"],
                    item["rating"], item["view_count"], item["favorite_count"], hot,
                    item["description"], item["ai_recommend_reason"], ts,
                ),
            )

        # 3. 初始化旅游分享与评论
        if db.execute("SELECT COUNT(*) FROM travel_share").fetchone()[0] == 0:
            demo_user = db.execute("SELECT id FROM sys_user WHERE username='traveler'").fetchone()
            uid = demo_user["id"] if demo_user else 1
            base_dt = datetime.now(timezone.utc)
            for idx, share in enumerate(SEED_SHARES):
                spot = db.execute("SELECT id FROM scenic_spot WHERE name=?", (share["spot_name"],)).fetchone()
                spot_id = spot["id"] if spot else None
                created = (base_dt - timedelta(days=idx % 6, hours=idx * 2)).isoformat()
                cur = db.execute(
                    """
                    INSERT INTO travel_share(
                      user_id, spot_id, title, content, ai_summary, tags,
                      like_count, view_count, audit_status, is_pinned, created_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        uid, spot_id, share["title"], share["content"], share["ai_summary"],
                        share["tags"], share["like_count"], share["view_count"],
                        share["audit_status"], share["is_pinned"], created,
                    ),
                )
                if idx < 3:
                    db.execute(
                        "INSERT INTO travel_share_comment(share_id, user_id, content, created_at) VALUES (?,?,?,?)",
                        (cur.lastrowid, 1, "写得非常实用，路线节奏很合理，已推荐置顶！", created),
                    )

        # 4. 初始化近 7 天 AI 调用示例日志（支撑大屏可视化）
        if db.execute("SELECT COUNT(*) FROM ai_call_log").fetchone()[0] == 0:
            base_dt = datetime.now(timezone.utc)
            samples: list[tuple[Any, ...]] = [
                (1, "ADVICE", settings.model_flash, 1420, "succeeded", (base_dt - timedelta(days=5)).isoformat()),
                (1, "RECOMMEND", settings.model_flash, 680, "succeeded", (base_dt - timedelta(days=4)).isoformat()),
                (2, "SHARE_SUMMARY", settings.model_flash, 720, "succeeded", (base_dt - timedelta(days=3)).isoformat()),
                (1, "ADVICE", settings.model_flash, 1650, "succeeded", (base_dt - timedelta(days=2)).isoformat()),
                (1, "POI_SYNC", "baidu_maps", 530, "succeeded", (base_dt - timedelta(days=1)).isoformat()),
                (2, "ADVICE", settings.model_flash, 1180, "succeeded", base_dt.isoformat()),
            ]
            db.executemany(
                "INSERT INTO ai_call_log(user_id, scene, model_name, duration_ms, status, created_at) VALUES (?,?,?,?,?,?)",
                samples,
            )
