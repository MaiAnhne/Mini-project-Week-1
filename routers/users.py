from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from models.user_model import User, get_db
from schemas.user_schema import MessageResponse, UserResponse, UserRoleUpdate, UserUpdate
from utils.jwt_handler import get_current_admin, get_current_user

logger = logging.getLogger("auth_api.users")

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user profile",
)
def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    """Return profile details for the currently authenticated user."""
    return current_user


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update current authenticated user profile",
)
def update_current_user(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """Update full name or email for the currently authenticated user."""
    if payload.email is not None and payload.email != current_user.email:
        duplicate = db.query(User).filter(User.email == payload.email, User.id != current_user.id).first()
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already in use",
            )
        current_user.email = payload.email

    if payload.full_name is not None:
        current_user.full_name = payload.full_name

    db.commit()
    db.refresh(current_user)
    logger.info("Updated profile for user id=%s", current_user.id)
    return current_user


@router.get(
    "/all",
    response_model=list[UserResponse],
    summary="List all users (admin only)",
)
def list_all_users(
    skip: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(default=100, ge=1, le=500, description="Max records to return"),
    admin_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> list[User]:
    """Return all user accounts. Accessible only to administrators."""
    logger.info("Admin id=%s listed users (skip=%s, limit=%s)", admin_user.id, skip, limit)
    return db.query(User).order_by(User.id.asc()).offset(skip).limit(limit).all()


@router.patch(
    "/{user_id}/role",
    response_model=UserResponse,
    summary="Update a user's role (admin only)",
)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    admin_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> User:
    """Change a user's role between 'user' and 'admin'."""
    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    target.role = payload.role
    db.commit()
    db.refresh(target)
    logger.info("Admin id=%s changed role of user id=%s to %s", admin_user.id, target.id, target.role)
    return target


@router.delete(
    "/{user_id}",
    response_model=MessageResponse,
    summary="Delete a user account (admin only)",
)
def delete_user(
    user_id: int,
    admin_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete a user account by ID (admins cannot delete their own active account)."""
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own currently authenticated admin account",
        )

    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    db.delete(target)
    db.commit()
    logger.info("Admin id=%s deleted user id=%s", admin_user.id, user_id)
    return MessageResponse(message="User deleted successfully", detail=f"User ID {user_id} removed")
