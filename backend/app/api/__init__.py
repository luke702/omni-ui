"""REST API blueprint and namespaces."""
from flask import Blueprint
from flask_restx import Api

from app.api.auth import ns as auth_ns
from app.api.projects import ns as projects_ns
from app.api.testcases import ns as testcases_ns
from app.api.executions import ns as executions_ns
from app.api.vector_search import ns as vector_ns
from app.api.health import ns as health_ns
from app.api.recording import ns as recording_ns
from app.api.batch_runs import ns as batch_runs_ns

api_blueprint = Blueprint("api", __name__)
api = Api(api_blueprint, version="1.0", title="AI Test Platform API", doc="/")

api.add_namespace(auth_ns, path="/auth")
api.add_namespace(projects_ns, path="/projects")
api.add_namespace(testcases_ns, path="/testcases")
api.add_namespace(executions_ns, path="/executions")
api.add_namespace(vector_ns, path="/vector")
api.add_namespace(health_ns, path="/health")
api.add_namespace(recording_ns, path="/recording")
api.add_namespace(batch_runs_ns, path="/batch-runs")
