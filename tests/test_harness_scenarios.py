"""Every JSON harness scenario runs headless on a scripted model and meets each of its expectations."""
from pathlib import Path

import pytest

from agentkern.harness.cli import run_scenario

KNOWN = {}  # a scenario expected to fail, by stem, with its reason
SCENARIO_DIR = Path(__file__).resolve().parents[1] / "src" / "agentkern" / "harness" / "scenarios"
SCENARIOS = [pytest.param(p, marks=pytest.mark.xfail(reason=KNOWN[p.stem], strict=True)) if p.stem in KNOWN else p
             for p in sorted(SCENARIO_DIR.glob("*.json"))]


def test_the_scenario_set_is_found():
    assert len(SCENARIOS) >= 5


@pytest.mark.parametrize("path", SCENARIOS, ids=lambda p: Path(p).stem)
def test_scenario_meets_its_expectations(path, tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    assert run_scenario(path) == 0
