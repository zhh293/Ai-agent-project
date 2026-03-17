from dataclasses import dataclass


@dataclass
class ApprovalRequiredException(Exception):
    tool_name: str
    tool_args: dict
