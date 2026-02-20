# -*- coding: utf-8 -*-
"""QtBatchRunItem model: Qt批量执行中的单条用例结果"""
import uuid
from datetime import datetime
from app.extensions import db


class QtBatchRunItem(db.Model):
    """Qt批量执行中的单条用例执行结果"""

    __tablename__ = "qt_batch_run_items"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    batch_run_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("qt_batch_runs.id"), nullable=False)
    qt_testcase_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("qt_test_cases.id"), nullable=True)
    testcase_name = db.Column(db.String(200), nullable=False, default="")
    execution_id = db.Column(db.UUID(as_uuid=True), nullable=True)  # 关联 qt_execution_records.id
    status = db.Column(db.String(20), default="pending")  # passed, failed, running, pending, cancelled
    error_message = db.Column(db.Text)
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": str(self.id),
            "batch_run_id": str(self.batch_run_id),
            "qt_testcase_id": str(self.qt_testcase_id) if self.qt_testcase_id else None,
            "testcase_name": self.testcase_name,
            "execution_id": str(self.execution_id) if self.execution_id else None,
            "status": self.status,
            "error_message": self.error_message,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
