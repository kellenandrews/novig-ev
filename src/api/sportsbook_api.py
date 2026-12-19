"""Client for The Odds API (v4) player-prop odds.

Player props are only available per event, so a league scan is one call to
list events followed by one odds call per upcoming event.
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Any

from src.api.http_client import UpstreamError, get_json
from src.core.config import HTTP_HEADERS, Settings, get_settings
from src.utils.market_mapper import get_market_by_league_key

BASE_URL = "https://api.the-odds-api.com/v4"


class SportsBookAPI:
    """Fetches upcoming events and their player-prop odds for one bookmaker."""

    def __init__(self, settings: Settings | None = None) -> None:
        """Create a client.

        Args:
            settings: Runtime settings; defaults to :func:`get_settings`.

        Raises:
            UpstreamError: If no API key is configured.
        """
        self.settings = settings or get_settings()
        if not self.settings.odds_api_key:
            raise UpstreamError("ODDS_API_KEY is not set; copy .env.example to .env and add your key")

    def get_all_props_for_league(self, league_key: str, max_games: int | None = None) -> list[dict[str, Any]]:
        """Return prop odds for every upcoming event in a league.

        Events that have already started or start more than
        ``settings.max_days_ahead`` days out are skipped, as are events the
        bookmaker has no props for.

        Args:
            league_key: The Odds API sport key, e.g. ``"basketball_nba"``.
            max_games: Stop after this many events with props.

        Returns:
            Event odds objects, each with a ``bookmakers`` list.

        Raises:
            UpstreamError: If the event list cannot be fetched.
        """
        markets = get_market_by_league_key(league_key)
        if not markets:
            return []

        events = filter_events_by_time(self._fetch_events(league_key), self.settings.max_days_ahead)

        games: list[dict[str, Any]] = []
        for index, event in enumerate(events):
            if max_games is not None and len(games) >= max_games:
                break
            if index:
                time.sleep(self.settings.request_delay)
            odds = self._fetch_props_for_event(league_key, event["id"], markets)
            if odds.get("bookmakers"):
                games.append(odds)
        return games

    def _get(self, path: str, **params: Any) -> Any:
        """GET an Odds API path with the API key attached."""
        return get_json(
            f"{BASE_URL}{path}",
            params={"apiKey": self.settings.odds_api_key, **params},
            headers=HTTP_HEADERS,
            timeout=self.settings.http_timeout,
            cache_dir=self.settings.cache_dir,
            cache_ttl=self.settings.cache_ttl,
        )

    def _fetch_events(self, league_key: str) -> list[dict[str, Any]]:
        """Return the event list for a league."""
        data = self._get(f"/sports/{league_key}/events")
        if not isinstance(data, list):
            raise UpstreamError(f"Unexpected events response for {league_key}")
        return data

    def _fetch_props_for_event(self, league_key: str, event_id: str, markets: list[str]) -> dict[str, Any]:
        """Return prop odds for one event, or an empty dict if the call fails."""
        try:
            data = self._get(
                f"/sports/{league_key}/events/{event_id}/odds",
                regions="us",
                bookmakers=self.settings.bookmaker,
                markets=",".join(markets),
                oddsFormat="american",
            )
        except UpstreamError:
            return {}
        return data if isinstance(data, dict) else {}


def parse_commence_time(value: str) -> datetime:
    """Parse an ISO-8601 timestamp, treating naive values as UTC.

    Args:
        value: Timestamp such as ``"2026-03-05T00:10:00Z"``.

    Returns:
        A timezone-aware datetime.

    Raises:
        ValueError: If the string is not ISO-8601.
    """
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def filter_events_by_time(
    events: list[dict[str, Any]], max_days_ahead: int, now: datetime | None = None
) -> list[dict[str, Any]]:
    """Keep events that have not started and start within ``max_days_ahead`` days.

    Args:
        events: Event objects with a ``commence_time`` field.
        max_days_ahead: Window length in days.
        now: Reference time (aware); defaults to the current UTC time.

    Returns:
        The events inside the window, in their original order.
    """
    now = now or datetime.now(timezone.utc)
    cutoff = now + timedelta(days=max_days_ahead)
    kept = []
    for event in events:
        try:
            start = parse_commence_time(event["commence_time"])
        except (KeyError, TypeError, ValueError):
            continue
        if now <= start <= cutoff:
            kept.append(event)
    return kept
