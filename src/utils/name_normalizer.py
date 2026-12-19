"""Normalize player names so the same player matches across platforms.

Platforms differ in accents (``Jokić`` vs ``Jokic``), punctuation
(``P.J. Washington`` vs ``PJ Washington``), case and generational suffixes
(``Jaren Jackson Jr.`` vs ``Jaren Jackson``).
"""

from __future__ import annotations

import re
import unicodedata

SUFFIXES = frozenset({"jr", "sr", "ii", "iii", "iv", "v"})


def normalize_name(name: str | None) -> str:
    """Return a comparison key for a player name.

    Strips accents, lowercases, removes periods and apostrophes, turns hyphens
    into spaces, drops a trailing generational suffix and collapses whitespace.

    Args:
        name: Player name as reported by any platform.

    Returns:
        Normalized name, or ``""`` for a missing name.
    """
    if not name:
        return ""
    decomposed = unicodedata.normalize("NFKD", name)
    ascii_name = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = re.sub(r"[.'’]", "", ascii_name.lower())
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned)
    tokens = cleaned.split()
    if len(tokens) > 1 and tokens[-1] in SUFFIXES:
        tokens = tokens[:-1]
    return " ".join(tokens)
