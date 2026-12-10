"""undo_fold puts a fold's turns back in context, returns the summaries a rollup superseded, and leaves every row."""
import pytest


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    monkeypatch.delenv("AGENTKERN_DB_PATH", raising=False)
    from agentkern import session_store as s
    c = s.connect(); c.close()
    return s


def _seqs(store, msgs):
    c = store.connect()
    try:
        return [c.execute("SELECT seq FROM events WHERE id=?", (m.id,)).fetchone()[0] for m in msgs]
    finally:
        c.close()


def _shape(msgs):
    return [getattr(m, "summary", None) or getattr(m, "content", "") for m in msgs]


def test_undo_a_fold_and_a_rollup(store):
    from agentkern.agent_types import UserMessage, AssistantMessage, CompactionMessage
    from agentkern.store_compaction import load_active_context, supersede_summaries, undo_fold
    sid = "qt_session"
    turns = [UserMessage(content="u1"), AssistantMessage(content="a1"),
             UserMessage(content="u2"), AssistantMessage(content="a2"), UserMessage(content="u3")]
    store.save_turns(turns, sid)
    s1, s2, s3, s4, s5 = _seqs(store, turns)
    store.mark_out_of_context([turns[0].id, turns[1].id], sid)
    store.save_compaction_summary(CompactionMessage(summary="S1", id="s1"), s1, s2, sid, level=1)
    store.mark_out_of_context([turns[2].id, turns[3].id], sid)
    supersede_summaries(["s1"], sid)
    store.save_compaction_summary(CompactionMessage(summary="S2", id="s2"), s1, s4, sid, level=1, supersedes=["s1"])
    assert _shape(load_active_context(sid)) == ["S2", "u3"]
    assert undo_fold(sid, s1, s4) == {"summary": "s2", "turns": 2, "summaries": 1}
    assert _shape(load_active_context(sid)) == ["S1", "u2", "a2", "u3"]
    assert undo_fold(sid, s1, s2) == {"summary": "s1", "turns": 2, "summaries": 0}
    assert _shape(load_active_context(sid)) == ["u1", "a1", "u2", "a2", "u3"]
    assert undo_fold(sid, s1, s2) == {}
    c = store.connect()
    try:
        assert c.execute("SELECT COUNT(*) FROM summaries").fetchone()[0] == 2
        assert c.execute("SELECT COUNT(*) FROM events WHERE type='fold_undone'").fetchone()[0] == 2
    finally:
        c.close()
