"""App settings, loaded from environment variables (or a .env file).

Think of this as the app's "control panel": every knob you might want to
change between your laptop, CI and production lives here.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Core ---
    database_url: str = "postgresql+psycopg://jobtrack:jobtrack@localhost:5432/jobtrack"
    secret_key: str = "change-me-in-production-please-use-a-long-random-string"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # --- Follow-up reminders ---
    default_follow_up_days: int = 7
    reminder_check_interval_seconds: int = 300  # how often the background job runs
    enable_reminder_worker: bool = True

    # --- Email (SMTP). If smtp_host is empty, emails are just logged. ---
    smtp_host: str = ""
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = False
    email_from: str = "JobTrack <noreply@jobtrack.local>"

    # --- AI (any OpenAI-compatible API). If llm_api_key is empty, a
    # keyword-based fallback is used so the app still works offline. ---
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 30.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_enabled(self) -> bool:
        return bool(self.llm_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
