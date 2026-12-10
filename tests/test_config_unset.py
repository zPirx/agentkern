"""AppConfig.unset removes a key from the merged view and the saved project file."""
import json


def test_unset_survives_a_reload(tmp_path, monkeypatch):
    from agentkern import config
    from agentkern.config import AppConfig
    monkeypatch.setitem(config._HOST_PATHS, "config_dir", str(tmp_path / "global"))
    cfg = AppConfig(tmp_path)
    cfg.settings["max_read_tokens"] = 30000
    cfg.save()
    cfg.unset("max_read_tokens")
    assert "max_read_tokens" not in cfg.settings
    assert "max_read_tokens" not in json.loads(cfg.project_cfg.config_file.read_text(encoding="utf-8"))
    assert "max_read_tokens" not in AppConfig(tmp_path).settings
