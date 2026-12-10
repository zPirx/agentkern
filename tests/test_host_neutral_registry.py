"""The engine registers no host's own tools and its tool texts name no host."""
import json

from agentkern.tool_registry import registry

HOSTS = ("rldeck", "craftwerk", "dev-center", "dev_center")


def test_the_rldeck_presets_tool_is_not_registered():
    assert registry.get_tool("read_project_presets") is None


def test_no_tool_schema_names_a_host():
    text = json.dumps(registry.get_schemas()).lower()
    assert [h for h in HOSTS if h in text] == []
