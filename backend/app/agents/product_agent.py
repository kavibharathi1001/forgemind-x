from app.services.llm import client

def product_plan(niche):

    prompt = f"""
    Create MVP product plan for:
    {niche}

    Include:
    - Core features
    - Tech stack
    - User flow
    - Monetization

    Keep under 500 words.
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