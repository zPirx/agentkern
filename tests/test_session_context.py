"""A turn's context names its session under both keys the engine reads, so nothing falls back to qt_session."""
from agentkern import agent_service


def test_run_passes_the_session_under_both_keys(monkeypatch):
    seen = {}

    class Loop:
        def __init__(self, model_config, options, ctx):
            seen.update(ctx)

        def __getattr__(self, name):
            raise RuntimeError("stop after the context is built")

    monkeypatch.setattr(agent_service, "AgentLoop", Loop)
    svc = agent_service.AgentService.__new__(agent_service.AgentService)
    for name in ("project", "model_config", "options", "hooks"):
        setattr(svc, name, None)
    try:
        svc.run("hi", session_id="chat-2", messages=[], on_messages_replaced=lambda m: None)
    except Exception:
        pass
    assert seen.get("session_id") == "chat-2" and seen.get("chat_session_id") == "chat-2"
