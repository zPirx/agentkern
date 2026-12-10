"""llama.cpp sends usage in a final chunk with an empty choices list; the stream still reports it."""
from agentkern import ai_client
from agentkern.harness.fake_server import FakeLlamaServer


def test_the_usage_chunk_reaches_the_engine(monkeypatch):
    monkeypatch.setenv("AGENTKERN_OFFLINE", "1")
    with FakeLlamaServer(turns=[[("text", "hello there")]]) as fake:
        events = list(ai_client.stream_llama(fake.model_config, "sys", [{"role": "user", "content": "hi"}], [], {}))
    usage = [d for k, d in events if k == "usage"]
    assert len(usage) == 1
    assert usage[0]["total_tokens"] > usage[0]["output_tokens"] > 0
