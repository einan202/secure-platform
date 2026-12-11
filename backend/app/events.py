"""Events. Admins see everything; everyone else only their own. Viewers see no IP addresses."""

import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import get_current_user
from .db import get_db
from .models import Event, User
from .schemas import EventOut

router = APIRouter(prefix="/api/events")
IP_ROLES = {"admin", "analyst"}  # roles allowed to see IP addresses
IPV4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d]|\.\d)")


def without_ips(value: str) -> str:
    return IPV4.sub("[IP hidden]", value)


def visible_to(user: User):
    query = select(Event).order_by(Event.id)
    return query if user.role == "admin" else query.where(Event.user_id == user.id)


def public(event: Event, role: str) -> EventOut:
    show_ips = role in IP_ROLES
    text = (lambda value: value) if show_ips else without_ips
    # Left unset, not null, so the fields are absent from a viewer's response.
    addresses = {"assetIp": event.asset_ip, "sourceIp": event.source_ip} if show_ips else {}
    return EventOut(
        id=event.id,
        timestamp=event.timestamp,
        severity=event.severity,
        title=text(event.title),
        description=text(event.description),
        assetHostname=text(event.asset_hostname),
        tags=[text(tag) for tag in event.tags],
        userId=event.user_id,
        **addresses,
    )


@router.get("", response_model=list[EventOut], response_model_exclude_unset=True)
def list_events(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [public(event, user.role) for event in db.scalars(visible_to(user))]


@router.get("/{event_id}", response_model=EventOut, response_model_exclude_unset=True)
def get_event(event_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Same 404 for "missing" and "not yours", so ids cannot be probed.
    event = db.scalar(visible_to(user).where(Event.id == event_id))
    if event is None:
        raise HTTPException(404, "Event not found")
    return public(event, user.role)
