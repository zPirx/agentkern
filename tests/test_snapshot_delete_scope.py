"""A snapshot spans the turns of its own session only: it blocks their delete and no other session's."""
import importlib
import tempfile

import pytest


@pytest.fixture()
def store(monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", tempfile.mkdtemp())
    from agentkern import session_store as s
    importlib.reload(s)
    return s


def _max_seq(store):
    c = store.connect()
    try:
        return c.execute("SELECT MAX(seq) FROM events").fetchone()[0]
    finally:
        c.close()


def test_a_snapshot_blocks_its_own_session_only(store):
    from agentkern.agent_types import UserMessage
    from agentkern.store_cleanup import delete_turns
    mine, other = UserMessage(content="kept by a snapshot"), UserMessage(content="another chat")
    store.save_turns([mine], "a")
    store.save_turns([other], "b")
    store.create_snapshot("a", "shot", _max_seq(store), "", "")
    n, why = delete_turns(mine.id, "a")
    assert n == 0 and "snapshot" in why
    assert delete_turns(other.id, "b") == (1, None)
