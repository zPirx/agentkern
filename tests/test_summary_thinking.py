"""A summary request carries the thinking switch its caller sets, and the summary keeps only the answer, never the reasoning."""
import inspect

import pytest

from agentkern import compaction, store_compaction
from agentkern.harness.fake_server import FakeLlamaServer


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("AGENTKERN_OFFLINE", "1")


@pytest.mark.parametrize("streamed", [False, True])
@pytest.mark.parametrize("thinking", [False, True])
def test_the_switch_reaches_the_server_and_reasoning_stays_out(thinking, streamed):
    deltas = []
    with FakeLlamaServer(summary_title="Span") as fake:
        body = compaction.summarize_with_llm(fake.model_config, "user: a", thinking=thinking,
                                             on_delta=deltas.append if streamed else None)
    assert fake.summary_thinking == [thinking]
    assert body.startswith("TITLE: Span")
    assert "weighing" not in body


def test_distill_defaults_to_no_thinking_and_takes_the_switch():
    param = inspect.signature(store_compaction.distill_span).parameters["thinking"]
    assert param.default is False
