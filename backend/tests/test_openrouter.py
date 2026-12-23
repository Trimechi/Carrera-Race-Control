"""OpenRouter: writer, model list, test button and photo-to-map (no network)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.commentary.openrouter import (
    MODELS_TTL_S,
    ModelCatalog,
    OpenRouterError,
    OpenRouterWriter,
    parse_models,
    run_line_test,
)
from app.race.store import RaceStore
from app.service import RaceController
from tests.test_api import make_client  # noqa: F401 (fixture)
from tests.test_commentary_fakes import FakeClock, FakeTTS
from tests.test_commentary_llm import ApiError, cand, out_text
from tests.test_service import make_config

SECRET = "or-secret-value-789"
PAYLOAD = {
    "data": [
        {
            "id": "z/thinker",
            "name": "Thinker",
            "architecture": {"input_modalities": ["text"], "output_modalities": ["text"]},
            "pricing": {"prompt": "0.000001", "completion": "0.000002"},
            "reasoning": {"mandatory": True},
        },
        {
            "id": "a/eyes",
            "name": "Eyes",
            "architecture": {"input_modalities": ["text", "image"], "output_modalities": ["text"]},
            "pricing": {"prompt": "-1", "completion": "-1"},
        },
        {"id": "p/painter", "architecture": {"output_modalities": ["image"]}},
        {"name": "no id"},
        "junk",
    ]
}


class ReasoningError(Exception):
    status_code = 400


def writer(create: Any, **kw: Any) -> OpenRouterWriter:
    client = SimpleNamespace(responses=SimpleNamespace(create=create))
    return OpenRouterWriter("k", "vendor/model", client=client, **kw)


async def test_request_names_the_model_and_prefers_the_fastest_host() -> None:
    calls: list[dict[str, Any]] = []

    async def create(**kwargs: Any) -> Any:
        calls.append(kwargs)
        return out_text("„Was für eine Runde!“")

    assert await writer(create).write_line(cand("de"), {}) == "Was für eine Runde!"
    assert calls[0]["model"] == "vendor/model"
    assert calls[0]["reasoning"] == {"effort": "none"}
    assert calls[0]["store"] is False  # OpenRouter refuses stored responses
    assert calls[0]["extra_body"] == {"provider": {"sort": "latency"}}


async def test_model_that_must_reason_is_asked_again_with_low_effort() -> None:
    efforts: list[str] = []

    async def create(**kwargs: Any) -> Any:
        efforts.append(kwargs["reasoning"]["effort"])
        if efforts[-1] == "none":
            raise ReasoningError("Reasoning is mandatory for this endpoint")
        return out_text("ok")

    w = writer(create)
    assert await w.write_line(cand(), {}) == "ok"
    assert await w.write_line(cand(), {}) == "ok"
    assert efforts == ["none", "low", "low"]  # remembered


@pytest.mark.parametrize(("status", "disabled"), [(401, True), (402, False), (403, False)])
async def test_only_a_rejected_key_turns_the_writer_off(status: int, disabled: bool) -> None:
    clock = FakeClock(1000.0)

    async def create(**kwargs: Any) -> Any:
        raise ApiError(status)

    w = writer(create, clock=clock)
    assert await w.write_line(cand(), {}) == "template text"
    assert not w.available
    clock.advance(1000)
    assert w.available is not disabled


def test_parse_models() -> None:
    eyes, thinker = parse_models(PAYLOAD)  # by name; image generators and junk are dropped
    assert (eyes.id, eyes.vision, eyes.always_reasons, eyes.input_usd) == (
        "a/eyes",
        True,
        False,
        None,
    )
    assert (thinker.vision, thinker.always_reasons) == (False, True)
    assert (thinker.input_usd, thinker.output_usd) == (1.0, 2.0)
    assert parse_models([]) == [] and parse_models({"data": None}) == []


async def test_catalog_caches_sends_no_key_and_survives_an_outage() -> None:
    requests: list[httpx.Request] = []
    state = {"status": 200}

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(state["status"], json=PAYLOAD)

    clock = FakeClock(1000.0)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        catalog = ModelCatalog(client, clock)
        assert len(await catalog.models()) == 2
        assert len(await catalog.models()) == 2 and len(requests) == 1
        assert "authorization" not in requests[0].headers
        state["status"] = 500
        clock.advance(MODELS_TTL_S + 1)
        assert len(await catalog.models()) == 2 and len(requests) == 2  # the old list
        with pytest.raises(OpenRouterError) as info:
            await ModelCatalog(client, clock).models()
    assert info.value.code == "llm_models_unavailable"


async def test_line_test_reports_text_and_time() -> None:
    sent: list[dict[str, Any]] = []

    async def create(**kwargs: Any) -> Any:
        sent.append(json.loads(kwargs["input"]))
        return out_text(' "Blitz fliegt!" ')

    result = await run_line_test(writer(create), "de")
    assert result.text == "Blitz fliegt!"
    assert result.fast_enough and result.short_enough and result.limit_ms == 2500
    assert sent[0]["event"]["driver"] == "Blitz" and "lap_time" in sent[0]["event"]


@pytest.mark.parametrize(
    ("status", "code"),
    [
        (400, "llm_model_rejected"),
        (401, "llm_key_rejected"),
        (402, "llm_no_credit"),
        (403, "llm_model_rejected"),
        (404, "llm_model_rejected"),
        (429, "llm_busy"),
        (500, "llm_unavailable"),
        (None, "llm_unavailable"),
    ],
)
async def test_line_test_errors_have_codes(status: int | None, code: str) -> None:
    async def create(**kwargs: Any) -> Any:
        raise ApiError(status)

    with pytest.raises(OpenRouterError) as info:
        await run_line_test(writer(create), "en")
    assert info.value.code == code


def test_writer_follows_the_model_setting(tmp_path: Path) -> None:
    config = make_config(tmp_path, openrouter_api_key="r")
    ctl = RaceController(config, RaceStore(":memory:"), tts=FakeTTS(available=False))
    first = ctl.director._writer.inner
    assert isinstance(first, OpenRouterWriter) and first.model == config.openrouter_model
    settings = ctl.settings.model_copy(deep=True)
    settings.commentary.openrouter_model = "vendor/fast"
    ctl.update_settings(settings)
    second = ctl.director._writer.inner
    assert isinstance(second, OpenRouterWriter) and second.model == "vendor/fast"


async def test_photo_uses_the_openrouter_vision_model(tmp_path: Path) -> None:
    from tests.test_vision import b64, fake_openai, make_png, reply

    vision = fake_openai(reply())
    ctl = RaceController(
        make_config(tmp_path, anthropic_api_key="a", openrouter_api_key="r"),
        RaceStore(":memory:"),
        tts=FakeTTS(available=False),
        vision_client=vision,
    )
    settings = ctl.settings.model_copy(deep=True)
    settings.commentary.llm_provider = "openrouter"
    settings.commentary.openrouter_vision_model = "vendor/eyes"
    ctl.update_settings(settings)
    await ctl.layout_from_photo(b64(make_png()), "Oval", "en")
    assert vision.responses.calls[0]["model"] == "vendor/eyes"


def test_api_needs_a_key_a_valid_model_and_the_pin(
    make_client: Callable[..., TestClient],  # noqa: F811
    tmp_path: Path,
) -> None:
    client = make_client()
    r = client.post("/api/openrouter/test", json={"model": "", "language": "de"})
    assert r.status_code == 503 and r.json()["code"] == "llm_unavailable"
    r = client.post("/api/openrouter/test", json={"model": "bad model!", "language": "de"})
    assert r.status_code == 422

    locked = make_client(make_config(tmp_path, race_pin="0815", openrouter_api_key=SECRET))
    assert locked.post("/api/openrouter/test", json={}).json()["code"] == "pin_required"
    settings = locked.get("/api/settings")
    assert settings.json()["keys"]["openrouter"] is True and SECRET not in settings.text
