import json
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from app.common.agent_context import AgentLoopContext
from app.common.models import Message, RuntimeEvent, ToolCall
from app.services.storage_paths import APPROVALS_DIR


class ApprovalService:
    def __init__(self, event_bus) -> None:
        self.event_bus = event_bus
        self._suspended: dict[str, AgentLoopContext] = {}

    async def suspend(self, context: AgentLoopContext) -> str:
        approval_id = str(uuid4())
        self._suspended[approval_id] = context
        await self._persist(approval_id, context)
        await self.event_bus.publish(
            context.session_id,
            RuntimeEvent(
                "tool.approval_required",
                {
                    "approval_id": approval_id,
                    "tool": context.tool_call.name if context.tool_call else "",
                    "args": context.tool_call.args if context.tool_call else {},
                },
            ),
        )
        return approval_id

    async def resume(self, approval_id: str) -> AgentLoopContext | None:
        context = self._suspended.pop(approval_id, None)
        if context is None:
            context = await self._load(approval_id)
        if context is not None:
            await self._cleanup(approval_id)
        return context

    async def _persist(self, approval_id: str, context: AgentLoopContext) -> None:
        path = APPROVALS_DIR / f"{approval_id}.json"
        payload = {
            "session_id": context.session_id,
            "messages": [asdict(m) for m in context.messages],
            "tool_call": asdict(context.tool_call) if context.tool_call else None,
            "resume_message": context.resume_message,
        }
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    async def _load(self, approval_id: str) -> AgentLoopContext | None:
        path = APPROVALS_DIR / f"{approval_id}.json"
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        
        messages = []
        for m in payload["messages"]:
            msg = Message(
                role=m["role"], 
                content=m.get("content"), 
                name=m.get("name"),
                tool_call_id=m.get("tool_call_id")
            )
            if m.get("tool_calls"):
                msg.tool_calls = [
                    ToolCall(id=tc.get("id"), name=tc["name"], args=tc["args"]) 
                    for tc in m["tool_calls"]
                ]
            messages.append(msg)

        tool_call_data = payload.get("tool_call")
        tool_obj = None
        if tool_call_data:
             tool_obj = ToolCall(
                name=tool_call_data["name"], 
                args=tool_call_data["args"],
                id=tool_call_data.get("id")
            )
            
        context = AgentLoopContext(
            session_id=payload["session_id"],
            messages=messages,
            tool_call=tool_obj,
            resume_message=payload.get("resume_message"),
        )
        return context

    async def _cleanup(self, approval_id: str) -> None:
        path = APPROVALS_DIR / f"{approval_id}.json"
        if path.exists():
            path.unlink()
