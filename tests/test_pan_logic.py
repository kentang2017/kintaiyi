"""Regression tests for PR 6 (plan P1-5 to P1-8) in pan-logic helpers."""

import pytest

from kintaiyi import config
from kintaiyi.kintaiyi import Taiyi


def test_flybird_wl_passes_accumulated_number_not_method(monkeypatch):
    seen = []

    def spy(value):
        seen.append(value)
        return 1

    monkeypatch.setattr(config, "flybird", spy)
    t = Taiyi(2026, 4, 14, 12, 0)
    expected = t.accnum(0, 2)
    t.flybird_wl(0, 2)
    assert seen == [expected]


def _char_with_wuxing(element):
    return next(c for c in "甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥" if config.Ganzhiwuxing(c) == element)


def test_wc_n_sj_reports_main_guan_when_hour_matches_skyeyes(monkeypatch):
    t = Taiyi(2026, 4, 14, 12, 0)
    hour_gz = config.gangzhi(2026, 4, 14, 12, 0)[3]
    hguan = config.multi_key_dict_get(config.nayin_wuxing, hour_gz)
    same = _char_with_wuxing(hguan)
    monkeypatch.setattr(t, "skyeyes", lambda *a: same)
    monkeypatch.setattr(t, "sf", lambda *a: same)
    monkeypatch.setattr(t, "home_general", lambda *a: 0)
    monkeypatch.setattr(t, "ty", lambda *a: 0)
    assert t.wc_n_sj(0, 0).startswith("主關")


@pytest.mark.parametrize(
    "tier, chariots, per_chariot_armour, per_chariot_foot",
    [("天子", 10000, 30, 72), ("諸侯", 1000, 30, 72), ("大夫", 100, 30, 72)],
)
def test_chushi_luedi_scales_with_chariot_count(tier, chariots, per_chariot_armour, per_chariot_foot):
    row = config.chushi_luedi()[tier]
    assert row["乘"] == chariots
    assert row["甲士"] == chariots * per_chariot_armour
    assert row["步卒"] == chariots * per_chariot_foot


@pytest.mark.parametrize("home_cal, away_cal, expect_hidden", [(11, 5, True), (12, 5, False), (5, 21, True)])
def test_qibing_hidden_ambush_depends_on_raw_calc_number(home_cal, away_cal, expect_hidden):
    result = config.qibing_fubing(0, "子", "午", home_cal, away_cal)
    assert ("伏形" in result) is expect_hidden


def test_junguo_message_states_missing_triad_means_not_recommended():
    assert config.junguo_jinxiang(12, "子")["斷語"] == "算未具三才，不可舉"
    assert config.junguo_jinxiang(16, "亥")["斷語"] == "三才算具且亥卯未三合年，宜舉賢良"


@pytest.mark.parametrize(
    "three_doors, five_gens, harmonious, expected_message",
    [
        ("三門具。", "五將發。", True, "算和門具將發，百事可為"),
        ("三門具。", "不發。", False, "算和而門不具，或門具而算不和，當以消息推之"),
        ("門不具。", "五將發。", True, None),
    ],
    ids=["doors-and-harmony", "doors-without-harmony", "doors-missing"],
)
def test_shiji_zhanshi_door_and_calc_messages(three_doors, five_gens, harmonious, expected_message):
    home_cal, away_cal = (2, 4) if harmonious else (2, 3)
    result = config.shiji_zhanshi(
        1,
        "子",
        "",
        three_doors,
        five_gens,
        home_cal,
        away_cal,
    )
    messages = result["諸事"]
    if expected_message is None:
        assert not any("算" in m for m in messages)
    else:
        assert expected_message in messages
