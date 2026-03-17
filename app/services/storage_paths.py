from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
WORKSPACE_DIR = ROOT_DIR / "workspace"
SESSIONS_DIR = WORKSPACE_DIR / "sessions"
APPROVALS_DIR = WORKSPACE_DIR / "approvals"
SCREENSHOTS_DIR = WORKSPACE_DIR / "screenshots"


def ensure_workspace() -> None:
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    APPROVALS_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
