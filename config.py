import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = "RepoIntelAgent"
APP_TITLE = "GitHub Repository Auditor & Tech Due-Diligence Agent"
APP_SUBTITLE = "Hệ thống Agentic AI Tự chủ Thẩm định Mã nguồn, Chỉ số Kỹ thuật & Rủi ro Dự án GitHub"
APP_VERSION = "1.0.0"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
DEFAULT_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

DATA_DIR = BASE_DIR / "data"
PRESETS_FILE = DATA_DIR / "presets.json"
