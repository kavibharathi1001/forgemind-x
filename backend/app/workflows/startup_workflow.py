import asyncio

from app.agents.idea_agent import startup_idea
from app.agents.market_agent import market_analysis
from app.agents.competitor_agent import competitor_analysis
from app.agents.product_agent import product_plan

from app.agents.pitch_generator import generate_pitch
from app.agents.orchestrator_agent import orchestrate_startup

async def run_startup_workflow(niche):

    startup = startup_idea(niche)

    market, competitor, product = await asyncio.gather(
        asyncio.to_thread(
            market_analysis,
            startup["startup_name"] + " " + startup["solution"]
        ),

        asyncio.to_thread(
            competitor_analysis,
            startup["startup_name"] + " " + startup["solution"]
        ),

        asyncio.to_thread(
            product_plan,
            startup["startup_name"] + " " + startup["solution"]
        )
    )

    pitch = generate_pitch(startup)

    return {
        "startup_idea": startup,
        "market_analysis": market,
        "competitor_analysis": competitor,
        "product_plan": product,
        "pitch": pitch
    }