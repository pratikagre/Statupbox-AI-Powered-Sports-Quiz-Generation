import os

from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not OPENAI_API_KEY and not GEMINI_API_KEY:

    print("[WARNING]: Both OPENAI_API_KEY and GEMINI_API_KEY are missing. Please check your .env file!")
