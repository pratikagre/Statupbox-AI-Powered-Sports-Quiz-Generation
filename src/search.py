from duckduckgo_search import DDGS

def get_live_news_context(sport_name):
    """
    Searches the live web for recent sport news, matches, or events.
    Returns a unified text summary of search snippets.
    """
    search_query = f"{sport_name} tournament results championship winners news 2025 2026"
    retrieved_texts = []

    print(f"Executing web search for: '{search_query}'...")
    try:
        # Initializing DuckDuckGo search context
        with DDGS() as ddgs:
            # We fetch the top 3 text search results
            results = list(ddgs.text(search_query, max_results=3))

            if not results:
                return "No recent search engine updates found for this query."

            for index, r in enumerate(results, start=1):
                title = r.get("title", "No Title")
                snippet = r.get("body") or r.get("snippet") or "No Snippet Content Available"
                retrieved_texts.append(f"Web Source {index}: {title}\nSnippet: {snippet}")

    except Exception as e:
        print(f"Web Search fell back or failed: {e}")
        return f"No recent search engine updates available due to system connectivity (Error: {e})."

    return "\n\n".join(retrieved_texts)
