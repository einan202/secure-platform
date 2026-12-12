"""Who is calling: the checks every protected route depends on."""

import logging

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..core.db import get_db
from ..models import User
from ..services.tokens import decode_token

log = logging.getLogger("penguwave.security")
bearer = HTTPBearer(auto_error=False)


def get_signed_in_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    unauthenticated = HTTPException(401, "Authentication required")
    if credentials is None:
        raise unauthenticated
    try:
        claims = decode_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise unauthenticated
    # Reloaded on every request: disabling, deleting or demoting applies at once.
    user = db.get(User, claims["sub"])
    if user is None or user.status != "active" or user.token_version != claims["ver"]:
        raise unauthenticated
    return user


def get_current_user(user: User = Depends(get_signed_in_user)) -> User:
    """Used by every protected route: a temporary password gives access to nothing."""
    if user.must_change_password:
        raise HTTPException(403, "Password change required")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        log.warning("forbidden: user=%s is not admin", user.id)
        raise HTTPException(403, "Forbidden")
    return user
