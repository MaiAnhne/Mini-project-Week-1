"""Chỉ chạy kiểm thử tích hợp trên cơ sở dữ liệu tạm có thể xóa sau khi thử."""
import os
import time
from uuid import uuid4

from pymongo import MongoClient

from scripts.benchmark_products import TestClient, app, benchmark, client, init_db, login, seed_default_admin
from utils.jwt_handler import decode_token
from utils.product_sync import snapshot


def check():
    if os.getenv("DISPOSABLE_TEST_DB") != "yes":
        raise RuntimeError("Use isolated SQL, Redis and MongoDB instances")
    init_db()
    seed_default_admin()
    api = TestClient(app)
    tokens = login(api)
    redis = client()
    key = "jwt:" + decode_token(tokens["refresh_token"])["jti"]
    assert redis.ttl(key) > 0
    category = api.post("/categories", json={"name": "Food", "slug": "food"})
    assert category.status_code == 201, category.text
    api.get("/products").raise_for_status()
    data = {"name": "Milk", "price": "10.25", "category_id": category.json()["id"]}
    for i in range(100):
        data.update(sku=f"SKU{i}", slug=f"milk-{i}")
        result = api.post("/products", json=data)
        assert result.status_code == 201, result.text
    assert not redis.exists("products:list")
    url = "/products/" + str(result.json()["id"])
    benchmark(api)
    assert 0 < redis.ttl("products:list") <= 30
    time.sleep(31)
    assert api.get("/products").headers["X-Cache"] == "MISS"
    data["stock"] = 37
    api.put(url, json=data).raise_for_status()
    assert api.get("/products").headers["X-Cache"] == "MISS"
    with MongoClient(os.environ["MONGO_URI"]) as mongo:
        db = mongo["demo_check_" + uuid4().hex]
        run = snapshot(db, daily=True)
        assert run and snapshot(db, daily=True) is None
        assert db.products.find_one({"sku": data["sku"]})["stock"] == 37
        api.delete(url).raise_for_status()
        assert api.get("/products").headers["X-Cache"] == "MISS"
        run = snapshot(db)
        assert db.sync_logs.find_one({"_id": run, "status": "success"})["deleted"] == 1
        assert db.products.count_documents({}) == 99
    api.post("/logout", json={"refresh_token": tokens["refresh_token"]}).raise_for_status()
    assert redis.get(key) == "revoked"
    assert api.get("/products").status_code == 401
    print("Integration OK")


if __name__ == "__main__":
    check()
