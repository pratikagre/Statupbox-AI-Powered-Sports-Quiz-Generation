import sys
import os

# Ensure src is importable
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from src.database import setup_and_populate_db, query_historic_facts
from src.search import get_live_news_context
from src.config import OPENAI_API_KEY, GEMINI_API_KEY

def run_tests():
    print("--- SYSTEM CONFIGURATION CHECK ---")
    print(f"Python Executable: {sys.executable}")
    print(f"GEMINI_API_KEY configured: {'Yes' if GEMINI_API_KEY else 'No (Optional, fallback to OpenAI)'}")
    print(f"OPENAI_API_KEY configured: {'Yes' if OPENAI_API_KEY else 'No (Optional, fallback to Gemini)'}")
    
    print("\n--- CHROMADB VECTOR STORE TEST ---")
    try:
        print("Seeding database...")
        collection = setup_and_populate_db()
        print(f"Database contains {collection.count()} total items.")
        
        print("Querying database for 'Cricket' history...")
        results = query_historic_facts("Cricket", "Test match Melboune Ground")
        print(f"ChromaDB Query Results: {results}")
        assert len(results) > 0, "No results returned for Cricket query!"
        print("ChromaDB Vector Store Test passed.")
    except Exception as e:
        print(f"ChromaDB Vector Store Test failed: {e}")
        
    print("\n--- DUCKDUCKGO WEB SEARCH TEST ---")
    try:
        print("Executing search for 'Cricket news'...")
        snippets = get_live_news_context("Cricket")
        print("DuckDuckGo retrieved snippet output preview:")
        print("-" * 50)
        # print first 300 chars
        print(snippets[:300] + "...")
        print("-" * 50)
        assert len(snippets) > 100, "Search context too short or failed."
        print("DuckDuckGo Web Search Test passed.")
    except Exception as e:
        print(f"DuckDuckGo Web Search Test failed: {e}")

if __name__ == "__main__":
    run_tests()
