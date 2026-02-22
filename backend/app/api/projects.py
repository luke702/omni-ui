"""Projects API: CRUD (name, url, login_url, description, openai_base_url, api_key)."""
import uuid
import logging
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import db
from app.models import Project, User
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid, is_valid_url
from app.utils.crypto import encrypt_password

logger = logging.getLogger(__name__)
ns = Namespace("projects", description="Project management")


def _org_id():
    from flask_jwt_extended import get_jwt
    claims = get_jwt()
    org_id = claims.get("org_id")
    if org_id:
        return org_id
    uid = get_jwt_identity()
    if uid:
        u = User.query.get(uid)
        if u:
            return str(u.org_id)
    return None


def _project_for_org(project_id):
    if not is_valid_uuid(project_id):
        return None, "Invalid project id"
    proj = db.session.get(Project, uuid.UUID(project_id))
    if not proj or str(proj.org_id) != str(_org_id()):
        return None, "Not found"
    return proj, None


def _serialize_project(p):
    return {
        "id": str(p.id),
        "name": p.name,
        "url": p.url,
        "login_url": p.login_url or None,
        "description": (p.description or "").strip() or None,
        "openai_base_url": (p.openai_base_url or "").strip() or None,
        "api_key_configured": bool((p.api_key_encrypted or "").strip()),
        "llm_config_id": str(p.llm_config_id) if p.llm_config_id else None,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@ns.route("")
class ProjectList(Resource):
    @jwt_required()
    def get(self):
        """List projects."""
        org = _org_id()
        projects = Project.query.filter_by(org_id=org).all()
        return api_success([_serialize_project(p) for p in projects])

    @jwt_required()
    def post(self):
        """Create project."""
        data = request.get_json() or {}
        name = (data.get("name") or "").strip()
        url = (data.get("url") or "").strip()
        org = _org_id()
        
        logger.info(f"[项目管理] 创建项目请求: name={name}, url={url}, org_id={org}")
        
        if not name or not url:
            logger.warning(f"[项目管理] 缺少必要参数: name={bool(name)}, url={bool(url)}")
            return api_error("name and url required"), 400
        if not is_valid_url(url):
            logger.warning(f"[项目管理] URL格式无效: url={url}")
            return api_error("Invalid url"), 400
        if not org:
            logger.error(f"[项目管理] 无效的token或组织")
            return api_error("Invalid token or org"), 401
        
        logger.debug(f"[项目管理] 项目详情: name={name}, url={url}, has_api_key={bool(data.get('api_key'))}, has_llm_config={bool(data.get('llm_config_id'))}")
        
        p = Project(org_id=org, name=name, url=url)
        p.login_url = (data.get("login_url") or "").strip() or None
        p.description = (data.get("description") or "").strip() or None
        p.openai_base_url = (data.get("openai_base_url") or "").strip() or None
        raw_key = (data.get("api_key") or "").strip()
        if raw_key:
            p.api_key_encrypted = encrypt_password(raw_key)
        # LLM config assignment
        llm_config_id = data.get("llm_config_id")
        if llm_config_id and is_valid_uuid(llm_config_id):
            p.llm_config_id = uuid.UUID(llm_config_id)
        db.session.add(p)
        db.session.commit()
        return api_success(_serialize_project(p)), 201


@ns.route("/<string:project_id>")
class ProjectDetail(Resource):
    @jwt_required()
    def get(self, project_id):
        proj, err = _project_for_org(project_id)
        if err:
            return api_error(err), 404
        return api_success(_serialize_project(proj))

    @jwt_required()
    def put(self, project_id):
        proj, err = _project_for_org(project_id)
        if err:
            return api_error(err), 404
        data = request.get_json() or {}
        if data.get("name") is not None:
            proj.name = (data.get("name") or "").strip() or proj.name
        if data.get("url") is not None:
            u = (data.get("url") or "").strip()
            if u and not is_valid_url(u):
                return api_error("Invalid url"), 400
            proj.url = u or proj.url
        if "login_url" in data:
            proj.login_url = (data.get("login_url") or "").strip() or None
        if "description" in data:
            proj.description = (data.get("description") or "").strip() or None
        if "openai_base_url" in data:
            proj.openai_base_url = (data.get("openai_base_url") or "").strip() or None
        if "api_key" in data:
            raw_key = (data.get("api_key") or "").strip()
            proj.api_key_encrypted = encrypt_password(raw_key) if raw_key else None
        if "llm_config_id" in data:
            llm_config_id = data.get("llm_config_id")
            if llm_config_id and is_valid_uuid(llm_config_id):
                proj.llm_config_id = uuid.UUID(llm_config_id)
            else:
                proj.llm_config_id = None
        db.session.commit()
        return api_success(_serialize_project(proj))

    @jwt_required()
    def delete(self, project_id):
        proj, err = _project_for_org(project_id)
        if err:
            return api_error(err), 404
        if proj.test_cases.count() > 0:
            return api_error("项目下存在测试用例，不能删除。请先删除该项目的全部测试用例。"), 400
        db.session.delete(proj)
        db.session.commit()
        return api_success(message="Deleted"), 200
