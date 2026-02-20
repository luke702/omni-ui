# -*- coding: utf-8 -*-
"""QtBatchRun model: Qt用例批量执行记录"""
import uuid
from datetime import datetime
from app.extensions import db


class QtBatchRun(db.Model):
    """Qt用例批量执行记录"""

    __tablename__ = "qt_batch_runs"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    qt_project_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("qt_projects.id"), nullable=False)
    project_name = db.Column(db.String(200), nullable=False, default="")
    strategy = db.Column(db.String(20), nullable=False, default="stop")  # stop=错误终止, skip=跳过错误
    execution_mode = db.Column(db.String(20), default="traditional")  # traditional=传统执行, ai=AI执行
    start_time = db.Column(db.DateTime, default=datetime.now)
    end_time = db.Column(db.DateTime)
    total_count = db.Column(db.Integer, default=0)
    passed_count = db.Column(db.Integer, default=0)
    failed_count = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default="running")  # running | completed | cancelled
    created_at = db.Column(db.DateTime, default=datetime.now)

    items = db.relationship(
        "QtBatchRunItem",
        backref="qt_batch_run",
        lazy="dynamic",
        cascade="all, delete-orphan",
        order_by="QtBatchRunItem.created_at",
    )

    def to_dict(self):
        return {
            "id": str(self.id),
            "qt_project_id": str(self.qt_project_id),
            "project_name": self.project_name,
            "strategy": self.strategy,
            "execution_mode": self.execution_mode or "traditional",
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "total_count": self.total_count,
            "passed_count": self.passed_count,
            "failed_count": self.failed_count,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
