"""jail_roots: unset keeps writes in the sandbox folders, [] opens the whole project, a list opens those folders."""
import pytest


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    monkeypatch.setenv("AGENTKERN_DB_PATH", str(tmp_path / "store.db"))
    return tmp_path


def _write(root, path, jail_roots):
    from agentkern.tool_registry import registry
    ctx = {"options": {"sandbox_jail": True, "jail_roots": jail_roots, "project_root": str(root)},
           "project_root": str(root), "session_id": "s"}
    r = registry.execute("write_file", {"path": path, "content": "x = 1\n"}, ctx)
    return "refused" if r.is_error else "written"


@pytest.mark.parametrize("jail_roots, src, sandbox", [
    (None, "refused", "written"),
    ([], "written", "written"),
    (["src"], "written", "refused"),
])
def test_the_three_scopes(root, jail_roots, src, sandbox):
    assert _write(root, "src/a.py", jail_roots) == src
    assert _write(root, "test_agent/b.py", jail_roots) == sandbox


def test_policy_files_stay_refused_in_the_whole_project(root):
    assert _write(root, ".agentkern/agent.json", []) == "refused"
    assert _write(root, "skills/x/SKILL.md", []) == "refused"
