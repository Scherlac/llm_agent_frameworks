"""
run_team.py — run the spike team from team.json headlessly (no UI).
Usage:
    python run_team.py "What is sqrt(1764) and what is the weather in Amsterdam?"
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


async def main(task: str) -> None:
    from autogen_agentchat.teams import BaseGroupChat

    config = json.loads(Path("team.json").read_text())
    team = BaseGroupChat.load_component(config)

    print(f"\n{'='*60}")
    print(f"TASK: {task}")
    print(f"{'='*60}\n")

    async for message in team.run_stream(task=task):
        # TaskResult arrives at the end; individual messages have .source + .content
        if hasattr(message, "source"):
            print(f"[{message.source}] {message.content}\n")
        else:
            # TaskResult summary
            print(f"\n{'='*60}")
            print(f"STOP REASON: {message.stop_reason}")
            print(f"{'='*60}")


if __name__ == "__main__":
    task = " ".join(sys.argv[1:]) or "What is sqrt(1764)? Also, what is the weather in Amsterdam?"
    asyncio.run(main(task))
