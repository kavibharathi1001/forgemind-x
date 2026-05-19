from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

def competitor_analysis(niche):

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",

        messages=[
            {
                "role": "system",
                "content": "You are a startup competitor research expert."
            },
            {
                "role": "user",
                "content": f"""
Analyze competitors in the niche: {niche}

Give:
1. Top competitors
2. Their strengths
3. Weaknesses
4. Market gaps
5. Opportunities

Keep response concise under 400 words.
"""
            }
        ],

        temperature=0.7,
        max_tokens=700
    )

    return response.choices[0].message.content