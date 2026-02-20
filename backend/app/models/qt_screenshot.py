"""Qt execution step screenshot."""
import uuid
from datetime import datetime

from app.extensions import db


class QtScreenshot(db.Model):
    __tablename__ = "qt_screenshots"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    qt_execution_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("qt_execution_records.id", ondelete="CASCADE"), nullable=False)
    seq = db.Column(db.Integer, nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
