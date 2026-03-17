from typing import Any

from app.services.browser_service import BrowserService


_browser_service: BrowserService | None = None


def set_browser_service(service: BrowserService) -> None:
    global _browser_service
    _browser_service = service


async def browser_action(args: dict[str, Any]) -> dict[str, Any]:
    if _browser_service is None:
        return {"error": "browser service not initialized"}
    return await _browser_service.action(args)
