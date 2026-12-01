import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    PROJECT_NAME = "Molecular Search API"
    VERSION = "1.0.0"
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./chem_database.db")
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    REDIS_TTL = int(os.getenv("REDIS_TTL", "3600"))
    CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL") or REDIS_URL
    CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND") or REDIS_URL


settings = Settings()
