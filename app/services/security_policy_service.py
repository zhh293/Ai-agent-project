from app.common.exception.exceptions import ApprovalRequiredException


class SecurityPolicyService:
    def __init__(self, approval_service) -> None:
        self.approval_service = approval_service

    def enforce(self, tool_name: str, needs_approval: bool, allow_sensitive: bool, tool_args: dict) -> None:
        if needs_approval and not allow_sensitive:
            raise ApprovalRequiredException(tool_name=tool_name, tool_args=tool_args)
