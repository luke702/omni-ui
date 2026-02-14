"""API tests for testcases."""
import pytest
from app import create_app
from app.extensions import db
from app.models import User, Organization, Project


@pytest.fixture
def app_with_project():
    """App with org, user, and one project."""
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        org = Organization(name="Test Org")
        db.session.add(org)
        db.session.flush()
        user = User(email="tc@example.com", org_id=org.id)
        user.set_password("pass")
        db.session.add(user)
        db.session.commit()
        org.owner_id = user.id
        proj = Project(org_id=org.id, name="P1", url="https://example.com")
        db.session.add(proj)
        db.session.commit()
        yield app
        db.drop_all()


@pytest.fixture
def auth_headers(app_with_project):
    """JWT header."""
    client = app_with_project.test_client()
    r = client.post("/api/v1/auth/login", json={"email": "tc@example.com", "password": "pass"})
    data = r.get_json()
    token = data and data.get("data") and data["data"].get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def test_testcase_create(app_with_project, auth_headers):
    """Create test case."""
    client = app_with_project.test_client()
    with client.application.app_context():
        proj = Project.query.filter_by(name="P1").first()
        pid = str(proj.id)
    r = client.post("/api/v1/testcases/", headers=auth_headers, json={
        "name": "TC1",
        "project_id": pid,
        "steps": [{"action": "navigate", "selector": None, "value": "https://a.com", "assertion": None, "ai_assertion": None}],
    })
    assert r.status_code == 201
    data = r.get_json()
    assert data.get("data", {}).get("id")
