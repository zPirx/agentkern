"""A user turn carries images: sent as data-URI parts, stored by reference, counted and named in summaries."""
import base64

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def _turn(tmp_path):
    from agentkern.agent_types import UserMessage, image_ref
    f = tmp_path / "shot.png"
    f.write_bytes(PNG)
    return UserMessage(content="what is this?", images=[image_ref(f)]), f


def test_a_turn_with_an_image_sends_parts(tmp_path):
    from agentkern.ai_client import convert_to_llm
    m, f = _turn(tmp_path)
    assert m.images[0]["mime"] == "image/png" and m.images[0]["name"] == "shot.png" and "sha256" in m.images[0]
    parts = convert_to_llm([m])[0]["content"]
    assert parts[0] == {"type": "text", "text": "what is this?"}
    assert parts[1]["image_url"]["url"] == "data:image/png;base64," + base64.b64encode(PNG).decode()
    f.unlink()
    assert convert_to_llm([m])[0]["content"][1] == {"type": "text", "text": "[image missing: shot.png]"}


def test_a_text_turn_stays_a_string():
    from agentkern.agent_types import UserMessage
    from agentkern.ai_client import convert_to_llm
    assert convert_to_llm([UserMessage(content="hi")])[0]["content"] == "hi"


def test_the_store_keeps_the_reference(tmp_path):
    from agentkern.session_store import _row_from_message
    from agentkern.store_db import _message_from_row
    m, _ = _turn(tmp_path)
    role, content, thinking, tcj, details = _row_from_message(m)
    assert "base64" not in (details or "")
    back = _message_from_row("t1", role, content, thinking, tcj, details)
    assert back.images == m.images and back.content == "what is this?"
    assert _message_from_row("t2", "user", "plain", None, None, None).images == []


def test_counted_and_named(tmp_path):
    from agentkern.agent_types import IMAGE_TOKENS_EACH, UserMessage
    from agentkern.compaction import _heuristic_tokens, estimate_tokens, serialize_conversation
    m, _ = _turn(tmp_path)
    plain = UserMessage(content=m.content)
    assert estimate_tokens(m) - estimate_tokens(plain) == IMAGE_TOKENS_EACH
    assert _heuristic_tokens(m) - _heuristic_tokens(plain) == IMAGE_TOKENS_EACH
    text = serialize_conversation([m])
    assert "[image: shot.png]" in text and "base64" not in text


def test_the_service_takes_images():
    import inspect
    from agentkern.agent_service import AgentService
    from agentkern.ai_client import AgentLoop
    assert "images" in inspect.signature(AgentService.run).parameters
    assert "images" in inspect.signature(AgentLoop.run).parameters
