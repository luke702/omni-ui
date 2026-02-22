"""Qt test cases API: CRUD + execute."""
import uuid
import logging
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity

from app.extensions import db
from app.models import QtProject, QtTestCase, QtExecutionRecord, QtBatchRunItem
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid
from app.utils.qt_validators import validate_qt_steps

logger = logging.getLogger(__name__)
ns = Namespace("qt-testcases", description="Qt test case management")


def _org_id():
    return get_jwt().get("org_id")


def _project_for_org(project_id):
    if not is_valid_uuid(project_id):
        return None, "Invalid project id"
    proj = db.session.get(QtProject, uuid.UUID(project_id))
    if not proj or str(proj.org_id) != str(_org_id()):
        return None, "Not found"
    return proj, None


def _case_for_org(case_id):
    if not is_valid_uuid(case_id):
        return None, "Invalid id"
    tc = db.session.get(QtTestCase, uuid.UUID(case_id))
    if not tc or str(tc.org_id) != str(_org_id()):
        return None, "Not found"
    return tc, None


def _serialize_case(tc):
    return {
        "id": str(tc.id),
        "qt_project_id": str(tc.qt_project_id),
        "name": tc.name,
        "remark": (tc.remark or "").strip() or None,
        "steps": tc.steps or [],
        "steps_count": len(tc.steps or []),
        "prompt_config": tc.prompt_config,
        "created_at": tc.created_at.isoformat() if tc.created_at else None,
        "updated_at": tc.updated_at.isoformat() if tc.updated_at else None,
    }


@ns.route("")
class QtTestCaseList(Resource):
    @jwt_required()
    def get(self):
        """List Qt test cases; optional qt_project_id filter."""
        org = _org_id()
        project_id = request.args.get("qt_project_id")
        q = QtTestCase.query.filter_by(org_id=org)
        if project_id and is_valid_uuid(project_id):
            q = q.filter_by(qt_project_id=uuid.UUID(project_id))
        cases = q.all()
        return api_success([_serialize_case(c) for c in cases])

    @jwt_required()
    def post(self):
        """Create Qt test case. Body: { qt_project_id, name, remark?, steps? }."""
        data = request.get_json() or {}
        project_id = data.get("qt_project_id")
        name = (data.get("name") or "").strip()
        if not name or not project_id:
            return api_error("qt_project_id and name required"), 400
        if not is_valid_uuid(project_id):
            return api_error("Invalid qt_project_id"), 400
        proj, err = _project_for_org(project_id)
        if err:
            return api_error(err), 404
        steps = data.get("steps")
        if steps is not None:
            ok, msg = validate_qt_steps(steps)
            if not ok:
                return api_error(msg), 400
        else:
            steps = []
        tc = QtTestCase(
            org_id=_org_id(),
            qt_project_id=proj.id,
            name=name,
            remark=(data.get("remark") or "").strip() or None,
            steps=steps,
        )
        db.session.add(tc)
        db.session.commit()
        return api_success(_serialize_case(tc)), 201


@ns.route("/<string:case_id>")
class QtTestCaseDetail(Resource):
    @jwt_required()
    def get(self, case_id):
        tc, err = _case_for_org(case_id)
        if err:
            return api_error(err), 404
        return api_success(_serialize_case(tc))

    @jwt_required()
    def put(self, case_id):
        tc, err = _case_for_org(case_id)
        if err:
            return api_error(err), 404
        data = request.get_json() or {}
        if data.get("name") is not None:
            tc.name = (data.get("name") or "").strip() or tc.name
        if "remark" in data:
            tc.remark = (data.get("remark") or "").strip() or None
        if "steps" in data:
            ok, msg = validate_qt_steps(data.get("steps"))
            if not ok:
                return api_error(msg), 400
            tc.steps = data.get("steps") or []
        if "prompt_config" in data:
            tc.prompt_config = (data.get("prompt_config") or "").strip() or None
        db.session.commit()
        return api_success(_serialize_case(tc))

    @jwt_required()
    def delete(self, case_id):
        """删除 Qt 测试用例。需要 confirm=true 参数确认删除。
        无 confirm 参数时返回关联数据统计。
        """
        tc, err = _case_for_org(case_id)
        if err:
            return api_error(err), 404
        
        # 统计关联数据
        execution_count = QtExecutionRecord.query.filter_by(qt_testcase_id=tc.id).count()
        batch_item_count = QtBatchRunItem.query.filter_by(qt_testcase_id=tc.id).count()
        
        # 如果没有确认，返回关联数据统计
        confirm = request.args.get("confirm", "").lower() == "true"
        if not confirm:
            return api_success({
                "require_confirm": True,
                "message": f"该用例有 {execution_count} 条执行记录、{batch_item_count} 条批量执行记录，确认删除？",
                "execution_count": execution_count,
                "batch_item_count": batch_item_count,
            })
        
        # 确认删除：将批量执行项的 qt_testcase_id 置为 NULL（保留执行历史）
        QtBatchRunItem.query.filter_by(qt_testcase_id=tc.id).update({"qt_testcase_id": None})
        # 删除执行记录（会级联删除日志和截图）
        QtExecutionRecord.query.filter_by(qt_testcase_id=tc.id).delete()
        # 删除用例
        db.session.delete(tc)
        db.session.commit()
        return api_success({"message": "Deleted", "deleted": True})


@ns.route("/<string:case_id>/execute")
class QtTestCaseExecute(Resource):
    @jwt_required()
    def post(self, case_id):
        """Create Qt execution record (pending). Runner will pick up and run.
        Body: { fast_mode?: boolean, step_delay?: float }
        """
        org_id = _org_id()
        logger.info(f"[Qt传统执行] 收到执行请求: case_id={case_id}, org_id={org_id}")
        
        tc, err = _case_for_org(case_id)
        if err:
            logger.error(f"[Qt传统执行] 用例不存在或无权限: case_id={case_id}, error={err}")
            return api_error(err), 404
        
        data = request.get_json() or {}
        fast_mode = data.get("fast_mode", False)
        step_delay = float(data.get("step_delay", 1.0))
        
        logger.debug(f"[Qt传统执行] 用例详情: name={tc.name}, steps={len(tc.steps or [])}, fast_mode={fast_mode}, step_delay={step_delay}")
        
        rec = QtExecutionRecord(
            org_id=tc.org_id,
            qt_testcase_id=tc.id,
            status="pending",
            execution_mode="traditional",
            fast_mode=bool(fast_mode),
            step_delay=step_delay,
        )
        db.session.add(rec)
        db.session.commit()
        
        logger.info(f"[Qt传统执行] 执行记录已创建: execution_id={rec.id}, testcase={tc.name}")
        return api_success({"execution_id": str(rec.id)}), 201


@ns.route("/<string:case_id>/execute-ai")
class QtTestCaseExecuteAI(Resource):
    @jwt_required()
    def post(self, case_id):
        """Create Qt execution record in AI mode. Runner will execute with AI assertions.
        Body: { fast_mode?: boolean, step_delay?: float }
        """
        org_id = _org_id()
        logger.info(f"[Qt AI执行] 收到执行请求: case_id={case_id}, org_id={org_id}")
        
        tc, err = _case_for_org(case_id)
        if err:
            logger.error(f"[Qt AI执行] 用例不存在或无权限: case_id={case_id}, error={err}")
            return api_error(err), 404
        
        data = request.get_json() or {}
        fast_mode = data.get("fast_mode", False)
        step_delay = float(data.get("step_delay", 1.0))
        
        logger.debug(f"[Qt AI执行] 用例详情: name={tc.name}, steps={len(tc.steps or [])}, fast_mode={fast_mode}, step_delay={step_delay}, prompt={bool(tc.prompt_config)}")
        
        rec = QtExecutionRecord(
            org_id=tc.org_id,
            qt_testcase_id=tc.id,
            status="pending",
            execution_mode="ai",
            fast_mode=bool(fast_mode),
            step_delay=step_delay,
        )
        db.session.add(rec)
        db.session.commit()
        
        logger.info(f"[Qt AI执行] 执行记录已创建: execution_id={rec.id}, testcase={tc.name}")
        return api_success({"execution_id": str(rec.id)}), 201
