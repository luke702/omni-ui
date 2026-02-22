"""Qt executions API: list, detail, logs."""
import uuid
import logging
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt

from app.extensions import db
from app.models import QtExecutionRecord, QtExecutionLog, QtTestCase, QtScreenshot
from app.utils.response import api_success, api_error

logger = logging.getLogger(__name__)
ns = Namespace("qt-executions", description="Qt execution records")


def _org_id():
    return get_jwt().get("org_id")


def _record_for_org(rec_id):
    if not isinstance(rec_id, str) or not rec_id:
        return None, "Invalid id"
    try:
        rid = uuid.UUID(rec_id)
    except ValueError:
        return None, "Invalid id"
    rec = db.session.get(QtExecutionRecord, rid)
    if not rec or str(rec.org_id) != str(_org_id()):
        return None, "Not found"
    return rec, None


@ns.route("")
class QtExecutionList(Resource):
    @jwt_required()
    def get(self):
        """List Qt executions; optional qt_testcase_id or qt_project_id filter."""
        org = _org_id()
        testcase_id = request.args.get("qt_testcase_id")
        project_id = request.args.get("qt_project_id")
        
        logger.info(f"[Qt执行记录] 查询执行记录列表: org_id={org}, testcase_id={testcase_id}, project_id={project_id}")
        
        q = db.session.query(QtExecutionRecord, QtTestCase).join(
            QtTestCase, QtExecutionRecord.qt_testcase_id == QtTestCase.id
        )
        q = q.filter(QtExecutionRecord.org_id == org)
        if testcase_id and len(testcase_id) == 36:
            try:
                q = q.filter(QtExecutionRecord.qt_testcase_id == uuid.UUID(testcase_id))
                logger.debug(f"[Qt执行记录] 按用例过滤: testcase_id={testcase_id}")
            except ValueError:
                logger.warning(f"[Qt执行记录] 无效的testcase_id: {testcase_id}")
                pass
        if project_id and len(project_id) == 36:
            try:
                q = q.filter(QtTestCase.qt_project_id == uuid.UUID(project_id))
                logger.debug(f"[Qt执行记录] 按项目过滤: project_id={project_id}")
            except ValueError:
                logger.warning(f"[Qt执行记录] 无效的project_id: {project_id}")
                pass
        q = q.order_by(QtExecutionRecord.created_at.desc())
        rows = q.limit(100).all()
        
        logger.debug(f"[Qt执行记录] 查询结果: count={len(rows)}")
        
        return api_success([{
            "id": str(r.id),
            "qt_testcase_id": str(r.qt_testcase_id),
            "qt_project_id": str(tc.qt_project_id) if tc else None,
            "testcase_name": tc.name if tc else None,
            "status": r.status,
            "execution_mode": r.execution_mode or "traditional",
            "runner_id": r.runner_id,
            "start_time": r.start_time.isoformat() if r.start_time else None,
            "end_time": r.end_time.isoformat() if r.end_time else None,
            "error_message": r.error_message,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        } for (r, tc) in rows])


@ns.route("/<string:execution_id>")
class QtExecutionDetail(Resource):
    @jwt_required()
    def get(self, execution_id):
        logger.info(f"[Qt执行记录] 查询执行详情: execution_id={execution_id}")
        
        rec, err = _record_for_org(execution_id)
        if err:
            logger.warning(f"[Qt执行记录] 执行记录不存在: execution_id={execution_id}, error={err}")
            return api_error(err), 404
        
        tc = db.session.get(QtTestCase, rec.qt_testcase_id)
        screenshots = list(rec.screenshots.order_by(QtScreenshot.seq).all())
        
        logger.debug(f"[Qt执行记录] 详情: testcase={tc.name if tc else 'Unknown'}, status={rec.status}, screenshots={len(screenshots)}")
        
        return api_success({
            "id": str(rec.id),
            "qt_testcase_id": str(rec.qt_testcase_id),
            "qt_project_id": str(tc.qt_project_id) if tc else None,
            "testcase_name": tc.name if tc else None,
            "status": rec.status,
            "execution_mode": rec.execution_mode or "traditional",
            "runner_id": rec.runner_id,
            "start_time": rec.start_time.isoformat() if rec.start_time else None,
            "end_time": rec.end_time.isoformat() if rec.end_time else None,
            "error_message": rec.error_message,
            "video_url": rec.video_url,
            "screenshots": [{"seq": s.seq, "file_path": s.file_path} for s in screenshots],
            "created_at": rec.created_at.isoformat() if rec.created_at else None,
        })


@ns.route("/<string:execution_id>/logs")
class QtExecutionLogs(Resource):
    @jwt_required()
    def get(self, execution_id):
        rec, err = _record_for_org(execution_id)
        if err:
            return api_error(err), 404
        logs = rec.logs.order_by(QtExecutionLog.seq).all()
        return api_success({
            "items": [{
                "id": str(l.id),
                "seq": l.seq,
                "level": l.level,
                "message": l.message,
                "tool": l.tool,
                "detail": l.detail,
                "timestamp": l.timestamp.isoformat() if l.timestamp else None,
            } for l in logs]
        })
