"""Connection check: can every role's model answer, and can the tool-using roles call a tool?

Run from the Final Project folder:  python smoke_test.py
It uses the same config.make_client() as the real system, through a MAF Agent.
Both API styles (responses, chat_completions) are tried, so you can see which one works.
"""
from __future__ import annotations

import asyncio
import os
import time

from agent_framework import Agent, tool

from triage import config

calls: list[tuple[int, int]] = []


@tool
def multiply(a: int, b: int) -> int:
    """Multiply two integers exactly."""
    calls.append((a, b))
    return a * b


async def check(role: str) -> None:
    client = config.make_client(role)
    label = f"{os.environ['LLM_API']:<16} {role:<6} {config.model_for(role):<24}"

    start = time.perf_counter()
    try:
        agent = Agent(client, "Answer briefly.", name=f"smoke_{role}", default_options=config.default_options())
        text = (await agent.run("Reply with exactly the word: OK")).text.strip()
        print(f"{label} text  {time.perf_counter() - start:5.1f}s  {'PASS' if 'OK' in text else 'FAIL'}  {text[:40]!r}")
    except Exception as exc:  # report and continue: this is a diagnostic script
        print(f"{label} text  FAIL  {type(exc).__name__}: {str(exc)[:90]}")

    if role == "guard":  # the gatekeeper never gets tools
        return
    calls.clear()
    start = time.perf_counter()
    try:
        agent = Agent(client, "Use the multiply tool for arithmetic. Never compute in your head.",
                      name=f"smoke_{role}_tool", tools=[multiply], default_options=config.default_options())
        text = (await agent.run("What is 1234 times 5678?")).text
        ok = calls == [(1234, 5678)] and "7006652" in text.replace(",", "").replace(" ", "")
        print(f"{label} tool  {time.perf_counter() - start:5.1f}s  {'PASS' if ok else 'FAIL'}  calls={calls} answer={text.strip()[:50]!r}")
    except Exception as exc:
        print(f"{label} tool  FAIL  {type(exc).__name__}: {str(exc)[:90]}")


async def main() -> None:
    for style in ("responses", "chat_completions"):
        os.environ["LLM_API"] = style
        for role in config.ROLES:
            await check(role)


if __name__ == "__main__":
    asyncio.run(main())
