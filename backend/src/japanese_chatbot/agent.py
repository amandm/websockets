"""Pydantic AI agent for Japanese language tutoring."""

import json
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass

from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel

from .config import get_config, get_settings

# Load .env file to set OPENAI_API_KEY environment variable
# pydantic-ai reads API key from env vars automatically
load_dotenv()


@dataclass
class ConversationContext:
    """Context for the conversation, tracking message history."""

    history: list[dict[str, str]]

    def add_user_message(self, content: str) -> None:
        """Add a user message to history."""
        self.history.append({"role": "user", "content": content})

    def add_assistant_message(self, content: str) -> None:
        """Add an assistant message to history."""
        self.history.append({"role": "assistant", "content": content})

    def get_context_string(self) -> str:
        """Get formatted conversation history for context."""
        if not self.history:
            return ""
        lines = []
        for msg in self.history[-6:]:  # Last 6 messages for context
            role = "Student" if msg["role"] == "user" else "Tutor"
            lines.append(f"{role}: {msg['content']}")
        return "\n".join(lines)


def create_tutor_agent() -> Agent[ConversationContext, str]:
    """Create the Japanese tutor agent."""
    config = get_config()

    # pydantic-ai reads OPENAI_API_KEY from environment automatically
    model = OpenAIModel(config.llm.model)

    agent = Agent(
        model=model,
        system_prompt=config.prompts.system,
        deps_type=ConversationContext,
        output_type=str,
    )

    return agent


def create_preset_agent() -> Agent[str, list[str]]:
    """Create agent for generating preset follow-up questions."""
    config = get_config()

    model = OpenAIModel(config.llm.model)

    agent = Agent(
        model=model,
        system_prompt=config.prompts.preset_generator,
        deps_type=str,
        output_type=list[str],
    )

    return agent


async def stream_response(
    agent: Agent[ConversationContext, str],
    message: str,
    context: ConversationContext,
) -> AsyncIterator[str]:
    """Stream response from the tutor agent.

    This is the core WebSocket streaming logic:
    - Takes a user message
    - Streams back response chunks as they're generated
    - Yields individual text chunks for real-time display
    """
    # Build prompt with conversation history
    history_context = context.get_context_string()
    if history_context:
        full_prompt = f"Previous conversation:\n{history_context}\n\nStudent's new question: {message}"
    else:
        full_prompt = message

    # Stream the response using pydantic-ai's streaming
    async with agent.run_stream(full_prompt, deps=context) as result:
        async for chunk in result.stream_text(delta=True):
            yield chunk


async def generate_presets(
    agent: Agent[str, list[str]],
    user_message: str,
    assistant_response: str,
) -> list[str]:
    """Generate preset follow-up questions based on the conversation."""
    context = f"User asked: {user_message}\n\nAssistant responded: {assistant_response[:500]}..."

    try:
        result = await agent.run(context, deps=context)
        # The agent should return a list of strings directly
        if isinstance(result.output, list):
            return result.output[:3]  # Ensure max 3 questions

        # Fallback: try to parse as JSON if string
        if isinstance(result.output, str):
            parsed = json.loads(result.output)
            if isinstance(parsed, list):
                return [str(q) for q in parsed[:3]]

    except Exception:
        pass

    # Default fallback questions
    return [
        "Can you give me more examples?",
        "How do I use this in a sentence?",
        "What's the polite form?",
    ]
