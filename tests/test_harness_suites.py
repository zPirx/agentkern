"""Every Python harness scenario and every eval suite arm runs headless on a scripted model and passes."""
import importlib
from pathlib import Path

import pytest

from agentkern.harness.eval import runner
from agentkern.harness.eval.record import config_hash, validate_record

# active_consult reaches its defer check only since the fold keyword fix; the defer is not honoured in band - w1-h1-g21.
KNOWN = {"active_consult": "an in-band defer_compaction is not honoured (w1-h1-g21)"}
SCENARIOS = [pytest.param(n, marks=pytest.mark.xfail(reason=KNOWN[n], strict=True)) if n in KNOWN else n
             for n in sorted(p.stem for p in (Path(__file__).resolve().parents[1] / "harness" / "scenarios").glob("*.py")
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
