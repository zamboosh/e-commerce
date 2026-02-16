"""Configuration management for the e-commerce data pipeline."""

import os
from functools import lru_cache
from typing import Optional, Set

from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # Application
    app_name: str = "E-Commerce Data Pipeline"
    debug: bool = Field(default=False, env="DEBUG")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # Data Processing
    batch_size: int = Field(default=1000, env="BATCH_SIZE")
    max_workers: int = Field(default=4, env="MAX_WORKERS")
    data_path: str = Field(default="data", env="DATA_PATH")
    
    # Database
    database_url: Optional[str] = Field(default=None, env="DATABASE_URL")
    db_pool_size: int = Field(default=5, env="DB_POOL_SIZE")
    db_max_overflow: int = Field(default=10, env="DB_MAX_OVERFLOW")
    
    # AWS Configuration
    aws_access_key_id: Optional[str] = Field(default=None, env="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: Optional[str] = Field(default=None, env="AWS_SECRET_ACCESS_KEY")
    aws_region: str = Field(default="us-east-1", env="AWS_REGION")
    s3_bucket: Optional[str] = Field(default=None, env="S3_BUCKET")
    
    # Streamlit Configuration
    streamlit_host: str = Field(default="localhost", env="STREAMLIT_HOST")
    streamlit_port: int = Field(default=8501, env="STREAMLIT_PORT")
    
    # Business Rules
    supported_currencies: Set[str] = Field(
        default={"USD", "EUR", "GBP", "JPY", "CAD", "AUD"}, 
        env="SUPPORTED_CURRENCIES"
    )
    max_transaction_amount: float = Field(default=100000.0, env="MAX_TRANSACTION_AMOUNT")
    chargeback_threshold_days: int = Field(default=180, env="CHARGEBACK_THRESHOLD_DAYS")
    
    # Fraud Detection
    fraud_detection_enabled: bool = Field(default=True, env="FRAUD_DETECTION_ENABLED")
    high_risk_threshold: float = Field(default=0.7, env="HIGH_RISK_THRESHOLD")
    velocity_check_minutes: int = Field(default=60, env="VELOCITY_CHECK_MINUTES")
    
    @validator("log_level")
    def validate_log_level(cls, v: str) -> str:
        """Validate log level values."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v.upper()
    
    @validator("supported_currencies")
    def validate_currencies(cls, v: Set[str]) -> Set[str]:
        """Validate currency codes."""
        if isinstance(v, str):
            v = {c.strip().upper() for c in v.split(",")}
        return {c.upper() for c in v if len(c) == 3}
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()