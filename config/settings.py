import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")

def groq_is_configured() -> bool:
    return bool(GROQ_API_KEY and GROQ_MODEL)
