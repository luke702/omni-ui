"""Configuration classes for the application."""
import os
from datetime import timedelta
from typing import Optional


class Config:
    """Base configuration loaded from environment."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    # 登录凭证过期：False=永久不过期；环境变量设为秒数（如 86400）则按秒过期，不设或 false 则永久
    _jwt_expires = os.getenv("JWT_ACCESS_TOKEN_EXPIRES", "false").strip().lower()
    if _jwt_expires in ("false", "0", "no", "never", ""):
        JWT_ACCESS_TOKEN_EXPIRES = False
    elif _jwt_expires.isdigit():
        JWT_ACCESS_TOKEN_EXPIRES = timedelta(seconds=int(_jwt_expires))
    else:
        JWT_ACCESS_TOKEN_EXPIRES = False
    ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", "dGVzdC0zMmJ5dGUta2V5LWZvci1mZXJuZXQ=")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL") or os.getenv("SQLALCHEMY_DATABASE_URI", "postgresql://test:test@localhost:5432/ai_test_platform")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1")
    CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")

    # AI 配置已迁移至项目级（项目管理中配置 AI 地址与 API Key），此处不再从环境变量读取

    PLAYWRIGHT_BROWSER = os.getenv("PLAYWRIGHT_BROWSER", "chromium")
    PLAYWRIGHT_HEADLESS = os.getenv("PLAYWRIGHT_HEADLESS", "true").lower() == "true"
    EXECUTION_TIMEOUT = int(os.getenv("EXECUTION_TIMEOUT", "600"))
    # 录屏分辨率（开启录屏时生效），默认 1280x720，可改为 1920x1080 等
    PLAYWRIGHT_VIDEO_WIDTH = int(os.getenv("PLAYWRIGHT_VIDEO_WIDTH", "1280"))
    PLAYWRIGHT_VIDEO_HEIGHT = int(os.getenv("PLAYWRIGHT_VIDEO_HEIGHT", "720"))

    SCREENSHOT_STORAGE = os.getenv("SCREENSHOT_STORAGE", "local")
    SCREENSHOT_BASE_URL = os.getenv("SCREENSHOT_BASE_URL", "http://localhost:5001/static/executions")
    SCREENSHOT_STORAGE_PATH = os.getenv("SCREENSHOT_STORAGE_PATH", "static/executions")

    EMBEDDING_MODEL_PATH = os.getenv("EMBEDDING_MODEL_PATH", "/app/models/all-MiniLM-L6-v2")

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # 接口返回时间使用的时区（如 Asia/Shanghai），与系统/业务一致，避免页面时间少 8 小时
    APP_TIMEZONE = os.getenv("TZ") or os.getenv("APP_TIMEZONE", "Asia/Shanghai")


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    ENV = "development"
    SCREENSHOT_BASE_URL = os.getenv("SCREENSHOT_BASE_URL", "http://localhost:5001/static/executions")


class LocalConfig(Config):
    """Local debugging: SQLite + optional Redis, no Docker."""
    DEBUG = True
    ENV = "development"
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL"
    ) or os.getenv(
        "SQLALCHEMY_DATABASE_URI"
    ) or "sqlite:///" + os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "instance", "local.db")
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    CELERY_TASK_ALWAYS_EAGER = True
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    ENV = "production"


config_by_name = {
    "development": DevelopmentConfig,
    "local": LocalConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config() -> type:
    """Return config class by FLASK_ENV."""
    env = os.getenv("FLASK_ENV", "development")
    if os.getenv("USE_SQLITE") == "1":
        return LocalConfig
    return config_by_name.get(env, DevelopmentConfig)
