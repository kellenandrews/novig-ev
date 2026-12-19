"""League identifiers across The Odds API, PrizePicks and Underdog.

Each platform names leagues differently: The Odds API uses ``sport_league``
keys, PrizePicks uses short codes (all soccer is ``SOCCER``, minor hockey is
``OHOCKEY``) and Underdog uses its own sport ids (all soccer is ``FIFA``).
Only leagues with player-prop markets in :mod:`src.utils.market_mapper` are
listed. ``None`` means the platform has no matching league.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class League:
    """One supported league and its identifier on each platform.

    Attributes:
        sportsbook_key: The Odds API sport key.
        prizepicks: PrizePicks league code, or ``None``.
        underdog: Underdog sport id, or ``None``.
    """

    sportsbook_key: str
    prizepicks: str | None
    underdog: str | None

    @property
    def sport(self) -> str:
        """Return the sport prefix of the sportsbook key, e.g. ``"basketball"``."""
        return self.sportsbook_key.split("_", 1)[0]


_SOCCER_KEYS = (
    "soccer_epl",
    "soccer_efl_champ",
    "soccer_england_league1",
    "soccer_england_league2",
    "soccer_fa_cup",
    "soccer_england_efl_cup",
    "soccer_spain_la_liga",
    "soccer_spain_segunda_division",
    "soccer_germany_bundesliga",
    "soccer_germany_bundesliga2",
    "soccer_germany_liga3",
    "soccer_italy_serie_a",
    "soccer_italy_serie_b",
    "soccer_france_ligue_one",
    "soccer_france_ligue_two",
    "soccer_netherlands_eredivisie",
    "soccer_portugal_primeira_liga",
    "soccer_spl",
    "soccer_austria_bundesliga",
    "soccer_belgium_first_div",
    "soccer_denmark_superliga",
    "soccer_greece_super_league",
    "soccer_poland_ekstraklasa",
    "soccer_switzerland_superleague",
    "soccer_turkey_super_league",
    "soccer_uefa_champs_league",
    "soccer_uefa_europa_league",
    "soccer_uefa_europa_conference_league",
    "soccer_usa_mls",
    "soccer_brazil_campeonato",
    "soccer_argentina_primera_division",
    "soccer_chile_campeonato",
    "soccer_mexico_ligamx",
    "soccer_conmebol_copa_libertadores",
    "soccer_conmebol_copa_sudamericana",
    "soccer_fifa_world_cup",
)

LEAGUES: dict[str, League] = {
    league.sportsbook_key: league
    for league in (
        League("basketball_nba", "NBA", "NBA"),
        League("basketball_ncaab", "CBB", "CBB"),
        League("basketball_wncaab", "WCBB", "WCBB"),
        League("basketball_nbl", "AUSNBL", None),
        League("basketball_euroleague", "BASKETBALL", "BASKETBALL"),
        League("icehockey_nhl", "NHL", "NHL"),
        League("icehockey_ahl", "OHOCKEY", None),
        League("icehockey_liiga", "OHOCKEY", None),
        League("icehockey_sweden_hockey_league", "OHOCKEY", None),
        *(League(key, "SOCCER", "FIFA") for key in _SOCCER_KEYS),
    )
}


def get_league(sportsbook_key: str) -> League | None:
    """Look up a league by its sportsbook key.

    Args:
        sportsbook_key: The Odds API sport key, e.g. ``"basketball_nba"``.

    Returns:
        The matching :class:`League`, or ``None`` if unsupported.
    """
    return LEAGUES.get(sportsbook_key)


def sportsbook_to_prizepicks(sportsbook_key: str) -> str | None:
    """Return the PrizePicks league code for a sportsbook key, or ``None``."""
    league = LEAGUES.get(sportsbook_key)
    return league.prizepicks if league else None


def sportsbook_to_underdog(sportsbook_key: str) -> str | None:
    """Return the Underdog sport id for a sportsbook key, or ``None``."""
    league = LEAGUES.get(sportsbook_key)
    return league.underdog if league else None


def get_all_sportsbook_keys() -> list[str]:
    """Return every supported sportsbook key, sorted."""
    return sorted(LEAGUES)
