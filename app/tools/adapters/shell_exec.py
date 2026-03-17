import asyncio
import base64
import locale
import re
import signal
import subprocess
import sys
import logging
from pathlib import Path
from typing import Any

from app.services.storage_paths import WORKSPACE_DIR

logger = logging.getLogger(__name__)


async def shell_exec(args: dict[str, Any]) -> dict[str, Any]:
    command = args.get("command")
    if not command:
        return {"error": "command is required"}
    if _is_delete_command(command):
        logger.warning(f"Blocked delete command: {command}")
        return {"error": "delete commands are blocked"}
    cwd = args.get("cwd")
    if cwd:
        path = Path(cwd).resolve()
        if WORKSPACE_DIR not in path.parents and path != WORKSPACE_DIR:
            logger.warning(f"Access denied for cwd: {cwd}")
            return {"error": "cwd access denied"}
        cwd = str(path)
    timeout_ms = args.get("timeout", 20000)
    if isinstance(timeout_ms, str) and timeout_ms.isdigit():
        timeout_ms = int(timeout_ms)
    if not isinstance(timeout_ms, (int, float)):
        timeout_ms = 20000
    if timeout_ms > 120000:
        timeout_ms = 120000
    timeout = timeout_ms / 1000
    try:
        result = await _run_with_timeout(command, cwd, timeout)
    except subprocess.TimeoutExpired:
        logger.error(f"Command timed out: {command}")
        return {"error": "command timeout", "timeout_ms": int(timeout * 1000)}
    except Exception as exc:
        logger.error(f"Command execution failed: {exc}", exc_info=True)
        return {"error": f"command failed: {exc}"}
    encoding = locale.getpreferredencoding(False) or "utf-8"
    stdout_bytes = result.stdout
    stderr_bytes = result.stderr
    stdout = stdout_bytes.decode(encoding, errors="replace")
    stderr = stderr_bytes.decode(encoding, errors="replace")
    
    # Check if command failed but stderr is empty, try to provide more info
    if result.returncode != 0:
        if not stderr.strip() and not stdout.strip():
            stderr = f"Command failed with exit code {result.returncode} but produced no output."
        # If there is stderr, append exit code info for clarity
        elif stderr.strip():
            stderr += f"\n(Command exited with code {result.returncode})"
        
        logger.warning(f"Command failed (code {result.returncode}): {command}\nStderr: {stderr}")

    return {
        "ok": result.returncode == 0,
        "exit_code": result.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "stdout_b64": base64.b64encode(stdout_bytes).decode("ascii"),
        "stderr_b64": base64.b64encode(stderr_bytes).decode("ascii"),
    }


def _is_delete_command(command: str) -> bool:
    lowered = command.lower()
    patterns = [
        r"\b(del|erase|rd|rmdir)\b",
        r"\brm\b",
        r"remove-item",
        r"clear-content",
        r"truncate\b",
    ]
    return any(re.search(p, lowered) for p in patterns)


async def _run_with_timeout(command: str, cwd: str | None, timeout: float) -> subprocess.CompletedProcess:
    creationflags = 0
    if sys.platform.startswith("win"):
        # On Windows, 'dir' is a shell builtin, so we MUST use shell=True (which create_subprocess_shell does).
        # But for 'powershell', we don't need 'cmd /c' wrapping if we call it directly.
        # However, to support ALL shell builtins (dir, echo, type, etc.), we rely on create_subprocess_shell.
        # If the loop is Proactor, it should work.
        pass
    
    # Prepend 'cmd /c' on Windows if it looks like a cmd builtin to be safe, 
    # although create_subprocess_shell usually handles this by invoking cmd.exe.
    # The issue might be that some environments don't default to cmd.exe.
    # Let's trust create_subprocess_shell first.
    
    try:
        proc = await asyncio.create_subprocess_shell(
            command,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            creationflags=creationflags,
        )
        stdout_bytes, stderr_bytes = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except NotImplementedError:
        # Fallback for Windows if ProactorLoop is not working as expected
        if sys.platform.startswith("win"):
            # Try running as a direct process with 'cmd /c'
            proc = await asyncio.create_subprocess_exec(
                "cmd", "/c", command,
                cwd=cwd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                creationflags=creationflags,
            )
            stdout_bytes, stderr_bytes = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        else:
            raise
    except Exception as exc:
        # Catch other potential errors during subprocess creation (e.g. invalid executable)
        # and try fallback if on Windows
        if sys.platform.startswith("win") and not isinstance(exc, asyncio.TimeoutError):
             logger.warning(f"create_subprocess_shell failed with {exc}, trying cmd /c fallback")
             try:
                proc = await asyncio.create_subprocess_exec(
                    "cmd", "/c", command,
                    cwd=cwd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    creationflags=creationflags,
                )
                stdout_bytes, stderr_bytes = await asyncio.wait_for(proc.communicate(), timeout=timeout)
             except Exception as fallback_exc:
                 # If fallback also fails or timeouts, re-raise original or handle timeout
                 if isinstance(fallback_exc, asyncio.TimeoutError):
                     # Let the outer handler deal with timeout
                     raise fallback_exc
                 raise exc # Raise original error if fallback failed differently
        else:
            raise exc

    return subprocess.CompletedProcess(command, proc.returncode, stdout_bytes, stderr_bytes)
