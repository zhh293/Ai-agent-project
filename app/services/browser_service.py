import asyncio
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

from app.services.storage_paths import SCREENSHOTS_DIR


class BrowserService:
    def __init__(self) -> None:
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._playwright = None
        self._browser = None
        self._sessions: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    def _sync_ensure_browser(self) -> None:
        if self._browser is not None:
            return
        if self._playwright is None:
            self._playwright = sync_playwright().start()
        try:
            self._browser = self._playwright.chromium.launch(headless=False)
        except Exception:
            try:
                self._browser = self._playwright.chromium.launch(channel="msedge", headless=False)
            except Exception:
                print("未检测到可用浏览器，正在自动安装 Chromium...")
                try:
                    subprocess.run(
                        [sys.executable, "-m", "playwright", "install", "chromium"],
                        check=True,
                    )
                    self._browser = self._playwright.chromium.launch(headless=False)
                except Exception as install_exc:
                    print(f"自动安装失败: {install_exc}")
                    raise

    def _sync_get_session(self, session_id: str) -> dict[str, Any]:
        try:
            self._sync_ensure_browser()
        except Exception as exc:
            raise RuntimeError(
                "浏览器启动失败。请先运行 `playwright install` 或确保本机已安装 Microsoft Edge。"
            ) from exc
        if session_id in self._sessions:
            return self._sessions[session_id]
        context = self._browser.new_context()
        page = context.new_page()
        self._sessions[session_id] = {"context": context, "page": page}
        return self._sessions[session_id]

    def _sync_close_session(self, session_id: str) -> None:
        session = self._sessions.pop(session_id, None)
        if not session:
            return
        session["page"].close()
        session["context"].close()

    async def action(self, args: dict[str, Any]) -> dict[str, Any]:
        session_id = args.get("session_id")
        if not session_id:
            return {"error": "session_id is required"}
        loop = asyncio.get_running_loop()
        async with self._lock:
            return await loop.run_in_executor(self._executor, self._sync_action, args)

    def _sync_action(self, args: dict[str, Any]) -> dict[str, Any]:
        session_id = args.get("session_id")
        if not session_id:
            return {"error": "session_id is required"}
        action = args.get("action")
        session = self._sync_get_session(session_id)
        page = session["page"]
        result: dict[str, Any] = {"status": "ok", "action": action, "url": page.url}
        if action == "goto" or action == "open":
            url = args.get("url") or args.get("target")
            if not url:
                return {"error": "url is required"}
            page.goto(url)
            result["url"] = page.url
        elif action == "click":
            selector = args.get("selector") or args.get("target")
            if not selector:
                return {"error": "selector is required"}
            page.click(selector)
        elif action == "type":
            selector = args.get("selector") or args.get("target")
            text = args.get("text", "")
            if not selector:
                return {"error": "selector is required"}
            page.fill(selector, text)
        elif action == "scroll":
            delta_y = args.get("delta_y", 800)
            page.evaluate("window.scrollBy(0, arguments[0])", delta_y)
        elif action == "screenshot":
            path = self._sync_screenshot(session_id, page)
            result["screenshot_path"] = str(path)
        else:
            return {"error": "unsupported action"}
        blocked_reason = self._sync_detect_block(page)
        if blocked_reason:
            path = self._sync_screenshot(session_id, page)
            result["status"] = "blocked"
            result["reason"] = blocked_reason
            result["screenshot_path"] = str(path)
            result["requires_human"] = True
        return result

    def _sync_detect_block(self, page) -> str | None:
        content = page.content()
        lowered = content.lower()
        keywords = ["captcha", "verify", "验证", "验证码", "扫码", "qr code"]
        for word in keywords:
            if word in lowered:
                return "blocked_by_verification"
        return None

    def _sync_screenshot(self, session_id: str, page) -> Path:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        path = SCREENSHOTS_DIR / f"{session_id}_{timestamp}.png"
        page.screenshot(path=str(path))
        return path

    async def close_session(self, session_id: str) -> None:
        loop = asyncio.get_running_loop()
        async with self._lock:
            await loop.run_in_executor(self._executor, self._sync_close_session, session_id)
