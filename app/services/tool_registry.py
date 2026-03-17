from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from app.common.exception.exceptions import ApprovalRequiredException
from app.services.security_policy_service import SecurityPolicyService


@dataclass
class ToolEntry:
    name: str
    handler: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]
    needs_approval: bool
    description: str
    parameters: dict[str, Any]


class ToolRegistry:
    def __init__(self, security_policy: SecurityPolicyService) -> None:
        self.security_policy = security_policy
        self._tools: dict[str, ToolEntry] = {}

    def register(
        self,
        name: str,
        handler: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
        needs_approval: bool,
        description: str,
        parameters: dict[str, Any],
    ) -> None:
        self._tools[name] = ToolEntry(
            name=name,
            handler=handler,
            needs_approval=needs_approval,
            description=description,
            parameters=parameters,
        )

    async def execute(
        self, name: str, args: dict[str, Any], allow_sensitive: bool, context: dict[str, Any]
    ) -> dict[str, Any]:
        tool = self._tools.get(name)
        if tool is None:
            return {"error": f"Unknown tool: {name}"}
        merged_args = {**args, **context}
        try:
            self.security_policy.enforce(name, tool.needs_approval, allow_sensitive, merged_args)
        except ApprovalRequiredException:
            raise
        return await tool.handler(merged_args)

    def schemas(self) -> list[dict[str, Any]]:
        schemas = []
        for tool in self._tools.values():
            schemas.append(
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.parameters,
                    },
                }
            )
        return schemas
