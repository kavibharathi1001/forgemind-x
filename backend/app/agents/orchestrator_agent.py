import asyncio

from app.agents.idea_agent import startup_idea
from app.agents.market_agent import market_analysis
from app.agents.competitor_agent import competitor_analysis
from app.agents.product_agent import product_plan
from app.agents.pitch_generator import generate_pitch
from app.agents.validation_agent import validate_startup


async def orchestrate_startup(niche):

    print("[1/6] Generating startup idea...")

    startup = startup_idea(niche)

    search_query = (
        startup["startup_name"]
        + " "
        + startup["solution"]
    )

    print("[2/6] Running market analysis...")
    print("[3/6] Running competitor analysis...")
    print("[4/6] Creating product plan...")

    market, competitor, product = await asyncio.gather(
        asyncio.to_thread(
            market_analysis,
            search_query
        ),

        asyncio.to_thread(
            competitor_analysis,
            search_query
        ),

        asyncio.to_thread(
            product_plan,
            search_query
        )
    )

    print("[5/6] Validating startup...")

    validation = await asyncio.to_thread(
        validate_startup,
        startup,
        market,
        competitor,
        product
    )

    print("[6/6] Generating investor pitch...")

    pitch = generate_pitch(startup)

    return {
        "startup_idea": startup,
        "market_analysis": market,
        "competitor_analysis": competitor,
        "product_plan": product,
        "validation": validation,
        "pitch": pitch
    }