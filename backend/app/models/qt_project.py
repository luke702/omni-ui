"""Qt project model: app_path, app_args, working_dir."""
import uuid
from datetime import datetime

from app.extensions import db


class QtProject(db.Model):
    __tablename__ = "qt_projects"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    app_path = db.Column(db.String(500), nullable=False)
    app_args = db.Column(db.String(500))
    working_dir = db.Column(db.String(500))
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间

    test_cases = db.relationship(
        "QtTestCase",
        backref="qt_project",
        lazy="dynamic",
        cascade="all, delete-orphan",
        foreign_keys="QtTestCase.qt_project_id",
    )
    recording_sessions = db.relationship(
        "QtRecordingSession",
        backref="qt_project",
        lazy="dynamic",
        cascade="all, delete-orphan",
        foreign_keys="QtRecordingSession.qt_project_id",
    )
