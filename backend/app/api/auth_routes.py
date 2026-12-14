from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select

from app.auth.security import (
    create_access_token,
    get_required_current_user,
    hash_password,
    verify_password,
)
from app.db.database import get_session_factory
from app.db.models import User

auth_router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(default="", max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


@auth_router.post("/register")
async def register(body: RegisterRequest):
    email_norm = body.email.strip().lower()
    factory = get_session_factory()
    async with factory() as db:
        existing = (
            await db.execute(select(User).where(User.email == email_norm))
        ).scalar_one_or_none()
        if existing is not None:
            raise HTTPException(status_code=409, detail="Email already registered.")

        user = User(
            email=email_norm,
            full_name=body.full_name.strip(),
            password_hash=hash_password(body.password),
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

    token = create_access_token(user.id, user.email)
    return {
        "success": True,
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name},
    }


@auth_router.post("/login")
async def login(body: LoginRequest):
    email_norm = body.email.strip().lower()
    factory = get_session_factory()
    async with factory() as db:
        user = (
            await db.execute(select(User).where(User.email == email_norm))
        ).scalar_one_or_none()
        if user is None or not verify_password(body.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = create_access_token(user.id, user.email)
    return {
        "success": True,
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name},
    }


@auth_router.get("/me")
async def me(current_user: User = Depends(get_required_current_user)):
    return {
        "success": True,
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "full_name": current_user.full_name,
        },
    }
