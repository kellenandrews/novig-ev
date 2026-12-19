"""Join DFS lines to fair sportsbook probabilities and rank them by EV.

Matching is a hash join on ``(normalized player name, canonical stat)``. When
a line tolerance is allowed, each DFS prop is paired with the closest
sportsbook line, and a side is only evaluated if the DFS line is at least as
favourable as the sportsbook line (over: DFS line <= book line; under: DFS
line >= book line). Otherwise the book's probability would overstate the
DFS pick's chance of winning.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Iterable

from src.api.http_client import UpstreamError
from src.api.prizepicks_api import PrizePicksAPI
from src.api.sportsbook_api import SportsBookAPI
from src.api.underdog_api import UnderdogAPI
from src.core.config import Settings, get_settings
from src.core.optimal_propper import OptimalPropFinder
from src.core.prop_creator import STANDARD, DFSProp, Opportunity, SportsbookProp
from src.utils.league_mapper import League
from src.utils.novig_calc import break_even_probability, dfs_leg_decimal_odds, expected_value

LINE_EPSILON = 1e-9


def match_props(
    sportsbook_props: Iterable[SportsbookProp],
    dfs_props: Iterable[DFSProp],
    variation: float = 0.0,
    include_non_standard: bool = False,
) -> list[tuple[SportsbookProp, DFSProp]]:
    """Pair each DFS prop with the closest sportsbook prop for the same player and stat.

    Args:
        sportsbook_props: Fair-priced sportsbook props.
        dfs_props: DFS lines to match.
        variation: Maximum absolute line difference; ``0`` means exact lines.
        include_non_standard: Also match demon, goblin, combo, alternate and
            adjusted-payout lines.

    Returns:
        ``(sportsbook_prop, dfs_prop)`` pairs, at most one per DFS prop.

    Raises:
        ValueError: If ``variation`` is negative.
    """
    if variation < 0:
        raise ValueError("variation must be non-negative")

    index: dict[tuple[str, str], list[SportsbookProp]] = defaultdict(list)
    for sb_prop in sportsbook_props:
        index[sb_prop.match_key].append(sb_prop)

    pairs: list[tuple[SportsbookProp, DFSProp]] = []
    for dfs_prop in dfs_props:
        if not include_non_standard and dfs_prop.bet_type != STANDARD:
            continue
        candidates = [
            sb_prop
            for sb_prop in index.get(dfs_prop.match_key, [])
            if abs(sb_prop.line - dfs_prop.line) <= variation + LINE_EPSILON
        ]
        if candidates:
            closest = min(candidates, key=lambda sb_prop: abs(sb_prop.line - dfs_prop.line))
            pairs.append((closest, dfs_prop))
    return pairs


def evaluate_pair(
    sb_prop: SportsbookProp, dfs_prop: DFSProp, leg_decimal_odds: float, min_ev: float = 0.0
) -> Opportunity | None:
    """Return the better side of a matched pair if its EV exceeds ``min_ev``.

    Args:
        sb_prop: Sportsbook prop with fair probabilities.
        dfs_prop: Matched DFS line.
        leg_decimal_odds: Effective decimal odds of one DFS leg.
        min_ev: Minimum expected return per unit to report.

    Returns:
        An :class:`Opportunity`, or ``None`` if neither valid side clears
        ``min_ev``.
    """
    break_even = break_even_probability(leg_decimal_odds)
    best: Opportunity | None = None
    for side, prob, odds, valid in (
        ("over", sb_prop.over_prob, sb_prop.over_odds, dfs_prop.line <= sb_prop.line + LINE_EPSILON),
        ("under", sb_prop.under_prob, sb_prop.under_odds, dfs_prop.line >= sb_prop.line - LINE_EPSILON),
    ):
        if not valid:
            continue
        ev = expected_value(prob, leg_decimal_odds)
        if ev <= min_ev or (best is not None and ev <= best.ev):
            continue
        best = Opportunity(
            platform=dfs_prop.platform,
            league=dfs_prop.league,
            player=dfs_prop.player,
            stat=dfs_prop.stat,
            side=side,
            dfs_line=dfs_prop.line,
            sportsbook_line=sb_prop.line,
            sportsbook_odds=odds,
            fair_prob=prob,
            over_prob=sb_prop.over_prob,
            under_prob=sb_prop.under_prob,
            break_even_prob=break_even,
            ev=ev,
        )
    return best


def rank_opportunities(
    sportsbook_props: Iterable[SportsbookProp],
    dfs_props: Iterable[DFSProp],
    leg_decimal_odds: float,
    variation: float = 0.0,
    include_non_standard: bool = False,
    min_ev: float = 0.0,
) -> list[Opportunity]:
    """Match, evaluate and sort opportunities by EV, highest first.

    Args:
        sportsbook_props: Fair-priced sportsbook props.
        dfs_props: DFS lines from any platforms.
        leg_decimal_odds: Effective decimal odds of one DFS leg.
        variation: Maximum line difference, see :func:`match_props`.
        include_non_standard: See :func:`match_props`.
        min_ev: Minimum expected return per unit to report.

    Returns:
        Opportunities sorted by descending EV.
    """
    sportsbook_props = list(sportsbook_props)
    opportunities = [
        opportunity
        for sb_prop, dfs_prop in match_props(sportsbook_props, dfs_props, variation, include_non_standard)
        if (opportunity := evaluate_pair(sb_prop, dfs_prop, leg_decimal_odds, min_ev)) is not None
    ]
    return sorted(opportunities, key=lambda opportunity: opportunity.ev, reverse=True)


@dataclass
class ScanResult:
    """Output of one league scan.

    Attributes:
        opportunities: Ranked +EV picks.
        sportsbook_count: Number of two-way sportsbook props found.
        dfs_counts: Number of DFS props fetched per platform.
        errors: Per-platform error messages for sources that failed.
    """

    opportunities: list[Opportunity]
    sportsbook_count: int
    dfs_counts: dict[str, int] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)


class PropComparer:
    """Runs a full scan: fetch all sources, match, evaluate and rank."""

    def __init__(
        self,
        settings: Settings | None = None,
        finder: OptimalPropFinder | None = None,
        prizepicks: PrizePicksAPI | None = None,
        underdog: UnderdogAPI | None = None,
    ) -> None:
        """Create a comparer; any dependency can be injected for testing.

        Args:
            settings: Runtime settings.
            finder: Sportsbook prop finder.
            prizepicks: PrizePicks client.
            underdog: Underdog client.
        """
        self.settings = settings or get_settings()
        self._finder = finder
        self.prizepicks = prizepicks or PrizePicksAPI(self.settings)
        self.underdog = underdog or UnderdogAPI(self.settings)

    @property
    def finder(self) -> OptimalPropFinder:
        """Return the sportsbook finder, creating it on first use."""
        if self._finder is None:
            self._finder = OptimalPropFinder(SportsBookAPI(self.settings))
        return self._finder

    @property
    def leg_decimal_odds(self) -> float:
        """Return the configured effective decimal odds of one DFS leg."""
        return dfs_leg_decimal_odds(self.settings.dfs_payout_multiplier, self.settings.dfs_picks)

    def scan(
        self,
        league: League,
        platforms: Iterable[str] = ("prizepicks", "underdog"),
        variation: float = 0.0,
        include_non_standard: bool = False,
        max_games: int | None = None,
    ) -> ScanResult:
        """Scan one league for +EV DFS picks.

        A failing DFS platform is reported in :attr:`ScanResult.errors`
        instead of aborting the scan; a failing sportsbook raises, since
        nothing can be priced without it.

        Args:
            league: League to scan.
            platforms: DFS platforms to include.
            variation: Maximum line difference for a match.
            include_non_standard: Include non-standard DFS lines.
            max_games: Optional cap on sportsbook events fetched.

        Returns:
            The ranked opportunities plus source counts and errors.

        Raises:
            UpstreamError: If the sportsbook cannot be reached.
        """
        sportsbook_props = self.finder.get_fair_props_by_league(league.sportsbook_key, max_games=max_games)

        sources = {"prizepicks": (self.prizepicks, league.prizepicks), "underdog": (self.underdog, league.underdog)}
        dfs_props: list[DFSProp] = []
        counts: dict[str, int] = {}
        errors: dict[str, str] = {}
        for name in platforms:
            client, code = sources[name]
            if code is None:
                counts[name] = 0
                continue
            try:
                props = client.get_props_by_league(code)
            except UpstreamError as exc:
                errors[name] = str(exc)
                continue
            counts[name] = len(props)
            dfs_props.extend(props)

        opportunities = rank_opportunities(
            sportsbook_props,
            dfs_props,
            self.leg_decimal_odds,
            variation=variation,
            include_non_standard=include_non_standard,
            min_ev=self.settings.min_ev,
        )
        return ScanResult(opportunities, len(sportsbook_props), counts, errors)
