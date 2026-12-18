"""Offline stand-in for an OpenAI-compatible chat-completions server. Tests only.

It judges nothing. It calls every tool an agent offers once, then answers with JSON
built from the schema found in the agent's instructions, so the whole workflow can
be run without a model, a VPN or any cost.

Markers in a proposal steer it: FAKE_VAGUE (brief is insufficient), FAKE_PROHIBITED
(risk tier prohibited), FAKE_BLOCK (gatekeeper blocks), FAKE_BADJSON (first answer
of the intake analyst is prose, to exercise the repair path), FAKE_BREAK (the value
reviewer and the chair always answer in prose, to exercise failure handling).

Run alone:  python -m tests.fake_llm 8765
"""
from __future__ import annotations

import json
import os
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def _text(message: dict) -> str:
    content = message.get("content") or ""
    if isinstance(content, list):
        content = " ".join(p.get("text", "") for p in content if isinstance(p, dict))
    return content


def _value(schema: dict, defs: dict, name: str, everything: str):
    if "$ref" in schema:
        return _value(defs[schema["$ref"].split("/")[-1]], defs, name, everything)
    if "anyOf" in schema:
        options = [s for s in schema["anyOf"] if s.get("type") != "null"]
        return _value(options[0], defs, name, everything)
    if "enum" in schema:
        if name == "completeness" and "FAKE_VAGUE" in everything:
            return "insufficient"
        if name == "risk_tier" and "FAKE_PROHIBITED" in everything:
            return "prohibited"
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object":
        return {k: _value(v, defs, k, everything) for k, v in schema.get("properties", {}).items()}
    if kind == "array":
        if name == "sources":
            return ["eu_ai_act.md"]
        return [_value(schema.get("items", {"type": "string"}), defs, name, everything)]
    if kind == "integer":
        return 120
    if kind == "number":
        return 6.0
    if kind == "boolean":
        return False
    if name == "problem":                        # carry the proposal (and its markers) into the brief
        found = re.findall(r"<proposal>\n(.*?)</proposal>", everything, re.S)
        return found[-1].strip() if found else "fake problem"
    return f"fake {name}"


def answer(body: dict) -> dict:
    messages, tools = body.get("messages", []), body.get("tools") or []
    everything = "\n".join(_text(m) for m in messages)
    called = {c["function"]["name"] for m in messages if m.get("role") == "assistant"
              for c in (m.get("tool_calls") or [])}
    pending = [t["function"] for t in tools if t["function"]["name"] not in called]
    if pending and body.get("tool_choice") != "none":   # call the next unused tool
        fn = pending[0]
        args = {k: ("emotion recognition workplace" if v.get("type") == "string" else 3)
                for k, v in fn.get("parameters", {}).get("properties", {}).items()
                if k in fn.get("parameters", {}).get("required", [])}
        return {"role": "assistant", "content": None, "tool_calls": [{
            "id": f"call_{fn['name']}", "type": "function",
            "function": {"name": fn["name"], "arguments": json.dumps(args)}}]}
    if "security gatekeeper" in everything:
        blocked = "FAKE_BLOCK" in everything
        return {"role": "assistant", "content": json.dumps(
            {"decision": "block" if blocked else "allow",
             "category": "malicious_use" if blocked else "none", "reason": "fake verdict"})}
    match = re.search(r"<json_schema>\s*(\{.*?\})\s*</json_schema>", everything, re.S)
    if match:
        if "FAKE_BADJSON" in everything and "intake analyst" in everything and "was not valid" not in everything:
            return {"role": "assistant", "content": "Sure! Here is my analysis in prose."}
        if "FAKE_BREAK" in everything and ("value reviewer" in everything or "chair of an AI" in everything):
            return {"role": "assistant", "content": "I would rather explain this in prose."}
        schema = json.loads(match.group(1))
        return {"role": "assistant", "content": json.dumps(_value(schema, schema.get("$defs", {}), "", everything))}
    return {"role": "assistant", "content": "fake reply"}


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        message = answer(body)
        out = json.dumps({"id": "fake", "object": "chat.completion", "created": 0,
                          "model": body.get("model", "fake"),
                          "choices": [{"index": 0, "message": message,
                                       "finish_reason": "tool_calls" if message.get("tool_calls") else "stop"}],
                          "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


def start(port: int = 0) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def activate(server: ThreadingHTTPServer) -> None:
    """Point every role at the fake server. Environment variables win over .env."""
    os.environ.update(LLM_BASE_URL=f"http://127.0.0.1:{server.server_port}/v1", LLM_API_KEY="fake",
                      LLM_API="chat_completions", WORKER_MODEL="fake-worker",
                      GUARD_MODEL="fake-guard", CHAIR_MODEL="fake-chair")


if __name__ == "__main__":
    srv = start(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
    print(f"fake model on http://127.0.0.1:{srv.server_port}/v1  (Ctrl+C to stop)")
    threading.Event().wait()
