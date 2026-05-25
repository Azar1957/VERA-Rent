"""Application configuration loaded from environment variables."""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # IRIS Database
    IRIS_HOST = os.getenv("IRIS_HOST", "localhost")
    IRIS_PORT = int(os.getenv("IRIS_PORT", 1972))
    IRIS_NAMESPACE = os.getenv("IRIS_NAMESPACE", "USER")
    IRIS_USERNAME = os.getenv("IRIS_USERNAME", "_SYSTEM")
    IRIS_PASSWORD = os.getenv("IRIS_PASSWORD", "SYS")

    # Flask
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() in ("true", "1")

    # App
    APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT = int(os.getenv("APP_PORT", 5000))

    # JWT
    JWT_SECRET = os.getenv("JWT_SECRET", SECRET_KEY)
    JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", 24))

    # Platform
    PLATFORM_COMMISSION_PERCENT = float(os.getenv("PLATFORM_COMMISSION_PERCENT", 6.0))
    MIN_RATING_THRESHOLD = float(os.getenv("MIN_RATING_THRESHOLD", 30.0))
