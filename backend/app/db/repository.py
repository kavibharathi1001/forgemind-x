from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_session_factory
from app.db.models import ConversationMessage, StartupSession


async def create_session(
    *,
    niche: str,
    normalized_niche: str,
    strategic_angle: str,
    workflow: Dict[str, Any],
    meta: Dict[str, Any],
    user_id: Optional[str] = None,
    guest_id: Optional[str] = None,
) -> StartupSession:
    idea = workflow.get("startup_idea") or {}
    raw_score = idea.get("venture_score", 75)
    try:
        score = int(raw_score)
    except Exception:
        score = 75

    factory = get_session_factory()
    async with factory() as db:
        row = StartupSession(
            user_id=user_id,
            guest_id=guest_id,
            niche=niche,
            normalized_niche=normalized_niche,
            strategic_angle=strategic_angle,
            startup_name=str(idea.get("startup_name", ""))[:255],
            tagline=str(idea.get("tagline", ""))[:500],
            venture_score=score,
            workflow_json=json.dumps(workflow),
            meta_json=json.dumps(meta),
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)
        return row


def _apply_owner_filter(stmt, *, user_id: Optional[str], guest_id: Optional[str]):
    if user_id:
        return stmt.where(StartupSession.user_id == user_id)
    if guest_id:
        return stmt.where(
            StartupSession.user_id.is_(None),
            (StartupSession.guest_id == guest_id) | StartupSession.guest_id.is_(None),
        )
    return stmt.where(StartupSession.user_id.is_(None))


async def list_sessions(
    *,
    user_id: Optional[str] = None,
    guest_id: Optional[str] = None,
    search: Optional[str] = None,
    starred_only: bool = False,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    factory = get_session_factory()
    async with factory() as db:
        stmt = (
            select(
                StartupSession,
                func.count(ConversationMessage.id).label("message_count"),
            )
            .outerjoin(ConversationMessage, StartupSession.id == ConversationMessage.session_id)
            .group_by(StartupSession.id)
            .order_by(desc(StartupSession.created_at))
            .limit(limit)
        )
        stmt = _apply_owner_filter(stmt, user_id=user_id, guest_id=guest_id)
        if starred_only:
            stmt = stmt.where(StartupSession.is_starred.is_(True))
        if search and search.strip():
            term = f"%{search.strip().lower()}%"
            stmt = stmt.where(
                func.lower(StartupSession.startup_name).like(term)
                | func.lower(StartupSession.niche).like(term)
            )

        rows = (await db.execute(stmt)).all()
        return [
            {
                "id": s.id,
                "niche": s.niche,
                "startup_name": s.startup_name,
                "tagline": s.tagline,
                "venture_score": s.venture_score,
                "strategic_angle": s.strategic_angle,
                "is_starred": s.is_starred,
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "message_count": int(msg_count or 0),
            }
            for s, msg_count in rows
        ]


async def get_session(
    session_id: str,
    *,
    user_id: Optional[str] = None,
    guest_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    factory = get_session_factory()
    async with factory() as db:
        stmt = select(StartupSession).where(StartupSession.id == session_id)
        stmt = _apply_owner_filter(stmt, user_id=user_id, guest_id=guest_id)
        row = (await db.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None

        msgs = (
            await db.execute(
                select(ConversationMessage)
                .where(ConversationMessage.session_id == session_id)
                .order_by(ConversationMessage.created_at.asc())
            )
        ).scalars().all()

        return {
            "session": {
                "id": row.id,
                "niche": row.niche,
                "startup_name": row.startup_name,
                "tagline": row.tagline,
                "venture_score": row.venture_score,
                "strategic_angle": row.strategic_angle,
                "is_starred": row.is_starred,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            },
            "workflow": json.loads(row.workflow_json or "{}"),
            "meta": json.loads(row.meta_json or "{}"),
            "messages": [
                {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "created_at": m.created_at.isoformat() if m.created_at else None,
                }
                for m in msgs
            ],
        }


async def update_session(
    session_id: str,
    *,
    is_starred: bool,
    user_id: Optional[str] = None,
    guest_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    factory = get_session_factory()
    async with factory() as db:
        stmt = select(StartupSession).where(StartupSession.id == session_id)
        stmt = _apply_owner_filter(stmt, user_id=user_id, guest_id=guest_id)
        row = (await db.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        row.is_starred = is_starred
        await db.commit()
        await db.refresh(row)
        return {"id": row.id, "is_starred": row.is_starred}


async def delete_session(
    session_id: str,
    *,
    user_id: Optional[str] = None,
    guest_id: Optional[str] = None,
) -> bool:
    factory = get_session_factory()
    async with factory() as db:
        stmt = select(StartupSession).where(StartupSession.id == session_id)
        stmt = _apply_owner_filter(stmt, user_id=user_id, guest_id=guest_id)
        row = (await db.execute(stmt)).scalar_one_or_none()
        if row is None:
            return False
        await db.delete(row)
        await db.commit()
        return True


async def get_recent_concepts_for_niche(
    normalized_niche: str, limit: int = 8
) -> List[Tuple[str, str, str]]:
    factory = get_session_factory()
    async with factory() as db:
        rows = (
            await db.execute(
                select(StartupSession)
                .where(StartupSession.normalized_niche == normalized_niche)
                .order_by(desc(StartupSession.created_at))
                .limit(limit)
            )
        ).scalars().all()
        results: List[Tuple[str, str, str]] = []
        for r in rows:
            try:
                wf = json.loads(r.workflow_json or "{}")
                sol = (wf.get("startup_idea") or {}).get("solution", "")
            except Exception:
                sol = ""
            results.append((r.startup_name, r.strategic_angle, sol[:160]))
        return results


async def add_message(session_id: str, role: str, content: str) -> Dict[str, Any]:
    factory = get_session_factory()
    async with factory() as db:
        msg = ConversationMessage(session_id=session_id, role=role, content=content)
        db.add(msg)
        await db.commit()
        await db.refresh(msg)
        return {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "created_at": msg.created_at.isoformat() if msg.created_at else None,
        }


async def get_messages(session_id: str, limit: int = 20) -> List[Dict[str, Any]]:
    factory = get_session_factory()
    async with factory() as db:
        rows = (
            await db.execute(
                select(ConversationMessage)
                .where(ConversationMessage.session_id == session_id)
                .order_by(ConversationMessage.created_at.desc())
                .limit(limit)
            )
        ).scalars().all()
        rows = list(reversed(rows))
        return [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in rows
        ]
