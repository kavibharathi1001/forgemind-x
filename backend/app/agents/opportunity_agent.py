from app.services.llm import call_groq, PRIMARY_MODEL


def generate_startup_idea(niche: str) -> str:
    prompt = f"""You are ForgeMind X. Generate an INVESTABLE AI startup idea for: {niche}

Include concisely:
1. Startup Name
2. Problem
3. Solution
4. Target Users
5. Revenue Model
6. MVP Features
7. Venture Score out of 100

Make it realistic and venture-scale."""

    return call_groq(
        messages=[
            {"role": "system", "content": "You are a concise, venture-scale AI startup strategist."},
            {"role": "user", "content": prompt},
        ],
        model=PRIMARY_MODEL,
        temperature=0.8,
        max_tokens=700,
    )
