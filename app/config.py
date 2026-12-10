
"""
FONAURIXIS MEGALODON
FALCON MASTER EDITION

Central application configuration.
"""

import os
from functools import lru_cache
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Application
    APP_NAME: str = "FONAURIXIS MEGALODON"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    PORT: int = 8000

    # Security
    SECRET_KEY: str = "development-only-change-this"
    ENCRYPTION_KEY: str = ""

    CREATOR_EMAIL: str = ""
    CREATOR_BOOTSTRAP_SECRET: str = ""

    # Database
    DATABASE_URL: str = "sqlite:///./fonaurixis.db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Frontend
    CORS_ALLOWED_ORIGINS: str = (
        "http://localhost:3000,"
        "http://127.0.0.1:3000"
    )

    # Authentication
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""

    APPLE_CLIENT_ID: str = ""
    APPLE_TEAM_ID: str = ""
    APPLE_KEY_ID: str = ""
    APPLE_PRIVATE_KEY: str = ""

    PHONE_OTP_PROVIDER: str = ""
    PHONE_OTP_API_KEY: str = ""

    # Deriv
    DERIV_APP_ID: str = ""
    DERIV_API_TOKEN: str = ""

    # Binance
    BINANCE_API_KEY: str = ""
    BINANCE_API_SECRET: str = ""
    BINANCE_TESTNET: bool = True

    # MT5 Bridge
    MT5_BRIDGE_URL: str = ""
    MT5_BRIDGE_API_KEY: str = ""

    # Exness and HFM
    EXNESS_MT5_SERVER: str = ""
    HFM_MT5_SERVER: str = ""

    # Payments
    MOBILE_MONEY_PROVIDER: str = ""
    MOBILE_MONEY_API_KEY: str = ""
    CARD_PAYMENT_PROVIDER: str = ""
    CARD_PAYMENT_SECRET: str = ""

    # Trading safety
    TRADING_MODE: str = "DEMO"
    LIVE_TRADING_ENABLED: bool = False
    EMERGENCY_STOP: bool = True

    MAX_RISK_PERCENT: float = Field(
        default=1.0,
        gt=0,
        le=5
    )

    MAX_DAILY_LOSS_PERCENT: float = Field(
        default=3.0,
        gt=0,
        le=10
    )

    MAX_OPEN_TRADES: int = Field(
        default=3,
        ge=1,
        le=15
    )

    # Worker
    CELERY_CONCURRENCY: int = Field(default=1, ge=1)
    WORKER_HEARTBEAT_SECONDS: int = Field(
        default=30,
        ge=5
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_safety(self):

        if self.TRADING_MODE.upper() != "DEMO":
            raise ValueError(
                "This project currently supports DEMO mode only."
            )

        if self.LIVE_TRADING_ENABLED:
            raise ValueError(
                "Live trading must remain disabled during development."
            )

        if self.ENVIRONMENT.lower() == "production":

            if self.SECRET_KEY == "development-only-change-this":
                raise ValueError(
                    "A secure SECRET_KEY is required in production."
                )

            if not self.ENCRYPTION_KEY:
                raise ValueError(
                    "ENCRYPTION_KEY is required in production."
                )

        return self

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.CORS_ALLOWED_ORIGINS.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
