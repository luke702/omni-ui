"""BatchRun model: 全部执行的一次记录（策略、执行类型、汇总结果）."""
import uuid
from datetime import datetime
from app.extensions import db


class BatchRun(db.Model):
    """一次「全部执行」的记录。"""

    __tablename__ = "batch_runs"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    project_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("projects.id"), nullable=False)
    project_name = db.Column(db.String(200), nullable=False, default="")
    strategy = db.Column(db.String(20), nullable=False, default="stop")  # stop=错误终止, skip=跳过错误
    execution_mode = db.Column(db.String(20), nullable=False, default="traditional")  # traditional | ai
    start_time = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
    end_time = db.Column(db.DateTime)
    total_count = db.Column(db.Integer, default=0)
    passed_count = db.Column(db.Integer, default=0)
    failed_count = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default="running")  # running | completed | cancelled
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间

    items = db.relationship(
        "BatchRunItem",
        backref="batch_run",
        lazy="dynamic",
        cascade="all, delete-orphan",
        order_by="BatchRunItem.created_at",
    )
