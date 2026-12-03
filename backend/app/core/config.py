from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    FRONTEND_ORIGIN: str = "http://localhost:5173"

    GROQ_API_KEY: str = ""
    GROK_API_KEY: str = ""
    CLOUDFLARE_ACCOUNT_ID: str = ""
    CLOUDFLARE_API_TOKEN: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )
    LLM_PROVIDER: str = "groq"
    GROQ_MODEL: str = "openai/gpt-oss-20b"
    GROK_MODEL: str = "grok-4.7"
    GREENHOUSE_BOARDS: str = "cloudflare,databricks,gitlab"


settings = Settings()