"""Project paths and secrets. Every other module imports from here.

Paths are built from this file's location, so code works no matter which
folder a notebook is started from (VS Code runs notebooks inside notebooks/).
"""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent          # .../Assignment 2
DATA = ROOT / "data"
PAPERS = DATA / "papers"
RAW = DATA / "raw"
RESULTS = ROOT / "results"
ENDPOINT_LOG = RAW / "endpoint_log.jsonl"
JUDGE_LOG = RAW / "judge_scores.jsonl"
SHEET_CSV = DATA / "AI Engineering Literature.csv"     # frozen copy of the client's document list
SHEET_URL = "https://docs.google.com/spreadsheets/d/1D5OBPuy1aj7od7OCEr76brFXTEWnvQQrU2Ylq8nagcY/export?format=csv"
DOC_CATALOG = DATA / "doc_catalog.csv"
SEED = 2026

load_dotenv(ROOT / ".env")

# Optional: without a .env every notebook still runs from the cached responses (data/raw/); only a request
# that is not in the cache needs the endpoint (src/endpoint.py then stops with a clear message).
EP_BASE_URL = os.environ.get("EP_BASE_URL", "").rstrip("/")
EP_API_KEY = os.environ.get("EP_API_KEY", "")
LEHMUS_BASE_URL = os.environ.get("LEHMUS_BASE_URL", "").rstrip("/")
LEHMUS_API_KEY = os.environ.get("LEHMUS_API_KEY", "")

REQUEST_BUDGET = 1000   # hard limit from the assignment, all endpoint calls included

# Lehmus models (university network / VPN only). Drafting and judging use DIFFERENT
# models, so the judge never scores against references it wrote (self-preference bias).
DRAFT_MODEL = "wnofibsjlomanbprgbdp"    # Gemma4 26B MoE: test-set drafting (bulk work)
JUDGE_MODEL = "azsydsttjnlbfjbgqnwd"    # GPT OSS 120B: Ragas judge (quality)
EMBED_MODEL = "sxnzyzvwqxurdogkfxoe"    # embeddings for Ragas, max 512 tokens
LLM_LOG = RAW / "llm_log.jsonl"         # every Lehmus call (cached), separate from endpoint log

TESTSET_DOCS = DATA / "testset_docs.csv"     # the sampled documents
TESTSET_DRAFT = DATA / "testset_draft.csv"   # LLM drafts + automatic checks (regenerated on every run)
TESTSET_REVIEW = DATA / "testset_review.xlsx"  # human review copy: created once, never overwritten
TESTSET = DATA / "testset.csv"               # final reviewed, frozen test set (deliverable 3)
COLLECTED = DATA / "collected.jsonl"         # test set + endpoint answers and chunks, one line per question
CONSISTENCY = DATA / "consistency.jsonl"     # repeated runs of 15 questions (stability)

for _d in (RAW, RESULTS):
    _d.mkdir(parents=True, exist_ok=True)
