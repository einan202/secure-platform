"""Events. Admins see everything; everyone else only their own."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import get_current_user
from .db import get_db
from .masking import Masker
from .models import Event, User
from .schemas import EventOut

router = APIRouter(prefix="/api/events")


def visible_to(user: User):
    query = select(Event).order_by(Event.id)
    return query if user.role == "admin" else query.where(Event.user_id == user.id)


def public(event: Event, masker: Masker) -> EventOut:
    return EventOut(
        id=event.id,
        timestamp=event.timestamp,
        severity=event.severity,
        title=masker.mask(event.title),
        description=masker.mask(event.description),
        assetHostname=masker.mask(event.asset_hostname),
        sourceName=masker.mask(event.source_ip),
        tags=[masker.mask(tag) for tag in event.tags],
        userId=event.user_id,
    )


def build_masker(db: Session) -> Masker:
    return Masker(db.scalars(select(Event).order_by(Event.id)))


@router.get("", response_model=list[EventOut])
def list_events(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    masker = build_masker(db)
    return [public(event, masker) for event in db.scalars(visible_to(user))]


@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Same 404 for "missing" and "not yours", so ids cannot be probed.
    event = db.scalar(visible_to(user).where(Event.id == event_id))
    if event is None:
        raise HTTPException(404, "Event not found")
    return public(event, build_masker(db))
