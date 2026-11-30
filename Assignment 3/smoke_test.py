"""Step 1 smoke tests: can ADK 2.14.1 talk to Gemma4 on Lehmus through LiteLLM?

Three one-agent ADK runs, each removing one risk before we build the Painter/Critic system:
  1. text   - a plain LlmAgent answers a question.
  2. tool   - an agent with one dummy tool makes a *structured* tool call (not a call written as text).
  3. vision - a before_model_callback injects a PNG into the request; the model must describe it.
              Two different images (red square top-left, blue circle bottom-right) so a lucky guess fails.

Usage (repo root, VPN on):  .venv-a3\\Scripts\\python "Assignment 3\\smoke_test.py" [text|tool|vision ...]
Note: the loops over test cases here are a test harness, not agent orchestration. The real system
runs all rounds inside one LoopAgent.
"""

from __future__ import annotations

import asyncio
import io
import os
import socket
import sys
import time
import warnings
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from dotenv import load_dotenv
from PIL import Image, ImageDraw

from google.adk.agents import LlmAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.lite_llm import LiteLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai import types

warnings.filterwarnings("ignore", category=DeprecationWarning)
sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
OUT = HERE / "runs" / "smoke"
load_dotenv(HERE / ".env")
BASE_URL = os.environ["LEHMUS_BASE_URL"]
MODEL_ID = os.environ["LEHMUS_MODEL"]

MODEL = LiteLlm(model=f"openai/{MODEL_ID}", api_base=BASE_URL, api_key=os.environ["LEHMUS_API_KEY"])


# ---------------------------------------------------------------- helpers
def check_network() -> None:
    """Fail fast with a clear message when the Lehmus host is unreachable (VPN off)."""
    host = urlparse(BASE_URL).hostname
    try:
        socket.create_connection((host, 443), timeout=5).close()
    except OSError as exc:
        sys.exit(f"Cannot reach {host}:443 ({exc}). Connect to the University VPN and retry.")


async def run_agent(agent: LlmAgent, prompt: str) -> dict:
    """Run one agent on one user message; return final text, structured tool calls and timing."""
    runner = InMemoryRunner(agent=agent, app_name="smoke")
    session = await runner.session_service.create_session(app_name="smoke", user_id="dev")
    calls, texts, t0 = [], [], time.perf_counter()
    async for event in runner.run_async(
        user_id="dev",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=prompt)]),
    ):
        for part in (event.content.parts if event.content and event.content.parts else []):
            if part.function_call:
                calls.append((part.function_call.name, dict(part.function_call.args or {})))
                print(f"    [{event.author}] function_call {part.function_call.name}({dict(part.function_call.args or {})})")
            elif part.function_response:
                print(f"    [{event.author}] function_response {part.function_response.response}")
            elif part.text and not part.thought:
                texts.append(part.text)
                print(f"    [{event.author}] text: {part.text.strip()[:300]}")
    return {"text": "\n".join(texts).strip(), "calls": calls, "seconds": time.perf_counter() - t0}


def report(name: str, ok: bool, detail: str) -> bool:
    print(f"  => {name}: {'PASS' if ok else 'FAIL'} ({detail})\n")
    return ok


# ---------------------------------------------------------------- test 1: text
async def test_text() -> bool:
    print("[1] text")
    agent = LlmAgent(name="text_probe", model=MODEL, instruction="Answer in one word.")
    r = await run_agent(agent, "What is the capital of Finland?")
    return report("text", "helsinki" in r["text"].lower(), f"{r['seconds']:.1f}s, answer={r['text'][:60]!r}")


# ---------------------------------------------------------------- test 2: tool call
def get_secret_number(seed: int) -> dict:
    """Return the secret number derived from a seed.

    Args:
        seed: Any integer.

    Returns:
        A dict with the secret number.
    """
    return {"secret": seed * 7 + 3}


async def test_tool(trials: int = 3) -> bool:
    print(f"[2] tool call ({trials} trials)")
    passed = 0
    for i in range(1, trials + 1):
        agent = LlmAgent(
            name="tool_probe",
            model=MODEL,
            instruction="You can call tools. Use the get_secret_number tool when asked for a secret number. "
                        "After the tool returns, answer with the number only.",
            tools=[get_secret_number],
        )
        seed = 5 + i
        expected = str(seed * 7 + 3)
        print(f"  trial {i}: seed={seed}, expected {expected}")
        r = await run_agent(agent, f"What is the secret number for seed {seed}?")
        structured = any(name == "get_secret_number" for name, _ in r["calls"])
        as_text = "get_secret_number" in r["text"]  # the failure mode: call written as text
        ok = structured and expected in r["text"]
        passed += ok
        print(f"    structured_call={structured} call_as_text={as_text} correct={expected in r['text']} "
              f"({r['seconds']:.1f}s)")
    return report("tool", passed == trials, f"{passed}/{trials} trials with a structured call and correct answer")


# ---------------------------------------------------------------- test 3: vision via callback
def make_image(kind: str) -> bytes:
    img = Image.new("RGB", (200, 200), "white")
    d = ImageDraw.Draw(img)
    if kind == "red_square_top_left":
        d.rectangle([10, 10, 70, 70], fill=(220, 20, 20))
    else:  # blue_circle_bottom_right
        d.ellipse([120, 120, 190, 190], fill=(20, 40, 220))
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / f"{kind}.png")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def make_image_callback(png: bytes):
    """before_model_callback that appends the PNG as an image part to the request."""

    def inject_image(callback_context: CallbackContext, llm_request: LlmRequest) -> Optional[LlmResponse]:
        llm_request.contents.append(
            types.Content(
                role="user",
                parts=[
                    types.Part(text="Here is the image (200x200 pixels):"),
                    types.Part.from_bytes(data=png, mime_type="image/png"),
                ],
            )
        )
        summary = [(c.role, ["image" if p.inline_data else "text" for p in (c.parts or [])])
                   for c in llm_request.contents]
        print(f"    [callback] request contents: {summary}")
        return None  # None = continue with the (modified) request

    return inject_image


async def test_vision() -> bool:
    print("[3] vision through before_model_callback")
    cases = {
        "red_square_top_left": (("red",), ("top", "left")),
        "blue_circle_bottom_right": (("blue",), ("bottom", "right")),
    }
    passed = 0
    for kind, (colours, position) in cases.items():
        print(f"  case {kind}")
        agent = LlmAgent(
            name="vision_probe",
            model=MODEL,
            instruction="You describe images precisely. Base your answer only on the image you receive.",
            before_model_callback=make_image_callback(make_image(kind)),
        )
        r = await run_agent(agent, "What colour is the shape, what shape is it, and where is it in the image "
                                   "(e.g. top-left, centre, bottom-right)? Answer in one sentence.")
        low = r["text"].lower()
        ok = all(c in low for c in colours) and all(p in low for p in position)
        passed += ok
        print(f"    correct={ok} ({r['seconds']:.1f}s)")
    return report("vision", passed == len(cases), f"{passed}/{len(cases)} images described correctly")


# ---------------------------------------------------------------- main
TESTS = {"text": test_text, "tool": test_tool, "vision": test_vision}


async def main(selected: list[str]) -> int:
    check_network()
    import google.adk
    import litellm  # noqa: F401  (version print only)
    from importlib.metadata import version
    print(f"google-adk {google.adk.__version__} | litellm {version('litellm')} | python {sys.version.split()[0]}\n")
    results = {name: await TESTS[name]() for name in selected}
    print("SUMMARY: " + ", ".join(f"{k}={'PASS' if v else 'FAIL'}" for k, v in results.items()))
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    names = sys.argv[1:] or list(TESTS)
    unknown = set(names) - set(TESTS)
    if unknown:
        sys.exit(f"unknown test(s): {sorted(unknown)}; choose from {list(TESTS)}")
    sys.exit(asyncio.run(main(names)))
