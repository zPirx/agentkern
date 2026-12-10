"""The scanner skips any Python virtualenv by its pyvenv.cfg marker and reads the excludes of the root it scans."""
from pathlib import Path

from agentkern import scanner
from agentkern.config import host_paths


def _touch(root, rel, text="x"):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def test_a_virtualenv_is_skipped_whatever_its_name(tmp_path):
    _touch(tmp_path, "src/app.py")
    for venv in (".venv", "venv", "my-env"):
        _touch(tmp_path, venv + "/pyvenv.cfg", "home = /usr/bin")
        _touch(tmp_path, venv + "/lib/python3/site-packages/pkg/mod.py")
    files = [str(p) for p in scanner.scan_files(root=tmp_path)]
    assert "src/app.py" in files
    assert not [f for f in files if "site-packages" in f or f.endswith("pyvenv.cfg")]


def test_an_unfiltered_scan_still_sees_the_virtualenv(tmp_path):
    _touch(tmp_path, ".venv/pyvenv.cfg")
    assert Path(".venv/pyvenv.cfg") in scanner.scan_files(apply_excludes=False, root=tmp_path)


def test_the_excludes_come_from_the_scanned_root(tmp_path, monkeypatch):
    other = tmp_path / "other"
    proj = tmp_path / "proj"
    _touch(proj, "keep.py")
    _touch(proj, "skipme/a.py")
    ex = host_paths(proj)[1]
    ex.parent.mkdir(parents=True, exist_ok=True)
    ex.write_text("skipme\n")
    other.mkdir()
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(other))
    files = scanner.scan_files(root=proj)
    assert Path("keep.py") in files
    assert Path("skipme/a.py") not in files
