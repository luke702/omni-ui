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
from app.api.statistics import ns as statistics_ns
from app.api.categories import ns as categories_ns
from app.api.import_tasks import ns as import_tasks_ns
from app.api.llm_configs import ns as llm_configs_ns
from app.api.qt_projects import ns as qt_projects_ns
from app.api.qt_testcases import ns as qt_testcases_ns
from app.api.qt_recording import ns as qt_recording_ns
from app.api.qt_executions import ns as qt_executions_ns
from app.api.qt_runners import ns as qt_runners_ns
from app.api.qt_batch_runs import ns as qt_batch_runs_ns

api_blueprint = Blueprint("api", __name__)
api = Api(api_blueprint, version="1.0", title="OmniUI Recorder API", doc="/")

api.add_namespace(auth_ns, path="/auth")
api.add_namespace(projects_ns, path="/projects")
api.add_namespace(testcases_ns, path="/testcases")
api.add_namespace(executions_ns, path="/executions")
api.add_namespace(vector_ns, path="/vector")
api.add_namespace(health_ns, path="/health")
api.add_namespace(recording_ns, path="/recording")
api.add_namespace(batch_runs_ns, path="/batch-runs")
api.add_namespace(statistics_ns, path="/statistics")
api.add_namespace(categories_ns, path="/categories")
api.add_namespace(import_tasks_ns, path="/import-tasks")
api.add_namespace(llm_configs_ns, path="/llm-configs")
api.add_namespace(qt_projects_ns, path="/qt/projects")
api.add_namespace(qt_testcases_ns, path="/qt/testcases")
api.add_namespace(qt_recording_ns, path="/qt/recording")
api.add_namespace(qt_executions_ns, path="/qt/executions")
api.add_namespace(qt_runners_ns, path="/qt/runners")
api.add_namespace(qt_batch_runs_ns, path="/qt/batch-runs")
