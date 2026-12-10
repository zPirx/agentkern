"""A settings file keeps only values that differ from their defaults; the thinking budget reaches the request."""
import json


def test_files_keep_only_non_default_values(tmp_path, monkeypatch):
    from agentkern import config
    from agentkern.config import AppConfig, GLOBAL_DEFAULTS, PROJECT_DEFAULTS
    monkeypatch.setitem(config._HOST_PATHS, "config_dir", str(tmp_path / "global"))
    cfg = AppConfig(tmp_path / "project")
    gkey, gdef = next((k, v) for k, v in GLOBAL_DEFAULTS.items() if isinstance(v, int) and not isinstance(v, bool))
    cfg.settings[gkey] = gdef + 1
    cfg.settings["some_project_value"] = "x"
    cfg.save()
    g = json.loads(cfg.global_cfg.config_file.read_text(encoding="utf-8"))
    p = json.loads(cfg.project_cfg.config_file.read_text(encoding="utf-8"))
    assert g[gkey] == gdef + 1 and p["some_project_value"] == "x"
    assert not [k for k in g if k in GLOBAL_DEFAULTS and g[k] == GLOBAL_DEFAULTS[k]]
    assert not [k for k in p if k in PROJECT_DEFAULTS and p[k] == PROJECT_DEFAULTS[k]]
    cfg.settings[gkey] = gdef
    cfg.save()
    assert gkey not in json.loads(cfg.global_cfg.config_file.read_text(encoding="utf-8"))
    assert AppConfig(tmp_path / "project").settings[gkey] == gdef


def test_the_old_slider_key_is_retired():
    from agentkern.config import GLOBAL_DEFAULTS, _retired_in
    assert "think_budget_slider" not in GLOBAL_DEFAULTS
    assert _retired_in({"think_budget_slider": 4342}) == {"think_budget_slider"}


def _sent(monkeypatch, options):
    from agentkern import ai_client
    seen = {}

    class R:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def raise_for_status(self):
            pass

        def iter_lines(self):
            return iter(())

    def post(url, json=None, **kw):
        seen.update(json)
        return R()
    monkeypatch.setattr(ai_client.requests, "post", post)
    list(ai_client.stream_llama({"host": "h", "port": 1}, "s", [{"role": "user", "content": "u"}], [], options))
    return seen


def test_the_thinking_budget_is_sent_when_set(monkeypatch):
    assert _sent(monkeypatch, {"thinking_budget_tokens": 3000})["thinking_budget_tokens"] == 3000
    assert "thinking_budget_tokens" not in _sent(monkeypatch, {})
    assert "thinking_budget_tokens" not in _sent(monkeypatch, {"thinking_budget_tokens": 3000,
                                                                "enable_thinking": False})
