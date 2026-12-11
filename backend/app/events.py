"""Events. Admins see everything; everyone else only their own."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import get_current_user
from .db import get_db
from .models import Event, User
from .schemas import EventOut

router = APIRouter(prefix="/api/events")


def visible_to(user: User):
    query = select(Event).order_by(Event.id)
    return query if user.role == "admin" else query.where(Event.user_id == user.id)


def public(event: Event) -> EventOut:
    return EventOut(
        id=event.id,
        timestamp=event.timestamp,
        severity=event.severity,
        title=event.title,
        description=event.description,
        assetHostname=event.asset_hostname,
        assetIp=event.asset_ip,
        sourceIp=event.source_ip,
        tags=event.tags,
        userId=event.user_id,
    )


@router.get("", response_model=list[EventOut])
def list_events(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [public(event) for event in db.scalars(visible_to(user))]


@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Same 404 for "missing" and "not yours", so ids cannot be probed.
    event = db.scalar(visible_to(user).where(Event.id == event_id))
    if event is None:
        raise HTTPException(404, "Event not found")
    return public(event)
