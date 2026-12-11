import re

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

MIN_LENGTH = 8
MAX_LENGTH = 128  # bounds the cost of hashing a huge input
RULE = (
    f"Password must be {MIN_LENGTH}-{MAX_LENGTH} characters and include a lowercase letter, "
    "an uppercase letter, a number and a special character"
)

_hasher = PasswordHasher()  # Argon2id with the library's RFC 9106 defaults
# Verified when an email is unknown, so both failures take about the same time.
_DUMMY_HASH = _hasher.hash("dummy-password-never-used")


def check_strength(password: str) -> str:
    required = (r"[a-z]", r"[A-Z]", r"[0-9]", r"[^A-Za-z0-9]")
    if not (MIN_LENGTH <= len(password) <= MAX_LENGTH) or not all(re.search(p, password) for p in required):
        raise ValueError(RULE)
    return password


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return bool(password_hash)


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)
