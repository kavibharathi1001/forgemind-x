from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def validate_startup(startup, market, competitor, product):

    prompt = f"""
    You are a world-class startup validator.

    Analyze this startup deeply.

    STARTUP:
    {startup}

    MARKET:
    {market}

    COMPETITOR:
    {competitor}

    PRODUCT:
    {product}

    Give:
    1. Venture score out of 10
    2. Market viability
    3. AI defensibility
    4. Risks
    5. Strengths
    6. Investor attractiveness

    Format clearly.
    """

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.4,
        max_tokens=1000
    )

    return response.choices[0].message.content