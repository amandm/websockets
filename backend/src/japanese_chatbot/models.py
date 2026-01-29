"""Pydantic models for WebSocket messages."""

from typing import Literal

from pydantic import BaseModel


class ChatMessage(BaseModel):
    """Incoming message from client."""

    type: Literal["message"] = "message"
    content: str


class StreamChunk(BaseModel):
    """Streaming response chunk sent to client."""

    type: Literal["stream"] = "stream"
    content: str


class StreamDone(BaseModel):
    """Signal that streaming is complete."""

    type: Literal["done"] = "done"


class PresetQueries(BaseModel):
    """Suggested follow-up questions."""

    type: Literal["presets"] = "presets"
    queries: list[str]


class ErrorMessage(BaseModel):
    """Error message sent to client."""

    type: Literal["error"] = "error"
    message: str


# Union type for all outgoing messages
OutgoingMessage = StreamChunk | StreamDone | PresetQueries | ErrorMessage
