"""A full agent turn over a long history folds through the real loop, store and network code, keeping a raw tail."""
from agentkern.agent_types import AssistantMessage, CompactionMessage, UserMessage
from agentkern.harness.driver import HarnessRun
from agentkern.harness.fake_server import FakeLlamaServer


def test_a_long_history_folds_and_keeps_recent_turns_raw(monkeypatch):
    monkeypatch.setenv("AGENTKERN_OFFLINE", "1")
    seed = []
    for i in range(40):
        seed += [UserMessage(content=("question %d " % i) * 60), AssistantMessage(content=("answer %d " % i) * 60)]
    with FakeLlamaServer(turns=[[("text", "ok")]], n_ctx=16000, summary_title="Early questions") as fake:
        with HarnessRun(live=True, model_config=fake.model_config, seed_turns=seed,
                        options={"context_window": 16000, "keep_recent_tokens": 2000}) as h:
            h.run("next question")
            messages = list(h.loop.messages)
    folds = [i for i, m in enumerate(messages) if isinstance(m, CompactionMessage)]
    assert fake.summaries == 1 and fake.keep_from_asks == 1
    assert len(folds) == 1 and "Early questions" in messages[folds[0]].summary
    raw_after = [m for m in messages[folds[0] + 1:] if isinstance(m, (UserMessage, AssistantMessage))]
    assert len(raw_after) >= 2
    assert raw_after[-1].content == "ok"
