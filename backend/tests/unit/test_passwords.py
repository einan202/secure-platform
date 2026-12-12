"""Password rule and hashing. No database."""

import pytest

from app.services.passwords import MAX_LENGTH, check_strength, hash_password, verify_password


@pytest.mark.parametrize("password", [
    "Aa1#aaaa",                          # exactly the minimum length
    "Aa1#" + "a" * (MAX_LENGTH - 4),     # exactly the maximum length
    "Pass word1",                        # a space counts as a special character
    "Sisma1@é",                          # non-ASCII characters are allowed
], ids=["min-length", "max-length", "space-as-special", "non-ascii"])
def test_accepts_passwords_meeting_the_rule(password):
    assert check_strength(password) == password


@pytest.mark.parametrize("password", [
    "",
    "Aa1#aaa",                           # one character short
    "Aa1#" + "a" * (MAX_LENGTH - 3),     # one character too long
    "AA1#AAAA",                          # no lowercase
    "aa1#aaaa",                          # no uppercase
    "Aaa#aaaa",                          # no number
    "Aa1aaaaa",                          # no special character
], ids=["empty", "too-short", "too-long", "no-lowercase", "no-uppercase", "no-number", "no-special"])
def test_rejects_passwords_breaking_the_rule(password):
    with pytest.raises(ValueError, match="Password must be"):
        check_strength(password)


def test_hash_is_argon2id_salted_and_verifiable():
    first, second = hash_password("Aa1#aaaa"), hash_password("Aa1#aaaa")
    assert first.startswith("$argon2id$")
    assert "Aa1#aaaa" not in first
    assert first != second  # random salt
    assert verify_password("Aa1#aaaa", first)
    assert not verify_password("Aa1#aaab", first)


@pytest.mark.parametrize("stored", [None, "", "not-a-hash", "plaintext"], ids=["no-user", "empty", "corrupt", "plaintext"])
def test_missing_or_corrupt_hash_never_verifies(stored):
    """None is the unknown-user path; the others must fail closed, not crash."""
    assert verify_password("dummy-password-never-used", stored) is False
