from groq import Groq
import os
from dotenv import load_dotenv
import json
import re

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def startup_idea(niche):

    prompt = f"""
    You are a world-class startup strategist participating in the Milan AI Week Hackathon.

    Generate a UNIQUE AI startup idea.

    RULES:
    - Make it realistic
    - Make it venture-scalable
    - Avoid generic AI SaaS ideas
    - Focus on innovation
    - Make it look investor-ready
    - Use modern AI trends:
    - edge AI
    - AI agents
    - autonomous systems
    - cloud-native AI
    - cybersecurity
    - robotics
    - generative AI
    - digital twins
    - explainable AI
    - neuromorphic AI

    Return STRICT JSON only.

    FORMAT:
    {{
    "startup_name": "",
    "tagline": "",
    "problem": "",
    "solution": "",
    "innovation": "",
    "target_users": [],
    "business_model": "",
    "tech_stack": [],
    "mvp_features": [],
    "go_to_market": "",
    "venture_score": 0
    }}

    NICHE:
    {niche}
    """

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=1.2
    )

    result = response.choices[0].message.content

    try:
        cleaned = result.strip()

        # remove markdown json blocks
        cleaned = re.sub(r"```json", "", cleaned)
        cleaned = re.sub(r"```", "", cleaned)

        return json.loads(cleaned)

    except Exception as e:
        print("JSON ERROR:", e)
        print("RAW RESPONSE:", result)

        return {
            "error": "Invalid JSON response",
            "raw": result
        }