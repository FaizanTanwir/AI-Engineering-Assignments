"""Cached, rate-limit-aware client for the LiteratureExplorer endpoint.

Every request and response is appended to data/raw/endpoint_log.jsonl
(deliverable 4). A request that already has a successful logged response is
never sent again, so re-running a notebook costs zero endpoint requests.

Never logged: the base URL and the real API key (both are secret).
"""
import hashlib
import json
import re
import threading
import time

import requests

from src.config import ENDPOINT_LOG, EP_API_KEY, EP_BASE_URL, REQUEST_BUDGET

RETRY_STATUSES = (429, 502, 503, 504)

_cache: dict = {}
_lock = threading.Lock()
_n_sent = 0          # every HTTP attempt ever made, including failed ones


def _load_log():
    global _n_sent
    if not ENDPOINT_LOG.exists():
        return
    with ENDPOINT_LOG.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            _n_sent += len(rec["attempts"])
            # Failed attempts stay in the log, but are not cached, so they get retried.
            if rec.get("once") or (rec["status"] is not None and rec["status"] not in RETRY_STATUSES):
                _cache[rec["key"]] = rec


_load_log()


def dumps_line(obj):
    """One JSON line. Unicode line/paragraph separators (U+2028/U+2029, which occur in the endpoint's chunk
    text) are escaped: identical data when parsed, but editors no longer treat them as line breaks."""
    return json.dumps(obj, ensure_ascii=False).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def save_jsonl(df, path):
    """Write a DataFrame as JSON lines (used for collected.jsonl and consistency.jsonl)."""
    with open(path, "w", encoding="utf-8") as f:
        for rec in json.loads(df.to_json(orient="records", force_ascii=False)):
            f.write(dumps_line(rec) + "\n")


def _count_request():
    global _n_sent
    with _lock:              # the notebooks call the endpoint from 2 threads at once
        _n_sent += 1


def _make_key(route, payload, raw_body, tag, run, headers, method="POST"):
    parts = [route, payload, raw_body, tag, run, headers] + ([method] if method != "POST" else [])
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def call_endpoint(route, payload=None, tag="main", run=0, headers=None, raw_body=None, max_tries=4,
                  method="POST", once=False):
    """POST to the endpoint, or return the cached response.

    route     "/v1/chat/completions" or "/v1/context"
    tag       what the call is for ("probe", "main", "coverage", ...); part of the cache key
    run       change it to repeat the same request on purpose (consistency tests)
    headers   only for error-handling tests (fake keys); the default uses the real key
    raw_body  only for malformed-request tests; sent instead of json.dumps(payload)
    method    "POST" (default) or e.g. "GET" for the error-handling tests
    once      error-handling tests: send exactly once and cache whatever status comes back (also 5xx)
    """
    key = _make_key(route, payload, raw_body, tag, run, headers, method)
    if key in _cache:
        return _cache[key]
    if not EP_BASE_URL:
        raise RuntimeError(f"Not in the cache ({route}, tag={tag!r}) and no endpoint configured: "
                           "set EP_BASE_URL and EP_API_KEY in Assignment 2/.env (see .env.example).")
    if once:
        max_tries = 1
    with _lock:
        if _n_sent >= REQUEST_BUDGET:
            raise RuntimeError(f"Request budget reached ({_n_sent}/{REQUEST_BUDGET}).")

    h = headers if headers is not None else {
        "Authorization": f"Bearer {EP_API_KEY}", "Content-Type": "application/json"}
    data = raw_body if raw_body is not None else json.dumps(payload)
    attempts, body = [], None

    for i in range(max_tries):
        last = i == max_tries - 1
        t0 = time.perf_counter()
        try:
            r = requests.request(method, f"{EP_BASE_URL}{route}", headers=h,
                                 data=data if method != "GET" else None, timeout=120)
            attempts.append({"status": r.status_code, "latency_s": round(time.perf_counter() - t0, 3)})
            if r.status_code in RETRY_STATUSES and not last:
                time.sleep(5 * 2 ** i)            # polite backoff: 5, 10, 20 s
                continue
            try:
                body = r.json()
            except ValueError:
                body = {"_non_json": r.text[:2000]}
            break
        except requests.RequestException as e:
            attempts.append({"status": None, "latency_s": round(time.perf_counter() - t0, 3),
                             "error": repr(e)})
            if not last:
                time.sleep(5 * 2 ** i)
        finally:
            _count_request()

    rec = {
        "key": key, "route": route, "payload": payload, "raw_body": raw_body,
        "custom_headers": headers is not None, "tag": tag, "run": run, "method": method,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "attempts": attempts,
        "status": attempts[-1]["status"], "latency_s": attempts[-1]["latency_s"], "body": body,
    }
    if once:
        rec["once"] = True
    with _lock:
        with ENDPOINT_LOG.open("a", encoding="utf-8") as f:
            f.write(dumps_line(rec) + "\n")
        if rec["status"] is not None and (once or rec["status"] not in RETRY_STATUSES):
            _cache[key] = rec
    return rec


def record_external(tag, run, payload, fn):
    """Run a request made outside call_endpoint (e.g. with the official openai client) once, and log it like
    any other request: counted, cached, never repeated. fn() must return (status, body)."""
    key = _make_key("external", payload, None, tag, run, None)
    if key in _cache:
        return _cache[key]
    if not EP_BASE_URL:
        raise RuntimeError(f"Not in the cache (external, tag={tag!r}) and no endpoint configured (see .env.example).")
    t0 = time.perf_counter()
    try:
        status, body = fn()
    except Exception as e:
        status, body = None, {"_exception": repr(e)[:1000]}
    finally:
        _count_request()
    rec = {"key": key, "route": "external", "payload": payload, "raw_body": None, "custom_headers": False,
           "tag": tag, "run": run, "method": "POST", "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "attempts": [{"status": status, "latency_s": round(time.perf_counter() - t0, 3)}],
           "status": status, "latency_s": round(time.perf_counter() - t0, 3), "body": body, "once": True}
    with _lock:
        with ENDPOINT_LOG.open("a", encoding="utf-8") as f:
            f.write(dumps_line(rec) + "\n")
        _cache[key] = rec
    return rec


_REFUSAL = re.compile(r"^\s*(sorry,?\s*)?i (don't|do not) (know|have the information)", re.I)


def is_refusal(text):
    """The endpoint's refusals: "I don't know." (most), "Sorry, I don't know the answer ... based on the provided
    context.", "Sorry, I don't have the information ...". Short answers starting like that make no factual claim.
    Answers saying "The context does not provide ..." and then giving partial information are NOT refusals."""
    t = str(text or "")
    return bool(_REFUSAL.match(t)) and len(t) < 200


def requests_used():
    """Total HTTP requests sent to the endpoint so far (counts against the ~1,000 budget)."""
    return _n_sent


def ask(q, tag="main", run=0, history=None):
    """Retrieval + generation. history = earlier turns, for multi-turn tests."""
    msgs = (history or []) + [{"role": "user", "content": q}]
    return call_endpoint("/v1/chat/completions", {"messages": msgs}, tag, run)


def retrieve(q, tag="main", run=0):
    """Retrieval only: the chunks the knowledge base returns for q."""
    return call_endpoint("/v1/context", {"query": q}, tag, run)


# ---------------------------------------------------------------------------
# Response parsers (format confirmed in 01_probe.ipynb).
#   /v1/context          -> {"query", "contexts": [{"text", "score", "source", "page"}, ...]}
#   /v1/chat/completions -> OpenAI chat.completion + "contexts" (same shape) + "sources"
# Both work on either route, since both return "contexts".
# ---------------------------------------------------------------------------

def answer_text(rec):
    return rec["body"]["choices"][0]["message"]["content"]


def chunks(rec):
    return rec["body"].get("contexts", [])


def chunk_texts(rec):
    return [c["text"] for c in chunks(rec)]


def chunk_sources(rec):
    return [c["source"] for c in chunks(rec)]


def chunk_scores(rec):
    return [c["score"] for c in chunks(rec)]


def chunk_pages(rec):
    return [c.get("page") for c in chunks(rec)]
