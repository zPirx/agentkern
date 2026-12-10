"""as_of assembles the context as it stood at a seq: raw turns before their fold, a summary before its rollup,
and today's context at the newest seq."""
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


def test_as_of_walks_back_through_folds(store):
    from agentkern.agent_types import UserMessage, AssistantMessage, CompactionMessage
    from agentkern.store_compaction import assemble_with_attribution, supersede_summaries
    sid = "qt_session"
    first = [UserMessage(content="u1"), AssistantMessage(content="a1"),
             UserMessage(content="u2"), AssistantMessage(content="a2")]
    store.save_turns(first, sid)
    s1, s2, s3, s4 = _seqs(store, first)
    store.mark_out_of_context([first[0].id, first[1].id], sid)
    fold1 = store.save_compaction_summary(CompactionMessage(summary="S1", id="s1"), s1, s2, sid, level=1)
    more = [UserMessage(content="u3"), AssistantMessage(content="a3")]
    store.save_turns(more, sid)
    store.mark_out_of_context([first[2].id, first[3].id], sid)
    supersede_summaries(["s1"], sid)
    fold2 = store.save_compaction_summary(CompactionMessage(summary="S2", id="s2"), s1, s4, sid, level=1,
                                          supersedes=["s1"])
    now = _shape(assemble_with_attribution(sid)[0])
    assert now == ["S2", "u3", "a3"]
    assert _shape(assemble_with_attribution(sid, as_of=fold2)[0]) == now
    assert _shape(assemble_with_attribution(sid, as_of=fold2 - 1)[0]) == ["S1", "u2", "a2", "u3", "a3"]
    assert _shape(assemble_with_attribution(sid, as_of=fold1 - 1)[0]) == ["u1", "a1", "u2", "a2"]
    assert _shape(assemble_with_attribution(sid, as_of=s2)[0]) == ["u1", "a1"]


def test_without_as_of_nothing_changes(store):
    from agentkern.agent_types import UserMessage, CompactionMessage
    from agentkern.store_compaction import assemble_with_attribution, load_active_context
    sid = "qt_session"
    raw = [UserMessage(content="x"), UserMessage(content="y")]
    store.save_turns(raw, sid)
    a, b = _seqs(store, raw)
    store.mark_out_of_context([raw[0].id], sid)
    store.save_compaction_summary(CompactionMessage(summary="SX", id="sx"), a, a, sid, level=1)
    assert _shape(load_active_context(sid)) == _shape(assemble_with_attribution(sid)[0]) == ["SX", "y"]
