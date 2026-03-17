from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    name: str
    args: dict[str, Any]
    id: str | None = None


@dataclass
class Message:
    role: str
    content: str | None
    name: str | None = None
    tool_calls: list[ToolCall] | None = None
    tool_call_id: str | None = None


@dataclass
class LLMResult:
    type: str
    content: str | None = None
    tool_call: ToolCall | None = None


@dataclass
class RuntimeEvent:
    event: str
    data: dict[str, Any] = field(default_factory=dict)
