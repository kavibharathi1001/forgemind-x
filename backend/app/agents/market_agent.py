from groq import Groq
from app.tools.web_search import search_web
import os
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def market_analysis(niche):

    web_results = search_web(
        f"{niche} market size trends competitors opportunities"
    )

    formatted_results = ""

    for r in web_results:

        if isinstance(r, dict):

            formatted_results += f"""
    SOURCE: {r.get('title', '')}

    CONTENT:
    {r.get('content', '')}

    URL:
    {r.get('url', '')}

    ------------------------
    """

        else:

            formatted_results += f"""
    CONTENT:
    {str(r)}

    ------------------------
    """

    prompt = f"""
    You are an expert startup market analyst.

    You are a startup market intelligence analyst.

    Analyze:
    - market size
    - trends
    - competitors
    - opportunities
    - risks
    - emerging technologies

    Use realistic startup language.

    If web data is limited:
    - provide reasoned analysis
    - mention assumptions clearly

    Always provide:
    - TAM/SAM/SOM style thinking
    - industry trends
    - adoption drivers
    - startup opportunities

    Do NOT invent statistics.

    If multiple market estimates conflict:
    - explain the differences
    - mention source variation

    Always include:
    - source-backed insights
    - realistic competitors
    - real trends

    Market:
    {niche}

    Web Research:
    {formatted_results}
    """

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.5,
        max_tokens=1200
    )

    return {
        "analysis": response.choices[0].message.content,

        "sources": [
            {
                "title": r.get("title", "Unknown"),
                "url": r.get("url", ""),
                "content": r.get("content", "")
            }
            for r in web_results
            if isinstance(r, dict)
        ],

        "raw_results": web_results
    }