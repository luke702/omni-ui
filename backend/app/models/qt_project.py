"""Qt project model: app_path, app_args, working_dir, AI config, llm_config_id."""
import uuid
from datetime import datetime

from app.extensions import db
from app.utils.crypto import encrypt_password, decrypt_password


class QtProject(db.Model):
    __tablename__ = "qt_projects"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    app_path = db.Column(db.String(500), nullable=False)
    app_args = db.Column(db.String(500))
    working_dir = db.Column(db.String(500))
    description = db.Column(db.Text)
    openai_base_url = db.Column(db.String(500))
    _api_key = db.Column("api_key", db.Text)
    api_key_configured = db.Column(db.Boolean, default=False)
    llm_config_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("llm_configs.id"), nullable=True)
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
    
    # Relationship to LLM config
    llm_config = db.relationship("LLMConfig", backref="qt_projects")

    @property
    def api_key(self):
        """解密返回API Key"""
        if not self._api_key:
            return None
        return decrypt_password(self._api_key)

    @api_key.setter
    def api_key(self, value):
        """加密存储API Key"""
        if value:
            self._api_key = encrypt_password(value)
            self.api_key_configured = True
        else:
            self._api_key = None
            self.api_key_configured = False

    def to_dict(self):
        return {
            "id": str(self.id),
            "name": self.name,
            "app_path": self.app_path,
            "app_args": self.app_args,
            "working_dir": self.working_dir,
            "description": self.description,
            "openai_base_url": self.openai_base_url,
            "api_key_configured": self.api_key_configured,
            "llm_config_id": str(self.llm_config_id) if self.llm_config_id else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
