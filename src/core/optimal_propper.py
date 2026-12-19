"""Turn raw sportsbook odds into de-vigged two-way player props."""

from __future__ import annotations

from typing import Any

from src.api.sportsbook_api import SportsBookAPI
from src.core.prop_creator import SportsbookProp
from src.utils.novig_calc import calculate_true_probability
from src.utils.stat_normalizer import normalize_stat


class OptimalPropFinder:
    """Fetches a league's sportsbook props and attaches fair probabilities."""

    def __init__(self, sportsbook: SportsBookAPI | None = None) -> None:
        """Create a finder.

        Args:
            sportsbook: Odds client; a default :class:`SportsBookAPI` is built
                if omitted.
        """
        self.sportsbook = sportsbook or SportsBookAPI()

    def get_fair_props_by_league(self, league_key: str, max_games: int | None = None) -> list[SportsbookProp]:
        """Return every two-way prop in a league with its no-vig probabilities.

        Args:
            league_key: The Odds API sport key.
            max_games: Optional cap on events fetched.

        Returns:
            Fair-priced props from all fetched events.
        """
        props: list[SportsbookProp] = []
        for game in self.sportsbook.get_all_props_for_league(league_key, max_games=max_games):
            props.extend(parse_game_props(game))
        return props


def parse_game_props(game: dict[str, Any]) -> list[SportsbookProp]:
    """Extract two-way props from one event's odds.

    Outcomes are grouped by ``(player, line)`` and only groups with exactly
    one ``Over`` and one ``Under`` are kept, so the result does not depend on
    the order outcomes are listed in, alternate markets with many lines per
    player are paired correctly, and one-sided or yes/no outcomes are ignored.
    Outcomes with invalid prices are skipped.

    Args:
        game: Event odds object with a ``bookmakers`` list; only the first
            bookmaker is read because the request is filtered to one.

    Returns:
        Props for this event.
    """
    bookmakers = game.get("bookmakers") or []
    if not bookmakers:
        return []

    props: list[SportsbookProp] = []
    for market in bookmakers[0].get("markets", []):
        stat = normalize_stat(market.get("key"))
        groups: dict[tuple[str, float], dict[str, list[float]]] = {}
        for outcome in market.get("outcomes", []):
            side = str(outcome.get("name", "")).lower()
            player = outcome.get("description")
            point = outcome.get("point")
            price = outcome.get("price")
            if side not in ("over", "under") or not player or point is None or price is None:
                continue
            groups.setdefault((player, float(point)), {"over": [], "under": []})[side].append(price)

        for (player, line), sides in groups.items():
            if len(sides["over"]) != 1 or len(sides["under"]) != 1:
                continue
            over_odds, under_odds = sides["over"][0], sides["under"][0]
            try:
                over_prob, under_prob = calculate_true_probability(over_odds, under_odds)
            except ValueError:
                continue
            props.append(
                SportsbookProp(
                    player=player,
                    stat=stat,
                    line=line,
                    over_odds=over_odds,
                    under_odds=under_odds,
                    over_prob=over_prob,
                    under_prob=under_prob,
                )
            )
    return props
