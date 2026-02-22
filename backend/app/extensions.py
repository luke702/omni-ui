"""Flask extensions initialization (db, jwt, migrate, cors, redis, celery, limiter)."""
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_socketio import SocketIO

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
cors = CORS()
limiter = Limiter(key_func=get_remote_address)
socketio = SocketIO(cors_allowed_origins="*", async_mode="threading", logger=False, engineio_logger=False)

# Redis client for non-Celery use (e.g. cache)
_redis_client = None


def get_redis():
    """Lazy Redis connection."""
    global _redis_client
    if _redis_client is None:
        from flask import current_app
        import redis
        _redis_client = redis.from_url(current_app.config["REDIS_URL"])
    return _redis_client
