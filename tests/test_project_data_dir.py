"""project_data_dir names the engine folder of a project; the old name dc_dir is gone."""
from agentkern import config
from agentkern.config import project_data_dir


def test_project_data_dir_is_the_agentkern_folder(tmp_path):
    assert project_data_dir(tmp_path) == tmp_path / ".agentkern"
    assert not (tmp_path / ".agentkern").exists()


def test_the_old_name_is_gone():
    assert not hasattr(config, "dc_dir")
