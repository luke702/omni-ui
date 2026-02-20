"""BatchRunItem model: 单条用例在一次全部执行中的结果."""
import uuid
from datetime import datetime
from app.extensions import db


class BatchRunItem(db.Model):
    """全部执行中的单条用例执行结果。"""

    __tablename__ = "batch_run_items"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    batch_run_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("batch_runs.id"), nullable=False)
    testcase_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("test_cases.id"), nullable=True)
    testcase_name = db.Column(db.String(200), nullable=False, default="")
    execution_id = db.Column(db.UUID(as_uuid=True), nullable=True)  # 关联 execution_records.id
    status = db.Column(db.String(20), default="pending")  # passed, failed, running, pending, cancelled
    error_message = db.Column(db.Text)
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
