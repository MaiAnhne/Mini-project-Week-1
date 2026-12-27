"""Đồng bộ sản phẩm mỗi ngày theo giờ UTC, dùng chung khóa giữa các tiến trình API."""
import asyncio
import logging
import os
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from bson import Decimal128
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from sqlalchemy import select

from models.user_model import Product, SessionLocal, utc_now

logger = logging.getLogger("auth_api.sync")


def snapshot(mongo, daily=False):
    start = utc_now()
    run = uuid4().hex
    day = start.date().isoformat()
    if daily and mongo.sync_logs.find_one({"day": day, "status": "success"}):
        return
    try:
        mongo.sync_locks.update_one(
            {"_id": "products", "until": {"$lt": start}},
            {"$set": {"owner": run, "until": start + timedelta(hours=1)}}, upsert=True,
        )
    except DuplicateKeyError:
        return
    try:
        if daily and mongo.sync_logs.find_one({"day": day, "status": "success"}):
            return
        mongo.sync_logs.insert_one({"_id": run, "day": day, "started_at": start,
                                    "status": "running", "source": "products"})
        count = 0
        with SessionLocal() as db:
            for row in db.execute(select(Product.__table__)).mappings():
                doc = {k: Decimal128(v) if isinstance(v, Decimal) else v for k, v in row.items()}
                doc.update(sync_version=run, synced_at=start)
                mongo.products.replace_one({"_id": row["id"]}, doc, upsert=True)
                count += 1
        deleted = mongo.products.delete_many({"sync_version": {"$ne": run}})
        mongo.sync_logs.update_one({"_id": run}, {"$set": {
            "status": "success", "count": count, "deleted": deleted.deleted_count,
            "finished_at": utc_now(),
        }})
        logger.info("Product sync version=%s rows=%d", run, count)
        return run
    except Exception as exc:
        mongo.sync_logs.update_one({"_id": run}, {"$set": {
            "status": "failed", "error": type(exc).__name__, "finished_at": utc_now(),
        }})
        raise
    finally:
        mongo.sync_locks.delete_one({"_id": "products", "owner": run})


def sync(daily=False):
    with MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=3000) as client:
        return snapshot(client[os.getenv("MONGO_INITDB_DATABASE") or "auth_logs"], daily)


async def schedule():
    while True:
        try:
            await asyncio.to_thread(sync, True)
        except Exception:
            logger.exception("Product sync failed")
        await asyncio.sleep(300)


if __name__ == "__main__":
    print(sync() or "Sync already running")
