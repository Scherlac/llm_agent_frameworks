"""
LangGraph agent with tool use.
Demonstrates: state machine, tool calling, streaming.
"""
from __future__ import annotations

import json
import math
import os
from typing import Annotated

from langchain_core.messages import AnyMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@tool
def calculator(expression: str) -> str:
    """Evaluate a safe mathematical expression. E.g. '2 ** 10' or 'sqrt(144)'."""
    allowed_names = {k: v for k, v in math.__dict__.items() if not k.startswith("_")}
    try:
        result = eval(expression, {"__builtins__": {}}, allowed_names)  # noqa: S307
        return str(result)
    except Exception as exc:
        return f"Error: {exc}"


@tool
def get_weather(city: str) -> str:
    """Return a mock weather report for a city (demo stub)."""
    forecasts = {
        "amsterdam": "12°C, overcast with light rain",
        "london": "9°C, partly cloudy",
        "new york": "18°C, sunny",
        "tokyo": "22°C, clear skies",
    }
    key = city.lower().strip()
    return forecasts.get(key, f"Weather data for '{city}' is unavailable (demo stub).")


@tool
def search_knowledge_base(query: str) -> str:
    """Search the internal knowledge base and return relevant snippets (demo stub)."""
    kb = {
        "chainlit": (
            "Chainlit is an open-source Python framework (Apache 2.0) for building "
            "conversational AI apps. It provides streaming, multimodal inputs, "
            "SSO, and automatic visualization of intermediate agent steps."
        ),
        "langgraph": (
            "LangGraph (MIT) is a graph-based agent orchestration library from the "
            "LangChain team. It models agents as state machines, supports "
            "multi-agent workflows, persistence, and streaming."
        ),
    }
    for keyword, snippet in kb.items():
        if keyword in query.lower():
            return snippet
    return "No relevant articles found."


TOOLS = [calculator, get_weather, search_knowledge_base]
TOOL_MAP = {t.name: t for t in TOOLS}


# ---------------------------------------------------------------------------
# Agent state & graph
# ---------------------------------------------------------------------------

class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


def build_agent(model_name: str = "gpt-4o-mini") -> StateGraph:
    llm = ChatOpenAI(model=model_name, streaming=True).bind_tools(TOOLS)

    system_prompt = SystemMessage(
        content=(
            "You are a helpful assistant with access to a calculator, a weather "
            "service, and an internal knowledge base. Use tools when appropriate. "
            "Be concise and accurate.\n\n"
            "IMPORTANT – math formatting rules:\n"
            "- Always wrap inline math in single dollar signs: $E = mc^2$\n"
            "- Always wrap block/display math in double dollar signs on their own lines:\n"
            "  $$\n"
            "  \\nabla \\cdot \\mathbf{E} = \\frac{\\rho}{\\epsilon_0}\n"
            "  $$\n"
            "- Never use bracket notation [ ... ] or \\[ ... \\] for math — "
            "the chat UI cannot render those."
        )
    )

    def call_llm(state: AgentState) -> dict:
        messages = [system_prompt] + state["messages"]
        response = llm.invoke(messages)
        return {"messages": [response]}

    def run_tools(state: AgentState) -> dict:
        last = state["messages"][-1]
        results: list[ToolMessage] = []
        for call in last.tool_calls:
            tool_fn = TOOL_MAP[call["name"]]
            output = tool_fn.invoke(call["args"])
            results.append(
                ToolMessage(content=str(output), tool_call_id=call["id"])
            )
        return {"messages": results}

    def should_continue(state: AgentState) -> str:
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "tools"
        return END

    graph = StateGraph(AgentState)
    graph.add_node("llm", call_llm)
    graph.add_node("tools", run_tools)
    graph.set_entry_point("llm")
    graph.add_conditional_edges("llm", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "llm")
    return graph.compile()


# Singleton — compiled once per process; reset by touching app.py or restarting
_agent = None


def get_agent() -> object:
    global _agent
    if _agent is None:
        _agent = build_agent(os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    return _agent


def reset_agent() -> None:
    """Force the singleton to rebuild (e.g. after config changes)."""
    global _agent
    _agent = None
