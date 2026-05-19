from duckduckgo_search import DDGS


def search_web(query):

    formatted_results = []

    try:

        print(f"\n🔍 SEARCHING: {query}\n")

        with DDGS() as ddgs:

            results = ddgs.text(
                keywords=query,
                region="wt-wt",
                safesearch="off",
                max_results=5
            )

            for r in results:

                print("RAW:", r)

                formatted_results.append({
                    "title": r.get("title", ""),
                    "content": r.get("body", ""),
                    "url": r.get("href", "")
                })

    except Exception as e:

        print("WEB SEARCH ERROR:", str(e))

    print("\nFINAL WEB RESULTS:")
    print(formatted_results)

    return formatted_results