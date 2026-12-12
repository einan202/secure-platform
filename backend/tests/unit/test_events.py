"""app/events.py: the event endpoints and the ownership filter."""

import pytest

from app.api.events import visible_to

CONTRACT_EVENT = {
    "id": "evt-1", "timestamp": "2025-02-18T14:32:01Z", "severity": "HIGH", "title": "t", "description": "d",
    "assetHostname": "web-01", "assetIp": "10.0.0.1", "sourceIp": "203.0.113.9", "tags": ["x"], "userId": "usr-2",
}


def test_list_events_returns_contract_fields(client, signed_in):
    signed_in("admin")

    response = client.get("/api/events")

    assert (response.status_code, response.json()) == (200, [CONTRACT_EVENT])


def test_get_event_returns_contract_fields(client, signed_in):
    signed_in("admin")

    assert client.get("/api/events/evt-1").json() == CONTRACT_EVENT


def test_get_missing_event_is_not_found(client, signed_in, db):
    signed_in("admin")
    db.event = None

    response = client.get("/api/events/evt-9")

    assert (response.status_code, response.json()) == (404, {"error": "Event not found"})


@pytest.mark.parametrize("role, filtered", [("analyst", True), ("viewer", True), ("admin", False)],
                         ids=["analyst-own-only", "viewer-own-only", "admin-all"])
def test_event_query_filters_by_owner(make_user, role, filtered):
    # Inspects the SQL because the fake database cannot filter. Real filtering is an integration test.
    assert ("events.user_id =" in str(visible_to(make_user(role=role)))) is filtered


@pytest.mark.parametrize("role, sees_ips", [("admin", True), ("analyst", True), ("viewer", False)])
def test_only_admin_and_analyst_get_ip_addresses(client, signed_in, event, role, sees_ips):
    event.description = "From 198.51.100.7:22 to 10.0.0.0/24, version 1.2.3."
    signed_in(role)

    body = client.get("/api/events/evt-1").json()

    assert ("assetIp" in body, "sourceIp" in body) == (sees_ips, sees_ips)
    assert ("198.51.100.7" in body["description"]) is sees_ips
    assert "version 1.2.3." in body["description"]
