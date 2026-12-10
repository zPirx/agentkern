"""A hygiene_report names the tool-call ids it evicted and their tokens, so a host can show what left the context."""
from types import SimpleNamespace as NS

import agentkern.hygiene as hy


def _msgs(big):
    calls = [NS(id="c1", name="read_file"), NS(id="c2", name="context_manifest")]
    return [NS(role="assistant", content="", tool_calls=calls, tool_call_id=None),
            NS(role="tool", content=big, tool_calls=None, tool_call_id="c1"),
            NS(role="tool", content="tiny listing", tool_calls=None, tool_call_id="c2")]


def test_size_cap_reports_ids_and_tokens(monkeypatch):
    events = []
    monkeypatch.setattr(hy.ContextHygiene, "_evict", lambda self, cids, stub: len(cids))
    h = hy.ContextHygiene("s1", options={"result_cap_tokens": 50}, emit=events.append)
    assert h.cap_oversized_results(_msgs("word " * 400)) == 1
    d = events[0].data
    assert d["action"] == "size_cap" and d["evicted_tcids"] == ["c1"] and d["tokens"] > 50


def test_ephemeral_sweep_reports_ids_and_tokens(monkeypatch):
    events = []
    monkeypatch.setattr(hy.ContextHygiene, "_evict", lambda self, cids, stub: len(cids))
    h = hy.ContextHygiene("s1", emit=events.append)
    h.sweep_ephemeral_results(_msgs("x"))
    d = events[0].data
    assert d["action"] == "ephemeral_sweep" and d["evicted_tcids"] == ["c2"] and d["tokens"] > 0
