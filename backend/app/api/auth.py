"""Auth namespace: login, register."""
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from flask import g

from app.extensions import db
from app.models import User, Organization
from app.utils.response import api_success, api_error

ns = Namespace("auth", description="Authentication")


@ns.route("/login")
class Login(Resource):
    def post(self):
        """Login and return JWT."""
        data = request.get_json() or {}
        email = (data.get("email") or "").strip()
        password = data.get("password") or ""
        if not email or not password:
            return api_error("email and password required"), 400
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            return api_error("Invalid email or password"), 401
        if not user.is_active:
            return api_error("User disabled"), 403
        token = create_access_token(
            identity=str(user.id),
            additional_claims={"org_id": str(user.org_id), "email": user.email},
        )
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
