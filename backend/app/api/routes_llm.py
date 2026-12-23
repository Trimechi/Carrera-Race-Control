"""REST routes of the OpenRouter model picker (settings page)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.api.routes import controller
from app.race.models import OPENROUTER_MODEL_RE, Language

router = APIRouter()


class LineTestRequest(BaseModel):
    model: str = Field(default="", max_length=120, pattern=OPENROUTER_MODEL_RE)  # "" = default
    language: Language = "en"


@router.get("/api/openrouter/models")
async def openrouter_models(request: Request) -> dict[str, Any]:
    return await controller(request).openrouter_models()


# Costs a little credit: locked by the race director PIN like every route not on the allow list.
@router.post("/api/openrouter/test")
async def openrouter_test(request: Request, body: LineTestRequest) -> dict[str, Any]:
    return await controller(request).openrouter_test(body.model, body.language)
