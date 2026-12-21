"""配置加载：优先读取本地 backend/.env，缺失时自动复用 E:\\毕设设计\\backend\\.env 中的模型与地图 Key。"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
FALLBACK_ENV = Path("E:/毕设设计/backend/.env")


def _load_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in {"'", '"'}:
            v = v[1:-1]
        values[k.strip()] = v
    return values


@dataclass(frozen=True)
class Settings:
    db_path: Path
    jwt_secret: str
    qnai_base_url: str
    qnai_api_key: str
    model_flash: str
    model_plus: str
    baidu_maps_ak: str
    port: int = 8080

    @classmethod
    def load(cls) -> "Settings":
        merged = {**_load_env_file(FALLBACK_ENV), **_load_env_file(BACKEND_DIR / ".env")}

        def get(key: str, default: str = "") -> str:
            return os.environ.get(key, merged.get(key, default)).strip()

        db_path = Path(get("TRAVEL_DB_PATH", str(BACKEND_DIR / "data" / "travel_admin.db"))).resolve()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return cls(
            db_path=db_path,
            jwt_secret=get("TRAVEL_JWT_SECRET", "travel-admin-jwt-secret-2026-hebau"),
            qnai_base_url=get("QNAI_BASE_URL", "https://api.qnaigc.com/v1").rstrip("/"),
            qnai_api_key=get("QNAI_API_KEY", ""),
            model_flash=get("MODEL_FLASH", "qwen/qwen3.7-flash"),
            model_plus=get("MODEL_PLUS", "qwen/qwen3.7-plus"),
            baidu_maps_ak=get("BAIDU_MAPS_API_KEY", ""),
            port=int(get("TRAVEL_PORT", "8080")),
        )


settings = Settings.load()
