"""evict_context declares the evict kind: autonomous by default, and its matrix row can make it ask or refuse."""
import pytest


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    monkeypatch.setenv("AGENTKERN_DB_PATH", str(tmp_path / "store.db"))
    return tmp_path


def _ctx(root, matrix, asked):
    from agentkern.hooks import HookRegistry
    from agentkern.builtin_hooks import install_builtin_hooks
    hooks = HookRegistry()
    install_builtin_hooks(hooks, lambda msg: asked.append(msg) or False)
    return {"options": {"curation_matrix": matrix, "project_root": str(root)}, "project_root": str(root),
            "session_id": "s", "hooks": hooks}


ARGS = {"path": "a.py", "finding": "f", "rating": "discard", "reason": "done"}


def test_evict_default_runs_without_asking(root):
    from agentkern.tool_registry import registry
    asked = []
    r = registry.execute("evict_context", ARGS, _ctx(root, {}, asked))
    assert asked == [] and "Confirmation required" not in r.content and "declined" not in r.content


def test_evict_row_asks_or_refuses(root):
    from agentkern.tool_registry import registry
    asked = []
    r = registry.execute("evict_context", ARGS, _ctx(root, {"evict": "confirm"}, asked))
    assert len(asked) == 1 and "declined" in r.content
    r = registry.execute("evict_context", ARGS, _ctx(root, {"evict": "human-only"}, asked))
    assert r.content.startswith("Confirmation required (human-only)") and len(asked) == 1
