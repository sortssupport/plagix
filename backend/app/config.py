"""Server-side configuration. Secrets live only here and are never sent to clients."""

from functools import lru_cache

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    environment: str = "development"
    public_base_url: str = ""  # public HTTPS URL of this backend; required for Copyleaks webhooks
    cors_origins: str = "http://localhost:3000"
    internal_api_key: SecretStr | None = None  # if set, required on /api/* (except webhooks/health)

    # --- Limits ---
    max_upload_bytes: int = 10 * 1024 * 1024
    max_text_chars: int = 150_000  # GPTZero API plan limit
    min_text_words: int = 20
    rate_limit_per_minute: int = 20
    job_ttl_seconds: int = 3600

    # --- Primary plagiarism ---
    enable_copyleaks: bool = False  # paid: stays off until explicitly enabled, even if keys are present
    copyleaks_email: str = ""
    copyleaks_api_key: SecretStr | None = None
    copyleaks_sandbox: bool = False
    copyleaks_scan_timeout_seconds: int = 900

    # --- Primary AI detection ---
    ai_detection_provider: str = "gptzero"  # gptzero | originality | winston
    enable_gptzero: bool = False  # paid: stays off until explicitly enabled
    gptzero_api_key: SecretStr | None = None

    # --- Optional alternatives (interfaces only) ---
    originality_api_key: SecretStr | None = None
    winston_api_key: SecretStr | None = None

    # --- Groq (LLM helper for explanations; NOT an AI-content detector) ---
    enable_groq: bool = False
    groq_api_key: SecretStr | None = None
    groq_api_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = ""
    groq_timeout_seconds: float = 30.0
    groq_max_retries: int = 2
    groq_max_input_words: int = 5000
    groq_max_output_tokens: int = 700

    # --- Free-first source discovery (web + academic) ---
    enable_tavily_search: bool = False
    tavily_api_key: SecretStr | None = None
    tavily_api_base_url: str = "https://api.tavily.com"
    tavily_monthly_credit_limit: int = 1000  # stop before the plan quota is reached
    tavily_max_queries_per_check: int = 6  # 1 credit each (search_depth=basic)
    tavily_results_per_query: int = 5
    enable_openalex: bool = False
    openalex_api_key: SecretStr | None = None
    openalex_api_base_url: str = "https://api.openalex.org"
    openalex_max_queries_per_check: int = 3
    openalex_results_per_query: int = 5
    source_max_chars: int = 60_000  # per candidate page compared locally
    source_search_timeout_seconds: float = 25.0

    # --- Supporting ---
    brave_search_api_key: SecretStr | None = None
    semantic_scholar_api_key: SecretStr | None = None
    crossref_mailto: str = ""
    google_cloud_project_id: str = ""
    google_application_credentials: str = ""
    languagetool_api_url: str = ""  # e.g. https://api.languagetool.org (public, rate-limited)
    languagetool_username: str = ""
    languagetool_api_key: SecretStr | None = None

    # --- Security ---
    turnstile_secret_key: SecretStr | None = None

    @field_validator("*", mode="before")
    @classmethod
    def _blank_is_unset(cls, v, info):
        """`KEY=` in .env means "not configured": blank secrets become None (never an empty secret)."""
        field = cls.model_fields.get(info.field_name)
        if field is not None and "SecretStr" in str(field.annotation) and isinstance(v, str) and not v.strip():
            return None
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
