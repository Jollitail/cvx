"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "Tesseract"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # PostgreSQL
    postgres_user: str = "tesseract"
    postgres_password: str = "tesseract_dev"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "tesseract"

    @property
    def postgres_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def postgres_url_sync(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # Neo4j
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "tesseract_dev"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Meilisearch
    meilisearch_url: str = "http://localhost:7700"
    meilisearch_key: str = "tesseract_dev_key"

    # Scraping
    scraper_rate_limit: float = 2.0  # seconds between requests
    scraper_user_agent: str = "Tesseract/0.1 (civic transparency research)"

    model_config = {"env_prefix": "TESSERACT_", "env_file": ".env"}


settings = Settings()
