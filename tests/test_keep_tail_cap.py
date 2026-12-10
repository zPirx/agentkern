"""The raw tail a fold keeps never exceeds half the window, so a keep setting larger than the window cannot stop every fold."""
from agentkern import ai_client
from agentkern.agent_types import AssistantMessage, CompactionMessage, UserMessage
from agentkern.compaction import keep_tail_tokens
from agentkern.harness.fake_server import FakeLlamaServer


def test_the_cap_is_half_the_window():
    assert keep_tail_tokens(20000, 16000) == 8000
    assert keep_tail_tokens(20000, 96000) == 20000
    assert keep_tail_tokens(500, 1000) == 500


def test_a_keep_setting_over_the_window_still_folds(monkeypatch):
    monkeypatch.setenv("AGENTKERN_OFFLINE", "1")
    msgs = []
    for i in range(40):
        msgs += [UserMessage(content=("question %d " % i) * 60), AssistantMessage(content=("answer %d " % i) * 60)]
    with FakeLlamaServer(n_ctx=16000) as fake:
        out = ai_client.compact_messages(msgs, fake.model_config, {"context_window": 16000}, "keep-cap",
                                         keep_recent_tokens=20000)
    assert fake.summaries == 1
    assert any(isinstance(m, CompactionMessage) for m in out)
