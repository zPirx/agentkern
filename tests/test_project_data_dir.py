"""project_data_dir names the engine folder of a project, and the old dc_dir name resolves the same folder."""
from agentkern.config import dc_dir, project_data_dir


def test_project_data_dir_is_the_agentkern_folder(tmp_path):
    assert project_data_dir(tmp_path) == tmp_path / ".agentkern"
    assert not (tmp_path / ".agentkern").exists()


def test_the_old_name_resolves_the_same_folder(tmp_path):
    (tmp_path / ".agentkern").mkdir()
    assert dc_dir(tmp_path) == project_data_dir(tmp_path)
