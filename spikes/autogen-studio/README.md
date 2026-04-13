# Spike: AutoGen Studio

Evaluation spike for [AutoGen Studio](https://microsoft.github.io/autogenstudio-ui/) — Microsoft's visual, no-code UI for building and running multi-agent workflows on top of the [AutoGen](https://github.com/microsoft/autogen) framework.

## Why AutoGen Studio?

| Criterion | Result |
|---|---|
| License | MIT |
| Language | Python (agents) + React (UI) |
| Approach | Visual drag-and-drop team builder + JSON component config |
| Multi-agent | First-class: teams, round-robin, selector, swarm patterns |
| Tool use | Declarative tools defined per agent in JSON |
| UI | Self-hosted web UI (`autogenstudio ui`) |
| Code execution | Sandboxed Docker or local code executor built in |
| Headless | Full Python API via `autogen-agentchat` + `autogen-ext` |

## Comparison with Chainlit + LangGraph

| | Chainlit + LangGraph | AutoGen Studio |
|---|---|---|
| UI style | Developer-written chat UI | Visual no-code builder |
| Agent config | Python code (state machine) | JSON component spec |
| Multi-agent | Manual graph edges | Built-in team patterns |
| Streaming | Yes (token level) | Yes (message level) |
| Observability | `cl.Step` cards | Built-in run trace timeline |
| Best for | Code-first, custom UIs | Rapid prototyping, non-dev team hand-off |

## Project structure

```
autogen-studio/
├── team.json           # Declarative 2-agent team (planner + executor)
├── run_team.py         # Headless runner — no UI needed for testing
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
├── .env                # Your local secrets (git-ignored)
└── .autogenstudio/     # AutoGen Studio app data & SQLite DB
```

## How it works

### Team design (`team.json`)

A `RoundRobinGroupChat` with two `AssistantAgent` participants:

```
User task
    │
    ▼
┌──────────┐    turn 1    ┌──────────┐
│ planner  │ ──────────►  │ executor │
│          │ ◄──────────  │ (tools)  │
└──────────┘    turn 2    └──────────┘
    │
    │  (planner says TERMINATE)
    ▼
  END
```

| Agent | Role |
|---|---|
| `planner` | Breaks the task into numbered steps, synthesises the final answer, says `TERMINATE` |
| `executor` | Calls tools (calculator, weather, knowledge base) and reports results |

### Headless runner (`run_team.py`)

Loads `team.json` via the AutoGen component registry and streams agent messages to the terminal. Useful for CI or quick verification without launching the UI.

### AutoGen Studio UI

A full web UI for visually building teams, running sessions, and inspecting trace timelines.

## Setup

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure your key
Copy-Item .env.example .env
# Edit .env: set OPENAI_API_KEY=sk-...

# 3a. Run headlessly
cd spikes\autogen-studio
python run_team.py "What is sqrt(1764) and what is the weather in Amsterdam?"

# 3b. Run the visual UI
autogenstudio ui --port 8081 --appdir .autogenstudio
# Opens http://localhost:8081
```

## Key findings

- AutoGen Studio stores all teams, agents, and run history in a local SQLite database under `--appdir`
- The JSON component spec (`provider`, `component_type`, `config`) is the canonical way to define agents — the UI serialises/deserialises the same format
- `RoundRobinGroupChat` is the simplest team pattern; `SelectorGroupChat` uses an LLM to route turns dynamically; `Swarm` allows agents to hand off autonomously
- Tools are registered per-agent in the JSON `tools` array — each tool is itself a component spec
- The headless `run_stream()` API is identical whether the team was built in the UI or in code
- `OPENAI_API_KEY` must be set in the shell environment (or `.env`) before starting the UI — the Studio does not have its own secrets manager
