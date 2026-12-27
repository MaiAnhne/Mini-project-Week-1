from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, field_validator


def validate_password_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password must not exceed 72 UTF-8 bytes")
    return value


BcryptPassword = Annotated[str, AfterValidator(validate_password_bytes)]


class UserRegister(BaseModel):  # Dữ liệu đăng ký tài khoản
    username: str = Field(..., min_length=3, max_length=50, examples=["johndoe"])
    email: EmailStr = Field(..., max_length=100, examples=["johndoe@example.com"])
    password: BcryptPassword = Field(..., min_length=6, max_length=72, examples=["Secret@123"])
    full_name: str | None = Field(default=None, max_length=100, examples=["John Doe"])

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Username must contain only letters, numbers, underscores, or hyphens")
        return cleaned


class UserLogin(BaseModel):  # Dữ liệu đăng nhập
    username: str = Field(..., min_length=1, examples=["johndoe"])
    password: BcryptPassword = Field(..., min_length=1, max_length=72, examples=["Secret@123"])


class UserUpdate(BaseModel): 
    full_name: str | None = Field(default=None, max_length=100)
    email: EmailStr | None = Field(None, max_length=100)


class UserRoleUpdate(BaseModel):
    role: Literal["user", "admin", "staff", "customer"]


class UserResponse(BaseModel):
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
    message: str
    detail: str | None = None
