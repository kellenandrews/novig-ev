"""Typed records passed between the API clients, the matcher and the web layer."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from src.utils.name_normalizer import normalize_name
from src.utils.stat_normalizer import normalize_stat

STANDARD = "standard"


@dataclass(frozen=True)
class SportsbookProp:
    """A two-way sportsbook player prop with its fair probabilities.

    Attributes:
        player: Player name as listed by the sportsbook.
        stat: Canonical stat key.
        line: Over/under line.
        over_odds: American odds of the over.
        under_odds: American odds of the under.
        over_prob: No-vig probability of the over.
        under_prob: No-vig probability of the under.
    """

    player: str
    stat: str
    line: float
    over_odds: float
    under_odds: float
    over_prob: float
    under_prob: float

    @property
    def match_key(self) -> tuple[str, str]:
        """Return the ``(normalized name, stat)`` key used to join platforms."""
        return normalize_name(self.player), self.stat


@dataclass(frozen=True)
class DFSProp:
    """A pick'em line from a DFS platform.

    Attributes:
        platform: ``"prizepicks"`` or ``"underdog"``.
        player: Player name as listed by the platform.
        stat: Canonical stat key.
        line: Projection line.
        bet_type: ``"standard"`` for lines paid at the normal multiplier;
            anything else (``"demon"``, ``"goblin"``, ``"alternate"``,
            ``"adjusted"``) pays differently and is excluded by default.
        league: Platform league code.
    """

    platform: str
    player: str
    stat: str
    line: float
    bet_type: str
    league: str

    @property
    def match_key(self) -> tuple[str, str]:
        """Return the ``(normalized name, stat)`` key used to join platforms."""
        return normalize_name(self.player), self.stat


@dataclass(frozen=True)
class Opportunity:
    """A DFS pick whose fair win probability beats its break-even probability.

    Attributes:
        platform: DFS platform the pick is on.
        league: Platform league code.
        player: Player name as listed on the DFS platform.
        stat: Canonical stat key.
        side: ``"over"`` or ``"under"``.
        dfs_line: Line on the DFS platform.
        sportsbook_line: Line the fair probability was derived from.
        sportsbook_odds: Sportsbook American odds for the chosen side.
        fair_prob: No-vig probability that the chosen side wins.
        over_prob: No-vig probability of the over.
        under_prob: No-vig probability of the under.
        break_even_prob: Win probability needed for zero EV on the DFS leg.
        ev: Expected return per unit staked on this leg.
    """

    platform: str
    league: str
    player: str
    stat: str
    side: str
    dfs_line: float
    sportsbook_line: float
    sportsbook_odds: float
    fair_prob: float
    over_prob: float
    under_prob: float
    break_even_prob: float
    ev: float

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dict of this opportunity."""
        return asdict(self)


def create_dfs_prop(
    platform: str, line: Any, bet_type: str, stat: str | None, player: str, league: str
) -> DFSProp | None:
    """Build a :class:`DFSProp`, normalizing the stat and coercing the line to float.

    Args:
        platform: DFS platform name.
        line: Line as returned by the API (number or numeric string).
        bet_type: Line type, see :class:`DFSProp`.
        stat: Raw stat name.
        player: Player name.
        league: Platform league code.

    Returns:
        The prop, or ``None`` if the line is missing or not numeric.
    """
    try:
        numeric_line = float(line)
    except (TypeError, ValueError):
        return None
    return DFSProp(platform, player, normalize_stat(stat), numeric_line, bet_type, league)
