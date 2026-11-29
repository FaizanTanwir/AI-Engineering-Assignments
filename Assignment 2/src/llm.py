"""Cached client for the Lehmus models (OpenAI-compatible).

Every call is appended to data/raw/llm_log.jsonl. A call with the same model, messages
and settings is answered from that log, so drafting and judging are never repeated
(the brief: "cache the judge's outputs, and do not rerun evaluations").
"""
import hashlib
import json
import re
import threading
import time

from openai import OpenAI

from src.config import LEHMUS_API_KEY, LEHMUS_BASE_URL, LLM_LOG

_client = None


def _get_client():
    """Created on first use, so cached runs work without Lehmus credentials."""
    global _client
    if _client is None:
        _client = OpenAI(base_url=LEHMUS_BASE_URL, api_key=LEHMUS_API_KEY, timeout=180, max_retries=0)
    return _client


_cache: dict = {}
_lock = threading.Lock()

if LLM_LOG.exists():
    with LLM_LOG.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                _cache[rec["key"]] = rec


def chat(model, messages, tag="", temperature=0.0, max_tokens=1500, max_tries=4):
    """Return the model's reply text (cached)."""
    key = hashlib.sha256(json.dumps([model, messages, temperature, max_tokens], sort_keys=True).encode()).hexdigest()
    if key in _cache:
        return _cache[key]["reply"]
    last_err = None
    for i in range(max_tries):
        t0 = time.perf_counter()
        try:
            r = _get_client().chat.completions.create(model=model, messages=messages,
                                                temperature=temperature, max_tokens=max_tokens)
            reply = r.choices[0].message.content or ""
            rec = {"key": key, "tag": tag, "model": model, "messages": messages, "temperature": temperature,
                   "max_tokens": max_tokens, "reply": reply, "latency_s": round(time.perf_counter() - t0, 2),
                   "usage": r.usage.model_dump() if r.usage else None, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
            with _lock:
                with LLM_LOG.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                _cache[key] = rec
            return reply
        except Exception as e:          # timeouts, 429, 5xx: wait and retry
            last_err = e
            time.sleep(5 * 2 ** i)
    raise RuntimeError(f"Lehmus call failed after {max_tries} tries (on the university network/VPN?): {last_err!r}")


def parse_json(reply):
    """First JSON object or array in a reply (models often wrap it in ```json fences)."""
    m = re.search(r"(\{.*\}|\[.*\])", reply, re.S)
    if not m:
        raise ValueError(f"No JSON in reply: {reply[:300]!r}")
    return json.loads(m.group(1))


def lehmus_reachable(timeout=10):
    import requests
    try:
        requests.get(f"{LEHMUS_BASE_URL}/models", headers={"Authorization": f"Bearer {LEHMUS_API_KEY}"}, timeout=timeout)
        return True
    except requests.RequestException:
        return False
