"""Pytest fixtures. For full model tests (including StepVector) use TEST_DATABASE_URL=postgresql://..."""
import pytest
from app import create_app
from app.extensions import db


@pytest.fixture
def app():
    """Create application for testing."""
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    """Test client."""
    return app.test_client()
