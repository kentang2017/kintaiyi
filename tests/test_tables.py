"""Table and structure tests for the PR 5 data fixes (plan P1-1 to P1-4).

Strict xfail tests document data defects that need a source decision before
they can be fixed; un-mark them when the data is corrected.
"""

import ast
from pathlib import Path

import pytest

from kintaiyi import config
from kintaiyi.kintaiyi import Taiyi

CONFIG_PATH = Path(config.__file__)


def test_king_wen_order_is_unique_and_indexed_by_gua_number():
    names = config._KING_WEN_64
    assert len(names) == 64
    assert len(set(names)) == 64
    assert names.index("乾") == 0
    assert names.index("小畜") == 8
    assert names.index("同人") == 12
    assert names.index("未濟") == 63


def test_gua_symbols_match_their_names():
    for number, name in enumerate(config._KING_WEN_64, start=1):
        symbol = config.gua[number]
        assert symbol[:-1] == name, f"gua {number}: {symbol!r} does not match {name!r}"


def test_nayin_covers_all_sixty_jiazi():
    elements = {config.multi_key_dict_get(config.nayin_wuxing, gz) for gz in config.jiazi()}
    assert elements <= set("金木水火土")
    assert None not in elements


def test_lunar_date_d_returns_documented_keys():
    assert set(config.lunar_date_d(2026, 4, 14)) == {"年", "月", "日"}


def test_liunian_zhigua_resolves_a_real_gua_name():
    for year in range(0, 130):
        assert config.liunian_zhigua(year)["直卦"] in config._KING_WEN_64


def test_tongyun_gua_symbol_matches_gua_name():
    for year in range(0, 200):
        result = config.tongyun_rugua(year)
        assert result["卦符"].startswith(result["卦"]), year


def test_taiyi_year_chin_returns_a_star_name():
    assert Taiyi(2026, 4, 14, 12, 0).year_chin() in config.su


@pytest.mark.xfail(strict=True, reason="_CHENG_XINGSHA has no 寅午戌 group (plan P1-4); needs source confirmation")
def test_cheng_xingsha_has_all_four_triads():
    assert {"申子辰", "亥卯未", "寅午戌", "巳酉丑"} <= set(config._CHENG_XINGSHA)


@pytest.mark.xfail(strict=True, reason="_TONGYUN_YUN_DEF lists 遇, which is not a gua name (plan P1-4)")
def test_tongyun_yun_names_are_all_gua_names():
    for _yun, _total, guas, _durations in config._TONGYUN_YUN_DEF:
        for gua_name in guas:
            assert gua_name in config._KING_WEN_64, gua_name


@pytest.mark.xfail(strict=True, reason="_WX_REL literal repeats keys, so earlier values are silently overwritten (plan P1-4)")
def test_wx_rel_has_no_duplicate_keys():
    tree = ast.parse(CONFIG_PATH.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "_WX_REL" for t in node.targets):
            keys = [
                tuple(elt.value for elt in k.elts)
                for k in node.value.keys
            ]
            assert len(keys) == len(set(keys))
            return
    pytest.fail("_WX_REL literal not found")
