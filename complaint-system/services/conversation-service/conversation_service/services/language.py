"""Lightweight English vs Roman-Urdu detection.

Roman Urdu is written in Latin script, so general language detectors fail on it.
We use a keyword/ratio heuristic over common Roman-Urdu function words — good
enough to choose the response language (the LLM can refine this when available).
"""

from __future__ import annotations

import re

# Distinctly Roman-Urdu tokens. Words that are also common English ("gas", "main",
# "par") are deliberately excluded to avoid false positives on English input.
_ROMAN_URDU_WORDS = {
    "hai", "hain", "nahi", "nahin", "mera", "meri", "mere", "kya", "ko", "ka", "ki", "ke",
    "mein", "raha", "rahi", "rha", "rhi", "hora", "horaha", "gaya", "gayi",
    "bijli", "pani", "shikayat", "karna", "karo", "karein", "bohat", "bahut", "boht",
    "ghar", "ilaqa", "ilaqe", "masla", "aata", "aati", "wala", "wali",
    "abhi", "yahan", "yahaan", "kab", "kyun", "theek", "acha", "bandish", "rasao",
}


def detect_language(text: str) -> str:
    """Return 'ur' for Roman Urdu, otherwise 'en'."""
    tokens = re.findall(r"[a-z']+", (text or "").lower())
    if not tokens:
        return "en"
    hits = sum(1 for token in tokens if token in _ROMAN_URDU_WORDS)
    if hits >= 2 or hits / len(tokens) > 0.25:
        return "ur"
    return "en"
