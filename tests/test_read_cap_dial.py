"""max_read_tokens is a dial: unset it reads half the window, and the old 20000 seed is cleared once."""
import json


def test_no_seed_and_the_cap_rule():
    from agentkern.config import PROJECT_DEFAULTS
    from agentkern.compaction import read_token_cap
    assert "max_read_tokens" not in PROJECT_DEFAULTS
    assert read_token_cap({}, 96000) == 48000 and read_token_cap({}, 16000) == 8000
    assert read_token_cap({"max_read_tokens": 30000}, 96000) == 30000
    assert read_token_cap({"max_read_tokens": None}, 1000) == 1000


def _project(tmp_path, saved):
    from agentkern.config import ProjectConfig
    pc = ProjectConfig(tmp_path)
    pc.config_file.parent.mkdir(parents=True, exist_ok=True)
    pc.config_file.write_text(json.dumps(saved), encoding="utf-8")
    return ProjectConfig(tmp_path)


def test_the_old_seed_is_cleared_once(tmp_path):
    pc = _project(tmp_path, {"max_read_tokens": 20000})
    assert "max_read_tokens" not in pc.settings and pc.settings["max_read_tokens_seed_cleared"] is True
    pc.settings["max_read_tokens"] = 20000
    pc.save()
    from agentkern.config import ProjectConfig
    assert ProjectConfig(tmp_path).settings["max_read_tokens"] == 20000


def test_a_chosen_value_stays(tmp_path):
    assert _project(tmp_path, {"max_read_tokens": 30000}).settings["max_read_tokens"] == 30000
