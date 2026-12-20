from __future__ import annotations

import os
from typing import Any

from sqlalchemy import text

from models.user_model import engine


def check_sql_database() -> dict[str, Any]:
    """Kiểm tra kết nối tới cơ sở dữ liệu SQL (SQLite hoặc MySQL)."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "dialect": engine.dialect.name}
    except Exception as exc:
        return {"status": "error", "dialect": engine.dialect.name, "detail": str(exc)}


def check_redis() -> dict[str, Any]:
    """Kiểm tra kết nối tới Redis cache nếu đã cấu hình REDIS_URL."""
    redis_url = os.getenv("REDIS_URL", "").strip()
    if not redis_url:
        return {"status": "not_configured"}

    try:
        import redis  # type: ignore import-not-found
    except ImportError:
        return {"status": "driver_missing", "detail": "Chưa cài đặt thư viện redis"}

    try:
        # Thử PING và ghi/đọc một key kiểm tra ngắn hạn trên Redis
        client = redis.from_url(redis_url, socket_connect_timeout=2, socket_timeout=2)
        pong = client.ping()
        client.set("auth_api:healthcheck", "ok", ex=60)
        cached = client.get("auth_api:healthcheck")
        return {
            "status": "ok" if pong else "error",
            "ping": bool(pong),
            "cache_read": cached.decode() if isinstance(cached, bytes) else cached,
        }
    except Exception as exc:
        return {"status": "error", "detail": str(exc)}


def check_mongodb() -> dict[str, Any]:
    """Kiểm tra kết nối tới MongoDB nếu đã cấu hình MONGO_URI."""
    mongo_uri = os.getenv("MONGO_URI", "").strip()
    if not mongo_uri:
        return {"status": "not_configured"}

    try:
        from pymongo import MongoClient  # type: ignore import-not-found
    except ImportError:
        return {"status": "driver_missing", "detail": "Chưa cài đặt thư viện pymongo"}

    client = None
    try:
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2000)
        result = client.admin.command("ping")
        return {"status": "ok" if result.get("ok") == 1 else "error"}
    except Exception as exc:
        return {"status": "error", "detail": str(exc)}
    finally:
        if client is not None:
            client.close()


def check_all_services() -> dict[str, Any]:
    """Tổng hợp trạng thái kết nối của SQL DB, Redis và MongoDB."""
    sql = check_sql_database()
    redis_status = check_redis()
    mongo_status = check_mongodb()
    healthy = sql["status"] == "ok" and all(
        svc["status"] in {"ok", "not_configured"} for svc in (redis_status, mongo_status)
    )
    return {
        "status": "ok" if healthy else "degraded",
        "services": {
            "database": sql,
            "redis": redis_status,
            "mongodb": mongo_status,
        },
    }
