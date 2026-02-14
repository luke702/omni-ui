"""API tests for projects (with auth)."""
import pytest
from app import create_app
from app.extensions import db
from app.models import User, Organization


@pytest.fixture
def app_with_user():
    """App with one org and user."""
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        org = Organization(name="Test Org")
        db.session.add(org)
        db.session.flush()
        user = User(email="test@example.com", org_id=org.id)
        user.set_password("pass")
        db.session.add(user)
        db.session.commit()
        org.owner_id = user.id
        db.session.commit()
        yield app
        db.drop_all()


@pytest.fixture
def auth_headers(app_with_user):
    """Login and return Authorization header."""
    client = app_with_user.test_client()
    r = client.post("/api/v1/auth/login", json={"email": "test@example.com", "password": "pass"})
    data = r.get_json()
    token = data and data.get("data") and data["data"].get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def test_health(app_with_user):
    """Health endpoint does not require auth."""
    client = app_with_user.test_client()
    r = client.get("/api/v1/health/")
    assert r.status_code == 200


def test_project_list_empty(app_with_user, auth_headers):
    """List projects returns empty list."""
    client = app_with_user.test_client()
    r = client.get("/api/v1/projects/", headers=auth_headers)
    assert r.status_code == 200
    data = r.get_json()
    assert data.get("code") == 0
    assert data.get("data") == []
