from dataclasses import dataclass

from app.common.models import Message, ToolCall


@dataclass
class AgentLoopContext:
    session_id: str
    messages: list[Message]
    tool_call: ToolCall | None = None
    resume_message: str | None = None
