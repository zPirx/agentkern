"""A fake llama.cpp server for tests: the engine's real network code runs against it, with no model and no GPU.

The reply shapes follow a recording of llama-server b9910 (2026-12-10): /props carries
default_generation_settings.n_ctx, a stream ends in a usage chunk whose choices list is empty, and
tool calls stream as an id and name first, then argument pieces.

Chat turns use the ScriptedLLM event format of harness/driver.py:
    [("thinking", "..."), ("text", "..."), ("tool_start", {"id", "name", "index"}), ("tool_arg", {"index", "chunk"})]
A request whose last user message opens with SUMMARY_PROMPT gets a summary instead of a scripted turn.
"""
import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# The opening of compaction.summarize_with_llm's prompt; a request carrying it is a fold, not a chat turn.
SUMMARY_PROMPT = "Summarize the following conversation history."
# The opening of compaction's pre-fold question; the engine expects one line, KEEP-FROM: <index> or KEEP-FROM: NONE.
KEEP_FROM_PROMPT = "These conversation turns are about to be folded into a summary"
MODEL_ID = "fake-llama"


def _tokens(text):
    """A stand-in count: one token per four characters, at least one for any text."""
    return max(1, (len(text) + 3) // 4) if text else 0


def _prompt_text(body):
    parts = []
    for m in body.get("messages") or []:
        c = m.get("content")
        parts.append(c if isinstance(c, str) else json.dumps(c))
    return "\n".join(parts)


class FakeLlamaServer:
    """Serve scripted chat turns and fixed summaries on 127.0.0.1; use as a context manager."""

    def __init__(self, turns=None, n_ctx=8192, summary_title="Scripted fold", summary_body="the folded turns"):
        self.turns = list(turns or [])
        self.n_ctx = n_ctx
        self.summary_title = summary_title
        self.summary_body = summary_body
        self.requests = []  # (method, path, body) in arrival order
        self.summaries = 0
        self.keep_from_reply = "KEEP-FROM: NONE"
        self.keep_from_asks = 0
        self.summary_thinking = []  # the enable_thinking switch of each summary request, in order
        self._lock = threading.Lock()
        self._httpd = None
        self._thread = None

    # --- lifecycle ---
    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc):
        self.stop()

    def start(self):
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                server._record("GET", self.path, None)
                server._get(self)

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b""
                try:
                    body = json.loads(raw or b"{}")
                except ValueError:
                    body = {}
                server._record("POST", self.path, body)
                server._post(self, body)

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._httpd.daemon_threads = True
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None

    @property
    def host(self):
        return "127.0.0.1"

    @property
    def port(self):
        return self._httpd.server_address[1]

    @property
    def model_config(self):
        """The host and port keys the engine reads from a model config."""
        return {"host": self.host, "port": self.port}

    # --- requests ---
    def _record(self, method, path, body):
        with self._lock:
            self.requests.append((method, path, body))

    def chat_requests(self):
        return [b for m, p, b in self.requests if p.startswith("/v1/chat/completions")]

    def _json(self, h, obj, code=200):
        data = json.dumps(obj).encode()
        h.send_response(code)
        h.send_header("Content-Type", "application/json")
        h.send_header("Content-Length", str(len(data)))
        h.end_headers()
        h.wfile.write(data)

    def _get(self, h):
        path = h.path.split("?")[0]
        if path == "/props":
            self._json(h, {"default_generation_settings": {"n_ctx": self.n_ctx}, "model_alias": MODEL_ID,
                           "total_slots": 1, "modalities": {"vision": False, "audio": False}})
        elif path == "/health":
            self._json(h, {"status": "ok"})
        elif path in ("/v1/models", "/models"):
            self._json(h, {"object": "list", "models": [{"name": MODEL_ID, "model": MODEL_ID}],
                           "data": [{"id": MODEL_ID, "object": "model", "owned_by": "llamacpp",
                                     "meta": {"n_ctx": self.n_ctx}}]})
        else:
            self._json(h, {"error": {"code": 404, "message": "File Not Found"}}, 404)

    def _post(self, h, body):
        path = h.path.split("?")[0]
        if path == "/tokenize":
            self._json(h, {"tokens": list(range(_tokens(body.get("content") or "")))})
        elif path in ("/v1/chat/completions", "/chat/completions"):
            self._chat(h, body)
        else:
            self._json(h, {"error": {"code": 404, "message": "File Not Found"}}, 404)

    def _next_events(self, body):
        msgs = body.get("messages") or []
        last = msgs[-1].get("content") if msgs else ""
        if isinstance(last, str) and last.startswith(SUMMARY_PROMPT):
            with self._lock:
                self.summaries += 1
                self.summary_thinking.append(bool(((body.get("chat_template_kwargs") or {}).get("enable_thinking"))))
            reply = [("text", "TITLE: " + self.summary_title + "\n" + self.summary_body)]
            return ([("thinking", "weighing the turns")] if self.summary_thinking[-1] else []) + reply
        if isinstance(last, str) and last.startswith(KEEP_FROM_PROMPT):
            with self._lock:
                self.keep_from_asks += 1
            return [("text", self.keep_from_reply)]
        with self._lock:
            return self.turns.pop(0) if self.turns else [("text", "[fake server: no turns left]")]

    def _chat(self, h, body):
        events = self._next_events(body)
        prompt_n = _tokens(_prompt_text(body))
        out_text = "".join(e[1] for e in events if e[0] in ("text", "thinking"))
        usage = {"completion_tokens": _tokens(out_text), "prompt_tokens": prompt_n,
                 "total_tokens": prompt_n + _tokens(out_text), "prompt_tokens_details": {"cached_tokens": 0}}
        cid = "chatcmpl-" + uuid.uuid4().hex[:24]
        base = {"created": int(time.time()), "id": cid, "model": MODEL_ID, "object": "chat.completion.chunk"}
        if not body.get("stream"):
            content = "".join(e[1] for e in events if e[0] == "text")
            reasoning = "".join(e[1] for e in events if e[0] == "thinking")
            msg = {"role": "assistant", "content": content}
            if reasoning:
                msg["reasoning_content"] = reasoning
            self._json(h, dict(base, object="chat.completion", usage=usage,
                               choices=[{"finish_reason": "stop", "index": 0, "message": msg}]))
            return
        h.send_response(200)
        h.send_header("Content-Type", "text/event-stream")
        h.end_headers()

        def send(obj):
            h.wfile.write(b"data: " + json.dumps(obj).encode() + b"\n\n")
            h.wfile.flush()

        def chunk(delta, finish=None):
            return dict(base, choices=[{"finish_reason": finish, "index": 0, "delta": delta}])

        first = chunk({"role": "assistant", "content": None})
        if body.get("return_progress"):
            first["prompt_progress"] = {"total": prompt_n, "cache": 0, "processed": prompt_n, "time_ms": 1}
        send(first)
        has_tools = False
        for etype, edata in events:
            if etype == "text":
                send(chunk({"content": edata}))
            elif etype == "thinking":
                send(chunk({"reasoning_content": edata}))
            elif etype == "tool_start":
                has_tools = True
                send(chunk({"tool_calls": [{"index": edata.get("index", 0), "id": edata.get("id", ""),
                                            "type": "function",
                                            "function": {"name": edata["name"], "arguments": ""}}]}))
            elif etype == "tool_arg":
                send(chunk({"tool_calls": [{"index": edata.get("index", 0),
                                            "function": {"arguments": edata.get("chunk", "")}}]}))
        send(chunk({}, "tool_calls" if has_tools else "stop"))
        if (body.get("stream_options") or {}).get("include_usage"):
            send(dict(base, choices=[], usage=usage))
        h.wfile.write(b"data: [DONE]\n\n")
        h.wfile.flush()
