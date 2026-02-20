"""Organization model for multi-tenancy."""
import uuid
from datetime import datetime
from app.extensions import db


class Organization(db.Model):
    """Organization (tenant) model."""

    __tablename__ = "organizations"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = db.Column(db.String(100), nullable=False)
    owner_id = db.Column(db.UUID(as_uuid=True), nullable=True)  # FK to users.id, set after User exists
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间

    users = db.relationship("User", backref="organization", lazy="dynamic", foreign_keys="User.org_id")
    projects = db.relationship("Project", backref="organization", lazy="dynamic", cascade="all, delete-orphan")
