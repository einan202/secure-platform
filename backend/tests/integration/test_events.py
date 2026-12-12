"""Events: contract shape and ownership."""

import json
import re
from pathlib import Path

import pytest

from app.core.config import get_settings

RAW = json.loads(Path(get_settings().events_file).read_text())


def owned(user_id):
    return {e["id"] for e in RAW if e["userId"] == user_id}


def test_requires_authentication(client):
    assert client.get("/api/events").status_code == 401
    assert client.get("/api/events/evt-001").status_code == 401


def test_admin_sees_every_event(client, login):
    assert {e["id"] for e in client.get("/api/events", headers=login("admin")).json()} == {e["id"] for e in RAW}


@pytest.mark.parametrize("role, user_id", [("analyst", "usr-002"), ("viewer", "usr-003")])
def test_non_admin_sees_exactly_their_own(client, login, role, user_id):
    events = client.get("/api/events", headers=login(role)).json()
    assert {e["id"] for e in events} == owned(user_id)


def test_someone_elses_event_looks_like_a_missing_one(client, login):
    analyst = login("analyst")
    others = client.get(f"/api/events/{sorted(owned('usr-001'))[0]}", headers=analyst)
    missing = client.get("/api/events/evt-999", headers=analyst)
    assert others.status_code == missing.status_code == 404
    assert others.json() == missing.json() == {"error": "Event not found"}


def test_query_parameters_cannot_widen_access(client, login):
    events = client.get("/api/events?userId=usr-001&role=admin", headers=login("analyst")).json()
    assert {e["id"] for e in events} == owned("usr-002")


def test_events_match_the_source_data_field_for_field(client, login):
    """Contract fields plus userId, including timestamps in the same format."""
    headers = login("admin")
    expected = sorted(RAW, key=lambda e: e["id"])
    assert client.get("/api/events", headers=headers).json() == expected
    assert client.get(f"/api/events/{expected[0]['id']}", headers=headers).json() == expected[0]


def test_seeding_twice_does_not_duplicate(client, login):
    from sqlalchemy.orm import Session
    from app.core.db import get_engine
    from app.seed import seed
    with Session(get_engine()) as db:
        seed(db, get_settings())
    assert len(client.get("/api/events", headers=login("admin")).json()) == len(RAW)


ANY_IP = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d]|\.\d)")


def test_viewer_gets_no_ip_address_anywhere(client, login):
    viewer = login("viewer")
    listing = client.get("/api/events", headers=viewer)
    assert listing.json() and not ANY_IP.findall(listing.text)
    for event in listing.json():
        assert "assetIp" not in event and "sourceIp" not in event
        assert not ANY_IP.findall(client.get(f"/api/events/{event['id']}", headers=viewer).text)


def test_analyst_gets_ip_addresses(client, login):
    events = client.get("/api/events", headers=login("analyst")).json()
    assert events and all(event["assetIp"] and event["sourceIp"] for event in events)


def test_promoting_a_viewer_reveals_ips_at_once(client, login):
    viewer = login("viewer")
    client.patch("/api/users/usr-003", json={"role": "analyst"}, headers=login("admin"))
    assert all("sourceIp" in event for event in client.get("/api/events", headers=viewer).json())
