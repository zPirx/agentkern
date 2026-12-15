"""agentkern keeps its data under its own names: .agentkern in a project, its platform config folder per user."""
from pathlib import Path

from agentkern.config import project_data_dir, user_dir

ROOT = Path(__file__).resolve().parents[1] / "src" / "agentkern"
OLD = (".craft" + "werk", "CRAFT" + "WERK_", "Dev Cen" + "ter")


def test_a_project_keeps_its_data_in_agentkern(tmp_path):
    assert project_data_dir(tmp_path) == tmp_path / ".agentkern"


def test_the_user_folder_is_named_agentkern():
    assert user_dir().name == "agentkern"


def test_no_old_name_is_left():
    paths = [p for p in ROOT.rglob("*.py") if not any(
        part.startswith(".") or part in ("tests", "werk") for part in p.relative_to(ROOT).parts[:-1])]
    paths += list(ROOT.glob("prompts/*.md"))
    left = [str(p.relative_to(ROOT)) for p in paths for old in OLD if old in p.read_text(encoding="utf-8")]
    assert left == []
