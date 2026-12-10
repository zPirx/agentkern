"""The token total reported after a fold counts thinking only where the send rules keep it."""
import pytest

from agentkern import ai_client
from agentkern.agent_types import AssistantMessage, UserMessage
from agentkern.compaction import estimate_tokens
from agentkern.harness.fake_server import FakeLlamaServer


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("AGENTKERN_OFFLINE", "1")


def _fold(options):
    msgs = []
    for i in range(40):
        msgs += [UserMessage(content=("question %d " % i) * 60),
                 AssistantMessage(content=("answer %d " % i) * 60, thinking=("reasoning %d " % i) * 80)]
    totals = []
    def emit(ev):
        if isinstance(ev.data, dict) and ev.data.get("type") == "usage":
            totals.append(ev.data["tokens"])
    with FakeLlamaServer() as fake:
        out = ai_client.compact_messages(msgs, fake.model_config, dict(options, context_window=16000,
                                         keep_recent_tokens=2000), "postfold", emit=emit)
    return totals, out


def test_stripped_thinking_is_not_counted_after_a_fold():
    opts = {"strip_thinking_from_history": True}
    totals, out = _fold(opts)
    assert len(totals) == 1
    assert totals[0] == sum(estimate_tokens(m, opts) for m in out)
    assert totals[0] < sum(estimate_tokens(m) for m in out)


def test_kept_thinking_is_counted_after_a_fold():
    totals, out = _fold({})
    assert totals[0] == sum(estimate_tokens(m) for m in out)
