"""Statistics API: global test statistics and analytics."""
import logging
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt
from sqlalchemy import func

from app.extensions import db
from app.models import TestCase, ExecutionRecord, Project, BatchRun
from app.models import QtTestCase, QtExecutionRecord, QtProject, QtBatchRun
from app.utils.response import api_success
from app.utils.time_utils import format_datetime_for_api

logger = logging.getLogger(__name__)
ns = Namespace("statistics", description="Test statistics and analytics")


def _org_id():
    return get_jwt().get("org_id")


@ns.route("")
class StatisticsResource(Resource):
    @jwt_required()
    def get(self):
        """Get global test statistics for the organization (Web + Qt)."""
        org = _org_id()
        
        logger.info(f"[统计] 查询组织统计数据: org_id={org}")
        
        # Web 项目统计
        web_test_cases = db.session.query(func.count(TestCase.id)).filter(
            TestCase.org_id == org
        ).scalar() or 0
        
        web_executions = db.session.query(func.count(ExecutionRecord.id)).filter(
            ExecutionRecord.org_id == org
        ).scalar() or 0
        
        web_passed = db.session.query(func.count(ExecutionRecord.id)).filter(
            ExecutionRecord.org_id == org,
            ExecutionRecord.status == "passed"
        ).scalar() or 0
        
        web_failed = db.session.query(func.count(ExecutionRecord.id)).filter(
            ExecutionRecord.org_id == org,
            ExecutionRecord.status.in_(["failed", "error"])
        ).scalar() or 0
        
        logger.debug(f"[统计] Web统计: cases={web_test_cases}, executions={web_executions}, passed={web_passed}, failed={web_failed}")
        
        # Qt 项目统计
        qt_test_cases = db.session.query(func.count(QtTestCase.id)).filter(
            QtTestCase.org_id == org
        ).scalar() or 0
        
        qt_executions = db.session.query(func.count(QtExecutionRecord.id)).filter(
            QtExecutionRecord.org_id == org
        ).scalar() or 0
        
        qt_passed = db.session.query(func.count(QtExecutionRecord.id)).filter(
            QtExecutionRecord.org_id == org,
            QtExecutionRecord.status == "passed"
        ).scalar() or 0
        
        qt_failed = db.session.query(func.count(QtExecutionRecord.id)).filter(
            QtExecutionRecord.org_id == org,
            QtExecutionRecord.status.in_(["failed", "error"])
        ).scalar() or 0
        
        logger.debug(f"[统计] Qt统计: cases={qt_test_cases}, executions={qt_executions}, passed={qt_passed}, failed={qt_failed}")
        
        # 合并统计
        total_test_cases = web_test_cases + qt_test_cases
        total_executions = web_executions + qt_executions
        passed_executions = web_passed + qt_passed
        failed_executions = web_failed + qt_failed
        
        # Success rate
        success_rate = round((passed_executions / total_executions * 100), 2) if total_executions > 0 else 0.0
        
        logger.info(f"[统计] 汇总: total_cases={total_test_cases}, total_executions={total_executions}, success_rate={success_rate}%")
        
        # Average duration (Web)
        web_avg = db.session.query(
            func.avg(
                func.extract('epoch', ExecutionRecord.end_time) - 
                func.extract('epoch', ExecutionRecord.start_time)
            )
        ).filter(
            ExecutionRecord.org_id == org,
            ExecutionRecord.start_time.isnot(None),
            ExecutionRecord.end_time.isnot(None)
        ).scalar()
        
        # Average duration (Qt)
        qt_avg = db.session.query(
            func.avg(
                func.extract('epoch', QtExecutionRecord.end_time) - 
                func.extract('epoch', QtExecutionRecord.start_time)
            )
        ).filter(
            QtExecutionRecord.org_id == org,
            QtExecutionRecord.start_time.isnot(None),
            QtExecutionRecord.end_time.isnot(None)
        ).scalar()
        
        # 合并平均时长（加权平均）
        total_duration = 0
        total_count = 0
        if web_avg:
            total_duration += float(web_avg) * web_executions
            total_count += web_executions
        if qt_avg:
            total_duration += float(qt_avg) * qt_executions
            total_count += qt_executions
        average_duration = round(total_duration / total_count, 2) if total_count > 0 else 0.0
        
        # Web Project statistics
        web_project_stats = db.session.query(
            Project.id,
            Project.name,
            func.count(TestCase.id).label("testcase_count")
        ).outerjoin(
            TestCase, 
            (TestCase.project_id == Project.id) & (TestCase.org_id == org)
        ).filter(
            Project.org_id == org
        ).group_by(Project.id, Project.name).all()
        
        web_projects = [
            {"project_id": str(p.id), "project_name": p.name, "testcase_count": p.testcase_count, "type": "web"}
            for p in web_project_stats
        ]
        
        # Qt Project statistics
        qt_project_stats = db.session.query(
            QtProject.id,
            QtProject.name,
            func.count(QtTestCase.id).label("testcase_count")
        ).outerjoin(
            QtTestCase, 
            (QtTestCase.qt_project_id == QtProject.id) & (QtTestCase.org_id == org)
        ).filter(
            QtProject.org_id == org
        ).group_by(QtProject.id, QtProject.name).all()
        
        qt_projects = [
            {"project_id": str(p.id), "project_name": p.name, "testcase_count": p.testcase_count, "type": "qt"}
            for p in qt_project_stats
        ]
        
        project_stats_list = web_projects + qt_projects
        
        # Recent executions (Web)
        web_recent = db.session.query(ExecutionRecord).filter(
            ExecutionRecord.org_id == org
        ).order_by(ExecutionRecord.created_at.desc()).limit(5).all()
        
        web_recent_list = [
            {
                "id": str(e.id),
                "testcase_id": str(e.testcase_id) if e.testcase_id else None,
                "status": e.status,
                "execution_mode": e.execution_mode,
                "start_time": format_datetime_for_api(e.start_time),
                "end_time": format_datetime_for_api(e.end_time),
                "error_message": e.error_message,
                "type": "web"
            }
            for e in web_recent
        ]
        
        # Recent executions (Qt)
        qt_recent = db.session.query(QtExecutionRecord).filter(
            QtExecutionRecord.org_id == org
        ).order_by(QtExecutionRecord.created_at.desc()).limit(5).all()
        
        qt_recent_list = [
            {
                "id": str(e.id),
                "testcase_id": str(e.qt_testcase_id) if e.qt_testcase_id else None,
                "status": e.status,
                "execution_mode": e.execution_mode,
                "start_time": format_datetime_for_api(e.start_time),
                "end_time": format_datetime_for_api(e.end_time),
                "error_message": e.error_message,
                "type": "qt"
            }
            for e in qt_recent
        ]
        
        # 合并并按时间排序
        all_recent = web_recent_list + qt_recent_list
        all_recent.sort(key=lambda x: x.get("start_time") or "", reverse=True)
        recent_executions_list = all_recent[:10]
        
        # Batch run statistics (Web + Qt)
        web_batch_runs = db.session.query(func.count(BatchRun.id)).filter(
            BatchRun.org_id == org
        ).scalar() or 0
        
        web_completed_batch = db.session.query(func.count(BatchRun.id)).filter(
            BatchRun.org_id == org,
            BatchRun.status == "completed"
        ).scalar() or 0
        
        qt_batch_runs = db.session.query(func.count(QtBatchRun.id)).filter(
            QtBatchRun.org_id == org
        ).scalar() or 0
        
        qt_completed_batch = db.session.query(func.count(QtBatchRun.id)).filter(
            QtBatchRun.org_id == org,
            QtBatchRun.status == "completed"
        ).scalar() or 0
        
        return api_success({
            "total_test_cases": total_test_cases,
            "total_executions": total_executions,
            "passed_executions": passed_executions,
            "failed_executions": failed_executions,
            "success_rate": success_rate,
            "average_duration": average_duration,
            "project_stats": project_stats_list,
            "recent_executions": recent_executions_list,
            "total_batch_runs": web_batch_runs + qt_batch_runs,
            "completed_batch_runs": web_completed_batch + qt_completed_batch,
            # 详细分类统计
            "web_stats": {
                "test_cases": web_test_cases,
                "executions": web_executions,
                "passed": web_passed,
                "failed": web_failed,
                "projects": len(web_projects)
            },
            "qt_stats": {
                "test_cases": qt_test_cases,
                "executions": qt_executions,
                "passed": qt_passed,
                "failed": qt_failed,
                "projects": len(qt_projects)
            }
        })


@ns.route("/project/<string:project_id>")
class ProjectStatisticsResource(Resource):
    @jwt_required()
    def get(self, project_id):
        """Get statistics for a specific project."""
        from app.utils.validators import is_valid_uuid
        
        org = _org_id()
        
        if not is_valid_uuid(project_id):
            return api_success({"error": "Invalid project_id"}), 400
        
        # Verify project belongs to org
        project = db.session.get(Project, project_id)
        if not project or str(project.org_id) != str(org):
            return api_success({"error": "Project not found"}), 404
        
        # Test case count
        testcase_count = db.session.query(func.count(TestCase.id)).filter(
            TestCase.project_id == project_id
        ).scalar() or 0
        
        # Execution count
        execution_count = db.session.query(func.count(ExecutionRecord.id)).filter(
            ExecutionRecord.testcase_id.in_(
                db.session.query(TestCase.id).filter(TestCase.project_id == project_id)
            )
        ).scalar() or 0
        
        # Passed/Failed counts
        passed_count = db.session.query(func.count(ExecutionRecord.id)).filter(
            ExecutionRecord.testcase_id.in_(
                db.session.query(TestCase.id).filter(TestCase.project_id == project_id)
            ),
            ExecutionRecord.status == "passed"
        ).scalar() or 0
        
        failed_count = db.session.query(func.count(ExecutionRecord.id)).filter(
            ExecutionRecord.testcase_id.in_(
                db.session.query(TestCase.id).filter(TestCase.project_id == project_id)
            ),
            ExecutionRecord.status.in_(["failed", "error"])
        ).scalar() or 0
        
        success_rate = round((passed_count / execution_count * 100), 2) if execution_count > 0 else 0.0
        
        return api_success({
            "project_id": str(project_id),
            "project_name": project.name,
            "testcase_count": testcase_count,
            "execution_count": execution_count,
            "passed_count": passed_count,
            "failed_count": failed_count,
            "success_rate": success_rate
        })
