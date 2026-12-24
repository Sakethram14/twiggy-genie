"""Genie over HTTP. Each message is answered as a stream of server-sent events."""

import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Annotated, Any

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.agent.genie import Turn
from app.agent.state import AgentState
from app.api.deps import Token, UserId
from app.db import transaction
from app.errors import DomainError
from app.models import Conversation, utcnow
from app.observability import log
from app.schemas import ProfileOut
from app.services import accounts

router = APIRouter(prefix="/api", tags=["genie"])

TURN_TIMEOUT_S = 90
MAX_SAVED_MESSAGES = 200
SAVED_CARDS = {"options", "preview", "order", "done"}  # events the web app needs to redraw a message after a reload
_running: set[asyncio.Task[None]] = set()  # asyncio only keeps weak references to tasks


class ChatIn(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
    conversation_id: uuid.UUID | None = None


class ConversationOut(BaseModel):
    conversation_id: uuid.UUID | None
    messages: list[dict[str, Any]]
    limits: dict[str, Any] = Field(default_factory=dict)
    awaiting_yes: bool = False


def _begin(
    user_id: uuid.UUID, conversation_id: uuid.UUID | None
) -> tuple[uuid.UUID, AgentState, list[Any], ProfileOut]:
    """Load the conversation and mark it busy, so two turns can never overwrite each other's state."""
    now = utcnow()
    with transaction() as db:
        profile = accounts.profile_out(accounts.get_profile(db, user_id))
        if conversation_id is None:
            conversation = Conversation(user_id=user_id, state={}, messages=[])
            db.add(conversation)
        else:
            mine = select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id)
            found = db.scalar(mine.with_for_update())
            if found is None:
                raise DomainError("CONVERSATION_NOT_FOUND", "That conversation does not exist.", 404)
            if found.answering_until and found.answering_until > now:
                raise DomainError("STILL_ANSWERING", "Genie is still answering your last message.")
            conversation = found
        conversation.answering_until = now + timedelta(seconds=TURN_TIMEOUT_S + 10)
        db.flush()
        return conversation.id, AgentState.model_validate(conversation.state), conversation.messages, profile


def _finish(conversation_id: uuid.UUID, state: AgentState, messages: list[Any]) -> None:
    with transaction() as db:
        conversation = db.get_one(Conversation, conversation_id)
        conversation.state = state.model_dump(mode="json")
        conversation.messages = messages[-MAX_SAVED_MESSAGES:]
        conversation.answering_until = None


@router.get("/conversations/latest")
def latest_conversation(user_id: UserId) -> ConversationOut:
    with transaction() as db:
        found = db.scalar(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
            .limit(1)
        )
        if found is None:
            return ConversationOut(conversation_id=None, messages=[])
        state = AgentState.model_validate(found.state)
        return ConversationOut(
            conversation_id=found.id,
            messages=found.messages,
            limits=state.limits(),
            awaiting_yes=state.pending is not None,
        )


@router.post("/chat")
async def chat(user_id: UserId, token: Token, body: ChatIn) -> StreamingResponse:
    conversation_id, state, history, profile = await run_in_threadpool(_begin, user_id, body.conversation_id)
    events: asyncio.Queue[tuple[str, dict[str, Any]] | None] = asyncio.Queue()

    cards: dict[str, Any] = {}
    steps: list[dict[str, Any]] = []

    async def emit(name: str, data: dict[str, Any]) -> None:
        if name in SAVED_CARDS:
            cards[name] = data
        elif name == "tool_end":
            steps.append({k: data[k] for k in ("id", "tool", "ok", "ms")})
        await events.put((name, data))

    async def work() -> None:
        turn = Turn(body.message, state, history, profile, emit)
        reply = ""
        try:
            async with asyncio.timeout(TURN_TIMEOUT_S):
                reply = await turn.run(token)
        except Exception:  # the last line of defence: the user must always get an answer
            log.exception("genie_turn_failed")
            reply = "Something went wrong on my side and I stopped. Please check your cart and try again."
            await emit("error", {"message": reply})
        finally:
            answer = {"role": "assistant", "text": reply, "cards": cards, "steps": steps}
            messages = [*history, {"role": "user", "text": body.message}, answer]
            try:
                await run_in_threadpool(_finish, conversation_id, state, messages)
            finally:
                await events.put(None)

    # The turn is its own task, started before the response: if the browser disconnects at any point,
    # the turn still finishes, is saved, and releases the conversation.
    task = asyncio.create_task(work())
    _running.add(task)
    task.add_done_callback(_running.discard)

    async def stream() -> AsyncIterator[str]:
        yield _sse("conversation", {"conversation_id": str(conversation_id)})
        while (item := await events.get()) is not None:
            yield _sse(*item)

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


def _sse(name: str, data: dict[str, Any]) -> str:
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"
