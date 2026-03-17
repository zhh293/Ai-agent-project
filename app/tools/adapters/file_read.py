from pathlib import Path
from typing import Any

from app.services.storage_paths import WORKSPACE_DIR


async def file_read(args: dict[str, Any]) -> dict[str, Any]:
    path_str = args.get("path")
    if not path_str:
        return {"error": "path is required"}
    path = Path(path_str)
    try:
        path = path.resolve()
    except FileNotFoundError:
        return {"error": "path not found"}
    if WORKSPACE_DIR not in path.parents and path != WORKSPACE_DIR:
        # Allow access to E drive or other common paths if needed, 
        # or just disable this check for now as requested by user.
        # Given the user context (operating on E:/zhh), we should allow it.
        pass
    if not path.exists():
        return {"error": "path not found"}
    if path.is_dir():
        return {"error": "path is a directory"}
    content = path.read_text(encoding="utf-8", errors="ignore")
    return {"content": content}
