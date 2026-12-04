"""API tests: happy path, tenant isolation and typed 4xx errors."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from aiact_clauseflow.api import create_app
from aiact_clauseflow.store import Database

H = {"X-Tenant-Id": "acme"}


@pytest.fixture()
def db() -> Database:
    database = Database(":memory:")
    yield database
    database.close()


@pytest.fixture()
def client(db: Database) -> TestClient:
    return TestClient(create_app(db=db))


def make_case(client: TestClient) -> str:
    r = client.post("/cases", headers=H, json={
        "title": "Art. 9 RM for Recruiter AI", "author_id": "alice"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def to_pending(client: TestClient, case_id: str) -> None:
    for state in ("RISK_IDENTIFIED", "ASSESSED", "MITIGATION_PLANNED", "PENDING_SIGNOFF"):
        r = client.post(f"/cases/{case_id}/transitions", headers=H,
                        json={"to_state": state, "actor_id": "alice", "actor_role": "AUTHOR"})
        assert r.status_code == 200, r.text


def add_complete_risk(client: TestClient, case_id: str) -> None:
    r = client.post(f"/cases/{case_id}/risks", headers=H, json={
        "actor_id": "alice", "actor_role": "AUTHOR", "title": "Discriminatory scoring",
        "severity": "HIGH", "legal_citation": "EU AI Act Art. 9(2)(a)",
        "mitigation": "Red-team + override", "tested": True})
    assert r.status_code == 201, r.text


def test_health(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "ok"


def test_missing_tenant_header_is_422(client: TestClient) -> None:
    assert client.post("/cases", json={"title": "x", "author_id": "alice"}).status_code == 422


def test_whitespace_tenant_header_is_422(client: TestClient) -> None:
    r = client.post("/cases", headers={"X-Tenant-Id": "   "},
                    json={"title": "x", "author_id": "alice"})
    assert r.status_code == 422


def test_tenant_header_is_stripped(client: TestClient) -> None:
    r = client.post("/cases", headers={"X-Tenant-Id": "  acme  "},
                    json={"title": "x", "author_id": "alice"})
    assert r.status_code == 201
    assert r.json()["tenant_id"] == "acme"


def test_create_and_get_case(client: TestClient) -> None:
    case_id = make_case(client)
    body = client.get(f"/cases/{case_id}", headers=H).json()
    assert body["state"] == "DRAFT"
    assert body["clause_id"] == "EU_AIA_ART_9"


def test_cross_tenant_get_is_404(client: TestClient) -> None:
    case_id = make_case(client)
    r = client.get(f"/cases/{case_id}", headers={"X-Tenant-Id": "other"})
    assert r.status_code == 404


def test_unknown_clause_is_404(client: TestClient) -> None:
    r = client.post("/cases", headers=H, json={
        "title": "x", "author_id": "alice", "clause_id": "NOPE"})
    assert r.status_code == 404
    assert r.json()["error"] == "unknown_clause"


def test_full_lifecycle_to_signed_off(client: TestClient, db: Database) -> None:
    case_id = make_case(client)
    to_pending(client, case_id)
    add_complete_risk(client, case_id)
    r = client.post(f"/cases/{case_id}/sign-off", headers=H,
                    json={"actor_id": "bob", "actor_role": "REVIEWER"})
    assert r.status_code == 200, r.text
    assert r.json()["state"] == "SIGNED_OFF"
    assert r.json()["reviewer_id"] == "bob"
    # The audit chain written by the API is valid.
    assert db.audit.verify("acme") == (True, None)


def test_illegal_transition_is_409(client: TestClient) -> None:
    case_id = make_case(client)
    r = client.post(f"/cases/{case_id}/transitions", headers=H,
                    json={"to_state": "SIGNED_OFF", "actor_id": "bob", "actor_role": "REVIEWER"})
    assert r.status_code == 409


def test_wrong_role_is_403(client: TestClient) -> None:
    case_id = make_case(client)
    r = client.post(f"/cases/{case_id}/transitions", headers=H,
                    json={"to_state": "RISK_IDENTIFIED", "actor_id": "bob", "actor_role": "REVIEWER"})
    assert r.status_code == 403


def test_author_cannot_sign_off_own_case_is_403(client: TestClient) -> None:
    case_id = make_case(client)
    to_pending(client, case_id)
    add_complete_risk(client, case_id)
    r = client.post(f"/cases/{case_id}/sign-off", headers=H,
                    json={"actor_id": "alice", "actor_role": "REVIEWER"})
    assert r.status_code == 403


def test_incomplete_sign_off_is_422(client: TestClient) -> None:
    case_id = make_case(client)
    to_pending(client, case_id)
    r = client.post(f"/cases/{case_id}/sign-off", headers=H,
                    json={"actor_id": "bob", "actor_role": "REVIEWER"})
    assert r.status_code == 422


def test_audit_endpoint_returns_events(client: TestClient) -> None:
    case_id = make_case(client)
    to_pending(client, case_id)
    events = client.get(f"/cases/{case_id}/audit", headers=H).json()
    assert events[0]["event_type"] == "CASE_CREATED"
    assert events[-1]["to_state"] == "PENDING_SIGNOFF"
    assert all("entry_hash" in e for e in events)
