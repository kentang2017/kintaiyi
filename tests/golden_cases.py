"""Golden-case definitions and regeneration for pan()/taiyi_life() snapshots.

Regenerate (only after an intentional, reviewed output change):
    python -m tests.golden_cases > tests/golden/pan_snapshots.json
"""

import datetime as _dt
import json
import sys
from contextlib import contextmanager

from kintaiyi import config, mingfa
from kintaiyi.kintaiyi import Taiyi

# Life output depends on "today" (age and query year); pin it for reproducible snapshots.
FROZEN_TODAY = _dt.date(2026, 12, 16)

PAN_CASES = [
    ("ji0_year_1990_method0", (1990, 5, 15, 8, 30), 0, 0),
    ("ji0_year_2000_leap_method1", (2000, 2, 29, 12, 0), 0, 1),
    ("ji1_month_2026_method2", (2026, 4, 14, 12, 0), 1, 2),
    ("ji1_month_2024_leap_method3", (2024, 2, 29, 6, 0), 1, 3),
    ("ji2_day_2026_eve_method0", (2026, 12, 31, 23, 0), 2, 0),
    ("ji2_day_1999_summer_solstice_method1", (1999, 6, 21, 15, 0), 2, 1),
    ("ji3_hour_1900_2330_method0", (1900, 1, 1, 23, 30), 3, 0),
    ("ji3_hour_2026_0030_method2", (2026, 1, 1, 0, 30), 3, 2),
    ("ji4_minute_2026_2359_method0", (2026, 12, 31, 23, 59), 4, 0),
    ("ji4_minute_1985_noon_method3", (1985, 12, 21, 12, 0), 4, 3),
]

LIFE_CASES = [
    ("life_male_1990", (1990, 5, 15, 8, 30), "男"),
    ("life_female_1990", (1990, 5, 15, 8, 30), "女"),
]


def _canon(value):
    return json.loads(json.dumps(value, sort_keys=True, ensure_ascii=False))


class _FrozenDate(_dt.date):
    @classmethod
    def today(cls):
        return FROZEN_TODAY


class _FrozenDatetimeModule:
    date = _FrozenDate

    def __getattr__(self, name):
        return getattr(_dt, name)


@contextmanager
def frozen_today():
    saved = (mingfa.date, config.datetime)
    mingfa.date = _FrozenDate
    config.datetime = _FrozenDatetimeModule()
    try:
        yield
    finally:
        mingfa.date, config.datetime = saved


def build() -> dict:
    out: dict = {"pan": {}, "life": {}, "errors": {}}
    with frozen_today():
        for name, (y, m, d, h, mi), ji, am in PAN_CASES:
            out["pan"][name] = {
                "input": {"date": [y, m, d, h, mi], "ji_style": ji, "taiyi_acumyear": am},
                "result": _canon(Taiyi(y, m, d, h, mi).pan(ji, am)),
            }
        for name, (y, m, d, h, mi), sex in LIFE_CASES:
            out["life"][name] = {
                "input": {"date": [y, m, d, h, mi], "sex": sex},
                "result": _canon(Taiyi(y, m, d, h, mi).taiyi_life(sex)),
            }
    try:
        Taiyi(-221, 6, 1, 12, 0).pan(0, 0)
        out["errors"]["bce_221_pan"] = "no error"
    except ValueError as exc:
        out["errors"]["bce_221_pan"] = {"type": "ValueError", "message": str(exc)}
    return out


if __name__ == "__main__":
    json.dump(build(), sys.stdout, sort_keys=True, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")
