from __future__ import annotations

import logging
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import ExpiredSignatureError, InvalidTokenError
from sqlalchemy.orm import Session

from models.user_model import RefreshToken, RevokedToken, User, get_db

from utils import cache

load_dotenv()

logger = logging.getLogger("auth_api.jwt")

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY or not SECRET_KEY.strip():
    raise RuntimeError("SECRET_KEY must be configured")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

bearer_scheme = HTTPBearer(auto_error=False)


def _create_token(  # Tạo mã truy cập hoặc mã làm mới
    subject: str,
    token_type: str,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + expires_delta,
    }
    if extra_claims:
        payload.update(extra_claims)
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    cache.call("set", "jwt:" + payload["jti"], token_type + ":" + subject,
               exat=int(payload["exp"].timestamp()))
    return token


def create_access_token(
    user_id: int,
    username: str,
    role: str,
    expires_delta: timedelta | None = None,
) -> str:
    delta = expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return _create_token(
        subject=str(user_id),
        token_type="access",
        expires_delta=delta,
        extra_claims={"username": username, "role": role},
    )


def create_refresh_token(
    user_id: int,
    username: str,
    role: str,
    expires_delta: timedelta | None = None,
) -> str:
    delta = expires_delta or timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    return _create_token(
        subject=str(user_id),
        token_type="refresh",
        expires_delta=delta,
        extra_claims={"username": username, "role": role},
    )

# Giải mã và kiểm tra chữ ký, thời hạn và loại token
def decode_token(token: str, expected_type: str | None = None) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if expected_type and payload.get("type") != expected_type:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token type: expected '{expected_type}'",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not payload.get("sub") or not payload.get("jti"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload is missing required claims",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload


def is_token_revoked(db: Session, jti: str) -> bool:  # Kiểm tra token bị thu hồi chưa
    if cache.call("get", "jwt:" + jti) == "revoked":
        return True
    return db.query(RevokedToken).filter(RevokedToken.jti == jti).first() is not None

# Dọn dẹp token hết hạn
def cleanup_expired_revoked_tokens(db: Session, *, commit: bool = True) -> int:
    now = datetime.now(timezone.utc)
    deleted = (
        db.query(RevokedToken)
        .filter(RevokedToken.expires_at.is_not(None), RevokedToken.expires_at < now)
        .delete(synchronize_session=False)
    )
    if deleted:
        if commit:
            db.commit()
        logger.info("Cleaned up %d expired revoked token(s)", deleted)
    return deleted


def revoke_token(db: Session, payload: dict[str, Any]) -> None:
    jti = payload.get("jti")
    if not jti or is_token_revoked(db, jti):
        return

    cleanup_expired_revoked_tokens(db, commit=False)

    exp_ts = payload.get("exp")
    expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc) if isinstance(exp_ts, (int, float)) else None

    revoked = RevokedToken(
        jti=jti,
        token_type=str(payload.get("type", "unknown")),
        expires_at=expires_at,
    )
    db.add(revoked)
    if payload.get("type") == "refresh":
        db.query(RefreshToken).filter_by(jti=jti).update({"revoked": True})
    db.commit()
    if expires_at:
        cache.call("set", "jwt:" + jti, "revoked", exat=int(exp_ts))
    logger.info("Revoked %s token jti=%s for sub=%s", revoked.token_type, jti, payload.get("sub"))


def get_bearer_credentials(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> HTTPAuthorizationCredentials:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization Bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials


def get_current_token_payload(
    credentials: HTTPAuthorizationCredentials = Depends(get_bearer_credentials),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    payload = decode_token(credentials.credentials, expected_type="access")
    if is_token_revoked(db, payload["jti"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


def get_current_user(  # Tìm người dùng từ mã truy cập đã xác thực
    payload: dict[str, Any] = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> User:
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )
    return user


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user
