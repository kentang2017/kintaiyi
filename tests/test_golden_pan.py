import json
from pathlib import Path

import pytest

from tests.golden_cases import LIFE_CASES, PAN_CASES, build

SNAPSHOT_PATH = Path(__file__).parent / "golden" / "pan_snapshots.json"


@pytest.fixture(scope="module")
def snapshot() -> dict:
    return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def current() -> dict:
    return build()


def _diff_keys(expected: dict, actual: dict) -> list[str]:
    keys = set(expected) | set(actual)
    return sorted(k for k in keys if expected.get(k) != actual.get(k))


@pytest.mark.parametrize("name", [name for name, *_ in PAN_CASES])
def test_pan_matches_golden(snapshot, current, name):
    expected = snapshot["pan"][name]["result"]
    actual = current["pan"][name]["result"]
    diff = _diff_keys(expected, actual)
    assert not diff, f"{name}: output changed for keys {diff}; review and regenerate if intended"


@pytest.mark.parametrize("name", [name for name, *_ in LIFE_CASES])
def test_life_matches_golden(snapshot, current, name):
    expected = snapshot["life"][name]["result"]
    actual = current["life"][name]["result"]
    diff = _diff_keys(expected, actual)
    assert not diff, f"{name}: output changed for keys {diff}; review and regenerate if intended"


def test_bce_year_error_is_locked(snapshot, current):
    assert current["errors"] == snapshot["errors"]
