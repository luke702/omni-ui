"""Import Task model for Excel import progress tracking."""
import uuid
from datetime import datetime
from app.extensions import db


class ImportTask(db.Model):
    """Import task for tracking Excel import progress."""

    __tablename__ = "import_tasks"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    import_mode = db.Column(db.String(20), default="smart")  # smart or standard
    status = db.Column(db.String(50), default="pending")  # pending, running, completed, failed, cancelled
    total_rows = db.Column(db.Integer, default=0)
    processed_rows = db.Column(db.Integer, default=0)
    success_rows = db.Column(db.Integer, default=0)
    failed_rows = db.Column(db.Integer, default=0)
    current_batch = db.Column(db.Integer, default=0)
    total_batches = db.Column(db.Integer, default=0)
    progress_percentage = db.Column(db.Float, default=0.0)
    import_options = db.Column(db.JSON)  # Additional import options
    error_log = db.Column(db.JSON)  # List of error messages
    result_summary = db.Column(db.JSON)  # Summary of import results
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, onupdate=datetime.now)

    def to_dict(self):
        """Convert to dictionary."""
        return {
            "id": str(self.id),
            "name": self.name,
            "file_name": self.file_name,
            "import_mode": self.import_mode,
            "status": self.status,
            "total_rows": self.total_rows,
            "processed_rows": self.processed_rows,
            "success_rows": self.success_rows,
            "failed_rows": self.failed_rows,
            "current_batch": self.current_batch,
            "total_batches": self.total_batches,
            "progress_percentage": self.progress_percentage,
            "import_options": self.import_options,
            "error_log": self.error_log,
            "result_summary": self.result_summary,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
