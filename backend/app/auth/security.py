from __future__ import annotations

import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from app.core.config import load_backend_env
from app.db.database import get_session_factory
from app.db.models import User

load_backend_env()
logger = logging.getLogger("forgemind.auth")

_DEV_EPHEMERAL_SECRET: Optional[str] = None
_bearer_scheme = HTTPBearer(auto_error=False)


def _get_jwt_secret() -> str:
    global _DEV_EPHEMERAL_SECRET
    secret = os.getenv("JWT_SECRET_KEY", "").strip()
    if secret:
        return secret
    env = os.getenv("ENVIRONMENT", "development").lower()
    if env == "development":
        if _DEV_EPHEMERAL_SECRET is None:
            _DEV_EPHEMERAL_SECRET = secrets.token_urlsafe(32)
            logger.warning("JWT_SECRET_KEY not set; using ephemeral development secret.")
        return _DEV_EPHEMERAL_SECRET
    raise RuntimeError("JWT_SECRET_KEY must be set in production!")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id: str, email: str) -> str:
    hours = int(os.getenv("JWT_EXPIRE_HOURS", "72"))
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "iat": now,
        "exp": now + timedelta(hours=hours),
    }
    return jwt.encode(payload, _get_jwt_secret(), algorithm="HS256")


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, _get_jwt_secret(), algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired token.") from exc


async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> Optional[User]:
    if credentials is None or not credentials.credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload.")

    factory = get_session_factory()
    async with factory() as db:
        user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
        if user is None:
            raise HTTPException(status_code=401, detail="User not found.")
        return user


async def get_required_current_user(
    user: Optional[User] = Depends(get_optional_current_user),
) -> User:
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user
