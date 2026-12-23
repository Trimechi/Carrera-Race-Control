"""REST routes of the race director PIN (see ``pin.py``)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from app.api.pin import COOKIE, PinGuard
from app.service import ControllerError

router = APIRouter()


class UnlockRequest(BaseModel):
    pin: str = Field(max_length=64)


def _guard(request: Request) -> PinGuard:
    return request.app.state.pin_guard  # type: ignore[no-any-return]


def _status(guard: PinGuard, token: str | None) -> dict[str, Any]:
    left = guard.seconds_left(token)
    return {"enabled": guard.enabled, "unlocked": not guard.enabled or left > 0, "locks_in_s": left}


@router.get("/api/pin")
async def get_pin(request: Request) -> dict[str, Any]:
    return _status(_guard(request), request.cookies.get(COOKIE))


@router.post("/api/pin/unlock")
async def unlock(request: Request, response: Response, body: UnlockRequest) -> dict[str, Any]:
    guard = _guard(request)
    if not guard.enabled:
        return _status(guard, None)
    client = request.client.host if request.client else ""
    if guard.retry_after(client):
        raise ControllerError(429, "Too many wrong PINs, wait a minute", "pin_locked_out")
    token = guard.unlock(body.pin, client)
    if token is None:
        raise ControllerError(403, "Wrong PIN", "pin_wrong")
    guard.lock(request.cookies.get(COOKIE))  # the new session replaces the old one
    # Session cookie, readable by the server only. Not `Secure`: the app is served over HTTP.
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", path="/")
    return _status(guard, token)


@router.post("/api/pin/lock")
async def lock(request: Request, response: Response) -> dict[str, Any]:
    guard = _guard(request)
    guard.lock(request.cookies.get(COOKIE))
    response.delete_cookie(COOKIE, path="/")
    return _status(guard, None)
