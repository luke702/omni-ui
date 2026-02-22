"""TestCase model with steps stored as JSONB."""
import uuid
from datetime import datetime
from app.extensions import db


class TestCase(db.Model):
    """TestCase model."""

    __tablename__ = "test_cases"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    project_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("projects.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    remark = db.Column(db.Text)  # 用例备注
    steps = db.Column(db.JSON, nullable=False)  # list of {action, selector, value, assertion, ai_assertion, remark}
    category_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("categories.id"), nullable=True)
    tags = db.Column(db.JSON, default=list)  # list of tag strings
    prompt_config = db.Column(db.Text)  # 用例级别的提示词配置
    created_by = db.Column(db.UUID(as_uuid=True), db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
    updated_at = db.Column(db.DateTime, onupdate=datetime.now)  # 使用本地时间

    execution_records = db.relationship(
        "ExecutionRecord", backref="test_case", lazy="dynamic", cascade="all, delete-orphan"
    )
