import asyncio
import base64
import json
import logging
import re

from app.common.agent_context import AgentLoopContext
from app.common.exception.exceptions import ApprovalRequiredException
from app.common.models import Message, RuntimeEvent, ToolCall
from app.services.approval_service import ApprovalService
from app.services.llm_client import LLMClient
from app.services.memory_service import MemoryService
from app.services.persona_service import PersonaService
from app.services.tool_registry import ToolRegistry


class AgentLoopService:
    def __init__(
        self,
        event_bus,
        memory_service: MemoryService,
        persona_service: PersonaService,
        tool_registry: ToolRegistry,
        approval_service: ApprovalService,
        llm_client: LLMClient,
    ) -> None:
        self.event_bus = event_bus
        self.memory_service = memory_service
        self.persona_service = persona_service
        self.tool_registry = tool_registry
        self.approval_service = approval_service
        self.llm_client = llm_client
        self.max_steps = 50
        self._logger = logging.getLogger(__name__)

    async def run(self, session_id: str, user_message: str) -> None:
        system_prompt = await self.persona_service.get_system_prompt()
        context_messages = await self.memory_service.get_context(session_id)
        memories = await self.memory_service.retrieve_memories(session_id, user_message)
        messages = self._build_context(system_prompt, context_messages, memories)
        messages.append(Message(role="user", content=user_message))
        await self.memory_service.append_message(session_id, messages[-1])
        steps = 0
        shell_failures: dict[str, int] = {}
        while steps < self.max_steps:
            steps += 1
            try:
                result = await self.llm_client.generate(messages, self.tool_registry.schemas())
            except Exception as exc:
                self._logger.exception("LLM request failed")
                await self.event_bus.publish(session_id, RuntimeEvent("llm.error", {"error": str(exc)}))
                await self._stream_text(session_id, f"LLM 调用失败: {exc}")
                await self.event_bus.publish(session_id, RuntimeEvent("agent.state", {"state": "idle"}))
                await self.event_bus.publish(session_id, RuntimeEvent("loop.end", {"session_id": session_id}))
                return
            if result.type == "text" and result.content is not None:
                if not result.content.strip():
                    await self.event_bus.publish(
                        session_id, RuntimeEvent("llm.error", {"error": "模型返回空内容"})
                    )
                    await self._stream_text(session_id, "模型返回空内容，请稍后重试。")
                    await self.event_bus.publish(session_id, RuntimeEvent("agent.state", {"state": "idle"}))
                    await self.event_bus.publish(session_id, RuntimeEvent("loop.end", {"session_id": session_id}))
                    return
                await self._stream_text(session_id, result.content)
                messages.append(Message(role="assistant", content=result.content))
                await self.memory_service.append_message(session_id, messages[-1])
                await self.event_bus.publish(session_id, RuntimeEvent("agent.state", {"state": "idle"}))
                await self.event_bus.publish(session_id, RuntimeEvent("loop.end", {"session_id": session_id}))
                return
            if result.type == "tool_call" and result.tool_call is not None:
                # 必须先添加 assistant 的 tool_calls 消息，否则后续 tool 消息会报 missing tool_call_id
                assistant_msg = Message(role="assistant", content=None, tool_calls=[result.tool_call])
                messages.append(assistant_msg)
                await self.memory_service.append_message(session_id, assistant_msg)

                await self.event_bus.publish(
                    session_id,
                    RuntimeEvent("tool.call", {"name": result.tool_call.name, "args": result.tool_call.args}),
                )
                try:
                    tool_output = await self.tool_registry.execute(
                        result.tool_call.name,
                        result.tool_call.args,
                        allow_sensitive=False,
                        context={"session_id": session_id},
                    )
                except ApprovalRequiredException as exc:
                    # 使用 result.tool_call 以保留 id
                    context = AgentLoopContext(session_id=session_id, messages=messages, tool_call=result.tool_call)
                    await self.approval_service.suspend(context)
                    await self.event_bus.publish(session_id, RuntimeEvent("agent.state", {"state": "suspended"}))
                    return
                await self.event_bus.publish(
                    session_id,
                    RuntimeEvent("tool.result", {"name": result.tool_call.name, "result": tool_output}),
                )
                tool_message = Message(
                    role="tool", 
                    content=json.dumps(tool_output, ensure_ascii=False), 
                    name=result.tool_call.name,
                    tool_call_id=result.tool_call.id
                )
                messages.append(tool_message)
                await self.memory_service.append_message(session_id, tool_message)
                context_msg = Message(role="assistant", content=self._format_tool_context(result.tool_call.name, tool_output))
                messages.append(context_msg)
                await self.memory_service.append_message(session_id, context_msg)
                if result.tool_call.name == "shell_exec":
                    command = str(result.tool_call.args.get("command") or "")
                    exit_code = tool_output.get("exit_code")
                    stdout = str(tool_output.get("stdout") or "")
                    stderr = str(tool_output.get("stderr") or "")
                    error = tool_output.get("error")
                    failed = bool(error) or (exit_code is not None and exit_code != 0)
                    if failed:
                        retry_output = await self._retry_shell_with_fix(
                            session_id, result.tool_call, tool_output
                        )
                        if retry_output is not None:
                            tool_message = Message(
                                role="tool",
                                content=json.dumps(retry_output, ensure_ascii=False),
                                name=result.tool_call.name,
                                tool_call_id=result.tool_call.id,
                            )
                            messages.append(tool_message)
                            await self.memory_service.append_message(session_id, tool_message)
                            continue
                        shell_failures[command] = shell_failures.get(command, 0) + 1
                        if shell_failures[command] >= 2:
                            msg = f"shell_exec 执行失败（exit_code={exit_code}）。stderr: {stderr or error or '无'}"
                            await self.event_bus.publish(session_id, RuntimeEvent("llm.error", {"error": msg}))
                            await self._stream_text(session_id, msg)
                            await self.event_bus.publish(session_id, RuntimeEvent("agent.state", {"state": "idle"}))
                            await self.event_bus.publish(session_id, RuntimeEvent("loop.end", {"session_id": session_id}))
                            return
                        hint = Message(
                            role="assistant",
                            content=(
                                "上一步 shell_exec 失败或无输出。请改写命令后再次调用 shell_exec。"
                                "Windows 路径优先用正斜杠，例如 E:/。不要把 JSON 作为字符串输出，不要额外转义。"
                            ),
                        )
                        messages.append(hint)
                        await self.memory_service.append_message(session_id, hint)
                if tool_output.get("requires_human"):
                    context = AgentLoopContext(
                        session_id=session_id,
                        messages=messages,
                        tool_call=None,
                        resume_message="User confirmed the browser step.",
                    )
                    await self.approval_service.suspend(context)
                    await self.event_bus.publish(session_id, RuntimeEvent("agent.state", {"state": "suspended"}))
                    return
                continue
            await self.event_bus.publish(session_id, RuntimeEvent("agent.state", {"state": "idle"}))
            await self.event_bus.publish(session_id, RuntimeEvent("loop.end", {"session_id": session_id}))
            return

    async def resume_from_approval(self, approval_id: str, confirmed: bool) -> None:
        context = await self.approval_service.resume(approval_id)
        if context is None:
            return
        session_id = context.session_id
        messages = context.messages
        try:
            if not confirmed:
                rejection = Message(role="system", content="User rejected the tool execution.")
                messages.append(rejection)
                await self.memory_service.append_message(session_id, rejection)
                await self.event_bus.publish(session_id, RuntimeEvent("agent.state", {"state": "idle"}))
                await self.event_bus.publish(session_id, RuntimeEvent("loop.end", {"session_id": session_id}))
                return
            if context.resume_message:
                resume_note = Message(role="system", content=context.resume_message)
                messages.append(resume_note)
                await self.memory_service.append_message(session_id, resume_note)
                await self.run(session_id, "继续执行")
                return
            if context.tool_call is None:
                await self.event_bus.publish(session_id, RuntimeEvent("loop.end", {"session_id": session_id}))
                return
            tool_output = await self.tool_registry.execute(
                context.tool_call.name,
                context.tool_call.args,
                allow_sensitive=True,
                context={"session_id": session_id},
            )
            await self.event_bus.publish(
                session_id, RuntimeEvent("tool.result", {"name": context.tool_call.name, "result": tool_output})
            )
            tool_message = Message(
                role="tool", 
                content=json.dumps(tool_output, ensure_ascii=False), 
                name=context.tool_call.name,
                tool_call_id=context.tool_call.id
            )
            messages.append(tool_message)
            await self.memory_service.append_message(session_id, tool_message)
            context_msg = Message(role="assistant", content=self._format_tool_context(context.tool_call.name, tool_output))
            messages.append(context_msg)
            await self.memory_service.append_message(session_id, context_msg)
            if context.tool_call.name == "shell_exec":
                command = str(context.tool_call.args.get("command") or "")
                exit_code = tool_output.get("exit_code")
                stdout = str(tool_output.get("stdout") or "")
                stderr = str(tool_output.get("stderr") or "")
                error = tool_output.get("error")
                failed = bool(error) or (exit_code is not None and exit_code != 0)
                if failed:
                    retry_output = await self._retry_shell_with_fix(
                        session_id, context.tool_call, tool_output
                    )
                    if retry_output is not None:
                        tool_message = Message(
                            role="tool",
                            content=json.dumps(retry_output, ensure_ascii=False),
                            name=context.tool_call.name,
                            tool_call_id=context.tool_call.id,
                        )
                        messages.append(tool_message)
                        await self.memory_service.append_message(session_id, tool_message)
                        await self.run(session_id, "继续执行")
                        return
                    hint = Message(
                        role="assistant",
                        content=(
                            "上一步 shell_exec 失败或无输出。请改写命令后再次调用 shell_exec。"
                            "Windows 路径优先用正斜杠，例如 E:/。不要把 JSON 作为字符串输出，不要额外转义。"
                        ),
                    )
                    messages.append(hint)
                    await self.memory_service.append_message(session_id, hint)
                    await self.run(session_id, "继续执行")
                    return
            await self.run(session_id, "继续执行")
        except Exception as exc:
            self._logger.exception("Approval resume failed")
            await self.event_bus.publish(session_id, RuntimeEvent("tool.error", {"error": str(exc)}))
            await self.event_bus.publish(session_id, RuntimeEvent("agent.state", {"state": "idle"}))
            await self.event_bus.publish(session_id, RuntimeEvent("loop.end", {"session_id": session_id}))

    async def _stream_text(self, session_id: str, content: str) -> None:
        parts = content.split()
        if not parts:
            await self.event_bus.publish(session_id, RuntimeEvent("llm.stream.delta", {"delta": ""}))
            return
        for part in parts:
            await self.event_bus.publish(session_id, RuntimeEvent("llm.stream.delta", {"delta": part + " "}))
            await asyncio.sleep(0)

    def _format_tool_context(self, tool_name: str, tool_output: dict) -> str:
        exit_code = tool_output.get("exit_code")
        stdout = str(tool_output.get("stdout") or "")
        stderr = str(tool_output.get("stderr") or "")
        error = tool_output.get("error")
        stdout = stdout[:1000]
        stderr = stderr[:1000]
        summary = f"工具 {tool_name} 执行结果：exit_code={exit_code}。"
        if error:
            summary += f" error={error}。"
        if stdout:
            summary += f" stdout={stdout}。"
        if stderr:
            summary += f" stderr={stderr}。"
        return summary

    async def _retry_shell_with_fix(
        self, session_id: str, tool_call: ToolCall, tool_output: dict
    ) -> dict | None:
        command = str(tool_call.args.get("command") or "")
        stderr = str(tool_output.get("stderr") or "")
        error = tool_output.get("error")
        if "已存在" in stderr or "already exists" in stderr or "exists" in stderr:
            fixed = dict(tool_output)
            fixed["ok"] = True
            fixed["exit_code"] = 0
            fixed["stderr"] = ""
            return fixed
        if "powershell" in command.lower() and "set-content" in command.lower():
            encoded = self._encode_powershell_set_content(command)
            if encoded:
                retry_args = {**tool_call.args, "command": encoded}
                if not retry_args.get("timeout"):
                    retry_args["timeout"] = 60000
                retry_output = await self.tool_registry.execute(
                    tool_call.name,
                    retry_args,
                    allow_sensitive=False,
                    context={"session_id": session_id},
                )
                return retry_output
        if "powershell" in command.lower() and "out-file" in command.lower() and "@'" in command:
            encoded = self._encode_powershell_here_string(command)
            if encoded:
                retry_args = {**tool_call.args, "command": encoded}
                if not retry_args.get("timeout"):
                    retry_args["timeout"] = 60000
                retry_output = await self.tool_registry.execute(
                    tool_call.name,
                    retry_args,
                    allow_sensitive=False,
                    context={"session_id": session_id},
                )
                return retry_output
        normalized = command.replace("\\\\", "/").replace("\\", "/")
        if normalized != command:
            retry_output = await self.tool_registry.execute(
                tool_call.name,
                {**tool_call.args, "command": normalized},
                allow_sensitive=False,
                context={"session_id": session_id},
            )
            return retry_output
        if error and "command timeout" in str(error):
            retry_output = await self.tool_registry.execute(
                tool_call.name,
                {**tool_call.args, "timeout": 60},
                allow_sensitive=False,
                context={"session_id": session_id},
            )
            return retry_output
        return None

    def _encode_powershell_set_content(self, command: str) -> str | None:
        match_path = re.search(r"-Path\s+'([^']+)'", command, re.IGNORECASE)
        match_value = re.search(r"-Value\s+'([\s\S]*)'\s*\"?$", command, re.IGNORECASE)
        if not match_path or not match_value:
            return None
        path = match_path.group(1)
        value = match_value.group(1)
        value = value.replace("''", "'").replace("'", "''")
        script = f"Set-Content -Path '{path}' -Value '{value}' -Encoding UTF8"
        b64 = base64.b64encode(script.encode("utf-16le")).decode("ascii")
        return f"powershell -NoProfile -NonInteractive -EncodedCommand {b64}"

    def _encode_powershell_here_string(self, command: str) -> str | None:
        match_html = re.search(r"@'([\s\S]*?)'@", command, re.IGNORECASE)
        match_path = re.search(r"-FilePath\s+'([^']+)'", command, re.IGNORECASE)
        if not match_html or not match_path:
            return None
        html = match_html.group(1)
        path = match_path.group(1)
        script = "$html = @'\n" + html + "\n'@\n" + f"$html | Out-File -FilePath '{path}' -Encoding UTF8"
        b64 = base64.b64encode(script.encode("utf-16le")).decode("ascii")
        return f"powershell -NoProfile -NonInteractive -EncodedCommand {b64}"

    def _build_context(
        self, system_prompt: str, history: list[Message], memories: list[Message]
    ) -> list[Message]:
        # 确保 system prompt 是第一条消息
        messages = [Message(role="system", content=system_prompt)]
        
        if memories:
            summary = "\n".join(m.content for m in memories)
            # 将记忆也作为 system 消息添加
            messages.append(Message(role="system", content=f"Relevant past memories: {summary}"))
            
        for item in history:
            messages.append(Message(
                role=item.role, 
                content=item.content, 
                name=item.name,
                tool_calls=item.tool_calls,
                tool_call_id=item.tool_call_id
            ))
        return messages
