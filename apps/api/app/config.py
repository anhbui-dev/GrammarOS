from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg://grammaros:grammaros@localhost:5433/grammaros"
    # ChatGPT (owner's own account, log in through /api/v1/admin/chatgpt/login) first, then Groq, then the Gemini API.
    groq_api_key: str = ""
    groq_models: str = "openai/gpt-oss-120b,openai/gpt-oss-20b"
    # Official free key from aistudio.google.com/apikey; the fallback that works from a server.
    gemini_api_key: str = ""
    gemini_api_models: str = "gemini-3.6-flash"
    # Unofficial: breaks when OpenAI changes the Codex backend. Used only after the owner has logged in.
    # Empty string turns it off. Names come from GET {BASE}/models (the account's plan decides which exist).
    chatgpt_models: str = "gpt-6-luna"
    chatgpt_reasoning_effort: str = "low"
    # "priority" is Codex's fast mode: quicker replies, the plan's quota drains faster. Empty string turns it off.
    chatgpt_service_tier: str = "priority"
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
