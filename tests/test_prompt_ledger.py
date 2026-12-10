"""The prompt ledger keeps each send's cache reuse and names the context changes that came before it."""
import pytest


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    monkeypatch.delenv("AGENTKERN_DB_PATH", raising=False)
    from agentkern import session_store as s
    return s


def test_a_send_after_an_eviction_names_it(store):
    from agentkern.agent_types import ToolResultMessage
    from agentkern.store_files import evict_turns, restore_evicted
    from agentkern.store_ledger import prompt_ledger, record_prompt
    sid = "s"
    r = ToolResultMessage(tool_call_id="c1", content="bytes")
    store.save_turns([r], sid)
    record_prompt(sid, 1000, 0)
    record_prompt(sid, 1200, 1000)
    evict_turns([r.id], sid, stub="[evicted x]")
    record_prompt(sid, 900, 300)
    restore_evicted([r.id], sid)
    restore_evicted([r.id], sid)  # nothing to restore: no event
    assert record_prompt(sid, 0, 0) is None
    rows = prompt_ledger(sid)
    assert [(x["total"], x["cache"], x["processed"]) for x in rows] == [(1000, 0, 1000), (1200, 1000, 200),
                                                                         (900, 300, 600)]
    assert [x["causes"] for x in rows] == [[], [], ["context_evict"]]
    assert prompt_ledger(sid, limit=1)[0]["total"] == 900
    assert prompt_ledger("other") == []
