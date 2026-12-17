"""Boundary tests: input validation, day/year rollover, solar terms, CLI defaults.

Tests without a marker characterise current behaviour. Tests marked xfail
(strict) document known defects from the modification plan; they must be
un-marked when the defect is fixed.
"""

import datetime as dt

import pytest
import typer

from kintaiyi import cli, config, jieqi
from kintaiyi.kintaiyi import Taiyi

# ---------------------------------------------------------------- input validation


def test_leap_day_is_accepted():
    assert isinstance(Taiyi(2024, 2, 29, 12, 0).pan(0, 0), dict)


def test_non_leap_feb_29_is_rejected():
    with pytest.raises(ValueError):
        Taiyi(2023, 2, 29, 12, 0).pan(0, 0)


def test_year_zero_is_rejected():
    with pytest.raises(ValueError):
        Taiyi(0, 1, 1, 12, 0).pan(0, 0)


@pytest.mark.parametrize(
    "args",
    [(2026, 13, 1, 12, 0), (2026, 1, 32, 12, 0), (2026, 1, 1, 24, 0), (2026, 1, 1, 12, 60)],
    ids=["month", "day", "hour", "minute"],
)
def test_out_of_range_fields_are_rejected(args):
    with pytest.raises(ValueError):
        Taiyi(*args).pan(0, 0)


@pytest.mark.parametrize("year", ["2026", 2026.0], ids=["str", "float"])
def test_non_integer_year_is_rejected(year):
    with pytest.raises(ValueError):
        Taiyi(year, 1, 1, 12, 0).pan(0, 0)


def test_year_one_ce_is_accepted():
    assert isinstance(Taiyi(1, 1, 1, 12, 0).pan(0, 0), dict)


def test_bool_month_is_rejected():
    with pytest.raises(ValueError):
        Taiyi(2026, True, 1, 12, 0)


@pytest.mark.parametrize("ji_style, method", [(5, 0), (0, 4), (0, -1)], ids=["ji5", "method4", "method-1"])
def test_invalid_ji_style_or_method_raises_value_error(ji_style, method):
    with pytest.raises(ValueError):
        Taiyi(2026, 1, 1, 12, 0).pan(ji_style, method)


# ---------------------------------------------------------------- day rollover


@pytest.mark.parametrize(
    "day",
    [dt.date(2026, 1, 31), dt.date(2026, 2, 28), dt.date(2024, 2, 29), dt.date(2026, 12, 31)],
    ids=["jan-31", "feb-28", "leap-feb-29", "dec-31"],
)
def test_23h_uses_next_day_pillar(day):
    """Hours 23:xx take the next day's day pillar (晚子 convention), across month/year ends."""
    nxt = day + dt.timedelta(days=1)
    late = jieqi.gangzhi(day.year, day.month, day.day, 23, 30)
    early = jieqi.gangzhi(nxt.year, nxt.month, nxt.day, 0, 30)
    assert late[2] == early[2]


# ---------------------------------------------------------------- solar terms


def test_year_pillar_changes_at_lichun_instant():
    """立春 2026 is at 04:01:51 on 2026-02-04 (pan path: config.gangzhi)."""
    assert config.gangzhi(2026, 2, 3, 23, 0)[0] == "乙巳"
    assert config.gangzhi(2026, 2, 4, 4, 0)[0] == "乙巳"
    assert config.gangzhi(2026, 2, 4, 4, 2)[0] == "丙午"


def test_jieqi_module_month_pillar_switches_at_lichun():
    """Characterises jieqi.gangzhi, the precise-time month logic (not the pan path)."""
    assert jieqi.gangzhi(2026, 2, 4, 4, 0)[1] == "己丑"
    assert jieqi.gangzhi(2026, 2, 4, 4, 2)[1] == "庚寅"


@pytest.mark.xfail(
    strict=True,
    reason="config.gangzhi (pan path) month pillar is day-level, not 交節-precise (plan P1-13)",
)
def test_pan_path_month_pillar_switches_at_lichun():
    assert config.gangzhi(2026, 2, 4, 4, 0)[1] == "己丑"
    assert config.gangzhi(2026, 2, 4, 4, 2)[1] == "庚寅"


def test_winter_solstice_2026_date():
    assert jieqi.find_jieqi_date(2026, "冬至") == (2026, 12, 22)


# ---------------------------------------------------------------- CLI input resolution


def test_cli_missing_fields_are_rejected():
    with pytest.raises(typer.BadParameter, match="Missing date/time fields: month, day, hour, minute"):
        cli._parse_date_time(None, None, 2026, None, None, None, None)


def test_cli_date_option_conflicting_with_year_is_rejected():
    with pytest.raises(typer.BadParameter, match="--date cannot be combined"):
        cli._parse_date_time("2026-03-24", "12:30", 1999, None, None, None, None)


def test_cli_full_components_resolve_exactly():
    assert cli._parse_date_time(None, None, 2026, 3, 24, 12, 30) == (2026, 3, 24, 12, 30)
