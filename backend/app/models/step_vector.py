"""StepVector model for pgvector similarity search."""
import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from app.extensions import db


class StepVector(db.Model):
    """Step embedding for similarity search."""

    __tablename__ = "step_vectors"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    testcase_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("test_cases.id"), nullable=False)
    step_index = db.Column(db.Integer, nullable=False)
    step_text = db.Column(db.String(500), nullable=False)
    embedding = db.Column(Vector(384))  # MiniLM dimension
    created_at = db.Column(db.DateTime, default=datetime.now)  # 使用本地时间
