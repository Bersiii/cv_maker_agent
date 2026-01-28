from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, AliasChoices
from typing import Optional
import os

class Settings(BaseSettings):
    PROJECT_NAME: str = "CV Maker Agent"
    
    # API Configuration
    PORT: int = 8001
    DEBUG: bool = True
    
    # Infrastructure
    # If running locally without docker-compose network, fallback to localhost
    REDIS_URL: str = Field(
        default=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        validation_alias=AliasChoices("REDIS_URL", "BROKER_URL")
    )
    RABBITMQ_URL: str = "amqp://guest:guest@rabbitmq:5672/"
    DATABASE_URL: Optional[str] = None
    
    # LLM Configuration
    LLM_PROVIDER: str = "openai"
    OPENAI_API_KEY: Optional[str] = None
    DEEPSEEK_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    
    # Services
    BACKEND_API_URL: str = "http://backend:8000/api/v1"
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        env_file_encoding="utf-8"
    )

settings = Settings()

if not settings.OPENAI_API_KEY and settings.LLM_PROVIDER == "openai":
    print("WARNING: OPENAI_API_KEY is not set. The agent will fail to generate responses.")
