"""coverage_diagnostics names the loss itself: a folded turn that no standing summary covers."""
import importlib
import tempfile

import pytest


@pytest.fixture()
def store(monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", tempfile.mkdtemp())
    from agentkern import session_store as s
    importlib.reload(s)
    return s


def _seqs(store, sid):
    c = store.connect()
    try:
        return [r[0] for r in c.execute(
            "SELECT e.seq FROM chat_turns t JOIN events e ON e.id=t.event_id WHERE e.session_id=? ORDER BY e.seq",
            (sid,))]
    finally:
        c.close()


def test_a_folded_turn_outside_every_summary_is_uncovered(store):
    from agentkern.agent_types import CompactionMessage, UserMessage
    sid = "cov"
    msgs = [UserMessage(content="turn %d" % i) for i in range(4)]
    store.save_turns(msgs, sid)
    s = _seqs(store, sid)
    summ = CompactionMessage(summary="first two", covers_from_seq=s[0], covers_to_seq=s[1])
    store.save_compaction_summary(summ, s[0], s[1], sid, level=1, supersedes=None)
    store.mark_out_of_context([m.id for m in store.load_folded_range(sid, s[0], s[1])], sid)
    assert store.coverage_diagnostics(sid)["uncovered"] == []
    store.mark_out_of_context([msgs[2].id], sid)
    assert store.coverage_diagnostics(sid)["uncovered"] == [s[2]]
