"""ExecutionLog model for per-step logs."""
from datetime import datetime
from app.extensions import db


class ExecutionLog(db.Model):
    """Single log entry for an execution step."""

    __tablename__ = "execution_logs"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    execution_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("execution_records.id"), nullable=False)
    seq = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
    level = db.Column(db.String(10), nullable=False)  # INFO, ERROR, DEBUG
    message = db.Column(db.Text)
    tool = db.Column(db.String(50))
    detail = db.Column(db.JSON)
