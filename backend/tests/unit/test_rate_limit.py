"""app/rate_limit.py, with a controlled clock."""

import pytest

from app.services.rate_limit import RateLimiter


@pytest.fixture
def clock():
    return [1000.0]


@pytest.fixture
def limiter(clock):
    return RateLimiter(clock=lambda: clock[0])


def attempt(limiter, key="a"):
    return limiter.acquire((key,), limit=3, window=60)


def test_allows_up_to_the_limit_then_blocks(limiter):
    assert [attempt(limiter) for _ in range(4)] == [0, 0, 0, 60]


def test_allows_again_once_the_window_has_passed(limiter, clock):
    for _ in range(3):
        attempt(limiter)
    clock[0] += 59
    assert attempt(limiter) == 1
    clock[0] += 1
    assert attempt(limiter) == 0


def test_blocked_attempts_do_not_extend_the_wait(limiter, clock):
    for _ in range(10):
        attempt(limiter)
    clock[0] += 60
    assert attempt(limiter) == 0


def test_keys_are_counted_separately(limiter):
    for _ in range(3):
        attempt(limiter, "a")
    assert attempt(limiter, "b") == 0


def test_reset_forgets_earlier_attempts(limiter):
    for _ in range(3):
        attempt(limiter)
    limiter.reset(("a",))
    assert attempt(limiter) == 0


def test_release_takes_back_one_attempt(limiter):
    for _ in range(3):
        attempt(limiter)
    limiter.release(("a",))
    assert [attempt(limiter), attempt(limiter)] == [0, 60]


def test_release_of_an_unknown_key_does_nothing(limiter):
    limiter.release(("never-seen",))
    assert attempt(limiter, "never-seen") == 0
