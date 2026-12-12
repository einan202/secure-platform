"""Creates the tables and loads initial data. Safe to run on every start."""

import json
from datetime import datetime
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .core.config import Settings, get_settings
from .core.db import get_engine
from .models import Base, Event, User
from .services.passwords import check_strength, hash_password


def seed(session: Session, settings: Settings) -> None:
    # Only into an empty table, so a deleted user stays deleted after a restart.
    if session.scalar(select(User.id).limit(1)) is None:
        for user_id, role, password in (
            ("usr-001", "admin", settings.seed_admin_password),
            ("usr-002", "analyst", settings.seed_analyst_password),
            ("usr-003", "viewer", settings.seed_viewer_password),
        ):
            session.add(User(
                id=user_id,
                email=f"{role}@penguwave.io",
                role=role,
                password_hash=hash_password(check_strength(password.get_secret_value())),
            ))
        session.flush()

    if session.scalar(select(Event.id).limit(1)) is None:
        user_ids = set(session.scalars(select(User.id)))
        for item in json.loads(Path(settings.events_file).read_text()):
            session.add(Event(
                id=item["id"],
                timestamp=datetime.fromisoformat(item["timestamp"]),
                severity=item["severity"],
                title=item["title"],
                description=item["description"],
                asset_hostname=item["assetHostname"],
                asset_ip=item["assetIp"],
                source_ip=item["sourceIp"],
                tags=item["tags"],
                user_id=item["userId"] if item["userId"] in user_ids else None,
            ))
    session.commit()


if __name__ == "__main__":
    Base.metadata.create_all(get_engine())
    # create_all does not alter existing tables, and there is no migration tool.
    with get_engine().begin() as connection:
        connection.execute(text(
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password boolean NOT NULL DEFAULT false"))
    with Session(get_engine()) as db_session:
        seed(db_session, get_settings())
