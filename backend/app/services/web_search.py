from tavily import TavilyClient
import os
from dotenv import load_dotenv

from duckduckgo_search import DDGS

load_dotenv()
def search_web(query):

    results = []

    try:

        with DDGS() as ddgs:

            search_results = ddgs.text(
                query,
                max_results=5
            )

            for r in search_results:

                results.append({
                    "title": r.get("title", ""),
                    "content": r.get("body", ""),
                    "url": r.get("href", "")
                })

    except Exception as e:

        print("WEB SEARCH ERROR:", e)

    return results