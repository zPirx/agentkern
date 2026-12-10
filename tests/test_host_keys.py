"""A host declares its own settings keys: a global key routes to the global file and is seeded; the engine's
keys cannot be redefined."""
import pytest


def test_register_host_keys(tmp_path, monkeypatch):
    from agentkern import config as C
    name = "zz_host_probe_color"
    monkeypatch.setitem(C._REGISTRY, "zz_placeholder", C.Key(1))  # restores the registry after the test
    C._REGISTRY.pop("zz_placeholder")
    try:
        C.register_host_keys({name: C.Key("#123456", group="theme")})
        assert name in C.GLOBAL_KEYS and C.GLOBAL_DEFAULTS[name] == "#123456"
        assert C.key_default(name) == "#123456" and name in C.keys_in_group("theme")
        C.register_host_keys({name: C.Key("#123456", group="theme")})  # same Key: a no-op
        with pytest.raises(ValueError):
            C.register_host_keys({name: C.Key("#000000", group="theme")})
        with pytest.raises(ValueError):
            C.register_host_keys({"font_unlinked": C.Key(0)})
        with pytest.raises(TypeError):
            C.register_host_keys({"zz_other": 5})
    finally:
        C._REGISTRY.pop(name, None)
        C.GLOBAL_KEYS.discard(name)
        C.GLOBAL_DEFAULTS.pop(name, None)


def test_host_owned_element_keys_left_the_engine():
    from agentkern import config as C
    assert not C.keys_in_group("element")
