"""Executions API: list, create+run, detail, logs."""
import logging
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt

from app.extensions import db
from app.models import ExecutionRecord, ExecutionLog, TestCase
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid
from app.services.executor.runner import start_execution

logger = logging.getLogger(__name__)
ns = Namespace("executions", description="Execution records")


def _org_id():
    return get_jwt().get("org_id")


def _record_for_org(rec_id):
    if not is_valid_uuid(rec_id):
        return None, "Invalid id"
    rec = db.session.get(ExecutionRecord, rec_id)
    if not rec or str(rec.org_id) != str(_org_id()):
        return None, "Not found"
    return rec, None


def _case_for_org(case_id):
    """校验用例存在且属于当前 org。"""
    if not is_valid_uuid(case_id):
        return None, "Invalid testcase id"
    tc = db.session.get(TestCase, case_id)
    if not tc or str(tc.org_id) != str(_org_id()):
        return None, "Test case not found"
    return tc, None


@ns.route("")
class ExecutionList(Resource):
    @jwt_required()
    def get(self):
        """List executions; optional testcase_id or project_id filter."""
        org = _org_id()
        testcase_id = request.args.get("testcase_id")
        project_id = request.args.get("project_id")
        # join TestCase to include testcase name in list
        q = db.session.query(ExecutionRecord, TestCase).join(TestCase, ExecutionRecord.testcase_id == TestCase.id)
        q = q.filter(ExecutionRecord.org_id == org)
        if testcase_id and is_valid_uuid(testcase_id):
            q = q.filter(ExecutionRecord.testcase_id == testcase_id)
        if project_id and is_valid_uuid(project_id):
            q = q.filter(TestCase.project_id == project_id)
        q = q.order_by(ExecutionRecord.created_at.desc())
        rows = q.limit(100).all()
        return api_success([{
            "id": str(r.id),
            "testcase_id": str(r.testcase_id),
            "testcase_name": (tc.name if tc else None),
            "status": r.status,
            "execution_mode": getattr(r, "execution_mode", None) or "traditional",
            "start_time": r.start_time.isoformat() if r.start_time else None,
            "end_time": r.end_time.isoformat() if r.end_time else None,
            "error_message": r.error_message,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        } for (r, tc) in rows])

    @jwt_required()
    def post(self):
        """按用例创建并启动一次 UI 自动化执行。Body: { "testcase_id": "uuid" }。"""
        data = request.get_json() or {}
        testcase_id = data.get("testcase_id")
        org_id = _org_id()
        
        logger.info(f"[Web执行] 收到执行请求: testcase_id={testcase_id}, org_id={org_id}")
        
        if not testcase_id:
            logger.warning(f"[Web执行] 缺少testcase_id参数")
            return api_error("testcase_id required"), 400
        
        tc, err = _case_for_org(testcase_id)
        if err:
            logger.error(f"[Web执行] 用例不存在或无权限: testcase_id={testcase_id}, error={err}")
            return api_error(err), 404
        
        logger.debug(f"[Web执行] 用例信息: name={tc.name}, steps_count={len(tc.steps or [])}")
        execution_id = start_execution(tc.id, org_id)
        
        if not execution_id:
            logger.error(f"[Web执行] 启动执行失败: testcase_id={testcase_id}")
            return api_error("Start execution failed"), 500
        
        logger.info(f"[Web执行] 执行已启动: execution_id={execution_id}, testcase={tc.name}")
        return api_success({"execution_id": execution_id}), 201


@ns.route("/<string:execution_id>")
class ExecutionDetail(Resource):
    @jwt_required()
    def get(self, execution_id):
        rec, err = _record_for_org(execution_id)
        if err:
            return api_error(err), 404
        tc = db.session.get(TestCase, rec.testcase_id)
        return api_success({
            "id": str(rec.id),
            "testcase_id": str(rec.testcase_id),
            "project_id": str(tc.project_id) if tc else None,
            "testcase_name": tc.name if tc else None,
            "status": rec.status,
            "execution_mode": getattr(rec, "execution_mode", None) or "traditional",
            "start_time": rec.start_time.isoformat() if rec.start_time else None,
            "end_time": rec.end_time.isoformat() if rec.end_time else None,
            "screenshots": rec.screenshots or [],
            "video_url": rec.video_url,
            "error_message": rec.error_message,
            "created_at": rec.created_at.isoformat() if rec.created_at else None,
        })


@ns.route("/<string:execution_id>/logs")
class ExecutionLogs(Resource):
    @jwt_required()
    def get(self, execution_id):
        """Paginated logs. Query: page, per_page."""
        rec, err = _record_for_org(execution_id)
        if err:
            return api_error(err), 404
        page = max(1, int(request.args.get("page", 1)))
        per_page = min(100, max(1, int(request.args.get("per_page", 20))))
        q = ExecutionLog.query.filter_by(execution_id=rec.id).order_by(ExecutionLog.seq)
        pagination = q.paginate(page=page, per_page=per_page)
        return api_success({
            "items": [{
                "id": log.id,
                "seq": log.seq,
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
                "level": log.level,
                "message": log.message,
                "tool": log.tool,
                "detail": log.detail,
            } for log in pagination.items],
            "total": pagination.total,
            "page": page,
            "per_page": per_page,
        })
