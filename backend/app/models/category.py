"""Category model for test case classification."""
import uuid
from datetime import datetime
from app.extensions import db


class Category(db.Model):
    """Category for organizing test cases."""

    __tablename__ = "categories"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("organizations.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    parent_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey("categories.id"), nullable=True)
    level = db.Column(db.Integer, default=0)  # 0 = root, 1 = first child, etc.
    sort_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, onupdate=datetime.now)

    # Self-referential relationship for hierarchical categories
    parent = db.relationship("Category", remote_side=[id], backref="children")
    
    # Relationship to test cases
    test_cases = db.relationship("TestCase", backref="category_obj", lazy="dynamic")

    def to_dict(self, include_children=False):
        """Convert to dictionary."""
        result = {
            "id": str(self.id),
            "name": self.name,
            "description": self.description,
            "parent_id": str(self.parent_id) if self.parent_id else None,
            "level": self.level,
            "sort_order": self.sort_order,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "testcase_count": self.test_cases.count() if self.test_cases else 0
        }
        if include_children:
            result["children"] = [child.to_dict(include_children=True) for child in self.children if child.is_active]
        return result
