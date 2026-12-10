"""A skill's engine keys read from the metadata map of the Agent Skills format, and from the older top level."""
from pathlib import Path

from agentkern import skills


def _skill(tmp_path, front):
    d = tmp_path / "s-one"
    d.mkdir()
    (d / "SKILL.md").write_text("---\nname: s-one\ndescription: test skill.\n" + front + "---\nbody\n")
    return skills._load_skill_file(d / "SKILL.md", "project", tmp_path)


def test_metadata_carries_the_engine_keys(tmp_path):
    s = _skill(tmp_path, 'license: MIT\nmetadata:\n  requires_confirmation: "true"\n  write_authority: shell\n'
                         '  thinking: "off"\n  version: "2"\n')
    assert (s.requires_confirmation, s.write_authority, s.thinking) == (True, "shell", "off")
    assert s.raw_frontmatter["metadata"]["version"] == "2" and s.warnings == []


def test_the_top_level_form_still_reads_and_wins(tmp_path):
    s = _skill(tmp_path, "write_authority: write\nmetadata:\n  write_authority: shell\n")
    assert s.write_authority == "write"


def test_every_bundled_skill_is_in_the_spec_form():
    for f in sorted((Path(skills.__file__).parent / "skills").glob("*/SKILL.md")):
        meta, _ = skills._parse_frontmatter(f.read_text())
        assert set(meta) - set(skills.ENGINE_KEYS) <= set(skills.SPEC_KEYS), f
        assert "write_authority" in meta["metadata"], f


def test_an_install_stamps_authored_by_into_metadata(tmp_path, monkeypatch):
    from agentkern import config
    monkeypatch.setattr(config, "project_data_dir", lambda root: tmp_path / ".agentkern")
    src = tmp_path / ".agentkern" / "pending_skills" / "s-two"
    src.mkdir(parents=True)
    (src / "SKILL.md").write_text('---\nname: s-two\ndescription: x.\nmetadata:\n  thinking: "off"\n---\nb\n')
    dst = skills.install_pending_skill(tmp_path, "s-two")
    meta, _ = skills._parse_frontmatter((dst / "SKILL.md").read_text())
    assert meta["authored_by"] == "agent" and meta["metadata"] == {"authored_by": "agent", "thinking": "off"}
