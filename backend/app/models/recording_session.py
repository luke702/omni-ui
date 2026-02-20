"""RecordingSession model: stores extension-recorded steps durably."""
import uuid
from datetime import datetime

from app.extensions import db


class RecordingSession(db.Model):
    """A durable recording session created from the web UI and filled by browser extension."""

    __tablename__ = "recording_sessions"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    project_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("projects.id"), nullable=False)
    created_by = db.Column(db.UUID(as_uuid=True), db.ForeignKey("users.id"), nullable=True)

    status = db.Column(db.String(32), nullable=False, default="recording")  # recording|stopped|converted
    # Raw recorded steps (click/fill/navigate...), as JSON list; merged/debounced by backend.
    steps = db.Column(db.JSON, nullable=False, default=list)

    started_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
    stopped_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
    updated_at = db.Column(db.DateTime, onupdate=datetime.now)  # 使用本地时间

