from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg://grammaros:grammaros@localhost:5433/grammaros"
    # Same chain as lexi_ielts: Groq (free API key) first, then Gemini through the web UI (no key).
    groq_api_key: str = ""
    groq_models: str = "openai/gpt-oss-120b,openai/gpt-oss-20b"
    # Official free key from aistudio.google.com/apikey; the fallback that works from a server.
    gemini_api_key: str = ""
    gemini_api_models: str = "gemini-3.6-flash"
    # Unofficial: breaks when Google changes the web app. Empty string turns it off.
    gemini_web_models: str = "gemini-3.6-flash"
    gemini_web_bl: str = "boq_assistant-bard-web-server_20260716.08_p0"
    llm_timeout_s: float = 30
    session_secret: str = "dev-secret"
    registration_open: bool = True  # set false on a public deployment once your account exists
    web_origin: str = "http://localhost:3000"
    content_dir: Path = ROOT / "content"
    telegram_bot_token: str = ""  # from @BotFather; empty turns reminders off
    cron_secret: str = ""  # shared with the cron worker; empty disables /cron/tick

    @field_validator("database_url")
    @classmethod
    def _psycopg(cls, v: str) -> str:
        # hosts like Render hand out postgres:// or postgresql:// URLs; only the psycopg 3 driver is installed
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v


settings = Settings()
