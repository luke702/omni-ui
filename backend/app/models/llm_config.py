"""LLM Configuration model for multi-provider support."""
import uuid
from datetime import datetime
from app.extensions import db


class LLMConfig(db.Model):
    """LLM provider configuration."""

    __tablename__ = "llm_configs"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    provider_id = db.Column(db.String(50), nullable=False)  # e.g., "deepseek", "openai", "doubao"
    provider_name = db.Column(db.String(100))  # Display name
    model_type = db.Column(db.String(50))  # Model type
    base_url = db.Column(db.String(500))  # API base URL
    model = db.Column(db.String(100))  # Model name
    api_keys_encrypted = db.Column(db.JSON)  # List of encrypted API keys
    temperature = db.Column(db.Float, default=0.7)
    max_tokens = db.Column(db.Integer, default=4096)
    rate_limit = db.Column(db.Integer, default=2)  # Requests per second
    is_active = db.Column(db.Boolean, default=True)
    is_default = db.Column(db.Boolean, default=False)  # Default provider for org
    current_key_index = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, onupdate=datetime.now)

    def to_dict(self, include_keys=False):
        """Convert to dictionary."""
        result = {
            "id": str(self.id),
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "model_type": self.model_type,
            "base_url": self.base_url,
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "rate_limit": self.rate_limit,
            "is_active": self.is_active,
            "is_default": self.is_default,
            "current_key_index": self.current_key_index,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "api_keys_count": len(self.api_keys_encrypted) if self.api_keys_encrypted else 0
        }
        if include_keys:
            result["api_keys_encrypted"] = self.api_keys_encrypted
        return result


class PromptConfig(db.Model):
    """Prompt template configuration."""

    __tablename__ = "prompt_configs"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    prompt_type = db.Column(db.String(50))  # e.g., "system", "assertion", "execution"
    content = db.Column(db.Text)
    is_default = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, onupdate=datetime.now)

    def to_dict(self):
        """Convert to dictionary."""
        return {
            "id": str(self.id),
            "name": self.name,
            "prompt_type": self.prompt_type,
            "content": self.content,
            "is_default": self.is_default,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
