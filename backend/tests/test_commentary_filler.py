"""Pace car lines and the invented weather before a race."""

import asyncio
import random

import pytest

from app.commentary.events import LANGUAGES
from app.commentary.weather import CONDITIONS, random_weather
from app.race.models import CommentarySettings, PaceCarIn, PaceCarOut, RacePhase, Verbosity
from tests.test_commentary_events import cands, ev_started, state
from tests.test_commentary_fakes import FakeTTS, make_budget, make_director
from tests.test_service import FakeTrack, make_controller, wait_for

LANGS = list(LANGUAGES)


@pytest.mark.parametrize("lang", LANGS)
def test_every_weather_condition_has_lines(lang):
    rng = random.Random(1)
    seen, previous = set(), None
    for _ in range(100):
        report = random_weather(previous, rng)
        assert report.condition != previous and report.air_c >= 2
        previous = report.condition
        seen.add(previous)
        (cand,) = cands(report, Verbosity.LOW, lang)
        assert "{" not in cand.text and not cand.cacheable
    assert seen == set(CONDITIONS)


@pytest.mark.parametrize("lang", LANGS)
def test_pace_car_lines_are_urgent_and_cacheable(lang):
    for event in (PaceCarOut(), PaceCarIn()):
        (cand,) = cands(event, Verbosity.LOW, lang)
        assert cand.priority == "high" and cand.cacheable


async def test_only_the_latest_pace_car_state_is_told():
    director, sink, _ = make_director()
    await director.submit(PaceCarOut(), state())
    await director.submit(PaceCarIn(), state())
    await director.step()
    assert [line.event_type for line in sink.lines] == ["pace_car_in"]
    assert director.queue_size == 0


async def test_green_light_interrupts_the_weather():
    director, sink, _ = make_director(tts=FakeTTS(), budget=make_budget())
    await director.submit(random_weather(), state())
    await director.step()
    await director.submit(ev_started(), state())
    await director.step()
    assert [line.event_type for line in sink.lines] == ["weather_report", "race_started"]
    assert sink.stops == [sink.lines[0].id]


async def test_the_pace_car_interrupts_even_an_urgent_line():
    director, sink, _ = make_director(tts=FakeTTS(), budget=make_budget())
    for event in (ev_started(), PaceCarOut(), PaceCarIn()):
        await director.submit(event, state())
        await director.step()
    assert [ln.event_type for ln in sink.lines] == ["race_started", "pace_car_out", "pace_car_in"]
    assert len(sink.stops) == 2


# --------------------------------------------------------------------------- controller


async def running(tmp_path, *, audible=True, **commentary):
    track = FakeTrack()
    ctl = make_controller(tmp_path, track)
    ctl.settings.commentary = CommentarySettings(**commentary)
    ctl.director.update_settings(ctl.settings.commentary)
    ctl.tts._available = audible
    ctl.tts.gate = asyncio.Event()  # the voice stays "speaking" until it is set
    await ctl.start(autoconnect=False)
    await ctl.connect("serial", "x")
    await wait_for(lambda: ctl.connection.status == "connected")
    return ctl, track


def said(ctl):
    return [line.event_type for line in ctl.commentary]


async def test_the_start_waits_for_the_weather(tmp_path):
    ctl, track = await running(tmp_path)
    try:
        await ctl.start_race()
        await asyncio.sleep(0.4)
        assert ctl.engine.phase is RacePhase.STARTING and track.starts == 0
        ctl.tts.gate.set()
        await wait_for(lambda: track.starts > 0, 8)
        assert said(ctl)[0] == "weather_report"
    finally:
        await ctl.shutdown()


async def test_stop_during_the_weather_never_starts_the_race(tmp_path):
    ctl, track = await running(tmp_path)
    try:
        await ctl.start_race()
        await asyncio.sleep(0.2)
        await ctl.stop_race()
        ctl.tts.gate.set()
        await asyncio.sleep(0.5)
        assert track.starts == 0 and ctl.engine.phase is not RacePhase.STARTING
    finally:
        await ctl.shutdown()


@pytest.mark.parametrize(
    ("audible", "muted", "commentary"),
    [
        (False, False, {}),
        (True, True, {}),
        (True, False, {"weather_report": False}),
        (True, False, {"enabled": False}),
        (True, False, {"tts_enabled": False}),
    ],
)
async def test_the_start_does_not_wait_for_a_silent_report(tmp_path, audible, muted, commentary):
    ctl, track = await running(tmp_path, audible=audible, **commentary)
    try:
        ctl.set_muted(muted)
        await ctl.start_race()
        assert track.starts == 1
    finally:
        await ctl.shutdown()


@pytest.mark.parametrize("enabled", [True, False])
async def test_pace_car_button_is_commented_unless_switched_off(tmp_path, enabled):
    ctl, _ = await running(tmp_path, audible=False, weather_report=False, pace_car_comments=enabled)
    submitted = []
    original = ctl.director.submit

    async def spy(event, st):
        submitted.append(event.type)
        await original(event, st)

    ctl.director.submit = spy
    try:
        await ctl.toggle_pace_car()  # no race: nothing to tell
        ctl.engine.prepare(ctl.settings.race)
        ctl.engine.start_now()
        await ctl.toggle_pace_car()
        await ctl.toggle_pace_car()
        assert submitted == (["pace_car_out", "pace_car_in"] if enabled else [])
    finally:
        await ctl.shutdown()
