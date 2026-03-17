from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from app.manager.agent_manager import AgentManager


router = APIRouter()
agent_manager = AgentManager()


class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str


class ConfirmRequest(BaseModel):
    approval_id: str
    confirmed: bool


@router.post("/api/chat")
async def chat(request: ChatRequest) -> EventSourceResponse:
    session_id = await agent_manager.ensure_session(request.session_id)
    generator = agent_manager.stream(session_id, request.message)
    return EventSourceResponse(generator)


@router.post("/api/confirm")
async def confirm(request: ConfirmRequest) -> dict:
    try:
        await agent_manager.confirm(request.approval_id, request.confirmed)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {"status": "ok"}
