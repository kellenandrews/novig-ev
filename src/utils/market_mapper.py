"""Sportsbook player-prop markets requested for each sport.

Only over/under markets are listed: yes/no markets such as "anytime goal
scorer" have no matching DFS line and would spend API credits for nothing.
"""

from __future__ import annotations

BASKETBALL_MARKETS: tuple[str, ...] = (
    "player_points",
    "player_rebounds",
    "player_assists",
    "player_threes",
    "player_blocks",
    "player_steals",
    "player_turnovers",
    "player_points_rebounds_assists",
    "player_points_rebounds",
    "player_points_assists",
    "player_rebounds_assists",
)

HOCKEY_MARKETS: tuple[str, ...] = (
    "player_points",
    "player_power_play_points",
    "player_assists",
    "player_blocked_shots",
    "player_shots_on_goal",
    "player_goals",
    "player_total_saves",
    "player_points_alternate",
    "player_assists_alternate",
    "player_power_play_points_alternate",
    "player_goals_alternate",
    "player_shots_on_goal_alternate",
    "player_blocked_shots_alternate",
    "player_total_saves_alternate",
)

SOCCER_MARKETS: tuple[str, ...] = (
    "player_shots_on_target",
    "player_shots",
    "player_assists",
)

MARKETS_BY_SPORT: dict[str, tuple[str, ...]] = {
    "basketball": BASKETBALL_MARKETS,
    "icehockey": HOCKEY_MARKETS,
    "soccer": SOCCER_MARKETS,
}


def get_market_by_league_key(league_key: str) -> list[str]:
    """Return the prop markets to request for a sportsbook league.

    Args:
        league_key: The Odds API sport key, e.g. ``"basketball_nba"``.

    Returns:
        Market keys for the league's sport, or an empty list if the sport has
        no supported player-prop markets.
    """
    sport = league_key.split("_", 1)[0]
    return list(MARKETS_BY_SPORT.get(sport, ()))
