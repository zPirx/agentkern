"""Every engine module reaches the project data folder by project_data_dir; no module names dc_dir."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_no_module_but_config_names_dc_dir_as_a_function():
    offenders = []
    for path in sorted(ROOT.glob("*.py")):
        if path.name == "config.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "agentkern.config":
                offenders += [path.name for a in node.names if a.name == "dc_dir"]
            if isinstance(node, ast.Attribute) and node.attr == "dc_dir" and isinstance(node.value, ast.Call):
                offenders.append(path.name)
    assert offenders == []
