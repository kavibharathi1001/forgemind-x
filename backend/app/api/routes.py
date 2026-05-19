from fastapi import APIRouter
from pydantic import BaseModel
from fastapi.responses import StreamingResponse
import json
import asyncio
from app.agents.opportunity_agent import generate_startup_idea
from app.workflows.startup_workflow import run_startup_workflow

router = APIRouter()


# Request Model
class StartupRequest(BaseModel):
    niche: str


# Generate Startup Idea
@router.post("/generate-startup")
async def generate(data: StartupRequest):

    result = generate_startup_idea(data.niche)

    return {
        "success": True,
        "result": result
    }


# Full Startup Workflow
@router.post("/startup-workflow")
async def startup_workflow(data: StartupRequest):

    result = await run_startup_workflow(data.niche)

    return {
        "success": True,
        "workflow": result
    }

#new
@router.post("/startup-workflow-stream")
async def startup_workflow_stream(data: StartupRequest):

    async def event_generator():

        yield json.dumps({
            "step": "idea",
            "message": "Generating startup idea..."
        }) + "\n"

        await asyncio.sleep(1)

        yield json.dumps({
            "step": "market",
            "message": "Researching market trends..."
        }) + "\n"

        await asyncio.sleep(1)

        yield json.dumps({
            "step": "competitor",
            "message": "Analyzing competitors..."
        }) + "\n"

        await asyncio.sleep(1)

        yield json.dumps({
            "step": "product",
            "message": "Building MVP roadmap..."
        }) + "\n"

        await asyncio.sleep(1)

        result = await run_startup_workflow(data.niche)

        yield json.dumps({
            "step": "done",
            "data": result
        }) + "\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/plain"
    )