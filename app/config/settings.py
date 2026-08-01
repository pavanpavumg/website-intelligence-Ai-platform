from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # AI Models
    OPENAI_API_KEY: SecretStr = SecretStr("")
    ANTHROPIC_API_KEY: SecretStr = SecretStr("")
    GEMINI_API_KEY: SecretStr = SecretStr("")
    AI_PROVIDER: str = "gemini"
    GEMINI_MODEL: str = "gemini-3.1-flash-lite"
    OPENAI_MODEL: str = "gpt-4"

    # Crawling
    FIRECRAWL_API_KEY: SecretStr = SecretStr("")

    # Search
    SERPER_API_KEY: SecretStr = SecretStr("")
    TAVILY_API_KEY: SecretStr = SecretStr("")

    # Application
    APP_NAME: str = "Website Intelligence Platform"
    APP_VERSION: str = "0.1.0"

    # Crawling
    MAX_CONCURRENT_REQUESTS: int = 5
    REQUEST_TIMEOUT: int = 30

    # Retry
    MAX_RETRIES: int = 3
    RETRY_DELAY: int = 2

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
