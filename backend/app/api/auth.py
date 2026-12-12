"""The authentication endpoints: login, logout, who am I, and the password change."""

import logging
import re

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.db import get_db
from ..models import User
from ..schemas import ChangePasswordRequest, LoginRequest, LoginResponse, SessionUser
from ..services.passwords import hash_password, needs_rehash, verify_password
from ..services.rate_limit import login_limiter
from ..services.tokens import create_token
from .deps import get_signed_in_user

EMAIL_SHAPE = re.compile(r"[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s]{2,}")
log = logging.getLogger("penguwave.security")
router = APIRouter(prefix="/api/auth")


def loggable(email: str) -> str:
    """The email field sometimes holds a password pasted by mistake, so only an email-shaped value is logged."""
    return email if EMAIL_SHAPE.fullmatch(email) else "<not an email>"


@router.post("/login", response_model=LoginResponse, response_model_exclude_defaults=True)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    # Counted before the password is checked, and for unknown emails too.
    address = request.client.host if request.client else ""
    address_key, key = (address,), (address, body.email.lower())
    # Per address stops one client trying many emails; per address and email stops guessing one account.
    wait = login_limiter.acquire(address_key, settings.login_ip_max_attempts, settings.login_window_seconds)
    if not wait:
        wait = login_limiter.acquire(key, settings.login_max_attempts, settings.login_window_seconds)
        if wait:
            login_limiter.release(address_key)  # no password was checked
    if wait:
        log.warning("login rate limited: email=%r", loggable(body.email))
        raise HTTPException(429, "Too many login attempts. Try again later.", {"Retry-After": str(wait)})
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    password_ok = verify_password(body.password, user.password_hash if user else None)
    if not (user and password_ok and user.status == "active"):
        # %r keeps a crafted email from forging extra log lines. The password is never logged.
        log.warning("failed login: email=%r", loggable(body.email))
        raise HTTPException(401, "Invalid email or password")
    login_limiter.reset(key)
    login_limiter.release(address_key)  # a success does not count against the address
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(body.password)
        db.commit()
    return {"token": create_token(user), "user": user}


@router.post("/logout")
def logout(user: User = Depends(get_signed_in_user), db: Session = Depends(get_db)):
    user.token_version += 1
    db.commit()
    return {"message": "Logged out"}


@router.get("/me", response_model=SessionUser, response_model_exclude_defaults=True)
def me(user: User = Depends(get_signed_in_user)):
    return user


@router.post("/change-password", response_model=LoginResponse, response_model_exclude_defaults=True)
def change_password(
    body: ChangePasswordRequest,
    request: Request,
    user: User = Depends(get_signed_in_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    # A stolen token must not allow unlimited guessing of the current password.
    key = (request.client.host if request.client else "", "change", user.id)
    wait = login_limiter.acquire(key, settings.login_max_attempts, settings.login_window_seconds)
    if wait:
        raise HTTPException(429, "Too many attempts. Try again later.", {"Retry-After": str(wait)})
    if not verify_password(body.currentPassword, user.password_hash):
        log.warning("wrong current password on change: user=%s", user.id)
        raise HTTPException(400, "Current password is incorrect")  # not 401: the session is still valid
    login_limiter.reset(key)
    if body.newPassword == body.currentPassword:
        raise HTTPException(400, "The new password must be different from the current one")
    user.password_hash = hash_password(body.newPassword)
    user.must_change_password = False
    user.token_version += 1  # ends every earlier session
    db.commit()
    return {"token": create_token(user), "user": user}
