from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    DATABASE_URL: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: Literal["HS256", "HS384", "HS512"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(480, ge=1, le=1440)
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    APP_ENV: Literal["development", "staging", "production"] = "development"
    ALLOWED_HOSTS: str = ""
    ALLOW_REGISTRATION: bool | None = None
    SYNTHETIC_RESUMES_ONLY: bool | None = None
    MAINTENANCE_TOKEN: str = ""
    AI_ENABLED: bool = True
    MAX_REQUEST_BODY_BYTES: int = Field(6 * 1024 * 1024, ge=1024, le=16 * 1024 * 1024)
    MAX_CONCURRENT_AI_REQUESTS: int = Field(1, ge=1, le=8)
    AI_DAILY_TOKEN_BUDGET: int = Field(300000, ge=1)
    AI_USER_DAILY_BUDGET: int = Field(100000, ge=1)
    AI_DEADLINE_SECONDS: int = Field(100, ge=5, le=180)
    DB_POOL_SIZE: int = Field(4, ge=2, le=20)
    DB_MAX_OVERFLOW: int = Field(2, ge=0, le=10)
    LOG_LEVEL: Literal["INFO", "WARNING", "ERROR", "DEBUG"] = "INFO"
    GROQ_API_KEY: str = ""
    GROK_API_KEY: str = ""
    CLOUDFLARE_ACCOUNT_ID: str = ""
    CLOUDFLARE_API_TOKEN: str = ""
    LLM_PROVIDER: Literal["groq", "grok"] = "groq"
    GROQ_MODEL: str = "openai/gpt-oss-20b"
    GROK_MODEL: str = "grok-4.7"
    GREENHOUSE_BOARDS: str = "cloudflare,databricks,gitlab"

    @property
    def hosted(self):
        return self.APP_ENV != "development"

    @model_validator(mode="after")
    def validate_environment(self):
        if self.ALLOW_REGISTRATION is None:
            self.ALLOW_REGISTRATION = not self.hosted
        if self.SYNTHETIC_RESUMES_ONLY is None:
            self.SYNTHETIC_RESUMES_ONLY = self.hosted
        if self.MAINTENANCE_TOKEN and len(self.MAINTENANCE_TOKEN) < 32:
            raise ValueError("Use a random maintenance token of at least 32 characters")
        if self.hosted:
            url = make_url(self.DATABASE_URL)
            if url.drivername != "postgresql+psycopg" or url.query.get("sslmode") != "verify-full":
                raise ValueError("Hosted DATABASE_URL requires postgresql+psycopg and sslmode=verify-full")
            origin = urlsplit(self.FRONTEND_ORIGIN)
            if (origin.scheme != "https" or not origin.hostname or origin.username or origin.password
                    or origin.path or origin.query or origin.fragment or "*" in origin.netloc):
                raise ValueError("Set FRONTEND_ORIGIN to an exact HTTPS origin without a trailing slash")
            if not self.ALLOWED_HOSTS.strip() or any("*" in h or not h.strip() for h in self.ALLOWED_HOSTS.split(",")):
                raise ValueError("Set ALLOWED_HOSTS to exact backend hostnames")
            key_bytes = {"HS256": 32, "HS384": 48, "HS512": 64}[self.JWT_ALGORITHM]
            if len(self.JWT_SECRET_KEY.encode()) < key_bytes or len(set(self.JWT_SECRET_KEY)) < 8:
                raise ValueError("Generate an independent random JWT secret of sufficient length for your selected HMAC algorithm")
            if self.AI_ENABLED and not (self.GROQ_API_KEY and self.CLOUDFLARE_ACCOUNT_ID and self.CLOUDFLARE_API_TOKEN):
                raise ValueError("AI requires Groq chat and Cloudflare embedding credentials")
            if self.AI_ENABLED and self.LLM_PROVIDER == "grok" and not self.GROK_API_KEY:
                raise ValueError("Grok resume analysis requires GROK_API_KEY")
        return self


settings = Settings()
