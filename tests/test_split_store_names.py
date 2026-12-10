"""The split store modules reach the functions they call: dropping skill spans, dropping a turn and staging a file
each do their work instead of failing on a name the split left behind - and no module names an undefined variable."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_drop_skill_spans_drops(monkeypatch):
    from agentkern import session_store, store_skills
    calls = []
    monkeypatch.setattr(session_store, "set_turn_status_range",
                        lambda eid, status, sid: calls.append((eid, status)) or (2, [eid]))
    assert store_skills.drop_skill_spans(["a", "b"], "s1") == (4, ["a", "b"])
    assert calls == [("a", "dropped"), ("b", "dropped")]


def test_drop_turns_drops(monkeypatch):
    from agentkern import session_store, store_cleanup
    monkeypatch.setattr(session_store, "set_turn_status_range", lambda eid, status, sid: (1, [eid]))
    assert store_cleanup.drop_turns("e1", "s1") == (1, ["e1"])


def test_a_staged_file_is_folded_out(monkeypatch):
    from agentkern import session_store, store_files
    folded = []
    monkeypatch.setattr(session_store, "save_turns", lambda turns, sid: None)
    monkeypatch.setattr(session_store, "mark_out_of_context", lambda ids, sid: folded.append(ids))
    store_files.stage_or_load_file("src/a.py", "x = 1", "s1", load=False, notify=True)
    assert len(folded) == 1 and len(folded[0]) == 2


def test_no_undefined_names():
    ruff = shutil.which("ruff")
    if ruff is None:
        pytest.skip("ruff is not installed")
    out = subprocess.run([ruff, "check", "--select", "F821", "--no-cache", "--output-format", "concise",
                          "--exclude", ".venv", "--exclude", "werk", "."], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout
