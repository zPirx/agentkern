"""A host can keep its context presets and excludes.txt outside .agentkern; with none set they stay there."""
from agentkern import config, scanner
from agentkern.ai_client import _load_context_list


def test_without_a_host_both_stay_in_agentkern(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "_HOST_PATHS", {"context_dir": None, "excludes_dir": None})
    context_dir, excludes_file = config.host_paths(tmp_path)
    assert context_dir == tmp_path / ".agentkern" / "context"
    assert excludes_file == tmp_path / ".agentkern" / "excludes.txt"


def test_a_host_folder_resolves_per_project_root(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "_HOST_PATHS", {"context_dir": None, "excludes_dir": None})
    config.set_host_paths(context_dir=".craftwerk/context", excludes_dir=".craftwerk")
    presets = tmp_path / ".craftwerk" / "context"
    presets.mkdir(parents=True)
    (presets / "p.json").write_text('{"name": "p", "files": ["a"]}')
    (tmp_path / ".craftwerk" / "excludes.txt").write_text("only_this\n")
    monkeypatch.setenv("AGENTKERN_PROJECT_ROOT", str(tmp_path))
    assert [p["name"] for p in _load_context_list(tmp_path)] == ["p"]
    assert scanner.get_excludes() == ["only_this"]
    project = config.ProjectConfig(tmp_path)
    assert project.context_dir == tmp_path.resolve() / ".craftwerk" / "context"
    assert project.excludes_file == tmp_path.resolve() / ".craftwerk" / "excludes.txt"
    assert not (tmp_path / ".agentkern" / "excludes.txt").exists()


def test_a_host_keeps_its_settings_and_scripts(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "_HOST_PATHS", dict.fromkeys(config._HOST_PATHS))
    home = tmp_path / "home"
    config.set_host_paths(settings_file=".host/host_settings.json", config_dir=str(home), scripts_dir=".host/scripts")
    assert config.user_dir() == home
    assert config.GlobalConfig().config_file == home / "settings.json"
    project = config.ProjectConfig(tmp_path)
    assert project.config_file == tmp_path.resolve() / ".host" / "host_settings.json"
    assert project.scripts_dir == tmp_path.resolve() / ".host" / "scripts"
    assert not (tmp_path / ".agentkern" / "scripts").exists()


def test_with_no_host_the_defaults_stay(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "_HOST_PATHS", dict.fromkeys(config._HOST_PATHS))
    assert config.user_dir().name == "agentkern"
    project = config.ProjectConfig(tmp_path)
    assert project.config_file == tmp_path.resolve() / ".agentkern" / "agentkern_settings.json"
    assert project.scripts_dir == tmp_path.resolve() / ".agentkern" / "scripts"
