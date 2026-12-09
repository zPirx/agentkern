"""A host passes one prompt line and its own skills folder; with neither set the prompt and catalog stay as they were."""
import pytest

from agentkern import ai_client, config, file_tools, skills

SKILL = "---\nname: {n}\ndescription: {d}\n---\nbody\n"
LINE = "You run inside Testhost."


def _unset(monkeypatch):
    monkeypatch.setattr(config, "_HOST", {"prompt": None, "skills_dir": None})


def test_prompt_line_follows_core_and_unset_changes_nothing(tmp_path, monkeypatch):
    _unset(monkeypatch)
    before = ai_client._build_system({}, tmp_path)
    config.set_host_prompt(LINE)
    after = ai_client._build_system({}, tmp_path)
    assert LINE not in before
    assert after.replace("\n\n" + LINE, "", 1) == before


def test_host_skills_join_and_a_project_skill_overrides(tmp_path, monkeypatch):
    _unset(monkeypatch)
    host = tmp_path / "host" / "skills"
    for n in ("only-host", "shared"):
        (host / n).mkdir(parents=True)
        (host / n / "SKILL.md").write_text(SKILL.format(n=n, d="host " + n))
    proj = tmp_path / "proj"
    (proj / ".agentkern" / "skills" / "shared").mkdir(parents=True)
    (proj / ".agentkern" / "skills" / "shared" / "SKILL.md").write_text(SKILL.format(n="shared", d="project"))
    before = {s.name for s in skills.discover_skills(proj)}
    config.set_host_skills(str(host))
    catalog = {s.name: s for s in skills.discover_skills(proj)}
    body = (host / "only-host" / "SKILL.md").resolve()
    assert set(catalog) - before == {"only-host"}
    assert catalog["only-host"].source == "host" and catalog["only-host"].relative_path == str(body)
    assert catalog["shared"].source == "project"
    assert file_tools._jail(str(body), project_root=proj, allow_app_skills=True) == body
    with pytest.raises(ValueError):
        file_tools._jail(str(body), project_root=proj)
