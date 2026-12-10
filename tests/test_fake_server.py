"""The fake llama.cpp server drives the engine's real network code: a streamed turn, the window, a summary and a fold."""
import pytest

from agentkern import ai_client, compaction
from agentkern.agent_types import AssistantMessage, CompactionMessage, UserMessage
from agentkern.harness.fake_server import FakeLlamaServer


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("AGENTKERN_OFFLINE", "1")


def test_a_streamed_turn_arrives_as_engine_events():
    turn = [("thinking", "hmm"), ("text", "hello"),
            ("tool_start", {"id": "t1", "name": "read_file", "index": 0}),
            ("tool_arg", {"index": 0, "chunk": '{"path": "a.txt"}'})]
    with FakeLlamaServer(turns=[turn]) as fake:
        events = list(ai_client.stream_llama(fake.model_config, "sys", [{"role": "user", "content": "hi"}], [], {}))
    kinds = [e[0] for e in events]
    assert ("thinking", "hmm") in events and ("text", "hello") in events
    assert ("tool_start", {"id": "t1", "name": "read_file", "index": 0}) in events
    assert ("tool_arg", {"chunk": '{"path": "a.txt"}', "index": 0}) in events
    assert kinds[-1] == "end"


def test_the_window_comes_from_props():
    with FakeLlamaServer(n_ctx=12345) as fake:
        assert compaction.resolve_server_window(fake.model_config) == 12345


def test_a_summary_request_gets_the_fixed_title():
    with FakeLlamaServer(summary_title="Two turns") as fake:
        text = compaction.summarize_with_llm(fake.model_config, "user: a\nassistant: b")
        streamed = []
        compaction.summarize_with_llm(fake.model_config, "user: a", on_delta=streamed.append)
    assert text.startswith("TITLE: Two turns")
    assert "".join(streamed).startswith("TITLE: Two turns")
    assert fake.summaries == 2


def test_compaction_folds_against_the_fake_server():
    msgs = []
    for i in range(40):
        msgs += [UserMessage(content=("question %d " % i) * 60), AssistantMessage(content=("answer %d " % i) * 60)]
    with FakeLlamaServer(summary_title="Early turns") as fake:
        out = ai_client.compact_messages(msgs, fake.model_config,
                                         {"context_window": 16000, "keep_recent_tokens": 2000}, "fake-fold")
    folds = [m for m in out if isinstance(m, CompactionMessage)]
    assert fake.summaries == 1
    assert len(folds) == 1 and "Early turns" in folds[0].summary
    assert len(out) < len(msgs)
