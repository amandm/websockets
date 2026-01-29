"""FastAPI application with WebSocket endpoint for streaming chat."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .agent import (
    ConversationContext,
    create_preset_agent,
    create_tutor_agent,
    generate_presets,
    stream_response,
)
from .config import get_config
from .models import ChatMessage, ErrorMessage, PresetQueries, StreamChunk, StreamDone

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - initialize agents on startup."""
    logger.info("Starting Japanese Learning Chatbot...")
    config = get_config()
    logger.info(f"Using model: {config.llm.model}")

    # Create agents and store in app state
    app.state.tutor_agent = create_tutor_agent()
    app.state.preset_agent = create_preset_agent()

    yield

    logger.info("Shutting down...")


app = FastAPI(
    title="Japanese Learning Chatbot",
    description="WebSocket-based Japanese language tutor with streaming responses",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS
config = get_config()
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.app.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "message": "Japanese Learning Chatbot API"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for streaming chat.

    Protocol:
    1. Client connects
    2. Client sends: {"type": "message", "content": "..."}
    3. Server streams: {"type": "stream", "content": "..."}  (multiple)
    4. Server sends: {"type": "done"}
    5. Server sends: {"type": "presets", "queries": [...]}

    The WebSocket stays open for multiple message exchanges.
    """
    await websocket.accept()
    logger.info("WebSocket connection established")

    # Create conversation context for this connection
    context = ConversationContext(history=[])

    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            logger.info(f"Received message: {data}")

            try:
                # Parse incoming message
                message = ChatMessage.model_validate(data)
            except Exception as e:
                error = ErrorMessage(message=f"Invalid message format: {e}")
                await websocket.send_json(error.model_dump())
                continue

            # Add user message to context
            context.add_user_message(message.content)

            # Stream response back to client
            full_response = ""

            try:
                async for chunk in stream_response(
                    app.state.tutor_agent,
                    message.content,
                    context,
                ):
                    # Send each chunk as it arrives
                    stream_chunk = StreamChunk(content=chunk)
                    await websocket.send_json(stream_chunk.model_dump())
                    full_response += chunk

                # Signal streaming is done
                done = StreamDone()
                await websocket.send_json(done.model_dump())

                # Add assistant response to context
                context.add_assistant_message(full_response)

                # Generate and send preset follow-up questions
                presets = await generate_presets(
                    app.state.preset_agent,
                    message.content,
                    full_response,
                )
                preset_msg = PresetQueries(queries=presets)
                await websocket.send_json(preset_msg.model_dump())
                logger.info(f"Sent presets: {presets}")

            except Exception as e:
                logger.error(f"Error during streaming: {e}")
                error = ErrorMessage(message=f"Error generating response: {e}")
                await websocket.send_json(error.model_dump())

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")


def main():
    """Run the application with uvicorn."""
    import uvicorn

    config = get_config()
    uvicorn.run(
        "japanese_chatbot.main:app",
        host=config.app.host,
        port=config.app.port,
        reload=True,
    )


if __name__ == "__main__":
    main()
