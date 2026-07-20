from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str

    # JWT
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 7
    refresh_token_ttl_days_extended: int = 30

    # Security
    bcrypt_rounds: int = 12
    reset_token_ttl_minutes: int = 30

    # SMTP
    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@example.com"
    smtp_tls: bool = True

    # App
    app_base_url: str = "http://localhost:5173"
    cors_origin: str = "http://localhost:5173"

    # Rate limits
    login_rate_limit_times: int = 10
    login_rate_limit_seconds: int = 60
    forgot_password_rate_limit_times: int = 5
    forgot_password_rate_limit_seconds: int = 60


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
