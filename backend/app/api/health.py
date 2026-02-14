"""Health check: DB, Redis, Celery, Playwright."""
from flask import current_app
from flask_restx import Namespace, Resource

from app.utils.response import api_success

ns = Namespace("health", description="Health check")


@ns.route("")
class Health(Resource):
    def get(self):
        """Return status of DB, Redis, Celery, Playwright."""
        status = {}
        try:
            from app.extensions import db
            db.session.execute(db.text("SELECT 1"))
            status["database"] = "ok"
        except Exception as e:
            status["database"] = str(e)
        try:
            from app.extensions import get_redis
            get_redis().ping()
            status["redis"] = "ok"
        except Exception as e:
            status["redis"] = str(e)
        status["celery"] = "unknown"
        status["playwright"] = "unknown"
        return api_success(status)
