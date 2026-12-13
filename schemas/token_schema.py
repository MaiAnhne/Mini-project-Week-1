from __future__ import annotations

from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    """JWT access and refresh token pair returned on login."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Access token lifetime in seconds")


class AccessTokenResponse(BaseModel):
    """New access token returned when refreshing an active session."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Access token lifetime in seconds")


class RefreshTokenRequest(BaseModel):
    """Request body for refreshing an access token."""

    refresh_token: str = Field(..., min_length=1)


class LogoutRequest(BaseModel):
    """Optional request body for logout to also revoke the refresh token."""

    refresh_token: str | None = None
