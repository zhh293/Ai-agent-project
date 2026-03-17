from pathlib import Path
import asyncio
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# On Windows, SelectorEventLoop is required for subprocess support in some environments,
# but ProactorEventLoop is default for asyncio. However, uvicorn/fastapi usually works better with Proactor.
# The issue 'NotImplementedError' in create_subprocess_shell usually happens when using ProactorEventLoop 
# with some specific python versions or environments that expect SelectorEventLoop for subprocesses,
# OR when the loop is not properly attached.
# 
# Actually, Python 3.8+ on Windows defaults to ProactorEventLoop which SUPPORTS subprocesses.
# The error 'NotImplementedError' in _make_subprocess_transport typically means the event loop 
# running is NOT a ProactorEventLoop, or it is a SelectorEventLoop which does NOT support subprocesses on Windows.
#
# Let's force ProactorEventLoop policy to be sure.
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI

from app.controllers.chat_controller import router as chat_router
from app.services.storage_paths import ensure_workspace


def create_app() -> FastAPI:
    app = FastAPI()
    app.include_router(chat_router)

    @app.on_event("startup")
    async def on_startup() -> None:
        ensure_workspace()

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
