"""Qt execution record."""
import uuid
from datetime import datetime

from app.extensions import db


class QtExecutionRecord(db.Model):
    __tablename__ = "qt_execution_records"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    qt_testcase_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("qt_test_cases.id", ondelete="CASCADE"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")
    runner_id = db.Column(db.String(100))
    execution_mode = db.Column(db.String(20), default="traditional")  # traditional | ai
    fast_mode = db.Column(db.Boolean, default=False)  # 快速执行模式，跳过录制间隔
    step_delay = db.Column(db.Float, default=1.0)  # 步骤间隔时间（秒）
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    error_message = db.Column(db.Text)
    video_url = db.Column(db.String(500))  # 执行过程录像URL
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间

    logs = db.relationship(
        "QtExecutionLog",
        backref="qt_execution_record",
        lazy="dynamic",
        cascade="all, delete-orphan",
        foreign_keys="QtExecutionLog.qt_execution_id",
    )
    screenshots = db.relationship(
        "QtScreenshot",
        backref="qt_execution_record",
        lazy="dynamic",
        cascade="all, delete-orphan",
        foreign_keys="QtScreenshot.qt_execution_id",
    )
