import asyncio
import json
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.agents.copilot_agent import run_founder_copilot
from app.agents.opportunity_agent import generate_startup_idea
from app.auth.security import get_optional_current_user
from app.core.guardrails import validate_niche_input
from app.core.orchestrator import run_verified_blackboard_dag
from app.db import repository
from app.db.models import User
from app.workflows.startup_workflow import run_startup_workflow

router = APIRouter()


class StartupRequest(BaseModel):
    niche: str
    angle: Optional[str] = None
    allow_cache: bool = False


class SessionPatchRequest(BaseModel):
    is_starred: bool


class CopilotChatRequest(BaseModel):
    message: str


@router.post("/generate-startup")
async def generate(data: StartupRequest):
    result = generate_startup_idea(data.niche)
    return {
        "success": True,
        "result": result,
    }


@router.post("/startup-workflow")
async def startup_workflow(
    data: StartupRequest,
    request: Request,
    current_user: Optional[User] = Depends(get_optional_current_user),
    x_guest_id: Optional[str] = Header(default=None, alias="X-Guest-Id"),
):
    request_id = getattr(request.state, "request_id", "")
    result = await run_startup_workflow(
        data.niche,
        request_id=request_id,
        angle=data.angle,
        allow_cache=data.allow_cache,
        user_id=current_user.id if current_user else None,
        guest_id=None if current_user else x_guest_id,
    )
    return {
        "success": True,
        "session_id": result["meta"].get("session_id"),
        "workflow": result["workflow"],
        "meta": result["meta"],
    }


@router.post("/startup-workflow/stream")
async def startup_workflow_sse(
    data: StartupRequest,
    request: Request,
    current_user: Optional[User] = Depends(get_optional_current_user),
    x_guest_id: Optional[str] = Header(default=None, alias="X-Guest-Id"),
):
    """Additive Server-Sent Events (SSE) endpoint streaming real-time VB-DAG progress."""
    request_id = getattr(request.state, "request_id", "")
    queue: asyncio.Queue[str] = asyncio.Queue()

    async def progress_cb(stage: str, message: str, progress: int) -> None:
        payload = json.dumps({"stage": stage, "message": message, "progress": progress})
        await queue.put(f"event: progress\ndata: {payload}\n\n")

    async def runner() -> None:
        try:
            result = await run_verified_blackboard_dag(
                data.niche,
                request_id=request_id,
                angle=data.angle,
                allow_cache=data.allow_cache,
                user_id=current_user.id if current_user else None,
                guest_id=None if current_user else x_guest_id,
                progress_callback=progress_cb,
            )
            final_payload = json.dumps(
                {
                    "stage": "done",
                    "message": "Startup package ready.",
                    "progress": 100,
                    "result": result,
                }
            )
            await queue.put(f"event: result\ndata: {final_payload}\n\n")
        except Exception as exc:
            err_payload = json.dumps({"stage": "error", "message": str(exc), "progress": 100})
            await queue.put(f"event: error\ndata: {err_payload}\n\n")
        finally:
            await queue.put("")

    async def sse_generator():
        task = asyncio.create_task(runner())
        try:
            while True:
                item = await queue.get()
                if item == "":
                    break
                yield item
        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(sse_generator(), media_type="text/event-stream")


@router.post("/startup-workflow-stream")
async def startup_workflow_stream(
    data: StartupRequest,
    request: Request,
    current_user: Optional[User] = Depends(get_optional_current_user),
    x_guest_id: Optional[str] = Header(default=None, alias="X-Guest-Id"),
):
    request_id = getattr(request.state, "request_id", "")

    async def event_generator():
        yield json.dumps({"step": "idea", "message": "Generating startup idea..."}) + "\n"
        await asyncio.sleep(0.2)
        yield json.dumps({"step": "market", "message": "Researching market trends..."}) + "\n"
        result = await run_startup_workflow(
            data.niche,
            request_id=request_id,
            angle=data.angle,
            allow_cache=data.allow_cache,
            user_id=current_user.id if current_user else None,
            guest_id=None if current_user else x_guest_id,
        )
        yield json.dumps({"step": "done", "data": result["workflow"], "meta": result["meta"]}) + "\n"

    return StreamingResponse(event_generator(), media_type="text/plain")


@router.get("/sessions")
async def get_sessions(
    search: Optional[str] = Query(default=None),
    starred_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: Optional[User] = Depends(get_optional_current_user),
    x_guest_id: Optional[str] = Header(default=None, alias="X-Guest-Id"),
):
    sessions = await repository.list_sessions(
        user_id=current_user.id if current_user else None,
        guest_id=None if current_user else x_guest_id,
        search=search,
        starred_only=starred_only,
        limit=limit,
    )
    return {"success": True, "sessions": sessions}


@router.get("/sessions/{session_id}")
async def get_session_detail(
    session_id: str,
    current_user: Optional[User] = Depends(get_optional_current_user),
    x_guest_id: Optional[str] = Header(default=None, alias="X-Guest-Id"),
):
    data = await repository.get_session(
        session_id,
        user_id=current_user.id if current_user else None,
        guest_id=None if current_user else x_guest_id,
    )
    if data is None:
        raise HTTPException(status_code=404, detail="Blueprint session not found.")
    return {"success": True, **data}


@router.patch("/sessions/{session_id}")
async def patch_session(
    session_id: str,
    body: SessionPatchRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    x_guest_id: Optional[str] = Header(default=None, alias="X-Guest-Id"),
):
    updated = await repository.update_session(
        session_id,
        is_starred=body.is_starred,
        user_id=current_user.id if current_user else None,
        guest_id=None if current_user else x_guest_id,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Blueprint session not found.")
    return {"success": True, "session": updated}


@router.delete("/sessions/{session_id}")
async def remove_session(
    session_id: str,
    current_user: Optional[User] = Depends(get_optional_current_user),
    x_guest_id: Optional[str] = Header(default=None, alias="X-Guest-Id"),
):
    deleted = await repository.delete_session(
        session_id,
        user_id=current_user.id if current_user else None,
        guest_id=None if current_user else x_guest_id,
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Blueprint session not found.")
    return {"success": True}


@router.post("/sessions/{session_id}/chat")
async def chat_with_session(
    session_id: str,
    body: CopilotChatRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    x_guest_id: Optional[str] = Header(default=None, alias="X-Guest-Id"),
):
    cleaned_msg = validate_niche_input(body.message)
    session_data = await repository.get_session(
        session_id,
        user_id=current_user.id if current_user else None,
        guest_id=None if current_user else x_guest_id,
    )
    if session_data is None:
        raise HTTPException(status_code=404, detail="Blueprint session not found.")

    user_msg = await repository.add_message(session_id, "user", cleaned_msg)
    reply_text = await run_founder_copilot(
        workflow=session_data["workflow"],
        history=session_data["messages"],
        user_message=cleaned_msg,
    )
    assistant_msg = await repository.add_message(session_id, "assistant", reply_text)

    return {
        "success": True,
        "user_message": user_msg,
        "assistant_message": assistant_msg,
    }
