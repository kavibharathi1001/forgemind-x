from groq import Groq
from dotenv import load_dotenv
import os

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

def generate_startup_idea(niche: str):

    prompt = f"""
    You are ForgeMind X.

    Generate an INVESTABLE AI startup idea for:

    {niche}

    Include:
    1. Startup Name
    2. Problem
    3. Solution
    4. Target Users
    5. Revenue Model
    6. MVP Features
    7. Venture Score out of 100

    Make it realistic and venture-scale.
    """

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response.choices[0].message.content