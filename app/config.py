import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest")
GEMINI_API_VERSION = os.getenv("GEMINI_API_VERSION", "v1beta").strip() or "v1beta"
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

MAX_SEARCHES = int(os.getenv("MAX_SEARCHES", "6"))
MAX_SOURCES = int(os.getenv("MAX_SOURCES", "15"))
MAX_RESEARCH_ITERATIONS = int(os.getenv("MAX_RESEARCH_ITERATIONS", "2"))
MAX_HISTORY_ITEMS = int(os.getenv("MAX_HISTORY_ITEMS", "100"))
MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", "9000"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "45"))
RATE_LIMIT_MAX_REQUESTS = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "5"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "3600"))

STATIC_DIR = ROOT_DIR / "static"
REPORT_DIR = ROOT_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

def validate_config():
    missing = []
    if not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")
    if not TAVILY_API_KEY:
        missing.append("TAVILY_API_KEY")
    if missing:
        raise ValueError("Missing environment variable(s): " + ", ".join(missing))
    if MAX_SEARCHES < 1 or MAX_SOURCES < 1:
        raise ValueError("MAX_SEARCHES and MAX_SOURCES must be positive")
    if REQUEST_TIMEOUT < 1:
        raise ValueError("REQUEST_TIMEOUT must be positive")
