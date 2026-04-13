"""
Chainlit front-end for the LangGraph agent spike.

Key Chainlit features demonstrated:
  - Streaming token output (cl.Message with stream)
  - Intermediate step cards (cl.Step) for every tool call + result
  - Chat session isolation (cl.user_session)
  - Starter suggestions shown on first load
"""
from __future__ import annotations

import os

import chainlit as cl
from dotenv import load_dotenv
from langchain_core.messages import AIMessageChunk, HumanMessage

from agent import TOOL_MAP, get_agent, reset_agent

load_dotenv()


# ---------------------------------------------------------------------------
# Lifecycle hooks
# ---------------------------------------------------------------------------

@cl.on_chat_start
async def on_start() -> None:
    """Initialize a fresh message history for this session."""
    reset_agent()  # ensure latest system prompt is used after hot-reload
    cl.user_session.set("history", [])

    # Starter suggestions (shown as clickable buttons in the UI)
    await cl.Message(
        content=(
            "Hi! I'm an agent built with **Chainlit + LangGraph**. "
            "I can use tools like a calculator, weather lookup, and a knowledge base.\n\n"
            "Try one of these:"
        ),
        actions=[
            cl.Action(name="starter", payload={"text": "What is sqrt(1764) + 2**8?"}, label="🧮 Calculator"),
            cl.Action(name="starter", payload={"text": "What's the weather in Amsterdam?"}, label="🌤 Weather"),
            cl.Action(name="starter", payload={"text": "Tell me about Chainlit"}, label="📚 Knowledge base"),
        ],
    ).send()


@cl.action_callback("starter")
async def on_starter(action: cl.Action) -> None:
    """Handle starter button clicks — treat them as user messages."""
    await on_message(cl.Message(content=action.payload["text"]))


# ---------------------------------------------------------------------------
# Message handler
# ---------------------------------------------------------------------------

@cl.on_message
async def on_message(message: cl.Message) -> None:
    history: list = cl.user_session.get("history", [])
    history.append(HumanMessage(content=message.content))

    agent = get_agent()
    reply = cl.Message(content="")
    tool_steps: dict[str, cl.Step] = {}

    async for event in agent.astream_events(
        {"messages": history},
        version="v2",
        config={"recursion_limit": 20},
    ):
        kind = event["event"]

        # --- Streaming LLM tokens ---
        if kind == "on_chat_model_stream":
            chunk: AIMessageChunk = event["data"]["chunk"]
            token = chunk.content
            if isinstance(token, str) and token:
                await reply.stream_token(token)

        # --- Tool call started ---
        elif kind == "on_tool_start":
            name = event["name"]
            inputs = event["data"].get("input", {})
            step = cl.Step(name=f"🔧 {name}", type="tool", show_input=True)
            step.input = _format_inputs(inputs)
            await step.send()
            tool_steps[event["run_id"]] = step

        # --- Tool call finished ---
        elif kind == "on_tool_end":
            run_id = event["run_id"]
            step = tool_steps.pop(run_id, None)
            if step:
                output = event["data"].get("output", "")
                step.output = str(output)
                await step.update()

    await reply.send()

    # Persist the final AI message for conversation memory
    last_ai = reply.content
    if last_ai:
        from langchain_core.messages import AIMessage
        history.append(AIMessage(content=last_ai))
    cl.user_session.set("history", history)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _format_inputs(inputs: object) -> str:
    if isinstance(inputs, dict):
        return ", ".join(f"{k}={v!r}" for k, v in inputs.items())
    return str(inputs)
