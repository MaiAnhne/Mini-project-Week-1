from __future__ import annotations

import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Configure isolated test database in system temp dir before importing app modules
TEST_DB_PATH = Path(tempfile.gettempdir()) / "auth_api_demo_pytest.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-at-least-32-chars"

from main import app, parse_cors_origins, seed_default_admin  # noqa: E402
from models.user_model import Base, RevokedToken, engine as app_engine, get_db  # noqa: E402
from utils import (  # noqa: E402
    cleanup_expired_revoked_tokens,
    create_access_token,
    decode_token,
    get_bearer_credentials,
    get_current_token_payload,
    revoke_token,
)

test_engine = create_engine(
    f"sqlite:///{TEST_DB_PATH.as_posix()}",
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    # Seed default admin using TestingSessionLocal
    import main as main_module

    original_session = main_module.SessionLocal
    main_module.SessionLocal = TestingSessionLocal
    try:
        seed_default_admin()
    finally:
        main_module.SessionLocal = original_session
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_db():
    yield
    test_engine.dispose()
    app_engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_ping(client: TestClient):
    res = client.get("/ping")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["message"] == "pong"
    assert "X-Request-ID" in res.headers


def test_register_login_me_refresh_and_logout_flow(client: TestClient):
    # 1. Register user
    reg_res = client.post(
        "/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "Password@123",
            "full_name": "Alice Nguyen",
        },
    )
    assert reg_res.status_code == 201
    user_data = reg_res.json()
    assert user_data["username"] == "alice"
    assert user_data["role"] == "user"
    assert "hashed_password" not in user_data

    # Duplicate registration returns 409 with standard REST error format
    dup_res = client.post(
        "/register",
        json={
            "username": "alice",
            "email": "alice2@example.com",
            "password": "Password@123",
        },
    )
    assert dup_res.status_code == 409
    assert dup_res.json()["success"] is False
    assert dup_res.json()["error"]["code"] == 409

    # 2. Login
    login_res = client.post(
        "/login",
        json={"username": "alice", "password": "Password@123"},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    assert tokens["token_type"] == "bearer"

    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    # 3. Get /users/me
    me_res = client.get("/users/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me_res.status_code == 200
    assert me_res.json()["username"] == "alice"

    # 4. Update /users/me
    update_res = client.put(
        "/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"full_name": "Alice Updated"},
    )
    assert update_res.status_code == 200
    assert update_res.json()["full_name"] == "Alice Updated"

    # 5. Non-admin cannot access /users/all
    forbidden_res = client.get("/users/all", headers={"Authorization": f"Bearer {access_token}"})
    assert forbidden_res.status_code == 403
    assert forbidden_res.json()["success"] is False

    # 6. Refresh access token
    refresh_res = client.post("/token/refresh", json={"refresh_token": refresh_token})
    assert refresh_res.status_code == 200
    new_access_token = refresh_res.json()["access_token"]
    assert new_access_token != access_token

    # Refresh fails if an access token is passed instead of refresh token
    wrong_type_res = client.post("/token/refresh", json={"refresh_token": access_token})
    assert wrong_type_res.status_code == 401

    # 7. Logout revokes both tokens
    logout_res = client.post(
        "/logout",
        headers={"Authorization": f"Bearer {new_access_token}"},
        json={"refresh_token": refresh_token},
    )
    assert logout_res.status_code == 200
    assert logout_res.json()["message"] == "Logged out successfully"

    # Revoked access token is rejected on /users/me
    revoked_me_res = client.get("/users/me", headers={"Authorization": f"Bearer {new_access_token}"})
    assert revoked_me_res.status_code == 401

    # Revoked refresh token is rejected on /token/refresh
    revoked_refresh_res = client.post("/token/refresh", json={"refresh_token": refresh_token})
    assert revoked_refresh_res.status_code == 401


def test_admin_endpoints_and_expired_token(client: TestClient):
    # Register normal user
    reg_res = client.post(
        "/register",
        json={
            "username": "bob",
            "email": "bob@example.com",
            "password": "Password@123",
        },
    )
    assert reg_res.status_code == 201
    bob_id = reg_res.json()["id"]

    # Login as seeded admin
    admin_login = client.post(
        "/login",
        json={"username": "admin", "password": "Admin@123"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    # Admin can list all users
    all_res = client.get("/users/all", headers={"Authorization": f"Bearer {admin_token}"})
    assert all_res.status_code == 200
    usernames = [u["username"] for u in all_res.json()]
    assert "admin" in usernames
    assert "bob" in usernames

    # Admin can update role & delete user
    role_res = client.patch(
        f"/users/{bob_id}/role",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role": "admin"},
    )
    assert role_res.status_code == 200
    assert role_res.json()["role"] == "admin"

    del_res = client.delete(
        f"/users/{bob_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert del_res.status_code == 200

    # Expired token returns 401
    expired_token = create_access_token(
        user_id=1,
        username="admin",
        role="admin",
        expires_delta=timedelta(seconds=-5),
    )
    expired_res = client.get("/users/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert expired_res.status_code == 401
    assert "expired" in expired_res.json()["error"]["message"].lower()


def test_logout_without_body_and_validation_error_format(client: TestClient):
    # Validation error returns standard 422 envelope
    invalid_reg = client.post(
        "/register",
        json={"username": "a", "email": "not-an-email", "password": "123"},
    )
    assert invalid_reg.status_code == 422
    err_body = invalid_reg.json()
    assert err_body["success"] is False
    assert err_body["error"]["code"] == 422
    assert len(err_body["error"]["details"]) >= 1

    # Missing auth header returns 401
    no_auth = client.get("/users/me")
    assert no_auth.status_code == 401

    # Logout works without JSON body
    login_res = client.post("/login", json={"username": "admin", "password": "Admin@123"})
    access_token = login_res.json()["access_token"]
    logout_res = client.post("/logout", headers={"Authorization": f"Bearer {access_token}"})
    assert logout_res.status_code == 200
    assert client.get("/users/me", headers={"Authorization": f"Bearer {access_token}"}).status_code == 401


def test_revoked_token_cleanup_and_cors_configuration():
    # Verify utils exports
    assert callable(get_bearer_credentials)
    assert callable(get_current_token_payload)

    # Verify CORS helper & default middleware configuration
    assert parse_cors_origins(" https://a.com , http://localhost:3000 ") == [
        "https://a.com",
        "http://localhost:3000",
    ]
    assert parse_cors_origins("") == ["*"]
    cors_mw = next(mw for mw in app.user_middleware if mw.cls is CORSMiddleware)
    assert cors_mw.kwargs["allow_origins"] == ["*"]
    assert cors_mw.kwargs["allow_credentials"] is False

    # Verify expired revoked tokens are purged while active revoked tokens stay
    db = TestingSessionLocal()
    try:
        now = datetime.now(timezone.utc)
        db.add(
            RevokedToken(
                jti="expired-jti-1",
                token_type="access",
                expires_at=now - timedelta(minutes=10),
            )
        )
        db.add(
            RevokedToken(
                jti="active-jti-1",
                token_type="access",
                expires_at=now + timedelta(minutes=10),
            )
        )
        db.commit()

        removed = cleanup_expired_revoked_tokens(db)
        assert removed == 1
        remaining = [row.jti for row in db.query(RevokedToken).all()]
        assert remaining == ["active-jti-1"]

        # revoking a new token also triggers cleanup of expired entries
        db.add(
            RevokedToken(
                jti="expired-jti-2",
                token_type="refresh",
                expires_at=now - timedelta(minutes=1),
            )
        )
        db.commit()
        fresh_token = create_access_token(user_id=1, username="admin", role="admin")
        fresh_payload = decode_token(fresh_token, expected_type="access")
        revoke_token(db, fresh_payload)

        remaining_after_revoke = {row.jti for row in db.query(RevokedToken).all()}
        assert "expired-jti-2" not in remaining_after_revoke
        assert fresh_payload["jti"] in remaining_after_revoke
        assert "active-jti-1" in remaining_after_revoke
    finally:
        db.close()
