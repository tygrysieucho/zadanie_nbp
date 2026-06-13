import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root (english_learner directory or parent)
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_env_path)

ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")

EMAIL_HOST: str = os.getenv("EMAIL_HOST", "imap.gmail.com")
EMAIL_PORT: int = int(os.getenv("EMAIL_PORT", "993"))
EMAIL_USER: str = os.getenv("EMAIL_USER", "")
EMAIL_PASSWORD: str = os.getenv("EMAIL_PASSWORD", "")

FACEBOOK_COOKIES_FILE: str = os.getenv("FACEBOOK_COOKIES_FILE", "fb_cookies.txt")

WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "base")

DB_PATH: str = os.getenv("DB_PATH", "english_learner.db")

CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
