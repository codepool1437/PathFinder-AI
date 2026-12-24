import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
os.environ["LANGSMITH_TRACING"] = "false"


def env(key, default=""):
    return os.getenv(key, "").strip() or default


GROQ = env("GROQ_API_KEY")
MODEL = env("GROQ_MODEL", "llama-3.3-70b-versatile")
PINE = env("PINECONE_API_KEY")
INDEX = env("PINECONE_INDEX_NAME", "career-guidance")
NAMESPACE = env("PINECONE_NAMESPACE", "pathfinder-v2")
EMBED = env("EMBEDDING_MODEL_NAME", "BAAI/bge-base-en-v1.5")
REDIS = env("UPSTASH_REDIS_REST_URL").rstrip("/")
TOKEN = env("UPSTASH_REDIS_REST_TOKEN")
HISTORY = min(40, max(2, int(env("CHAT_HISTORY_MAX_MESSAGES", "20"))))
ORIGINS = [
    s.strip()
    for s in env(
        "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
]

GEMINI = env("GEMINI_API_KEY")
GEMINI_MODEL = env("GEMINI_MODEL", "gemini-3.1-flash-lite")
OPENROUTER = env("OPENROUTER_API_KEY")
OPENROUTER_MODEL = env("OPENROUTER_MODEL", "openrouter/free")
ORDER = env("AI_PROVIDER_ORDER", "groq,gemini,openrouter")
