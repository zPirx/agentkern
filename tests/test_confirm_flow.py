"""A matrix confirm asks the user through the host's callback; a flagged shell command's prompt never leaks into the
next tool call; a host with no confirm callback keeps the gate's message."""
import pytest


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    monkeypatch.setenv("AGENTKERN_DB_PATH", str(tmp_path / "store.db"))
    (tmp_path / "a.txt").write_text("hello")
    return tmp_path


def _ctx(root, answer, asked, ui=True):
    from agentkern.hooks import HookRegistry
    from agentkern.builtin_hooks import install_builtin_hooks
    hooks = HookRegistry()
    cb = (lambda msg: asked.append(msg) or answer) if ui else None
    install_builtin_hooks(hooks, cb, review_callback=(None if ui else (lambda *a: None)))
    return {"options": {"curation_matrix": {"supersede": "confirm"}, "project_root": str(root)},
            "project_root": str(root), "session_id": "s", "hooks": hooks}


def test_matrix_confirm_asks_the_user(root):
    from agentkern.tool_registry import registry
    asked = []
    r = registry.execute("apply_supersede", {"eids": ["x"]}, _ctx(root, False, asked))
    assert "declined" in r.content and len(asked) == 1 and "curation matrix" in asked[0]
    asked.clear()
    r = registry.execute("apply_supersede", {"eids": ["x"]}, _ctx(root, True, asked))
    assert len(asked) == 1 and "FACT set" in r.content


def test_a_shell_prompt_does_not_leak(root):
    from agentkern.tool_registry import registry
    asked = []
    ctx = _ctx(root, False, asked)
    r = registry.execute("execute_bash", {"command": "sudo true"}, ctx)
    assert "declined" in r.content and len(asked) == 1
    assert "_force_confirmation" not in ctx
    registry.execute("read_file", {"path": "a.txt"}, ctx)
    assert len(asked) == 1


def test_no_confirm_ui_keeps_the_message(root):
    from agentkern.tool_registry import registry
    asked = []
    r = registry.execute("apply_supersede", {"eids": ["x"]}, _ctx(root, True, asked, ui=False))
    assert r.content.startswith("Confirmation required (confirm)") and asked == []
