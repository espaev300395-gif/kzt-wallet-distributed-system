from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "KZT Wallet API"
    environment: str = "development"
    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    database_url: str = "postgresql+asyncpg://wallet:wallet@localhost:5432/wallet"
    redis_url: str = "redis://localhost:6379/0"
    rate_limit_per_minute: int = 120
    log_level: str = "INFO"
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
