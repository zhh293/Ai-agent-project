import asyncio
import json
from pathlib import Path
from uuid import uuid4

from app.common.models import Message, ToolCall
from app.services.long_term_memory_service import LongTermMemoryService
from app.services.storage_paths import SESSIONS_DIR


class MemoryService:
    def __init__(self) -> None:
        self.long_term_memory = LongTermMemoryService()
        self._locks: dict[str, asyncio.Lock] = {}

    async def ensure_session(self, session_id: str | None) -> str:
        if session_id is None:
            session_id = str(uuid4())
        path = self._session_path(session_id)
        if not path.exists():
            payload = {"session_id": session_id, "messages": [], "memory": {}, "settings": {}}
            self._write_json(path, payload)
        return session_id

    async def load_session(self, session_id: str) -> dict:
        await self.ensure_session(session_id)
        path = self._session_path(session_id)
        payload = json.loads(path.read_text(encoding="utf-8"))
        if self._repair_session(payload):
            self._atomic_write(path, payload)
        return payload

    async def append_message(self, session_id: str, message: Message) -> None:
        async with self._lock(session_id):
            payload = await self.load_session(session_id)
            tool_call_id = message.tool_call_id
            if message.role == "tool" and not tool_call_id:
                for item in reversed(payload.get("messages", [])):
                    tool_calls = item.get("tool_calls") or []
                    if tool_calls:
                        tool_call_id = tool_calls[-1].get("id")
                        if tool_call_id:
                            break
            msg_dict = {
                "role": message.role, 
                "content": message.content, 
                "name": message.name
            }
            if message.tool_calls:
                fixed_calls = []
                for tc in message.tool_calls:
                    tc_id = tc.id or f"call_{uuid4().hex[:24]}"
                    fixed_calls.append({"id": tc_id, "name": tc.name, "args": tc.args})
                msg_dict["tool_calls"] = fixed_calls
            if tool_call_id:
                msg_dict["tool_call_id"] = tool_call_id
                
            payload["messages"].append(msg_dict)
            self.long_term_memory.maybe_archive(payload, max_messages=12, max_chars=12000)
            self._atomic_write(self._session_path(session_id), payload)

    async def get_context(
        self, session_id: str, max_messages: int = 12, max_chars: int = 12000
    ) -> list[Message]:
        session = await self.load_session(session_id)
        raw_messages = session["messages"]
        messages: list[Message] = []
        for item in raw_messages:
            content = item.get("content")
            msg = Message(
                role=item["role"],
                content=content,
                name=item.get("name"),
                tool_call_id=item.get("tool_call_id"),
            )
            if item.get("tool_calls"):
                msg.tool_calls = [
                    ToolCall(id=tc.get("id"), name=tc["name"], args=tc["args"])
                    for tc in item["tool_calls"]
                ]
            messages.append(msg)

        selected: list[Message] = []
        included_tool_ids: set[str] = set()
        total_chars = 0
        i = len(messages) - 1
        while i >= 0:
            if len(selected) >= max_messages:
                break
            msg = messages[i]
            content_len = len(msg.content) if msg.content else 0

            if msg.role == "tool":
                if not msg.tool_call_id or i == 0:
                    i -= 1
                    continue
                prev = messages[i - 1]
                if (
                    prev.role != "assistant"
                    or not prev.tool_calls
                    or msg.tool_call_id not in {tc.id for tc in prev.tool_calls if tc.id}
                ):
                    i -= 1
                    continue
                prev_len = len(prev.content) if prev.content else 0
                if len(selected) + 2 > max_messages:
                    break
                if total_chars + content_len + prev_len > max_chars:
                    break
                selected.append(msg)
                selected.append(prev)
                total_chars += content_len + prev_len
                included_tool_ids.add(msg.tool_call_id)
                i -= 2
                continue

            if msg.role == "assistant" and msg.tool_calls:
                tool_ids = {tc.id for tc in msg.tool_calls if tc.id}
                if not tool_ids or not tool_ids.issubset(included_tool_ids):
                    i -= 1
                    continue

            if total_chars + content_len > max_chars:
                break
            selected.append(msg)
            total_chars += content_len
            i -= 1

        return list(reversed(selected))

    async def retrieve_memories(self, session_id: str, query: str) -> list[Message]:
        session = await self.load_session(session_id)
        return self.long_term_memory.retrieve(session, query)

    def _session_path(self, session_id: str) -> Path:
        return SESSIONS_DIR / f"{session_id}.json"

    def _write_json(self, path: Path, data: dict) -> None:
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def _atomic_write(self, path: Path, data: dict) -> None:
        temp_path = path.with_suffix(".tmp")
        temp_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        temp_path.replace(path)
        
    def _repair_session(self, payload: dict) -> bool:
        messages = payload.get("messages") or []
        changed = False
        last_tool_call_ids: list[str] = []
        for msg in messages:
            if msg.get("role") == "assistant" and msg.get("tool_calls"):
                last_tool_call_ids = []
                for tc in msg["tool_calls"]:
                    tc_id = tc.get("id")
                    if not tc_id:
                        tc_id = f"call_{uuid4().hex[:24]}"
                        tc["id"] = tc_id
                        changed = True
                    last_tool_call_ids.append(tc_id)
                continue
            if msg.get("role") == "tool":
                if not msg.get("tool_call_id") and last_tool_call_ids:
                    msg["tool_call_id"] = last_tool_call_ids[-1]
                    changed = True
        return changed

    def _lock(self, session_id: str) -> asyncio.Lock:
        if session_id not in self._locks:
            self._locks[session_id] = asyncio.Lock()
        return self._locks[session_id]
