"""A whole agent loop sends a user turn with an image: the context line rides it as one more text part."""
import base64

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def test_append_text_takes_both_shapes():
    from agentkern.ai_client import append_text
    a = {"content": "x"}
    append_text(a, "!")
    b = {"content": [{"type": "text", "text": "x"}]}
    append_text(b, "!")
    assert a["content"] == "x!" and b["content"][-1] == {"type": "text", "text": "!"}


def test_a_loop_turn_with_an_image_reaches_the_model(tmp_path):
    from agentkern.agent_types import image_ref
    from agentkern.harness.driver import HarnessRun, ScriptedLLM
    f = tmp_path / "shot.png"
    f.write_bytes(PNG)
    seen = []

    class Capture(ScriptedLLM):
        def __call__(self, model_config, system_prompt, llm_messages, tools, options):
            seen.append(llm_messages)
            return super().__call__(model_config, system_prompt, llm_messages, tools, options)
    with HarnessRun(script=Capture([[("text", "a dot")]])) as h:
        h.run("what is this?", images=[image_ref(f)])
    assert seen, "the model was never called"
    user = [m for m in seen[0] if m["role"] == "user"][-1]
    kinds = [p["type"] for p in user["content"]]
    assert kinds[:2] == ["text", "image_url"] and all(k == "text" for k in kinds[2:])
