"""Tests for immutable input models and enum parsing (plan P1-14, P2-4)."""

import dataclasses

import pytest

from kintaiyi.kintaiyi import Taiyi
from kintaiyi.models import ChartInput, JiStyle, TaiyiMethod, parse_enum


def test_chart_input_is_frozen():
    chart = ChartInput(2026, 4, 14, 12, 0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        chart.year = 1999


@pytest.mark.parametrize(
    "fields",
    [
        {"year": True},
        {"month": 2.0},
        {"day": "14"},
        {"hour": 24},
        {"minute": -1},
        {"month": 13},
    ],
)
def test_chart_input_rejects_invalid_fields(fields):
    base = {"year": 2026, "month": 4, "day": 14, "hour": 12, "minute": 0}
    with pytest.raises(ValueError):
        ChartInput(**{**base, **fields})


def test_taiyi_exposes_validated_chart_input():
    t = Taiyi(2026, 4, 14, 12, 0)
    assert t.input == ChartInput(2026, 4, 14, 12, 0)


def test_enum_values_are_plain_integers():
    assert JiStyle.MINUTE == 4
    assert TaiyiMethod.TAIYIJU == 3


@pytest.mark.parametrize("bad", [5, -1, True, "1", 1.0])
def test_parse_enum_rejects_invalid_ji_style(bad):
    with pytest.raises(ValueError):
        parse_enum(JiStyle, "ji_style", bad)


def test_pan_accepts_enum_members_and_plain_ints_identically():
    t = Taiyi(2026, 4, 14, 12, 0)
    assert t.pan(JiStyle.DAY, TaiyiMethod.JINGJING) == t.pan(2, 1)


def test_taiyi_life_rejects_unknown_sex():
    with pytest.raises(ValueError, match="sex must be"):
        Taiyi(2026, 4, 14, 12, 0).taiyi_life("male")
