"""Testcases API: CRUD, execute."""
import logging
from flask import request, current_app
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity

from app.extensions import db
from app.models import TestCase, Project
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid, validate_steps
from app.services.executor.runner import start_execution

logger = logging.getLogger(__name__)
ns = Namespace("testcases", description="Test case management")


def _org_id():
    return get_jwt().get("org_id")


def _user_id():
    return get_jwt_identity()


def _case_for_org(case_id):
    if not is_valid_uuid(case_id):
        return None, "Invalid id"
    tc = db.session.get(TestCase, case_id)
    if not tc or str(tc.org_id) != str(_org_id()):
        return None, "Not found"
    return tc, None


@ns.route("")
class TestCaseList(Resource):
    @jwt_required()
    def get(self):
        """List test cases; optional project_id filter."""
        org = _org_id()
        project_id = request.args.get("project_id")
        category_id = request.args.get("category_id")
        tag = request.args.get("tag")
        
        q = TestCase.query.filter_by(org_id=org)
        if project_id and is_valid_uuid(project_id):
            q = q.filter_by(project_id=project_id)
        if category_id and is_valid_uuid(category_id):
            q = q.filter_by(category_id=category_id)
        if tag:
            # Filter by tag (JSON array contains)
            q = q.filter(TestCase.tags.contains([tag]))
        
        cases = q.all()
        return api_success([{
            "id": str(c.id),
            "project_id": str(c.project_id),
            "name": c.name,
            "remark": (c.remark or "").strip() or None,
            "steps_count": len(c.steps or []),
            "category_id": str(c.category_id) if c.category_id else None,
            "tags": c.tags or [],
            "has_prompt": bool(c.prompt_config),
            "created_at": c.created_at.isoformat() if c.created_at else None,
        } for c in cases])

    @jwt_required()
    def post(self):
        """Save test case (with steps JSON)."""
        data = request.get_json() or {}
        name = (data.get("name") or "").strip()
        project_id = data.get("project_id")
        steps = data.get("steps")
        category_id = data.get("category_id")
        tags = data.get("tags", [])
        prompt_config = (data.get("prompt_config") or "").strip() or None
        
        if not name or not project_id:
            return api_error("name and project_id required"), 400
        if not is_valid_uuid(project_id):
            return api_error("Invalid project_id"), 400
        
        proj = db.session.get(Project, project_id)
        if not proj or str(proj.org_id) != str(_org_id()):
            return api_error("Project not found"), 404
        
        ok, msg = validate_steps(steps)
        if not ok:
            return api_error(msg), 400
        steps = steps or []
        uid = _user_id()
        remark = (data.get("remark") or "").strip() or None
        
        # Validate category_id if provided
        if category_id and is_valid_uuid(category_id):
            from app.models import Category
            cat = db.session.get(Category, category_id)
            if not cat or str(cat.org_id) != str(_org_id()):
                category_id = None
        
        tc = TestCase(
            org_id=_org_id(), 
            project_id=project_id, 
            name=name, 
            remark=remark, 
            steps=steps, 
            created_by=uid,
            category_id=category_id,
            tags=tags if isinstance(tags, list) else [],
            prompt_config=prompt_config
        )
        db.session.add(tc)
        db.session.commit()
        return api_success({"id": str(tc.id), "name": tc.name}), 201


@ns.route("/<string:case_id>")
class TestCaseDetail(Resource):
    @jwt_required()
    def get(self, case_id):
        tc, err = _case_for_org(case_id)
        if err:
            return api_error(err), 404
        return api_success({
            "id": str(tc.id),
            "project_id": str(tc.project_id),
            "name": tc.name,
            "remark": (tc.remark or "").strip() or None,
            "steps": tc.steps or [],
            "category_id": str(tc.category_id) if tc.category_id else None,
            "tags": tc.tags or [],
            "prompt_config": tc.prompt_config,
            "created_at": tc.created_at.isoformat() if tc.created_at else None,
        })

    @jwt_required()
    def put(self, case_id):
        tc, err = _case_for_org(case_id)
        if err:
            return api_error(err), 404
        data = request.get_json() or {}
        if data.get("name") is not None:
            tc.name = (data.get("name") or "").strip() or tc.name
        if "steps" in data:
            ok, msg = validate_steps(data["steps"])
            if not ok:
                return api_error(msg), 400
            tc.steps = data["steps"] or []
        if "remark" in data:
            tc.remark = (data.get("remark") or "").strip() or None
        if "category_id" in data:
            category_id = data.get("category_id")
            if category_id and is_valid_uuid(category_id):
                from app.models import Category
                cat = db.session.get(Category, category_id)
                if cat and str(cat.org_id) == str(_org_id()):
                    tc.category_id = category_id
                else:
                    tc.category_id = None
            else:
                tc.category_id = None
        if "tags" in data:
            tags = data.get("tags")
            tc.tags = tags if isinstance(tags, list) else []
        if "prompt_config" in data:
            tc.prompt_config = (data.get("prompt_config") or "").strip() or None
        db.session.commit()
        return api_success({"id": str(tc.id)})

    @jwt_required()
    def delete(self, case_id):
        tc, err = _case_for_org(case_id)
        if err:
            return api_error(err), 404
        db.session.delete(tc)
        db.session.commit()
        return api_success(message="Deleted"), 200


@ns.route("/<string:case_id>/execute")
class TestCaseExecute(Resource):
    @jwt_required()
    def post(self, case_id):
        """按用例触发异步 UI 自动化执行（传统模式）；返回 execution_id。"""
        org_id = _org_id()
        logger.info(f"[Web传统执行] 收到执行请求: case_id={case_id}, org_id={org_id}")
        
        tc, err = _case_for_org(case_id)
        if err:
            logger.error(f"[Web传统执行] 用例不存在或无权限: case_id={case_id}, error={err}")
            return api_error(err), 404
        
        logger.debug(f"[Web传统执行] 用例详情: name={tc.name}, steps={len(tc.steps or [])}")
        execution_id = start_execution(tc.id, org_id, execution_mode="traditional")
        
        if not execution_id:
            logger.error(f"[Web传统执行] 启动失败: case_id={case_id}")
            return api_error("Start execution failed"), 500
        
        logger.info(f"[Web传统执行] 已启动: execution_id={execution_id}, testcase={tc.name}")
        return api_success({"execution_id": execution_id})


@ns.route("/<string:case_id>/execute-ai")
class TestCaseExecuteAI(Resource):
    @jwt_required()
    def post(self, case_id):
        """按用例触发 AI 执行模式：每步执行后根据断言文本由 AI 评估并得到结论，不通过则终止。"""
        org_id = _org_id()
        logger.info(f"[Web AI执行] 收到执行请求: case_id={case_id}, org_id={org_id}")
        
        tc, err = _case_for_org(case_id)
        if err:
            logger.error(f"[Web AI执行] 用例不存在或无权限: case_id={case_id}, error={err}")
            return api_error(err), 404
        
        logger.debug(f"[Web AI执行] 用例详情: name={tc.name}, steps={len(tc.steps or [])}, prompt={bool(tc.prompt_config)}")
        execution_id = start_execution(tc.id, org_id, execution_mode="ai")
        
        if not execution_id:
            logger.error(f"[Web AI执行] 启动失败: case_id={case_id}")
            return api_error("Start execution failed"), 500
        
        logger.info(f"[Web AI执行] 已启动: execution_id={execution_id}, testcase={tc.name}")
        return api_success({"execution_id": execution_id})
