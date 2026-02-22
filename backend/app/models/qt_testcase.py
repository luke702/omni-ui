"""Qt test case with steps (JSON) using selector_qt."""
import uuid
from datetime import datetime

from app.extensions import db


class QtTestCase(db.Model):
    __tablename__ = "qt_test_cases"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    qt_project_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("qt_projects.id", ondelete="CASCADE"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    remark = db.Column(db.Text)
    steps = db.Column(db.JSON, nullable=False, default=list)
    prompt_config = db.Column(db.Text)  # 用例级别的提示词配置
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
    updated_at = db.Column(db.DateTime, onupdate=datetime.now)  # 使用本地时间

    execution_records = db.relationship(
        "QtExecutionRecord",
        backref="qt_test_case",
        lazy="dynamic",
        cascade="all, delete-orphan",
        foreign_keys="QtExecutionRecord.qt_testcase_id",
    )
