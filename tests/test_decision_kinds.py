"""save_finding and delete_turns declare their decision kinds, so the curation matrix rows for them take effect."""
import pytest


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    monkeypatch.setenv("AGENTKERN_DB_PATH", str(tmp_path / "store.db"))
    return tmp_path


def _ctx(root, opts, asked):
    from agentkern.hooks import HookRegistry
    from agentkern.builtin_hooks import install_builtin_hooks
    hooks = HookRegistry()
    install_builtin_hooks(hooks, lambda msg: asked.append(msg) or False)
    return {"options": dict(opts, project_root=str(root)), "project_root": str(root), "session_id": "s",
            "hooks": hooks}


FIND = {"path": "a.py", "title": "t", "body": "b"}


def test_save_finding_follows_its_row(root):
    from agentkern.tool_registry import registry
    asked = []
    registry.execute("save_finding", FIND, _ctx(root, {}, asked))
    assert asked == []
    r = registry.execute("save_finding", FIND, _ctx(root, {"curation_matrix": {"save_finding": "confirm"}}, asked))
    assert len(asked) == 1 and "declined" in r.content
    r = registry.execute("save_finding", FIND, _ctx(root, {"curation_matrix": {"save_finding": "suggest"}}, asked))
    assert r.content.startswith("Confirmation required (suggest)") and len(asked) == 1


def test_delete_keeps_its_default_and_obeys_its_row(root):
    from agentkern.tool_registry import registry
    args = {"seqs": [1], "reason": "throwaway"}
    asked = []
    r = registry.execute("delete_turns", args, _ctx(root, {}, asked))
    assert "human-only" in r.content and asked == []
    r = registry.execute("delete_turns", args, _ctx(root, {"allow_agent_delete": True}, asked))
    assert len(asked) == 1 and "PERMANENTLY" in asked[0] and "declined" in r.content
    r = registry.execute("delete_turns", args,
                         _ctx(root, {"allow_agent_delete": True, "curation_matrix": {"delete": "suggest"}}, asked))
    assert r.content.startswith("Confirmation required (suggest)") and len(asked) == 1
