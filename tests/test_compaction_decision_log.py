"""The compaction check logs what it decided, so a deferred fold never reads as compacting."""
import logging

from agentkern.harness.scenarios import active_consult


def test_a_deferred_fold_logs_deferred_not_compacting(caplog, monkeypatch):
    monkeypatch.setenv("AGENTKERN_OFFLINE", "1")
    with caplog.at_level(logging.INFO):
        active_consult.run()
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("[COMPACT]")]
    decisions = [ln for ln in lines if ln.startswith("[COMPACT] decision:")]
    assert "[COMPACT] decision: deferred by the agent" in decisions
    assert not any("-> COMPACTING" in ln for ln in lines)
