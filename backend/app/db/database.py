from __future__ import annotations

import os
from pathlib import Path
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import load_backend_env

load_backend_env()

DEFAULT_SQLITE_PATH = Path(__file__).resolve().parents[2] / "data" / "forgemind.db"


def get_database_url() -> str:
    return os.getenv("DATABASE_URL") or f"sqlite+aiosqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"


class Base(DeclarativeBase):
    pass


_engine = None
_session_factory = None


def get_engine():
    global _engine
    if _engine is None:
        url = get_database_url()
        if url.startswith("sqlite"):
            DEFAULT_SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
            _engine = create_async_engine(url, echo=False, future=True)
        else:
            _engine = create_async_engine(url, echo=False, future=True, pool_pre_ping=True)
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def init_db() -> None:
    from app.db import models  # noqa: F401

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory()
    async with factory() as session:
        yield session
