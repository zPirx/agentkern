"""Every Python harness scenario and every eval suite arm runs headless on a scripted model and passes."""
import importlib
from pathlib import Path

import pytest

from agentkern.harness.eval import runner
from agentkern.harness.eval.record import config_hash, validate_record

KNOWN = {}  # a suite expected to fail, by name, with its reason
SCENARIO_DIR = Path(__file__).resolve().parents[1] / "src" / "agentkern" / "harness" / "scenarios"
SCENARIOS = [pytest.param(n, marks=pytest.mark.xfail(reason=KNOWN[n], strict=True)) if n in KNOWN else n
             for n in sorted(p.stem for p in SCENARIO_DIR.glob("*.py")
                             if p.name != "__init__.py")]
ARMS = [(m.__name__.rsplit(".", 1)[1], arm) for m in runner.discover() for arm in m.SUITE_META["arm_flags"]]


@pytest.fixture(autouse=True)
def _own_root(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    monkeypatch.chdir(tmp_path)


def test_the_sets_are_found():
    assert len(SCENARIOS) >= 6 and len(ARMS) >= 3


@pytest.mark.parametrize("name", SCENARIOS)
def test_python_scenario(name):
    result = importlib.import_module("agentkern.harness.scenarios." + name).run()
    assert result in (None, 0)


@pytest.mark.parametrize("name,arm", ARMS, ids=[n + "-" + str(a) for n, a in ARMS])
def test_eval_suite(name, arm):
    module = next(m for m in runner.discover() if m.__name__.endswith("." + name))
    record = module.run(arm=arm, k_index=0, model="scripted", config_hash=config_hash({"name": "scripted"}, {}))
    assert validate_record(record) == []
    assert record["pass"], [a for a in record["asserts"] if not a["pass"]]
