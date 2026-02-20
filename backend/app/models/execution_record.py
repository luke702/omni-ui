"""ExecutionRecord model."""
import uuid
from datetime import datetime
from app.extensions import db


class ExecutionRecord(db.Model):
    """Execution record for a test case run."""

    __tablename__ = "execution_records"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    testcase_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("test_cases.id"), nullable=False)
    status = db.Column(db.String(20), default="pending")  # pending, running, passed, failed, cancelled
    execution_mode = db.Column(db.String(20), default="traditional")  # traditional | ai
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    screenshots = db.Column(db.JSON)  # [{"seq": 1, "url": "..."}]
    video_url = db.Column(db.String(500))  # 执行过程录屏回放 URL
    error_message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间

    logs = db.relationship("ExecutionLog", backref="execution_record", lazy="dynamic", cascade="all, delete-orphan")
