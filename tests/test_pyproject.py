"""pyproject.toml keeps every [project] key in [project]; a table opened in its middle captures the keys after it."""
import tomllib
from pathlib import Path

DATA = tomllib.loads((Path(__file__).resolve().parent.parent / "pyproject.toml").read_text())


def test_classifiers_sit_under_project():
    assert "classifiers" in DATA["project"]
    assert all("::" in c for c in DATA["project"]["classifiers"])


def test_every_optional_dependency_is_a_requirement():
    groups = DATA["project"].get("optional-dependencies", {})
    assert set(groups) == {"dev"}
    for reqs in groups.values():
        assert all("::" not in r for r in reqs)
