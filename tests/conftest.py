"""The tests load this repository as the package agentkern, whatever its folder is called."""
import os
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if "agentkern" not in sys.modules and not os.environ.get("AGENTKERN_TEST_INSTALLED"):
    spec = importlib.util.spec_from_file_location(
        "agentkern", ROOT / "__init__.py", submodule_search_locations=[str(ROOT)])
    module = importlib.util.module_from_spec(spec)
    sys.modules["agentkern"] = module
    spec.loader.exec_module(module)

# Every test runs on a throwaway engine root unless it sets its own, so none opens a store under the cwd.
import tempfile
os.environ["AGENTKERN_PROJECT_ROOT"] = tempfile.mkdtemp(prefix="agentkern-tests-")
