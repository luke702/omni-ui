"""Project model: name, url, login_url, description, openai_base_url, api_key_encrypted, llm_config_id."""
import uuid
from datetime import datetime
from app.extensions import db


class Project(db.Model):
    """Project model."""

    __tablename__ = "projects"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    login_url = db.Column(db.String(500))
    description = db.Column(db.Text)
    openai_base_url = db.Column(db.String(500))
    api_key_encrypted = db.Column(db.Text)
    llm_config_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("llm_configs.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间

    test_cases = db.relationship("TestCase", backref="project", lazy="dynamic", cascade="all, delete-orphan")
    recording_sessions = db.relationship(
        "RecordingSession",
        backref="project",
        lazy="dynamic",
        cascade="all, delete-orphan",
        foreign_keys="RecordingSession.project_id",
    )
    
    # Relationship to LLM config
    llm_config = db.relationship("LLMConfig", backref="projects")
