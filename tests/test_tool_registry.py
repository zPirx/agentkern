"""list_context lists the open project's presets from the folder host_paths names, and says where it looked."""
import json

from agentkern import config
from agentkern.tool_registry import ListContextTool


def test_list_context_reads_the_project_presets(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "_HOST_PATHS", dict.fromkeys(config._HOST_PATHS))
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    presets = tmp_path / ".agentkern" / "context"
    presets.mkdir(parents=True)
    (presets / "p.json").write_text('{"name": "p", "files": ["a"]}')
    out = ListContextTool().execute(None, {}).content
    assert [p["name"] for p in json.loads(out)] == ["p"]


def test_no_presets_names_the_host_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "_HOST_PATHS", dict.fromkeys(config._HOST_PATHS))
    config.set_host_paths(context_dir=".host/context")
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    out = ListContextTool().execute(None, {}).content
    assert out == "No presets found. Check the " + str(tmp_path.resolve() / ".host" / "context") + " folder."
