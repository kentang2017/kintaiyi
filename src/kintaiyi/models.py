"""Immutable input models and enums for Taiyi calculations.

Values are validated on construction. ``bool`` is never accepted as an integer.
"""

from __future__ import annotations

import numbers
from dataclasses import dataclass
from enum import IntEnum
from typing import TypeVar

E = TypeVar("E", bound=IntEnum)


class JiStyle(IntEnum):
    """太乙計式 (0=年計, 1=月計, 2=日計, 3=時計, 4=分計)."""

    YEAR = 0
    MONTH = 1
    DAY = 2
    HOUR = 3
    MINUTE = 4


class TaiyiMethod(IntEnum):
    """太乙積年法 (0=統宗, 1=金鏡, 2=淘金歌, 3=太乙局)."""

    TONGZONG = 0
    JINGJING = 1
    TAOJINGE = 2
    TAIYIJU = 3


def require_int(name: str, value: object, lo: int | None = None, hi: int | None = None) -> int:
    """Return *value* as int if it is a real integer (within [lo, hi] when given)."""
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        raise ValueError(f"{name} must be an integer, got {type(value).__name__}")
    if (lo is not None and value < lo) or (hi is not None and value > hi):
        raise ValueError(f"{name} must be in {lo}..{hi}, got {value}")
    return int(value)


def parse_enum(enum_cls: type[E], name: str, value: object) -> E:
    """Convert an int (or enum member) to *enum_cls*, rejecting unknown values."""
    number = require_int(name, value)
    try:
        return enum_cls(number)
    except ValueError:
        allowed = ", ".join(str(member.value) for member in enum_cls)
        raise ValueError(f"{name} must be one of {allowed}, got {number}") from None


@dataclass(frozen=True)
class ChartInput:
    """Calendar input for a Taiyi chart (clock time, UTC+8 by convention)."""

    year: int
    month: int
    day: int
    hour: int
    minute: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "year", require_int("year", self.year))
        object.__setattr__(self, "month", require_int("month", self.month, 1, 12))
        object.__setattr__(self, "day", require_int("day", self.day, 1, 31))
        object.__setattr__(self, "hour", require_int("hour", self.hour, 0, 23))
        object.__setattr__(self, "minute", require_int("minute", self.minute, 0, 59))
