"""agentkern logs through the sink a host registers, and its modules import with no host installed."""
import importlib
import pkgutil
import sys

import agentkern
from agentkern.log_sink import add_log_sink, host_log


def test_a_registered_sink_hears_the_line():
    heard = []
    add_log_sink(lambda channel, text: heard.append((channel, text)))
    host_log.append("System Log", "hello")
    assert ("System Log", "hello") in heard


def test_the_modules_import_without_craftwerk():
    names = [m.name for m in pkgutil.walk_packages(agentkern.__path__, "agentkern.")
             if ".tests" not in m.name and ".harness" not in m.name]
    for name in names:
        importlib.import_module(name)
    assert not [m for m in sys.modules if m.split(".")[0] == "craftwerk"]
