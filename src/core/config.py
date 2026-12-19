"""Runtime settings, read from environment variables (and ``.env`` if present).

Defaults are documented in ``.env.example``. The DFS payout defaults describe
a 2-pick entry paying 3x, a common all-or-nothing structure; change them to
match the entry type you are evaluating.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

load_dotenv(PROJECT_ROOT / ".env")

HTTP_HEADERS: dict[str, str] = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "application/json",
}


def _env_float(name: str, default: float) -> float:
    """Read a float environment variable, falling back to ``default``."""
    value = os.getenv(name)
    return float(value) if value not in (None, "") else default


def _env_int(name: str, default: int) -> int:
    """Read an int environment variable, falling back to ``default``."""
    value = os.getenv(name)
    return int(value) if value not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    """Application settings.

    Attributes:
        odds_api_key: The Odds API key (``ODDS_API_KEY``).
        bookmaker: Sportsbook whose prices are de-vigged (``ODDS_BOOKMAKER``).
        dfs_payout_multiplier: Total payout multiple of a winning DFS entry
            (``DFS_PAYOUT_MULTIPLIER``).
        dfs_picks: Number of legs in that entry (``DFS_PICKS``).
        min_ev: Minimum expected return per leg to report (``MIN_EV``).
        http_timeout: Per-request timeout in seconds (``HTTP_TIMEOUT``).
        request_delay: Pause between per-event sportsbook calls
            (``REQUEST_DELAY``).
        max_days_ahead: Ignore events starting further out (``MAX_DAYS_AHEAD``).
        cache_dir: Directory for cached API responses; ``None`` disables
            caching (``NOVIG_CACHE_DIR``).
        cache_ttl: Seconds a cached response stays valid (``NOVIG_CACHE_TTL``).
    """

    odds_api_key: str | None = field(default_factory=lambda: os.getenv("ODDS_API_KEY") or None)
    bookmaker: str = field(default_factory=lambda: os.getenv("ODDS_BOOKMAKER", "fanduel"))
    dfs_payout_multiplier: float = field(default_factory=lambda: _env_float("DFS_PAYOUT_MULTIPLIER", 3.0))
    dfs_picks: int = field(default_factory=lambda: _env_int("DFS_PICKS", 2))
    min_ev: float = field(default_factory=lambda: _env_float("MIN_EV", 0.0))
    http_timeout: float = field(default_factory=lambda: _env_float("HTTP_TIMEOUT", 15.0))
    request_delay: float = field(default_factory=lambda: _env_float("REQUEST_DELAY", 0.5))
    max_days_ahead: int = field(default_factory=lambda: _env_int("MAX_DAYS_AHEAD", 14))
    cache_dir: Path | None = field(
        default_factory=lambda: Path(os.environ["NOVIG_CACHE_DIR"]) if os.getenv("NOVIG_CACHE_DIR") else None
    )
    cache_ttl: int = field(default_factory=lambda: _env_int("NOVIG_CACHE_TTL", 300))


def get_settings() -> Settings:
    """Return settings built from the current environment."""
    return Settings()
