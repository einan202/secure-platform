"""Everything about identity: tokens, the current user, and the auth endpoints."""

import logging
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db
from .models import User
from .passwords import hash_password, needs_rehash, verify_password
from .schemas import LoginRequest, LoginResponse, UserOut

ALGORITHM = "HS256"
log = logging.getLogger("penguwave.security")
router = APIRouter(prefix="/api/auth")
bearer = HTTPBearer(auto_error=False)


def create_token(user: User, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    claims = {
        "sub": user.id,
        "role": user.role,
        "ver": user.token_version,
        "iat": now,
        "exp": now + timedelta(minutes=get_settings().token_minutes),
    }
    return jwt.encode(claims, get_settings().jwt_secret.get_secret_value(), algorithm=ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    unauthenticated = HTTPException(401, "Authentication required")
    if credentials is None:
        raise unauthenticated
    try:
        claims = jwt.decode(
            credentials.credentials,
            get_settings().jwt_secret.get_secret_value(),
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp", "ver"]},
        )
    except jwt.InvalidTokenError:
        raise unauthenticated
    # Reloaded on every request: disabling, deleting or demoting applies at once.
    user = db.get(User, claims["sub"])
    if user is None or user.status != "active" or user.token_version != claims["ver"]:
        raise unauthenticated
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        log.warning("forbidden: user=%s is not admin", user.id)
        raise HTTPException(403, "Forbidden")
    return user


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    password_ok = verify_password(body.password, user.password_hash if user else None)
    if not (user and password_ok and user.status == "active"):
        # %r keeps a crafted email from forging extra log lines. The password is never logged.
        log.warning("failed login: email=%r", body.email)
        raise HTTPException(401, "Invalid email or password")
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(body.password)
        db.commit()
    return {"token": create_token(user), "user": user}


@router.post("/logout")
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.token_version += 1
    db.commit()
    return {"message": "Logged out"}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
