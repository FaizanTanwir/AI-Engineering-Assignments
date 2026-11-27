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

load_dotenv(ROOT / ".env")

EP_BASE_URL = os.environ["EP_BASE_URL"].rstrip("/")
EP_API_KEY = os.environ["EP_API_KEY"]
LEHMUS_BASE_URL = os.environ.get("LEHMUS_BASE_URL", "").rstrip("/")
LEHMUS_API_KEY = os.environ.get("LEHMUS_API_KEY", "")

REQUEST_BUDGET = 1000   # hard limit from the assignment, all endpoint calls included

for _d in (RAW, RESULTS):
    _d.mkdir(parents=True, exist_ok=True)
