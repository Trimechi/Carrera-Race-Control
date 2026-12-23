"""Race director PIN (``RACE_PIN``): who may change things, and who may only race.

Without a PIN nothing changes: the API stays open, as before. With a PIN, every
state-changing request is refused with 401 (``pin_required``) until the browser has unlocked
itself with the PIN, **except** the ones on :data:`OPEN_ROUTES`: what is needed to race
(connect, start, stop, reset, pace car, incidents, who drives which car, running a program,
mute). It is an allow list on purpose: a route added later is locked until someone decides
otherwise. Reading (GET, ``/ws``) is always open.

Unlocking sets an ``HttpOnly`` session cookie with a random token, kept only in memory. It
expires after :data:`IDLE_S` without a protected change, so a forgotten unlocked browser
locks itself. Wrong PINs are rate limited per client address.

This keeps children and guests on the home network from changing the setup. It is no
protection against someone who can read the network traffic: there is no TLS.
"""

from __future__ import annotations

import hmac
import json
import math
import re
import secrets
import time
from collections.abc import Callable
from http.cookies import CookieError, SimpleCookie

from starlette.types import ASGIApp, Receive, Scope, Send

from app.api.security import UNSAFE_METHODS

COOKIE = "race_pin"
IDLE_S = 10 * 60.0
MAX_SESSIONS = 50
MAX_FAILURES = 5
LOCKOUT_S = 60.0
MAX_CLIENTS = 1000

#: (method, path pattern) of the changes that never need the PIN.
OPEN_ROUTES: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (method, re.compile(pattern))
    for method, pattern in (
        ("POST", r"/api/pin/(unlock|lock)"),
        ("POST", r"/api/(connect|disconnect)"),
        ("POST", r"/api/race/(start|stop|reset|pace-car)"),
        ("POST", r"/api/race/incidents/[^/]+(/clear)?"),
        ("POST", r"/api/commentary/mute"),
        ("PUT", r"/api/event/assignments"),
        ("POST", r"/api/event/assign-next-crossing"),
        ("DELETE", r"/api/event/assign-next-crossing"),
        ("POST", r"/api/event/(start|next|stop)"),
    )
)


def needs_pin(method: str, path: str) -> bool:
    if method not in UNSAFE_METHODS:
        return False
    return not any(method == m and pattern.fullmatch(path) for m, pattern in OPEN_ROUTES)


class PinGuard:
    """The PIN, the unlocked browsers and the wrong attempts. Used from the event loop only."""

    def __init__(self, pin: str | None, clock: Callable[[], float] = time.monotonic) -> None:
        self._pin = pin or None
        self._clock = clock
        self._sessions: dict[str, float] = {}  # token -> expiry
        self._failures: dict[str, tuple[int, float]] = {}  # client -> (wrong PINs, last one)

    @property
    def enabled(self) -> bool:
        return self._pin is not None

    def retry_after(self, client: str) -> int:
        """Seconds until this client may try again (0 = now)."""
        count, last = self._failures.get(client, (0, 0.0))
        left = last + LOCKOUT_S - self._clock()
        if left <= 0:
            self._failures.pop(client, None)
            return 0
        return math.ceil(left) if count >= MAX_FAILURES else 0

    def unlock(self, pin: str, client: str) -> str | None:
        """A new session token, or None for a wrong PIN. Check ``retry_after`` first."""
        if self._pin is None:
            return None
        now = self._clock()
        if not hmac.compare_digest(pin.encode(), self._pin.encode()):
            count, _ = self._failures.pop(client, (0, 0.0))
            while len(self._failures) >= MAX_CLIENTS:
                self._failures.pop(next(iter(self._failures)))
            self._failures[client] = (count + 1, now)
            return None
        self._failures.pop(client, None)
        self._sessions = {t: e for t, e in self._sessions.items() if e > now}
        while len(self._sessions) >= MAX_SESSIONS:
            self._sessions.pop(next(iter(self._sessions)))
        token = secrets.token_urlsafe(32)
        self._sessions[token] = now + IDLE_S
        return token

    def seconds_left(self, token: str | None) -> int:
        """Seconds until the session ends (0 = locked). Does not extend it."""
        left = self._sessions.get(token or "", 0.0) - self._clock()
        if left <= 0:
            self._sessions.pop(token or "", None)
            return 0
        return math.ceil(left)

    def use(self, token: str | None) -> bool:
        """True when the session is unlocked; restarts its idle time."""
        if token is None or self.seconds_left(token) == 0:
            return False
        self._sessions[token] = self._clock() + IDLE_S
        return True

    def lock(self, token: str | None) -> None:
        self._sessions.pop(token or "", None)


def _cookie_token(scope: Scope) -> str | None:
    for key, value in scope["headers"]:
        if key == b"cookie":
            try:
                morsel = SimpleCookie(value.decode("latin-1")).get(COOKIE)
            except CookieError:
                continue
            if morsel is not None:
                return morsel.value
    return None


class PinMiddleware:
    """Pure ASGI middleware (does not buffer streaming responses)."""

    def __init__(self, app: ASGIApp, guard: PinGuard) -> None:
        self.app = app
        self.guard = guard

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            self.guard.enabled
            and scope["type"] == "http"
            and needs_pin(scope["method"], scope["path"])
            and not self.guard.use(_cookie_token(scope))
        ):
            await _pin_required(send)
            return
        await self.app(scope, receive, send)


async def _pin_required(send: Send) -> None:
    body = json.dumps(
        {"detail": "The race director PIN is needed for this", "code": "pin_required"}
    ).encode()
    await send(
        {
            "type": "http.response.start",
            "status": 401,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode()),
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})
