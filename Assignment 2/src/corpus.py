"""Helpers for the document collection: the client's sheet and the PDFs from the ZIP."""
import random
import re
import unicodedata

import pandas as pd
import pymupdf
import requests

from src.config import SEED, SHEET_CSV, SHEET_URL

# 18 PDFs have minor internal defects (e.g. broken colour-space objects in images) that make
# MuPDF print errors; their text extracts normally, so the messages are silenced.
pymupdf.TOOLS.mupdf_display_errors(False)


def load_sheet():
    """The client's document list. Downloaded once, then always read from the frozen copy."""
    if not SHEET_CSV.exists():
        r = requests.get(SHEET_URL, timeout=60)
        r.raise_for_status()
        SHEET_CSV.write_bytes(r.content)
    # Row 1 is the sheet's title ("AI Engineering Course Literature, ..."), row 2 the headers.
    df = pd.read_csv(SHEET_CSV, skiprows=1, encoding="utf-8")
    df.columns = [c.strip().lower() for c in df.columns]
    df["title"] = df["title"].str.strip()
    df["url"] = df["url"].str.strip()
    return df


def norm(s):
    """Lower-case, ASCII, letters/digits only: for comparing titles with file names."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def file_stem(file_name):
    """'175 - WOLF.pdf' -> 'WOLF'"""
    return re.sub(r"^\d+\s*-\s*", "", file_name).removesuffix(".pdf")


def file_num(file_name):
    return int(file_name.split(" ", 1)[0])


def clean_text(t):
    """Join words hyphenated across line breaks and collapse whitespace."""
    t = re.sub(r"­\s*", "", t)                      # soft hyphens
    t = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", t)
    return re.sub(r"\s+", " ", t).strip()


def read_pdf(path):
    """Text of every page (cleaned). Returns [] if the file cannot be opened."""
    try:
        with pymupdf.open(path) as doc:
            return [clean_text(p.get_text()) for p in doc]
    except Exception:
        return []


_BAD = re.compile(
    r"\[\d|et al|https?:|www\.|doi|arxiv|@|\bfig(ure)?\b|\btable\b|\bsection\b|\bappendix\b"
    r"|\(\d{4}\)|\d{4}[a-z]?\)|\bequation\b|\beq\.",
    re.I,
)


_FUNCTION_WORDS = {"the", "a", "an", "of", "to", "in", "and", "is", "are", "that", "for", "on", "with", "as",
                   "by", "this", "it", "be", "can", "we", "their", "from", "which", "not", "more"}


def _good_sentence(s):
    """True for a sentence of normal prose (not a table row, author list, caption or label)."""
    words = s.split()
    if not 15 <= len(words) <= 30:
        return False
    if not (s[0].isupper() and s.endswith(".")):
        return False
    if _BAD.search(s) or "n/a" in s or ":" in s[:25] or re.search(r"\. [a-z]", s):   # last: merged caption
        return False
    letters = sum(ch.isalpha() for ch in s)
    digits = sum(ch.isdigit() for ch in s)
    if letters / len(s) < 0.75 or digits / len(s) > 0.03:
        return False
    lower = [w.strip(",.;()").lower() for w in words]
    capitalised = sum(w[0].isupper() for w in words[1:]) / (len(words) - 1)
    return (sum(w in _FUNCTION_WORDS for w in lower) >= 4    # real prose has function words
            and capitalised <= 0.25                          # name lists / titles do not
            and s.count(",") <= 3)


def sentences(page_text):
    return re.split(r"(?<=[.!?])\s+(?=[A-Z])", page_text)


def pick_probe_sentence(pages, file_name):
    """A distinctive 15-30 word sentence from the middle of the document.

    Looks at the 25%-60% range of pages first (skips title page, abstract and the
    reference list at the end), falls back to all pages. The random choice is seeded
    with SEED + file name, so the same file always gives the same sentence.
    Returns (sentence, page_number_1_based) or (None, None).
    """
    rng = random.Random(f"{SEED}-{file_name}")
    n = len(pages)
    middle = range(int(n * 0.25), max(int(n * 0.6), int(n * 0.25) + 1)) if n >= 3 else range(n)
    for page_range in (middle, range(n)):
        cands = [(s, i + 1) for i in page_range for s in sentences(pages[i]) if _good_sentence(s)]
        if cands:
            return rng.choice(cands)
    return None, None
