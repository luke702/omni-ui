"""Qt execution log."""
import uuid
from datetime import datetime

from app.extensions import db


class QtExecutionLog(db.Model):
    __tablename__ = "qt_execution_logs"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    qt_execution_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("qt_execution_records.id", ondelete="CASCADE"), nullable=False)
    seq = db.Column(db.Integer, nullable=False)
    level = db.Column(db.String(20), nullable=False, default="INFO")
    message = db.Column(db.Text)
    tool = db.Column(db.String(100))
    detail = db.Column(db.JSON)
    timestamp = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
