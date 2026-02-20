"""Qt recording session (Spy 上报步骤)."""
import uuid
from datetime import datetime

from app.extensions import db


class QtRecordingSession(db.Model):
    __tablename__ = "qt_recording_sessions"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    qt_project_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("qt_projects.id", ondelete="CASCADE"), nullable=False)
    created_by = db.Column(db.UUID(as_uuid=True), db.ForeignKey("users.id"))
    status = db.Column(db.String(32), nullable=False, default="recording")
    steps = db.Column(db.JSON, nullable=False, default=list)
    recorder_pid = db.Column(db.Integer)  # 录制器进程PID，用于停止时关闭
    started_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
    stopped_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
    updated_at = db.Column(db.DateTime, onupdate=datetime.now)  # 使用本地时间
