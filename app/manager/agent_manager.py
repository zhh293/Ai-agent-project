import asyncio
import json
from collections.abc import AsyncGenerator
from datetime import datetime, timezone

from app.common.event.bus import RuntimeEventBus
from app.common.models import RuntimeEvent
from app.services.agent_loop_service import AgentLoopService
from app.services.approval_service import ApprovalService
from app.services.browser_service import BrowserService
from app.services.config import AppConfig
from app.services.llm_client import LLMClient
from app.services.memory_service import MemoryService
from app.services.persona_service import PersonaService
from app.services.security_policy_service import SecurityPolicyService
from app.services.tool_registry import ToolRegistry
from app.tools.adapters.browser_actions import browser_action, set_browser_service
from app.tools.adapters.file_read import file_read
from app.tools.adapters.file_write import file_write
from app.tools.adapters.shell_exec import shell_exec


class AgentManager:
    def __init__(self) -> None:
        self.config = AppConfig()
        self.event_bus = RuntimeEventBus()
        self.memory_service = MemoryService()
        self.persona_service = PersonaService()
        self.approval_service = ApprovalService(self.event_bus)
        self.security_policy_service = SecurityPolicyService(self.approval_service)
        self.tool_registry = ToolRegistry(self.security_policy_service)
        self.browser_service = BrowserService()
        set_browser_service(self.browser_service)
        self.tool_registry.register(
            "shell_exec",
            shell_exec,
            needs_approval=False,
            description="Execute a shell command in workspace",
            parameters={
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "cwd": {"type": "string"},
                    "timeout": {"type": "integer"},
                },
                "required": ["command"],
            },
        )
        self.tool_registry.register(
            "browser_action",
            browser_action,
            needs_approval=True,
            description="Control browser to navigate, click, type, scroll, or screenshot",
            parameters={
                "type": "object",
                "properties": {
                    "action": {"type": "string"},
                    "url": {"type": "string"},
                    "target": {"type": "string"},
                    "selector": {"type": "string"},
                    "text": {"type": "string"},
                    "delta_y": {"type": "integer"},
                },
                "required": ["action"],
            },
        )
        self.tool_registry.register(
            "file_read",
            file_read,
            needs_approval=False,
            description="Read a file from workspace",
            parameters={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        )
        self.tool_registry.register(
            "file_write",
            file_write,
            needs_approval=False,
            description="Write content to a file in workspace",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                    "append": {"type": "boolean"},
                    "encoding": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        )
        llm_client = LLMClient(
            api_key=self.config.openai_api_key,
            base_url=self.config.openai_base_url,
            model=self.config.openai_model,
            app_url=self.config.openrouter_app_url,
            app_name=self.config.openrouter_app_name,
        )
        self.agent_loop = AgentLoopService(
            self.event_bus,
            self.memory_service,
            self.persona_service,
            self.tool_registry,
            self.approval_service,
            llm_client,
        )

    async def ensure_session(self, session_id: str | None) -> str:
        return await self.memory_service.ensure_session(session_id)

    async def stream(self, session_id: str, message: str) -> AsyncGenerator[dict, None]:
        queue = self.event_bus.subscribe(session_id)
        task = asyncio.create_task(self.agent_loop.run(session_id, message))
        await self.event_bus.publish(session_id, RuntimeEvent("loop.start", {"session_id": session_id}))
        await self.event_bus.publish(session_id, RuntimeEvent("agent.state", {"state": "thinking"}))
        try:
            while True:
                try:
                    # 增加超时时间到 60 秒，减少频繁 ping
                    event = await asyncio.wait_for(queue.get(), timeout=60)
                except asyncio.TimeoutError:
                    yield {"event": "ping", "data": self._json({"ts": self._now()})}
                    continue
                yield {"event": event.event, "data": self._json(event.data)}
                if event.event == "loop.end":
                    break
        finally:
            task.cancel()
            self.event_bus.unsubscribe(session_id, queue)

    async def confirm(self, approval_id: str, confirmed: bool) -> None:
        await self.agent_loop.resume_from_approval(approval_id, confirmed)

    def _json(self, data: dict) -> str:
        return json.dumps(data, ensure_ascii=False)

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()
