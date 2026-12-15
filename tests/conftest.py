"""The tests import agentkern from src, which [tool.pytest.ini_options] pythonpath puts first."""
import os

# Every test runs on a throwaway engine root unless it sets its own, so none opens a store under the cwd.
import tempfile
os.environ["AGENTKERN_PROJECT_ROOT"] = tempfile.mkdtemp(prefix="agentkern-tests-")
