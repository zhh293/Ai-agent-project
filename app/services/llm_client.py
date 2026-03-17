import json
import re
from typing import Any
from uuid import uuid4

import httpx

from app.common.models import LLMResult, Message, ToolCall


class LLMClient:
    def __init__(self, api_key: str, base_url: str, model: str, app_url: str, app_name: str) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.app_url = app_url
        self.app_name = app_name

    async def generate(self, messages: list[Message], tools: list[dict[str, Any]]) -> LLMResult:
        if not self.api_key or self.api_key == "sk-fake":
            return self._fallback(messages)
        
        sanitized_messages = self._sanitize_messages(messages)
        if self._supports_native_tools():
            payload = self._build_payload(sanitized_messages, tools, enable_tools=True)
        else:
            flattened = self._flatten_tool_messages(sanitized_messages)
            normalized = self._normalize_text_only(flattened)
            payload = self._build_payload(normalized, tools, enable_tools=False)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": self.app_url,
            "X-Title": self.app_name,
        }
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                response = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                details = exc.response.text
                if status == 400 and "Input validation error" in details:
                    flattened = self._flatten_tool_messages(sanitized_messages)
                    normalized = self._normalize_text_only(flattened)
                    payload = self._build_payload(normalized, tools, enable_tools=False)
                    response = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                    response.raise_for_status()
                    data = response.json()
                else:
                    raise RuntimeError(f"LLM request failed with status {status}: {details}") from exc
            except httpx.RequestError as exc:
                raise RuntimeError("LLM request failed due to network error") from exc
            except ValueError as exc:
                raise RuntimeError("LLM response is not valid JSON") from exc
        choices = data.get("choices")
        if not choices:
            error_info = data.get("error") if isinstance(data, dict) else None
            raise RuntimeError(f"LLM response missing choices: {error_info}")
        choice = choices[0]["message"]
        tool_calls = choice.get("tool_calls")
        if tool_calls:
            first = tool_calls[0]
            call_id = first.get("id") or f"call_{uuid4().hex[:24]}"
            name = first["function"]["name"]
            args = json.loads(first["function"].get("arguments") or "{}")
            return LLMResult(type="tool_call", tool_call=ToolCall(name=name, args=args, id=call_id))
        content = choice.get("content") or ""
        tool_result = self._try_parse_tool_call_from_content(content)
        if tool_result:
            return tool_result
        return LLMResult(type="text", content=content)

    def _build_payload(
        self, messages: list[Message], tools: list[dict[str, Any]], enable_tools: bool
    ) -> dict[str, Any]:
        api_messages = [self._to_openai_message(m) for m in messages]
        system_msg = next((m for m in api_messages if m["role"] == "system"), None)
        if system_msg:
            print(f"[DEBUG] System Prompt sent: {system_msg.get('content')[:100]}...")
        else:
            print("[DEBUG] WARNING: No system prompt found in messages!")
        payload: dict[str, Any] = {"model": self.model, "messages": api_messages}
        if enable_tools:
            payload["tools"] = tools
            if tools:
                payload["tool_choice"] = "auto"
            if any(k in self.model for k in ["deepseek-r1", "lite", "seed", "novita"]):
                payload.pop("tools", None)
                payload.pop("tool_choice", None)
        print("[DEBUG] Outgoing payload messages:")
        print(json.dumps(payload["messages"], ensure_ascii=False, indent=2))
        return payload

    def _supports_native_tools(self) -> bool:
        lower_model = self.model.lower()
        return not any(k in lower_model for k in ["deepseek-r1", "lite", "seed", "novita", "qwen"])

    def _sanitize_messages(self, messages: list[Message]) -> list[Message]:
        sanitized: list[Message] = []
        tool_call_ids: set[str] = set()
        for msg in messages:
            if msg.role == "assistant" and msg.tool_calls:
                fixed_calls: list[ToolCall] = []
                for tc in msg.tool_calls:
                    tc_id = tc.id or f"call_{uuid4().hex[:24]}"
                    fixed_calls.append(ToolCall(name=tc.name, args=tc.args, id=tc_id))
                    tool_call_ids.add(tc_id)
                sanitized.append(
                    Message(
                        role=msg.role,
                        content=msg.content if msg.content is not None else "",
                        name=msg.name,
                        tool_calls=fixed_calls,
                        tool_call_id=msg.tool_call_id,
                    )
                )
                continue
            if msg.role == "tool":
                if not msg.tool_call_id or msg.tool_call_id not in tool_call_ids:
                    continue
                sanitized.append(
                    Message(
                        role=msg.role,
                        content=msg.content or "",
                        name=msg.name,
                        tool_calls=msg.tool_calls,
                        tool_call_id=msg.tool_call_id,
                    )
                )
                continue
            sanitized.append(
                Message(
                    role=msg.role,
                    content=msg.content if msg.content is not None else "",
                    name=msg.name,
                    tool_calls=msg.tool_calls,
                    tool_call_id=None if msg.role != "tool" else msg.tool_call_id,
                )
            )
        return sanitized

    def _flatten_tool_messages(self, messages: list[Message]) -> list[Message]:
        flattened: list[Message] = []
        for msg in messages:
            if msg.role == "assistant" and msg.tool_calls:
                continue
            if msg.role == "tool":
                tool_name = msg.name or "tool"
                content = msg.content or ""
                compact = content
                try:
                    payload = json.loads(content)
                    if isinstance(payload, dict):
                        payload.pop("stdout_b64", None)
                        payload.pop("stderr_b64", None)
                        compact = json.dumps(payload, ensure_ascii=False)
                except Exception:
                    compact = content
                flattened.append(Message(role="assistant", content=f"[{tool_name} result] {compact}"))
                continue
            flattened.append(msg)
        return flattened

    def _normalize_text_only(self, messages: list[Message]) -> list[Message]:
        normalized: list[Message] = []
        for msg in messages:
            if msg.role not in {"system", "user", "assistant"}:
                continue
            content = msg.content if msg.content is not None else ""
            if msg.role == "assistant" and content == "":
                continue
            normalized.append(Message(role=msg.role, content=content))
        return normalized

    def _try_parse_tool_call_from_content(self, content: str) -> LLMResult | None:
        candidates: list[str] = []
        if "```json" in content:
            json_match = re.search(r"```json\s*(\{.*?\})\s*```", content, re.DOTALL)
            if json_match:
                candidates.append(json_match.group(1))
        elif content.strip().startswith("{") and content.strip().endswith("}"):
            candidates.append(content)
        else:
            candidates.extend(self._extract_json_candidates(content))
        if not candidates:
            return None
        for json_str in candidates[:5]:
            attempts = 0
            while attempts < 3:
                attempts += 1
                try:
                    tool_data = json.loads(json_str)
                    if isinstance(tool_data, str):
                        json_str = tool_data
                        continue
                    parsed = self._parse_tool_data(tool_data)
                    if parsed:
                        return parsed
                    break
                except (json.JSONDecodeError, TypeError, KeyError):
                    if json_str.startswith('"') and json_str.endswith('"'):
                        json_str = json_str[1:-1]
                    json_str = (
                        json_str.replace('\\"', '"')
                        .replace("\\'", "'")
                        .replace("\\n", " ")
                        .replace("`", "")
                    )
        return None

    def _parse_tool_data(self, tool_data: Any) -> LLMResult | None:
        if "tool_calls" in tool_data and isinstance(tool_data["tool_calls"], list):
            first_call = tool_data["tool_calls"][0]
            if "function" in first_call:
                name = first_call["function"]["name"]
                args = first_call["function"].get("arguments")
                if args is None:
                    args = first_call["function"].get("parameters")
                if isinstance(args, str):
                    args = json.loads(args)
                call_id = first_call.get("id") or f"call_{uuid4().hex[:24]}"
                return LLMResult(type="tool_call", tool_call=ToolCall(name=name, args=args, id=call_id))
        if "name" in tool_data and ("arguments" in tool_data or "parameters" in tool_data or "args" in tool_data):
            args = tool_data.get("arguments")
            if args is None:
                args = tool_data.get("parameters")
            if args is None:
                args = tool_data.get("args")
            return LLMResult(
                type="tool_call",
                tool_call=ToolCall(
                    name=tool_data["name"],
                    args=args,
                    id=f"call_{uuid4().hex[:24]}",
                ),
            )
        if "action" in tool_data:
            return LLMResult(
                type="tool_call",
                tool_call=ToolCall(
                    name="browser_action",
                    args=tool_data,
                    id=f"call_{uuid4().hex[:24]}",
                ),
            )
        return None

    def _extract_json_candidates(self, content: str) -> list[str]:
        text = content[:20000]
        candidates: list[str] = []
        for start in range(len(text)):
            if text[start] != "{":
                continue
            depth = 0
            in_str = False
            escape = False
            for idx in range(start, len(text)):
                ch = text[idx]
                if in_str:
                    if escape:
                        escape = False
                    elif ch == "\\":
                        escape = True
                    elif ch == '"':
                        in_str = False
                else:
                    if ch == '"':
                        in_str = True
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            candidates.append(text[start : idx + 1])
                            if len(candidates) >= 5:
                                return candidates
                            break
        return candidates

    def _to_openai_message(self, message: Message) -> dict[str, Any]:
        payload = {"role": message.role}
        if message.content is not None:
            payload["content"] = message.content
        if message.name and message.role in {"user", "assistant"}:
            payload["name"] = message.name
        if message.tool_calls:
            payload["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": json.dumps(tc.args)
                    }
                } for tc in message.tool_calls
            ]
            if "content" not in payload and message.role == "assistant":
                payload["content"] = ""
        if message.tool_call_id:
            payload["tool_call_id"] = message.tool_call_id
        return payload

    def _fallback(self, messages: list[Message]) -> LLMResult:
        last = messages[-1].content if messages else ""
        if last.startswith("/tool "):
            parts = last.split(" ", 2)
            name = parts[1] if len(parts) > 1 else ""
            args: dict[str, Any] = {}
            if len(parts) == 3:
                try:
                    args = json.loads(parts[2])
                except json.JSONDecodeError:
                    args = {"raw": parts[2]}
            return LLMResult(type="tool_call", tool_call=ToolCall(name=name, args=args, id=f"call_{uuid4().hex[:24]}"))
        url_match = re.search(r"https?://\S+", last)
        if url_match:
            return LLMResult(
                type="tool_call",
                tool_call=ToolCall(name="browser_action", args={"action": "goto", "url": url_match.group(0)}, id=f"call_{uuid4().hex[:24]}"),
            )
        return LLMResult(type="text", content=f"已收到: {last}")
