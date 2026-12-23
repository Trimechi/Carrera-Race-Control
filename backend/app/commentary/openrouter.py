"""OpenRouter: one key for the models of many providers (https://openrouter.ai).

OpenRouter speaks the OpenAI Responses API, so the commentary writer is the OpenAI one with
another base URL and two differences: the fastest host of the model is preferred, and models
that cannot switch their reasoning off are asked for as little of it as possible.

This module also reads the public model list (for the model picker) and runs the "Test"
button. The key is never logged and never sent to the browser.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable
from typing import Any

import httpx
from pydantic import BaseModel

from app.commentary.events import Candidate
from app.commentary.llm import ERROR_BACKOFF_S, MAX_WORDS, OpenAIWriter, clean_line
from app.race.models import CommentaryPriority

log = logging.getLogger(__name__)

BASE_URL = "https://openrouter.ai/api/v1"
MODELS_TTL_S = 3600.0
MODELS_TIMEOUT_S = 15.0
LIVE_LIMIT_S = 2.5  # OpenAIWriter's timeout: slower lines are replaced by a template
TEST_TIMEOUT_S = 20.0
TEST_NAME = "Blitz"


def openrouter_client(api_key: str, timeout_s: float) -> Any:
    from openai import AsyncOpenAI

    return AsyncOpenAI(api_key=api_key, base_url=BASE_URL, timeout=timeout_s, max_retries=0)


def rejects_reasoning_setting(exc: Exception) -> bool:
    """A 400 because this model does not take the reasoning effort we asked for."""
    return getattr(exc, "status_code", None) == 400 and "reasoning" in str(exc).lower()


class OpenRouterWriter(OpenAIWriter):
    label = "OpenRouter"

    def __init__(self, api_key: str, model: str, timeout_s: float = LIVE_LIMIT_S, **kw: Any):
        kw["client"] = kw.get("client") or openrouter_client(api_key, timeout_s)
        super().__init__(api_key, model=model, timeout_s=timeout_s, **kw)
        self._effort = "none"

    def _handle_error(self, exc: Exception) -> None:
        if getattr(exc, "status_code", None) == 403:
            # Here 403 is about this model or this text (moderation), not the key: pause only.
            self._backoff_until = self._clock() + ERROR_BACKOFF_S
            self._log_once("403", "OpenRouter refused the request (403), using templates")
            return
        super()._handle_error(exc)

    def _request(self, candidate: Candidate, context: dict[str, Any]) -> dict[str, Any]:
        return {
            **super()._request(candidate, context),
            "reasoning": {"effort": self._effort},
            "extra_body": {"provider": {"sort": "latency"}},
        }

    async def _create(self, candidate: Candidate, context: dict[str, Any]) -> Any:
        try:
            return await super()._create(candidate, context)
        except Exception as exc:
            if self._effort != "none" or not rejects_reasoning_setting(exc):
                raise
        self._effort = "low"  # every reasoning model has it; remembered for the next lines
        return await super()._create(candidate, context)


# --------------------------------------------------------------------------- model list


class OpenRouterModel(BaseModel):
    id: str
    name: str
    vision: bool  # accepts images
    always_reasons: bool  # thinks before every answer: usually too slow for live commentary
    input_usd: float | None  # per million tokens
    output_usd: float | None


class OpenRouterError(Exception):
    """``code`` is a stable API error code, ``status`` the HTTP status to answer with."""

    def __init__(self, status: int, detail: str, code: str) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail
        self.code = code


def _per_million(value: Any) -> float | None:
    try:
        price = float(value)
    except (TypeError, ValueError):
        return None
    return round(price * 1_000_000, 4) if price >= 0 else None  # -1 = varies (routers)


def parse_models(payload: Any) -> list[OpenRouterModel]:
    """The text models of a ``GET /models`` answer by name; unreadable entries are skipped."""
    models: list[OpenRouterModel] = []
    for item in payload.get("data") or [] if isinstance(payload, dict) else []:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        arch = item.get("architecture") or {}
        if "text" not in (arch.get("output_modalities") or ["text"]):
            continue
        pricing = item.get("pricing") or {}
        models.append(
            OpenRouterModel(
                id=item["id"],
                name=str(item.get("name") or item["id"]),
                vision="image" in (arch.get("input_modalities") or []),
                always_reasons=bool((item.get("reasoning") or {}).get("mandatory")),
                input_usd=_per_million(pricing.get("prompt")),
                output_usd=_per_million(pricing.get("completion")),
            )
        )
    return sorted(models, key=lambda m: m.name.casefold())


class ModelCatalog:
    """The public model list, fetched when first needed and kept for an hour. No key is sent."""

    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._client = client
        self._clock = clock
        self._models: list[OpenRouterModel] = []
        self._fetched_at = 0.0
        self._lock = asyncio.Lock()

    async def models(self) -> list[OpenRouterModel]:
        async with self._lock:
            if self._models and self._clock() - self._fetched_at < MODELS_TTL_S:
                return self._models
            try:
                models = parse_models(await self._fetch())
            except (httpx.HTTPError, ValueError, AttributeError, TypeError) as exc:
                log.warning("OpenRouter model list unavailable (%s)", type(exc).__name__)
                models = []
            if models:
                self._models = models
                self._fetched_at = self._clock()
            elif not self._models:  # an old list is better than none
                raise OpenRouterError(
                    503, "The OpenRouter model list is unavailable", "llm_models_unavailable"
                )
            return self._models

    async def _fetch(self) -> Any:
        client = self._client or httpx.AsyncClient(timeout=MODELS_TIMEOUT_S)
        try:
            response = await client.get(f"{BASE_URL}/models")
            response.raise_for_status()
            return response.json()
        finally:
            if self._client is None:
                await client.aclose()


# --------------------------------------------------------------------------- test button


class LineTest(BaseModel):
    text: str
    ms: int
    limit_ms: int = int(LIVE_LIMIT_S * 1000)
    fast_enough: bool
    short_enough: bool


def _test_error(exc: Exception) -> OpenRouterError:
    status = getattr(exc, "status_code", None)
    if status == 401:
        return OpenRouterError(503, "OpenRouter rejected the API key", "llm_key_rejected")
    if status == 402:
        return OpenRouterError(503, "The OpenRouter credit is used up", "llm_no_credit")
    if status in (400, 403, 404):
        return OpenRouterError(422, "OpenRouter cannot use this model", "llm_model_rejected")
    if status == 429:
        return OpenRouterError(503, "The model is busy (HTTP 429)", "llm_busy")
    return OpenRouterError(503, f"OpenRouter failed ({type(exc).__name__})", "llm_unavailable")


async def run_line_test(writer: OpenRouterWriter, language: str) -> LineTest:
    """Ask for one made-up line and measure it, the same way the live commentary does."""
    candidate = Candidate(
        text="",
        priority=CommentaryPriority.HIGH,
        event_type="best_lap",
        template_key="best_lap",
        facts={"type": "best_lap", "driver": TEST_NAME, "lap_ms": 7120, "overall": True},
        language=language,
    )
    started = time.monotonic()
    try:
        async with asyncio.timeout(TEST_TIMEOUT_S):
            text = clean_line(await writer.generate(candidate, {}))
    except TimeoutError as exc:
        raise OpenRouterError(503, "The model did not answer in time", "llm_timeout") from exc
    except Exception as exc:  # noqa: BLE001 - mapped to a stable code for the UI
        error = _test_error(exc)
        log.warning("OpenRouter test failed: %s", error.detail)
        raise error from exc
    ms = round((time.monotonic() - started) * 1000)
    if not text:
        raise OpenRouterError(503, "The model answered without text", "llm_empty")
    return LineTest(
        text=text,
        ms=ms,
        fast_enough=ms <= LIVE_LIMIT_S * 1000,
        short_enough=len(text.split()) <= MAX_WORDS,
    )
