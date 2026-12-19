"""Tests for normalization, sportsbook parsing, DFS parsing and the matcher."""

import pytest

from src.api.prizepicks_api import parse_projections
from src.api.sportsbook_api import filter_events_by_time, parse_commence_time
from src.api.underdog_api import line_bet_type, parse_lines
from src.core.optimal_propper import parse_game_props
from src.core.prop_comparer import evaluate_pair, match_props, rank_opportunities
from src.core.prop_creator import DFSProp, SportsbookProp, create_dfs_prop
from src.utils.league_mapper import sportsbook_to_prizepicks, sportsbook_to_underdog
from src.utils.market_mapper import get_market_by_league_key
from src.utils.name_normalizer import normalize_name
from src.utils.novig_calc import calculate_true_probability
from src.utils.stat_normalizer import normalize_stat

LEG = 3.0 ** 0.5


def sb(player="Jalen Brunson", stat="assists", line=5.5, over=-170, under=140):
    over_prob, under_prob = calculate_true_probability(over, under)
    return SportsbookProp(player, stat, line, over, under, over_prob, under_prob)


def dfs(player="Jalen Brunson", stat="assists", line=5.5, bet_type="standard", platform="prizepicks"):
    return DFSProp(platform, player, stat, line, bet_type, "NBA")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Nikola Jokić", "nikola jokic"),
        ("P.J. Washington", "pj washington"),
        ("Jaren Jackson Jr.", "jaren jackson"),
        ("Shai Gilgeous-Alexander", "shai gilgeous alexander"),
        ("  De'Aaron  Fox ", "deaaron fox"),
        ("Gary Payton II", "gary payton"),
        (None, ""),
    ],
)
def test_normalize_name(raw, expected):
    assert normalize_name(raw) == expected


def test_stat_normalization_across_sources():
    assert normalize_stat("player_threes") == normalize_stat("3-PT Made") == normalize_stat("three_points_made")
    assert normalize_stat("player_points_alternate") == normalize_stat("Points") == "points"
    assert normalize_stat("player_blocked_shots") == normalize_stat("Blocked Shots") == normalize_stat("blocked_shots")
    assert normalize_stat(None) == ""
    assert normalize_stat("Something New") == "something new"


def test_league_mapping():
    assert sportsbook_to_prizepicks("icehockey_nhl") == "NHL"
    assert sportsbook_to_prizepicks("basketball_wncaab") == "WCBB"
    assert sportsbook_to_underdog("soccer_epl") == "FIFA"
    assert sportsbook_to_prizepicks("not_a_league") is None


def test_market_mapping_unknown_sport_is_empty():
    assert get_market_by_league_key("darts") == []
    assert "player_points" in get_market_by_league_key("basketball_nba")


def test_parse_game_props_pairs_by_side_not_position():
    game = {
        "bookmakers": [
            {
                "markets": [
                    {
                        "key": "player_assists",
                        "outcomes": [
                            {"name": "Under", "description": "A Player", "price": 120, "point": 5.5},
                            {"name": "Over", "description": "A Player", "price": -150, "point": 5.5},
                            {"name": "Over", "description": "B Player", "price": -110, "point": 2.5},
                            {"name": "Over", "description": "C Player", "price": -120, "point": 1.5},
                            {"name": "Under", "description": "C Player", "price": -105, "point": 1.5},
                        ],
                    },
                    {
                        "key": "player_points_alternate",
                        "outcomes": [
                            {"name": "Over", "description": "A Player", "price": -300, "point": 10.5},
                            {"name": "Over", "description": "A Player", "price": 150, "point": 20.5},
                            {"name": "Under", "description": "A Player", "price": 220, "point": 10.5},
                            {"name": "Under", "description": "A Player", "price": -190, "point": 20.5},
                        ],
                    },
                ]
            }
        ]
    }
    props = {(p.player, p.stat, p.line): p for p in parse_game_props(game)}
    assert set(props) == {
        ("A Player", "assists", 5.5),
        ("C Player", "assists", 1.5),
        ("A Player", "points", 10.5),
        ("A Player", "points", 20.5),
    }
    a = props[("A Player", "assists", 5.5)]
    assert a.over_odds == -150 and a.under_odds == 120
    assert a.over_prob > a.under_prob
    assert props[("A Player", "points", 20.5)].over_odds == 150


def test_parse_game_props_skips_invalid_prices_and_empty_games():
    game = {
        "bookmakers": [
            {
                "markets": [
                    {
                        "key": "player_points",
                        "outcomes": [
                            {"name": "Over", "description": "X", "price": 0, "point": 1.5},
                            {"name": "Under", "description": "X", "price": -110, "point": 1.5},
                        ],
                    }
                ]
            }
        ]
    }
    assert parse_game_props(game) == []
    assert parse_game_props({}) == []


def test_match_exact_line_and_normalized_name():
    pairs = match_props([sb(player="Nikola Jokić")], [dfs(player="Nikola Jokic")])
    assert len(pairs) == 1


def test_match_rejects_other_stat_player_or_line():
    sportsbook = [sb()]
    assert match_props(sportsbook, [dfs(stat="points")]) == []
    assert match_props(sportsbook, [dfs(player="Josh Hart")]) == []
    assert match_props(sportsbook, [dfs(line=6.5)]) == []


def test_match_variation_picks_closest_line():
    sportsbook = [sb(line=5.5), sb(line=6.5), sb(line=4.5)]
    pairs = match_props(sportsbook, [dfs(line=6.0)], variation=1.0)
    assert len(pairs) == 1
    assert pairs[0][0].line in (5.5, 6.5)
    pairs = match_props(sportsbook, [dfs(line=4.6)], variation=1.0)
    assert pairs[0][0].line == 4.5


def test_match_excludes_non_standard_by_default():
    sportsbook = [sb()]
    for bet_type in ("demon", "goblin", "combo", "alternate", "adjusted"):
        assert match_props(sportsbook, [dfs(bet_type=bet_type)]) == []
    assert len(match_props(sportsbook, [dfs(bet_type="goblin")], include_non_standard=True)) == 1


def test_match_rejects_negative_variation():
    with pytest.raises(ValueError):
        match_props([sb()], [dfs()], variation=-1)


def test_evaluate_pair_picks_positive_side():
    opp = evaluate_pair(sb(over=-170, under=140), dfs(), LEG)
    assert opp is not None
    assert opp.side == "over"
    assert opp.ev == pytest.approx(opp.fair_prob * LEG - 1)
    assert opp.break_even_prob == pytest.approx(1 / LEG)


def test_evaluate_pair_none_when_below_break_even():
    assert evaluate_pair(sb(over=-110, under=-110), dfs(), LEG) is None


def test_evaluate_pair_respects_line_direction():
    book = sb(line=5.5, over=-170, under=140)
    assert evaluate_pair(book, dfs(line=6.5), LEG) is None
    better = evaluate_pair(book, dfs(line=4.5), LEG)
    assert better is not None and better.side == "over"
    under_book = sb(line=5.5, over=140, under=-170)
    assert evaluate_pair(under_book, dfs(line=4.5), LEG) is None
    assert evaluate_pair(under_book, dfs(line=6.5), LEG).side == "under"


def test_rank_opportunities_sorted_by_ev():
    sportsbook = [sb(player="A", over=-170, under=140), sb(player="B", over=-200, under=160)]
    picks = [dfs(player="A"), dfs(player="B", platform="underdog")]
    ranked = rank_opportunities(sportsbook, picks, LEG)
    assert [o.player for o in ranked] == ["B", "A"]
    assert ranked[0].ev > ranked[1].ev


def test_create_dfs_prop_coerces_line():
    assert create_dfs_prop("underdog", "30.5", "standard", "points", "A", "NBA").line == 30.5
    assert create_dfs_prop("underdog", None, "standard", "points", "A", "NBA") is None
    assert create_dfs_prop("underdog", "n/a", "standard", "points", "A", "NBA") is None


def test_parse_prizepicks_projections():
    document = {
        "data": [
            {
                "attributes": {"line_score": 25.5, "odds_type": "standard", "stat_type": "Points", "status": "pre_game"},
                "relationships": {"new_player": {"data": {"id": "1"}}},
            },
            {
                "attributes": {"line_score": 20.5, "odds_type": "goblin", "stat_type": "Points", "status": "pre_game"},
                "relationships": {"new_player": {"data": {"id": "1"}}},
            },
            {
                "attributes": {"line_score": 40.5, "odds_type": "standard", "stat_type": "Points (Combo)"},
                "relationships": {"new_player": {"data": {"id": "2"}}},
            },
            {
                "attributes": {"line_score": 3.5, "odds_type": "standard", "stat_type": "Goals"},
                "relationships": {"new_player": {"data": {"id": "3"}}},
            },
            {
                "attributes": {"line_score": 3.5, "odds_type": "standard", "stat_type": "Points"},
                "relationships": {"new_player": {"data": {"id": "missing"}}},
            },
        ],
        "included": [
            {"type": "new_player", "id": "1", "attributes": {"name": "A Player", "league": "NBA", "combo": False}},
            {"type": "new_player", "id": "2", "attributes": {"name": "A + B", "league": "NBA", "combo": True}},
            {"type": "new_player", "id": "3", "attributes": {"name": "C Player", "league": "NHL", "combo": False}},
        ],
    }
    props = parse_projections(document, "NBA")
    assert [(p.player, p.line, p.bet_type, p.stat) for p in props] == [
        ("A Player", 25.5, "standard", "points"),
        ("A Player", 20.5, "goblin", "points"),
        ("A + B", 40.5, "combo", "points"),
    ]


def underdog_line(appearance_id, value="30.5", line_type="balanced", multipliers=("1.0", "1.0")):
    choices = ("higher", "lower")
    return {
        "status": "active",
        "line_type": line_type,
        "stat_value": value,
        "options": [{"choice": c, "payout_multiplier": m} for c, m in zip(choices, multipliers)],
        "over_under": {"appearance_stat": {"appearance_id": appearance_id, "stat": "three_points_made"}},
    }


def test_underdog_bet_type():
    assert line_bet_type(underdog_line("a")) == "standard"
    assert line_bet_type(underdog_line("a", line_type="alternate")) == "alternate"
    assert line_bet_type(underdog_line("a", multipliers=("1.03", "0.88"))) == "adjusted"
    assert line_bet_type(underdog_line("a", multipliers=("1.0",))) == "adjusted"


def test_parse_underdog_lines():
    document = {
        "players": [
            {"id": "p1", "first_name": "A", "last_name": "Player", "sport_id": "NBA"},
            {"id": "p2", "first_name": "B", "last_name": "Player", "sport_id": "NHL"},
        ],
        "appearances": [{"id": "a1", "player_id": "p1"}, {"id": "a2", "player_id": "p2"}],
        "over_under_lines": [underdog_line("a1"), underdog_line("a2"), underdog_line("unknown")],
    }
    props = parse_lines(document, "NBA")
    assert len(props) == 1
    assert props[0].player == "A Player"
    assert props[0].line == 30.5
    assert props[0].stat == "threes"


def test_commence_time_parsing_is_timezone_aware():
    assert parse_commence_time("2026-03-05T00:10:00Z").utcoffset().total_seconds() == 0
    assert parse_commence_time("2026-03-05T00:10:00").tzinfo is not None


def test_filter_events_by_time():
    now = parse_commence_time("2026-03-01T12:00:00Z")
    events = [
        {"id": "past", "commence_time": "2026-03-01T11:00:00Z"},
        {"id": "soon", "commence_time": "2026-03-01T19:00:00-05:00"},
        {"id": "naive", "commence_time": "2026-03-02T00:00:00"},
        {"id": "far", "commence_time": "2026-04-01T00:00:00Z"},
        {"id": "bad", "commence_time": "tomorrow"},
        {"id": "missing"},
    ]
    kept = [e["id"] for e in filter_events_by_time(events, 14, now=now)]
    assert kept == ["soon", "naive"]
