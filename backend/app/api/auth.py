"""Auth namespace: login, register."""
import logging
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from flask import g

from app.extensions import db
from app.models import User, Organization
from app.utils.response import api_success, api_error

logger = logging.getLogger(__name__)
ns = Namespace("auth", description="Authentication")


@ns.route("/login")
class Login(Resource):
    def post(self):
        """Login and return JWT."""
        data = request.get_json() or {}
        email = (data.get("email") or "").strip()
        password = data.get("password") or ""
        
        logger.info(f"[登录] 收到登录请求: email={email}")
        
        if not email or not password:
            logger.warning(f"[登录] 缺少邮箱或密码")
            return api_error("email and password required"), 400
        
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            logger.warning(f"[登录] 邮箱或密码错误: email={email}")
            return api_error("Invalid email or password"), 401
        
        if not user.is_active:
            logger.warning(f"[登录] 用户已禁用: user_id={user.id}, email={email}")
            return api_error("User disabled"), 403
        
        token = create_access_token(
            identity=str(user.id),
            additional_claims={"org_id": str(user.org_id), "email": user.email},
        )
        
        logger.info(f"[登录] 登录成功: user_id={user.id}, email={email}, org_id={user.org_id}")
        return api_success({"token": token, "user": {"id": str(user.id), "email": user.email, "name": user.name}})


@ns.route("/register")
class Register(Resource):
    def post(self):
        """Register new user and create default org."""
        data = request.get_json() or {}
        email = (data.get("email") or "").strip()
        password = data.get("password") or ""
        name = (data.get("name") or "").strip()
        if not email or not password:
            return api_error("email and password required"), 400
        if User.query.filter_by(email=email).first():
            return api_error("Email already registered"), 409
        org = Organization(name=f"Org-{email.split('@')[0]}")
        db.session.add(org)
        db.session.flush()
        user = User(email=email, name=name or email, org_id=org.id)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        org.owner_id = user.id
        db.session.commit()
        token = create_access_token(
            identity=str(user.id),
            additional_claims={"org_id": str(user.org_id), "email": user.email},
        )
        return api_success({"token": token, "user": {"id": str(user.id), "email": user.email, "name": user.name}})


@ns.route("/profile")
class Profile(Resource):
    @jwt_required()
    def get(self):
        """Get current user profile."""
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        if not user:
            return api_error("User not found"), 404
        return api_success({
            "id": str(user.id),
            "email": user.email,
            "name": user.name,
            "created_at": user.created_at.isoformat() if user.created_at else None
        })

    @jwt_required()
    def put(self):
        """Update user profile (name)."""
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        if not user:
            return api_error("User not found"), 404
        
        data = request.get_json() or {}
        name = (data.get("name") or "").strip()
        
        if name:
            user.name = name
            db.session.commit()
        
        return api_success({"id": str(user.id), "email": user.email, "name": user.name})


@ns.route("/password")
class Password(Resource):
    @jwt_required()
    def put(self):
        """Change user password."""
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        if not user:
            return api_error("User not found"), 404
        
        data = request.get_json() or {}
        old_password = data.get("old_password") or ""
        new_password = data.get("new_password") or ""
        
        if not old_password or not new_password:
            return api_error("Old password and new password are required"), 400
        
        if not user.check_password(old_password):
            return api_error("Old password is incorrect"), 400
        
        if len(new_password) < 6:
            return api_error("New password must be at least 6 characters"), 400
        
        user.set_password(new_password)
        db.session.commit()
        
        return api_success({"message": "Password updated successfully"})
