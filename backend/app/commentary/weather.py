"""Invented weather for the report before a race. Colour only: it has no effect on the cars."""

from __future__ import annotations

import random

from app.race.models import WeatherReport

# condition -> (air temperature range, how much warmer the track is), in whole degrees Celsius.
# Never below 2 degrees: every language then needs the plural only.
CONDITIONS: dict[str, tuple[tuple[int, int], tuple[int, int]]] = {
    "sunny": ((19, 26), (8, 14)),
    "hot": ((30, 36), (14, 20)),
    "cloudy": ((13, 19), (2, 5)),
    "rain": ((9, 15), (0, 2)),
    "fog": ((5, 10), (0, 1)),
    "cold": ((2, 6), (0, 2)),
}


def random_weather(previous: str | None = None, rng: random.Random | None = None) -> WeatherReport:
    """A plausible report, never the same condition twice in a row."""
    pick = rng or random
    condition = pick.choice([c for c in CONDITIONS if c != previous])
    air_range, warmer = CONDITIONS[condition]
    air = pick.randint(*air_range)
    return WeatherReport(condition=condition, air_c=air, track_c=air + pick.randint(*warmer))
