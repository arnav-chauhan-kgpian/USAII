"""
End-to-end API tests against the real eligibility engine.

Run: cd apps/api && python -m pytest -q
No external infra required — in-process SQLite + deterministic engine (no key).
"""
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(_SRC))
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_sentinel.db"

from main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def auth_client(client):
    """A client authenticated as a citizen (cookie set on register)."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "citizen@example.com", "password": "password12345", "full_name": "Test Citizen"},
    )
    return client


SARAH = {
    "first_name": "Sarah",
    "age": 29,
    "state_of_residence": "TX",
    "household_size": 3,
    "number_of_children": 2,
    "has_children": True,
    "annual_income": 28000,
    "income_type": "employed",
    "employment_status": "part_time",
    "citizenship_status": "us_citizen",
    "housing_status": "rented",
    "asset_value": 500,
}


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["engine"] == "live"


def test_programs_catalog(client):
    r = client.get("/api/v1/programs")
    assert r.status_code == 200
    assert r.json()["count"] == 9


def test_eligibility_requires_auth(client):
    # Unauthenticated → 401 (fresh client w/o cookie via new headers)
    r = client.post(
        "/api/v1/eligibility/evaluate",
        json={"profile": SARAH},
        cookies={},  # ensure no auth cookie
    )
    assert r.status_code == 401


def test_sarah_is_snap_eligible(auth_client):
    r = auth_client.post(
        "/api/v1/eligibility/evaluate",
        json={"profile": SARAH, "citizen_id": "c_sarah_test"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "SNAP" in data["summary"]["eligible_programs"]
    snap = next(x for x in data["results"] if x["program_code"] == "SNAP")
    assert snap["verdict"] == "eligible"
    assert len(snap["failed_rules"]) == 0
    assert snap["audit_id"]


def test_audit_integrity(auth_client):
    r = auth_client.post(
        "/api/v1/eligibility/evaluate",
        json={"profile": SARAH, "program_code": "SNAP", "citizen_id": "c_audit_test"},
    )
    audit_id = r.json()["results"][0]["audit_id"]
    v = auth_client.get(f"/api/v1/audit/{audit_id}/verify")
    assert v.status_code == 200
    assert v.json()["integrity_ok"] is True


def test_rbac_blocks_citizen_from_reviews(auth_client):
    # Citizen role must not access the caseworker review queue.
    r = auth_client.get("/api/v1/reviews/queue")
    assert r.status_code == 403


def test_auth_and_protected_route(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "t@example.com", "password": "password12345", "full_name": "T"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    fresh = TestClient(app)
    assert fresh.get("/api/v1/auth/me").status_code == 401
    me = fresh.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "t@example.com"
