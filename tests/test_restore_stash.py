"""A restore names its stash, and popping that stash brings the edits back or keeps it when git refuses."""
import subprocess

import pytest

from agentkern import git_tools


def _git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@example.invalid")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "f.txt").write_text("a\\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-qm", "a")
    first = _git(tmp_path, "rev-parse", "HEAD")
    (tmp_path / "f.txt").write_text("b\\n")
    _git(tmp_path, "commit", "-qam", "b")
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    return tmp_path, first


def test_restore_names_its_stash_and_the_pop_brings_the_edits_back(repo):
    root, first = repo
    (root / "note.txt").write_text("my edit\\n")
    out = git_tools.restore_to_sha(first)
    assert out["ok"] and out["stashed"] and out["stash"]
    assert not (root / "note.txt").exists()
    popped = git_tools._pop_restore_stash(out["stash"])
    assert popped["ok"], popped
    assert (root / "note.txt").read_text() == "my edit\\n"
    assert _git(root, "stash", "list") == ""


def test_a_refused_pop_keeps_the_stash(repo):
    root, first = repo
    (root / "f.txt").write_text("edited\\n")
    out = git_tools.restore_to_sha(first)
    popped = git_tools._pop_restore_stash(out["stash"])
    assert not popped["ok"]
    assert out["stash"] in _git(root, "stash", "list", "--format=%H")


def test_an_unknown_stash_is_refused(repo):
    assert not git_tools._pop_restore_stash("0" * 40)["ok"]
