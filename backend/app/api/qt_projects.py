"""Qt projects API: CRUD (app_path, app_args, working_dir)."""
import uuid
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt

from app.extensions import db
from app.models import QtProject, User
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid
from flask_jwt_extended import get_jwt_identity

ns = Namespace("qt-projects", description="Qt project management")


def _org_id():
    claims = get_jwt()
    org_id = claims.get("org_id")
    if org_id:
        return org_id
    uid = get_jwt_identity()
    if uid:
        u = db.session.get(User, uid)
        if u:
            return str(u.org_id)
    return None


def _project_for_org(project_id):
    if not is_valid_uuid(project_id):
        return None, "Invalid project id"
    proj = db.session.get(QtProject, uuid.UUID(project_id))
    if not proj or str(proj.org_id) != str(_org_id()):
        return None, "Not found"
    return proj, None


def _serialize(p):
    return {
        "id": str(p.id),
        "name": p.name,
        "app_path": p.app_path,
        "app_args": (p.app_args or "").strip() or None,
        "working_dir": (p.working_dir or "").strip() or None,
        "description": (p.description or "").strip() or None,
        "openai_base_url": p.openai_base_url,
        "api_key_configured": p.api_key_configured,
        "llm_config_id": str(p.llm_config_id) if p.llm_config_id else None,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@ns.route("")
class QtProjectList(Resource):
    @jwt_required()
    def get(self):
        """List Qt projects."""
        projects = QtProject.query.filter_by(org_id=_org_id()).all()
        return api_success([_serialize(p) for p in projects])

    @jwt_required()
    def post(self):
        """Create Qt project."""
        data = request.get_json() or {}
        name = (data.get("name") or "").strip()
        app_path = (data.get("app_path") or "").strip()
        if not name or not app_path:
            return api_error("name and app_path required"), 400
        proj = QtProject(
            org_id=_org_id(),
            name=name,
            app_path=app_path,
            app_args=(data.get("app_args") or "").strip() or None,
            working_dir=(data.get("working_dir") or "").strip() or None,
            description=(data.get("description") or "").strip() or None,
            openai_base_url=(data.get("openai_base_url") or "").strip() or None,
        )
        if data.get("api_key"):
            proj.api_key = data.get("api_key")
        # LLM config assignment
        llm_config_id = data.get("llm_config_id")
        if llm_config_id and is_valid_uuid(llm_config_id):
            proj.llm_config_id = uuid.UUID(llm_config_id)
        db.session.add(proj)
        db.session.commit()
        return api_success(_serialize(proj)), 201


@ns.route("/<string:project_id>")
class QtProjectDetail(Resource):
    @jwt_required()
    def get(self, project_id):
        proj, err = _project_for_org(project_id)
        if err:
            return api_error(err), 404
        return api_success(_serialize(proj))

    @jwt_required()
    def put(self, project_id):
        proj, err = _project_for_org(project_id)
        if err:
            return api_error(err), 404
        data = request.get_json() or {}
        if data.get("name") is not None:
            proj.name = (data.get("name") or "").strip() or proj.name
        if data.get("app_path") is not None:
            proj.app_path = (data.get("app_path") or "").strip() or proj.app_path
        if "app_args" in data:
            proj.app_args = (data.get("app_args") or "").strip() or None
        if "working_dir" in data:
            proj.working_dir = (data.get("working_dir") or "").strip() or None
        if "description" in data:
            proj.description = (data.get("description") or "").strip() or None
        if "openai_base_url" in data:
            proj.openai_base_url = (data.get("openai_base_url") or "").strip() or None
        if "api_key" in data and data.get("api_key"):
            proj.api_key = data.get("api_key")
        if "llm_config_id" in data:
            llm_config_id = data.get("llm_config_id")
            if llm_config_id and is_valid_uuid(llm_config_id):
                proj.llm_config_id = uuid.UUID(llm_config_id)
            else:
                proj.llm_config_id = None
        db.session.commit()
        return api_success(_serialize(proj))

    @jwt_required()
    def delete(self, project_id):
        proj, err = _project_for_org(project_id)
        if err:
            return api_error(err), 404
        db.session.delete(proj)
        db.session.commit()
        return api_success(message="Deleted"), 200
