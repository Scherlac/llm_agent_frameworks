# Spike: Chainlit + LangGraph

Evaluation spike for AI agent UI frameworks. Selected after comparing the candidates from [fast.io/resources/best-ui-frameworks-ai-agents](https://fast.io/resources/best-ui-frameworks-ai-agents/).

## Why Chainlit + LangGraph?

| Criterion | Result |
|---|---|
| License | Apache 2.0 (Chainlit) + MIT (LangGraph) |
| Language | Python |
| Streaming | Built-in token streaming, zero config |
| Tool observability | Automatic step cards per tool call |
| Agent pattern | State machine — scales from 1 tool to multi-agent |
| Math rendering | KaTeX via `latex = true` in config |
| Production auth | Okta / Azure AD / Google SSO out of the box |

## Project structure

```
chainlit-langgraph/
├── agent.py            # LangGraph state machine + 3 demo tools
├── app.py              # Chainlit UI: streaming, step cards, starters
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
├── chainlit.md         # Welcome page shown in the chat UI
└── .chainlit/
    └── config.toml     # UI name, KaTeX enabled, telemetry off
```

## How it works

### Agent (`agent.py`)

Built with [LangGraph](https://github.com/langchain-ai/langgraph). The agent is a compiled state machine with a `llm → tools → llm → …` loop:

```
┌─────┐    tool_calls?    ┌───────┐
│ LLM │ ───── yes ──────► │ Tools │
│     │ ◄──── done ─────  │       │
└──┬──┘                   └───────┘
   │ no tool_calls
   ▼
  END
```

Three demo tools are registered:

| Tool | Description |
|---|---|
| `calculator` | Evaluates math expressions using Python's `math` module |
| `get_weather` | Returns a mock weather report for a given city |
| `search_knowledge_base` | Returns stub KB snippets about Chainlit and LangGraph |

### UI (`app.py`)

Built with [Chainlit 2.x](https://github.com/Chainlit/chainlit). Features demonstrated:

- **Token streaming** — responses appear word-by-word via `cl.Message.stream_token()`
- **Tool step cards** — every tool call + result is shown as a collapsible `cl.Step` before the final answer
- **Starter buttons** — three click-to-try prompts rendered on session start
- **Conversation memory** — `cl.user_session` preserves `HumanMessage`/`AIMessage` history across turns
- **Math rendering** — KaTeX renders `$$...$$` display math and `$...$` inline math

## Setup

```powershell
# 1. Copy and fill in your OpenAI key
Copy-Item .env.example .env
# Edit .env: set OPENAI_API_KEY=sk-...

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
chainlit run app.py --watch
# Opens http://localhost:8000
```

## Try these prompts

- `What is sqrt(1764) + 2**8?` — triggers the calculator tool
- `What's the weather in Amsterdam?` — triggers the weather tool
- `Tell me about LangGraph` — triggers the knowledge base tool
- `Show me Maxwell's equations` — demonstrates KaTeX math rendering

## Key findings

- Chainlit's `Action` in v2.x requires a `payload={}` dict (not `value=`)
- Math rendering requires `latex = true` under `[features]` in `.chainlit/config.toml` — placing it under `[UI]` is silently ignored
- The LangGraph agent singleton must be reset on `on_chat_start` after hot-reloads to pick up system prompt changes
- `astream_events(version="v2")` is the correct API for streaming both tokens and tool lifecycle events
