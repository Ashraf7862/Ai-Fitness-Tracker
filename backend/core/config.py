import os
from pathlib import Path
from pydantic_settings import BaseSettings

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = PROJECT_ROOT / "fitness_app.db"
PROCESSED_VIDEOS_DIR = BACKEND_DIR / "processed_videos"


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Fitness API"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "b308c1ea-9c04-4c60-8f24-63304561b369")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH}")
    DEBUG: bool = os.getenv("DEBUG", "True").lower() in ["true", "1", "yes"]


settings = Settings()
