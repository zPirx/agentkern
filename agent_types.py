import hashlib
import mimetypes
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Union, List, Optional
from uuid import uuid4

# A token estimate for one image until the server reports the turn: a Qwen3-VL projector spends about one token per
# 32x32 pixels, so 1024 covers roughly a 1000x1000 image.
IMAGE_TOKENS_EACH = 1024


def image_ref(path) -> dict:
    """The reference a user turn keeps for one image file: path, name, mime and sha256 - never its bytes."""
    p = Path(path)
    mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    return {"path": str(p), "name": p.name, "mime": mime, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}

@dataclass
class ToolCall:
    id: str
    name: str
    args: dict[str, Any] = field(default_factory=dict)
    _raw_args: str = field(default="", repr=False)
    index: int = 0

@dataclass
class UserMessage:
    role: Literal["user"] = "user"
    content: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    images: list = field(default_factory=list)  # image_ref dicts; sent as image parts, stored in the turn's details

@dataclass
class AssistantMessage:
    role: Literal["assistant"] = "assistant"
    content: str = ""
    thinking: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid4()))

@dataclass
class ToolResultMessage:
    role: Literal["tool_result"] = "tool_result"
    tool_call_id: str = ""
    content: str = ""
    is_error: bool = False
    details: str | None = None  # Shown in UI, but stripped from LLM context
    id: str = field(default_factory=lambda: str(uuid4()))

@dataclass
class CompactionMessage:
    role: Literal["compaction"] = "compaction"
    summary: str = ""
    first_kept_entry_id: str = ""
    read_files: list[str] = field(default_factory=list)
    modified_files: list[str] = field(default_factory=list)
    covers_from_seq: Optional[int] = None
    covers_to_seq: Optional[int] = None
    level: int = 1
    id: str = field(default_factory=lambda: str(uuid4()))

# The union of all internal app-domain messages
AgentMessage = Union[UserMessage, AssistantMessage, ToolResultMessage, CompactionMessage]

@dataclass
class AgentEvent:
    type: str
    data: Any = None


