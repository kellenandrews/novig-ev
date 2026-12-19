"""Client for Underdog Fantasy's public over/under lines feed.

The feed returns three flat lists that reference each other by id:
``players`` -> ``appearances`` (a player in a game) -> ``over_under_lines``.
"""

from __future__ import annotations

from typing import Any

from src.api.http_client import UpstreamError, get_json
from src.core.config import HTTP_HEADERS, Settings, get_settings
from src.core.prop_creator import STANDARD, DFSProp, create_dfs_prop

UNDERDOG_URL = "https://api.underdogfantasy.com/beta/v5/over_under_lines"
PLATFORM = "underdog"


class UnderdogAPI:
    """Fetches Underdog lines and normalizes them to :class:`DFSProp`."""

    def __init__(self, settings: Settings | None = None) -> None:
        """Create a client.

        Args:
            settings: Runtime settings; defaults to :func:`get_settings`.
        """
        self.settings = settings or get_settings()

    def get_all_data(self) -> dict[str, Any]:
        """Return the raw lines document.

        Raises:
            UpstreamError: If the request fails or the body is malformed.
        """
        data = get_json(
            UNDERDOG_URL,
            headers=HTTP_HEADERS,
            timeout=self.settings.http_timeout,
            cache_dir=self.settings.cache_dir,
            cache_ttl=self.settings.cache_ttl,
        )
        if not isinstance(data, dict) or "over_under_lines" not in data:
            raise UpstreamError("Underdog response is missing 'over_under_lines'")
        return data

    def get_props_by_league(self, sport_id: str) -> list[DFSProp]:
        """Return every active line for one Underdog sport.

        Args:
            sport_id: Underdog sport id, e.g. ``"NBA"`` or ``"FIFA"``.

        Returns:
            Props for the sport.

        Raises:
            UpstreamError: If the feed cannot be fetched.
        """
        return parse_lines(self.get_all_data(), sport_id)


def line_bet_type(line: dict[str, Any]) -> str:
    """Classify an Underdog line as standard or not.

    A line is standard only when it is a ``balanced`` line offering both
    higher and lower at a 1.0 payout multiplier. Alternate lines, one-sided
    lines and lines with boosted or discounted multipliers pay differently.

    Args:
        line: One entry of ``over_under_lines``.

    Returns:
        ``"standard"``, ``"alternate"`` or ``"adjusted"``.
    """
    if line.get("line_type", "balanced") != "balanced":
        return "alternate"
    options = line.get("options")
    if options is None:
        return STANDARD
    choices = {option.get("choice") for option in options}
    multipliers = {str(option.get("payout_multiplier", "1.0")) for option in options}
    if choices != {"higher", "lower"} or not multipliers <= {"1", "1.0", "1.00"}:
        return "adjusted"
    return STANDARD


def parse_lines(document: dict[str, Any], sport_id: str) -> list[DFSProp]:
    """Convert an Underdog lines document to props for one sport.

    Args:
        document: Raw response with ``players``, ``appearances`` and
            ``over_under_lines``.
        sport_id: Underdog sport id to keep.

    Returns:
        Props for the sport; lines whose appearance or player is unknown,
        or that are not active, are skipped.
    """
    players = {player.get("id"): player for player in document.get("players", [])}
    appearance_to_player = {
        appearance.get("id"): players[appearance.get("player_id")]
        for appearance in document.get("appearances", [])
        if appearance.get("player_id") in players
    }

    props: list[DFSProp] = []
    for line in document.get("over_under_lines", []):
        if line.get("status", "active") != "active":
            continue
        appearance_stat = (line.get("over_under") or {}).get("appearance_stat") or {}
        player = appearance_to_player.get(appearance_stat.get("appearance_id"))
        if not player or player.get("sport_id") != sport_id:
            continue

        name = f"{player.get('first_name', '')} {player.get('last_name', '')}".strip()
        prop = create_dfs_prop(
            PLATFORM,
            line.get("stat_value"),
            line_bet_type(line),
            appearance_stat.get("stat"),
            name,
            sport_id,
        )
        if prop:
            props.append(prop)
    return props
