import asyncio
from collections.abc import AsyncIterator
from typing import Annotated, Self

import anyio
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from decks.agents.models import StreamEvent
from decks.api.chat.models import ChatMessage, ChatTranscript, Role, ToolCall, ToolStatus
from decks.api.payloads import QuestionResponse
from decks.limits import MESSAGE_CHARS, STREAM_PING_SECONDS


class ChatMessageCreate(BaseModel):
    """Request body to send one chat message."""

    model_config = ConfigDict(extra="forbid")

    message: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MESSAGE_CHARS.value),
    ] = Field(
        description="The text of the user message.", examples=["Make a deck for the sales team."]
    )


class ToolCallResponse(BaseModel):
    """One tool call of an assistant turn."""

    id: str = Field(description="Id of the tool call.")
    name: str = Field(description="Name of the tool.")
    status: ToolStatus = Field(description="`done` when the call has an output, else `error`.")

    @classmethod
    def from_call(cls, call: ToolCall) -> Self:
        return cls(id=call.id, name=call.name, status=call.status)


class ChatMessageResponse(BaseModel):
    """One message of the chat."""

    id: str = Field(description="Stable id of the message.")
    role: Role = Field(description="Who wrote the message.")
    text: str = Field(description="Text of the message. An assistant turn may have none.")
    tool_calls: list[ToolCallResponse] = Field(description="Tool calls of an assistant turn.")
    question: QuestionResponse | None = Field(
        description="The question that this assistant turn asks, or null."
    )

    @classmethod
    def from_message(cls, message: ChatMessage) -> Self:
        question = message.question
        return cls(
            id=message.id,
            role=message.role,
            text=message.text,
            tool_calls=[ToolCallResponse.from_call(c) for c in message.tool_calls],
            question=QuestionResponse.from_question(question) if question is not None else None,
        )


class ChatHistoryResponse(BaseModel):
    """Response body for the chat of a project: the whole transcript, oldest message first."""

    messages: list[ChatMessageResponse] = Field(description="The messages, oldest first.")
    pending_question: QuestionResponse | None = Field(
        description="The question that waits for an answer, or null."
    )

    @classmethod
    def from_transcript(cls, transcript: ChatTranscript) -> Self:
        pending = transcript.pending_question
        return cls(
            messages=[ChatMessageResponse.from_message(m) for m in transcript.messages],
            pending_question=QuestionResponse.from_question(pending)
            if pending is not None
            else None,
        )


class ServerSentEvents:
    def __init__(
        self, events: AsyncIterator[StreamEvent], *, ping_seconds: float = STREAM_PING_SECONDS.value
    ) -> None:
        self._events = events
        self._ping_seconds = ping_seconds

    def __aiter__(self) -> AsyncIterator[str]:
        return self._encode()

    async def _encode(self) -> AsyncIterator[str]:
        events = aiter(self._events)
        # The wait for the next event goes on over the pings: to cancel it would end the turn.
        waiting: asyncio.Future[StreamEvent | None] | None = None
        try:
            while True:
                waiting = waiting or asyncio.ensure_future(anext(events, None))
                done, _ = await asyncio.wait([waiting], timeout=self._ping_seconds)
                if not done:
                    yield ": ping\n\n"
                    continue
                event, waiting = waiting.result(), None
                if event is None:
                    return
                yield f"event: {event.type}\ndata: {event.model_dump_json()}\n\n"
        finally:
            if waiting is not None:
                waiting.cancel()
                with anyio.CancelScope(shield=True):
                    await asyncio.wait([waiting])
