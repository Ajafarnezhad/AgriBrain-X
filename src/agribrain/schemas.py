"""Typed request parameters and strict HTTP boundary validation."""
from dataclasses import dataclass
from math import isfinite


def number(data, key, default, low, high, *, integer=False):
    value = data.get(key, default)
    if type(value) not in (int, float) or not low <= value <= high or not isfinite(value):
        raise ValueError(f"{key} must be a number between {low} and {high}.")
    if integer and value != int(value):
        raise ValueError(f"{key} must be a whole number.")
    return int(value) if integer else float(value)


def boolean(data, key):
    value = data.get(key, False)
    if type(value) is not bool:
        raise ValueError(f"{key} must be a boolean.")
    return value


@dataclass(frozen=True, slots=True)
class Conditions:
    sun: float = .78
    temperature: float = .64
    moisture: float = .41
    duration: int = 15
    current_angle: float = 35
    rain: bool = False
    frost: bool = False

    @classmethod
    def parse(cls, data):
        return cls(
            number(data, "sun", .78, 0, 1), number(data, "temperature", .64, 0, 1),
            number(data, "moisture", .41, 0, 1), number(data, "duration", 15, 1, 60, integer=True),
            number(data, "current_angle", 35, 0, 180), boolean(data, "rain"), boolean(data, "frost"),
        )


@dataclass(frozen=True, slots=True)
class Scenario:
    years: int = 8
    panels: int = 2400
    capex_per_watt: float = .95
    seed: int = 42

    @classmethod
    def parse(cls, data):
        return cls(
            number(data, "years", 8, 1, 25, integer=True),
            number(data, "panels", 2400, 1, 100_000, integer=True),
            number(data, "capex_per_watt", .95, .5, 2),
            number(data, "seed", 42, 0, 2**32 - 1, integer=True),
        )
