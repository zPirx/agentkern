"""A deferred diff is stored with its texts, listed until resolved, and survives a new connection."""
import pytest


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTKERN_DB_PATH", str(tmp_path / "store.db"))
    from agentkern import session_store
    return session_store


def test_defer_list_resolve(store):
    a = store.defer_diff("src/a.py", "old a", "new a", "edit_file", session_id="s1")
    b = store.defer_diff("src/b.py", "old b", "new b", "write_file")
    rows = store.deferred_diffs()
    assert [r["event_id"] for r in rows] == [a, b]
    assert rows[0]["file_path"] == "src/a.py" and rows[0]["original"] == "old a"
    assert rows[0]["proposed"] == "new a" and rows[0]["tool"] == "edit_file" and rows[0]["session_id"] == "s1"
    store.resolve_deferred_diff(a, "applied")
    store.resolve_deferred_diff(b, "discarded")
    assert store.deferred_diffs() == []


def test_a_bad_status_is_refused(store):
    eid = store.defer_diff("x.py", "", "y", "edit_file")
    with pytest.raises(ValueError):
        store.resolve_deferred_diff(eid, "maybe")
    assert [r["event_id"] for r in store.deferred_diffs()] == [eid]
