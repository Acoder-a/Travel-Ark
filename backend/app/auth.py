"""轻量无外部依赖 JWT（HS256）签发校验与角色鉴权依赖。"""
from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
from typing import Any

from fastapi import Depends, Header, HTTPException

from .config import settings
from .db import get_db


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + padding).encode("ascii"))


def create_token(user: dict[str, Any], hours: int = 24 * 7) -> str:
    header = _b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    exp = int((datetime.now(timezone.utc) + timedelta(hours=hours)).timestamp())
    payload = _b64url(
        json.dumps(
            {"sub": user["id"], "username": user["username"], "role": user["role"], "exp": exp},
            separators=(",", ":"),
        ).encode()
    )
    sig = _b64url(
        hmac.new(settings.jwt_secret.encode("utf-8"), f"{header}.{payload}".encode("ascii"), hashlib.sha256).digest()
    )
    return f"{header}.{payload}.{sig}"


def decode_token(token: str) -> dict[str, Any] | None:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        expected = _b64url(
            hmac.new(
                settings.jwt_secret.encode("utf-8"),
                f"{header_b64}.{payload_b64}".encode("ascii"),
                hashlib.sha256,
            ).digest()
        )
        if not hmac.compare_digest(expected, sig_b64):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(datetime.now(timezone.utc).timestamp()):
            return None
        return payload
    except Exception:
        return None


def get_current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="请先登录系统")
    token = authorization[7:].strip()
    claims = decode_token(token)
    if not claims:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    with get_db() as db:
        row = db.execute(
            "SELECT id, username, nickname, role, status, created_at FROM sys_user WHERE id=?",
            (claims["sub"],),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="账号不存在")
    if row["status"] != 1:
        raise HTTPException(status_code=403, detail="该账号已被禁用")
    return dict(row)


def require_admin(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    if user.get("role") != "ADMIN":
        raise HTTPException(status_code=403, detail="仅管理员可执行此操作")
    return user
