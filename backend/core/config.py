import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Fitness API"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "b308c1ea-9c04-4c60-8f24-63304561b369")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 days
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///../fitness_app.db")
    DEBUG: bool = os.getenv("DEBUG", "True").lower() in ["true", "1", "yes"]

settings = Settings()
