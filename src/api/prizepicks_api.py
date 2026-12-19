"""Client for PrizePicks' public projections feed.

The feed is a JSON:API document: ``data`` holds projections and ``included``
holds the referenced players. Projections are joined to players by id and
converted to :class:`~src.core.prop_creator.DFSProp`.
"""

from __future__ import annotations

from typing import Any

from src.api.http_client import UpstreamError, get_json
from src.core.config import HTTP_HEADERS, Settings, get_settings
from src.core.prop_creator import STANDARD, DFSProp, create_dfs_prop

PRIZEPICKS_URL = "https://partner-api.prizepicks.com/projections"
PLATFORM = "prizepicks"


class PrizePicksAPI:
    """Fetches PrizePicks projections and normalizes them to :class:`DFSProp`."""

    def __init__(self, settings: Settings | None = None) -> None:
        """Create a client.

        Args:
            settings: Runtime settings; defaults to :func:`get_settings`.
        """
        self.settings = settings or get_settings()

    def get_all_data(self) -> dict[str, Any]:
        """Return the raw projections document.

        Raises:
            UpstreamError: If the request fails or the body is malformed.
        """
        data = get_json(
            PRIZEPICKS_URL,
            params={"per_page": 10000},
            headers=HTTP_HEADERS,
            timeout=self.settings.http_timeout,
            cache_dir=self.settings.cache_dir,
            cache_ttl=self.settings.cache_ttl,
        )
        if not isinstance(data, dict) or "data" not in data:
            raise UpstreamError("PrizePicks response is missing 'data'")
        return data

    def get_props_by_league(self, league: str) -> list[DFSProp]:
        """Return every pre-game projection for one league.

        Demon and goblin lines keep their ``odds_type`` as ``bet_type``;
        two-player combo projections are labelled ``"combo"``. Both are
        excluded from matching unless the caller opts in.

        Args:
            league: PrizePicks league code, e.g. ``"NBA"``.

        Returns:
            Props for the league.

        Raises:
            UpstreamError: If the feed cannot be fetched.
        """
        return parse_projections(self.get_all_data(), league)


def parse_projections(document: dict[str, Any], league: str) -> list[DFSProp]:
    """Convert a PrizePicks projections document to props for one league.

    Args:
        document: Raw response with ``data`` and ``included`` keys.
        league: PrizePicks league code to keep.

    Returns:
        Props for the league; projections with no known player or a
        non-numeric line are skipped.
    """
    players: dict[str, dict[str, Any]] = {
        item["id"]: item.get("attributes", {})
        for item in document.get("included", [])
        if item.get("type") == "new_player"
    }

    props: list[DFSProp] = []
    for projection in document.get("data", []):
        attributes = projection.get("attributes", {})
        if attributes.get("in_game") or attributes.get("status", "pre_game") != "pre_game":
            continue
        player_ref = projection.get("relationships", {}).get("new_player", {}).get("data") or {}
        player = players.get(player_ref.get("id"))
        if not player or player.get("league") != league:
            continue

        bet_type = attributes.get("odds_type") or STANDARD
        if player.get("combo"):
            bet_type = "combo"

        prop = create_dfs_prop(
            PLATFORM,
            attributes.get("line_score"),
            bet_type,
            attributes.get("stat_type"),
            player.get("name", ""),
            league,
        )
        if prop:
            props.append(prop)
    return props
