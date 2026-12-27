from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Request, Body, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.user_model import RefreshToken, User, get_db
from schemas.token_schema import (
    AccessTokenResponse,
    LogoutRequest,
    RefreshTokenRequest,
    TokenResponse,
)
from schemas.user_schema import MessageResponse, UserLogin, UserRegister, UserResponse
from utils.jwt_handler import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_token_payload,
    is_token_revoked,
    revoke_token,
)
from utils.password_hash import hash_password, verify_password

logger = logging.getLogger("auth_api.auth")

router = APIRouter(tags=["Authentication"])


@router.post(
    "/register", 
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> User:
    existing_user = (
        db.query(User)
        .filter(or_(User.username == payload.username, User.email == payload.email))
        .first()
    )
    if existing_user is not None:
        conflict_field = "Username" if existing_user.username == payload.username else "Email"
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{conflict_field} is already registered",
        )

    user = User(
        username=payload.username,
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role="user",
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username or email is already registered") from exc
    db.refresh(user)
    logger.info("Registered new user id=%s username=%s", user.id, user.username)
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate user and issue access & refresh tokens",
)
def login(request: Request, payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    identifier = payload.username.strip()
    user = (
        db.query(User)
        .filter(or_(User.username == identifier, User.email == identifier))
        .first()
    )
    if user is None or not verify_password(payload.password, user.hashed_password):
        logger.warning("Failed login attempt for identifier=%s", identifier)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    access_token = create_access_token(user_id=user.id, username=user.username, role=user.role)
    refresh_token = create_refresh_token(user_id=user.id, username=user.username, role=user.role)
    claims = decode_token(refresh_token)
    db.add(RefreshToken(
        user_id=user.id, jti=claims["jti"],
        expired_at=datetime.fromtimestamp(claims["exp"], timezone.utc),
        ip_address=request.client.host[:45] if request.client else None,
        user_agent=request.headers.get("user-agent", "")[:512],
    ))
    db.commit()
    logger.info("User logged in id=%s username=%s", user.id, user.username)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/token/refresh",
    response_model=AccessTokenResponse,
    summary="Issue a new access token from a valid refresh token",
)
def refresh_access_token(
    payload: RefreshTokenRequest,
    db: Session = Depends(get_db),
) -> AccessTokenResponse:
    decoded = decode_token(payload.refresh_token, expected_type="refresh")
    session = db.query(RefreshToken).filter_by(jti=decoded["jti"]).first()
    if (not session or session.revoked or str(session.user_id) != decoded["sub"]
            or is_token_revoked(db, decoded["jti"])):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id = int(decoded["sub"])
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token subject",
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

    new_access_token = create_access_token(user_id=user.id, username=user.username, role=user.role)
    logger.info("Refreshed access token for user id=%s", user.id)
    return AccessTokenResponse(
        access_token=new_access_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Logout and revoke the current access token (and optional refresh token)",
)
def logout(
    token_payload: dict[str, Any] = Depends(get_current_token_payload),
    body: LogoutRequest | None = Body(default=None),
    db: Session = Depends(get_db),
) -> MessageResponse:
    refresh_payload = None
    if body and body.refresh_token:
        try:
            refresh_payload = decode_token(body.refresh_token, expected_type="refresh")
        except HTTPException:
            logger.debug("Skipped revoking invalid or expired refresh token during logout")
        if refresh_payload and refresh_payload["sub"] != token_payload["sub"]:
            raise HTTPException(status_code=403, detail="Refresh token belongs to another user")

    revoke_token(db, token_payload)
    if refresh_payload:
        revoke_token(db, refresh_payload)

    logger.info("User sub=%s logged out", token_payload.get("sub"))
    return MessageResponse(
        message="Logged out successfully",
        detail="Token has been invalidated",
    )
