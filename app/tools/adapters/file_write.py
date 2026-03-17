from pathlib import Path
from typing import Any

from app.services.storage_paths import WORKSPACE_DIR


async def file_write(args: dict[str, Any]) -> dict[str, Any]:
    path_str = args.get("path")
    if not path_str:
        return {"error": "path is required"}
    content = args.get("content")
    if content is None:
        return {"error": "content is required"}
    encoding = args.get("encoding") or "utf-8"
    append = bool(args.get("append", False))
    path = Path(path_str)
    try:
        path = path.resolve()
    except FileNotFoundError:
        return {"error": "path not found"}
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if append:
            with path.open("a", encoding=encoding, errors="replace") as handle:
                handle.write(content)
        else:
            path.write_text(content, encoding=encoding, errors="replace")
    except Exception as exc:
        return {"error": f"write failed: {exc}"}
    return {"ok": True, "path": str(path)}
