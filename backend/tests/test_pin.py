"""Race director PIN: what stays open, what is locked, expiry and rate limit."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.pin import (
    COOKIE,
    IDLE_S,
    LOCKOUT_S,
    MAX_FAILURES,
    PinGuard,
    needs_pin,
)
from tests.test_api import make_client  # noqa: F401 (fixture)
from tests.test_service import make_config

PIN = "0815"


class Clock:
    now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.mark.parametrize(
    ("method", "path", "locked"),
    [
        ("GET", "/api/settings", False),
        ("POST", "/api/connect", False),
        ("POST", "/api/race/start", False),
        ("POST", "/api/race/incidents/3/clear", False),
        ("PUT", "/api/event/assignments", False),
        ("POST", "/api/event/next", False),
        ("PUT", "/api/settings", True),
        ("PUT", "/api/layouts/Dachboden", True),
        ("DELETE", "/api/drivers/x", True),
        ("POST", "/api/import", True),
        ("POST", "/api/event/transcribe", True),
        ("POST", "/api/race/start/", True),
        ("POST", "/api/race/start\n", True),
        ("DELETE", "/api/event/assignments", True),
        ("POST", "/api/something/new", True),
    ],
)
def test_allow_list(method: str, path: str, locked: bool) -> None:
    assert needs_pin(method, path) is locked


def test_session_expires_when_idle_and_use_extends_it() -> None:
    clock = Clock()
    guard = PinGuard(PIN, clock)
    token = guard.unlock(PIN, "a")
    assert token
    clock.now += IDLE_S - 1
    assert guard.use(token)
    clock.now += IDLE_S - 1
    assert guard.seconds_left(token) == 1  # reading the status does not extend it
    clock.now += 1
    assert not guard.use(token)
    assert not guard.use(None) and not guard.use("made-up")


def test_wrong_pins_lock_out_one_client_for_a_while() -> None:
    clock = Clock()
    guard = PinGuard(PIN, clock)
    for _ in range(MAX_FAILURES):
        assert guard.retry_after("kid") == 0
        assert guard.unlock("9999", "kid") is None
    assert guard.retry_after("kid") == LOCKOUT_S
    assert guard.retry_after("dad") == 0
    clock.now += LOCKOUT_S
    assert guard.retry_after("kid") == 0
    assert guard.unlock(PIN, "kid")


def test_no_pin_leaves_everything_open(
    make_client: Callable[..., TestClient],  # noqa: F811
) -> None:
    client = make_client()
    assert client.get("/api/pin").json() == {"enabled": False, "unlocked": True, "locks_in_s": 0}
    settings = client.get("/api/settings").json()
    settings.pop("keys")
    assert client.put("/api/settings", json=settings).status_code == 200


def test_unlock_change_lock(
    make_client: Callable[..., TestClient],  # noqa: F811
    tmp_path: Path,
) -> None:
    client = make_client(make_config(tmp_path, race_pin=PIN))
    settings = client.get("/api/settings").json()
    settings.pop("keys")

    r = client.put("/api/settings", json=settings)
    assert r.status_code == 401 and r.json()["code"] == "pin_required"
    # Racing does not need the PIN.
    assert client.post("/api/connect", json={"mode": "simulator"}).status_code == 200
    assert client.post("/api/race/start").status_code == 200

    r = client.post("/api/pin/unlock", json={"pin": "1234"})
    assert r.status_code == 403 and r.json()["code"] == "pin_wrong"
    r = client.post("/api/pin/unlock", json={"pin": PIN})
    assert r.status_code == 200 and r.json()["unlocked"] is True
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and PIN not in cookie
    assert client.cookies.get(COOKIE)
    assert client.put("/api/settings", json=settings).status_code == 200

    assert client.post("/api/pin/lock").json()["unlocked"] is False
    assert client.put("/api/settings", json=settings).status_code == 401


def test_too_many_wrong_pins_answer_429(
    make_client: Callable[..., TestClient],  # noqa: F811
    tmp_path: Path,
) -> None:
    client = make_client(make_config(tmp_path, race_pin=PIN))
    for _ in range(MAX_FAILURES):
        assert client.post("/api/pin/unlock", json={"pin": "1"}).status_code == 403
    r = client.post("/api/pin/unlock", json={"pin": PIN})
    assert r.status_code == 429 and r.json()["code"] == "pin_locked_out"


@pytest.mark.parametrize("bad", ["123", "1234567890123", "12a4", "१२३४"])
def test_pin_must_be_4_to_12_digits(tmp_path: Path, bad: str) -> None:
    with pytest.raises(ValidationError) as err:
        make_config(tmp_path, race_pin=bad)
    assert bad not in str(err.value)
    assert make_config(tmp_path, race_pin="").race_pin is None
