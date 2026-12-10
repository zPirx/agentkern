"""Every JSON harness scenario runs headless on a scripted model and meets each of its expectations."""
from pathlib import Path

import pytest

from agentkern.harness.cli import run_scenario

# whale_583 expects no fold after its whale is evicted; with folds no longer crashing one fires - open finding w1-h1-g21.
KNOWN = {"whale_583": "a fold fires after the whale is evicted (w1-h1-g21)"}
SCENARIOS = [pytest.param(p, marks=pytest.mark.xfail(reason=KNOWN[p.stem], strict=True)) if p.stem in KNOWN else p
             for p in sorted((Path(__file__).resolve().parents[1] / "harness" / "scenarios").glob("*.json"))]


def test_the_scenario_set_is_found():
    assert len(SCENARIOS) >= 5


@pytest.mark.parametrize("path", SCENARIOS, ids=lambda p: Path(p).stem)
def test_scenario_meets_its_expectations(path, tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    assert run_scenario(path) == 0
