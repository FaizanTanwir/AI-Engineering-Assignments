"""Run an agent and get back a validated Pydantic object, plus call metadata.

The model is asked for JSON (schema in its instructions). The answer is parsed and
validated here; if it fails, the agent gets one repair request (Lecture 5: output
parsing is a common failure, "contract/format" in Harness-Bench).

Why the schema goes in the prompt instead of response_format: the reviewers must call
tools AND return JSON, and server-enforced JSON is unreliable on vLLM-style servers
such as Lehmus (Gemma4 31B looped on whitespace under response_format). Asking for
JSON, then validating and repairing in code, works on any OpenAI-compatible server.
"""
from __future__ import annotations

import asyncio
import json
import re
import time
from typing import TypeVar

from agent_framework import Agent, Message
from pydantic import BaseModel, ValidationError

from . import config
from .models import CallMeta

T = TypeVar("T", bound=BaseModel)


class StructuredCallError(RuntimeError):
    """No valid answer after all attempts. Carries the call record, so a failed agent
    is still logged with its attempts, tokens, tool calls and latency."""

    def __init__(self, message: str, meta: CallMeta):
        super().__init__(message)
        self.meta = meta


def schema_block(model: type[BaseModel]) -> str:
    return ("Respond with ONLY one JSON object, no prose and no code fences, that validates "
            "against this JSON Schema:\n<json_schema>\n"
            + json.dumps(model.model_json_schema()) + "\n</json_schema>")


def extract_json(text: str) -> str:
    """Take the outermost {...} block; models sometimes wrap JSON in prose or fences."""
    text = re.sub(r"```(?:json)?", "", text or "")
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object in the answer")
    return text[start:end + 1]


def _usage(response, key: str) -> int:
    usage = response.usage_details or {}
    return int(usage.get(key) or 0)


def _tool_calls(response) -> list[str]:
    """Names of the tools the model called: the evidence that tools were really used."""
    names = []
    for message in response.messages or []:
        for content in message.contents or []:
            if getattr(content, "type", None) == "function_call":
                names.append(content.name)
    return names


async def run_structured(agent: Agent, prompt: str, model_cls: type[T], model_name: str,
                         max_attempts: int = 2, timeout_s: float | None = None) -> tuple[T, CallMeta]:
    """One agent call that returns a validated `model_cls`, with at most one repair.

    A failed attempt is an invalid answer, a timeout or a service error. Timeouts and
    service errors are retried as they were. An invalid answer gets a repair request that
    runs with tools off and server-enforced JSON: the model already has its answer and only
    has to rewrite it, and enforced JSON (unreliable together with tool calls) removes the
    syntax slips seen in long answers, such as a missing final brace.
    """
    timeout_s = timeout_s or config.CALL_TIMEOUT_S
    started = time.perf_counter()
    conversation: list[Message] = [Message("user", [prompt])]
    meta = CallMeta(agent=agent.name or "agent", model=model_name, latency_ms=0)
    last_error: Exception | None = None
    repair_options: dict | None = None        # set after an invalid answer
    for attempt in range(1, max_attempts + 1):
        meta.attempts = attempt
        try:
            response = await asyncio.wait_for(agent.run(conversation, options=repair_options), timeout_s)
        except TimeoutError as error:
            last_error = error
            meta.warnings.append(f"attempt {attempt}: no answer within {timeout_s:.0f} s")
            continue
        except Exception as error:  # service errors (HTTP 5xx, connection): retry once
            last_error = error
            meta.warnings.append(f"attempt {attempt}: service error ({type(error).__name__})")
            continue
        meta.input_tokens += _usage(response, "input_token_count")
        meta.output_tokens += _usage(response, "output_token_count")
        meta.tool_calls += _tool_calls(response)
        try:
            value = model_cls.model_validate_json(extract_json(response.text))
            meta.latency_ms = int((time.perf_counter() - started) * 1000)
            return value, meta
        except (ValueError, ValidationError) as error:
            last_error = error
            meta.warnings.append(f"attempt {attempt}: invalid JSON ({type(error).__name__})")
            conversation += [Message("assistant", [response.text or ""]),
                             Message("user", [f"That answer was not valid ({str(error)[:300]}). "
                                              "Answer again with the JSON object only."])]
            repair_options = {"tool_choice": "none", "response_format": model_cls}
    meta.latency_ms = int((time.perf_counter() - started) * 1000)
    raise StructuredCallError(
        f"{agent.name}: no valid JSON after {max_attempts} attempts: {last_error}", meta)
