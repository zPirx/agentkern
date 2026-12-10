"""compaction_trigger: a host percent of the window, else the window less its reserve capped at 85%."""
from agentkern.compaction import compaction_trigger


def test_default_and_percent():
    assert compaction_trigger(96000) == 81600
    assert compaction_trigger(96000, 70) == 67200
    assert compaction_trigger(96000, 0) == compaction_trigger(96000, 150) == 81600
    assert compaction_trigger(1000, 10) == 1000
    assert compaction_trigger(0) == compaction_trigger(8192)


def test_the_check_uses_it():
    import inspect
    from agentkern import ai_client
    src = inspect.getsource(ai_client)
    assert "compaction_trigger_pct" in src and "int(_hard * 0.85)" not in src
