"""Chạy từ thư mục gốc của dự án bằng lệnh python -m scripts.benchmark_products."""
import os
from statistics import median
from time import perf_counter

from fastapi.testclient import TestClient

from main import app, seed_default_admin
from models.user_model import init_db
from routers.products import KEY
from utils.cache import client


def login(api):
    response = api.post("/login", json={
        "username": os.getenv("DEFAULT_ADMIN_USERNAME", "admin"),
        "password": os.environ["DEFAULT_ADMIN_PASSWORD"],
    })
    response.raise_for_status()
    api.headers["Authorization"] = "Bearer " + response.json()["access_token"]
    return response.json()


def benchmark(api, repetitions=20):
    samples = {"MISS": [], "HIT": []}
    for _ in range(repetitions):
        client().delete(KEY)
        for state in samples:
            start = perf_counter()
            response = api.get("/products")
            elapsed = (perf_counter() - start) * 1000
            response.raise_for_status()
            if response.headers["X-Cache"] != state:
                raise RuntimeError("Unexpected cache state, check Redis and concurrent traffic")
            samples[state].append(elapsed)
            if state == "MISS":
                original = response.json()
            elif response.json() != original:
                raise RuntimeError("Different catalog responses")
    print(f"rows={len(original)} pairs={repetitions}")
    for state, values in samples.items():
        print(f"{state} median_ms={median(values):.3f}")


if __name__ == "__main__":
    init_db()
    api = TestClient(app)
    login(api)
    benchmark(api)
