"""User model."""
import uuid
from datetime import datetime
from app.extensions import db


class User(db.Model):
    """User model."""

    __tablename__ = "users"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(50))
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间

    def check_password(self, password: str) -> bool:
        """Check password against hash (assume werkzeug security)."""
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

    def set_password(self, password: str) -> None:
        """Set password hash."""
        from werkzeug.security import generate_password_hash
        self.password_hash = generate_password_hash(password)
