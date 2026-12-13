from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserRegister(BaseModel):
    """Payload for registering a new user account."""

    username: str = Field(..., min_length=3, max_length=50, examples=["johndoe"])
    email: EmailStr = Field(..., examples=["johndoe@example.com"])
    password: str = Field(..., min_length=6, max_length=128, examples=["Secret@123"])
    full_name: str | None = Field(default=None, max_length=100, examples=["John Doe"])

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Username must contain only letters, numbers, underscores, or hyphens")
        return cleaned


class UserLogin(BaseModel):
    """Payload for user authentication (accepts username or email)."""

    username: str = Field(..., min_length=1, examples=["johndoe"])
    password: str = Field(..., min_length=1, examples=["Secret@123"])


class UserUpdate(BaseModel):
    """Payload for updating the current user's profile."""

    full_name: str | None = Field(default=None, max_length=100)
    email: EmailStr | None = None


class UserRoleUpdate(BaseModel):
    """Payload for admin role assignment."""

    role: Literal["user", "admin"]


class UserResponse(BaseModel):
    """Public representation of a user account."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    full_name: str | None = None
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class MessageResponse(BaseModel):
    """Standard simple message response."""

    message: str
    detail: str | None = None
