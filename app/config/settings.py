from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # AI Models
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    # Crawling
    FIRECRAWL_API_KEY: str = ""

    # Search
    SERPER_API_KEY: str = ""
    TAVILY_API_KEY: str = ""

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
