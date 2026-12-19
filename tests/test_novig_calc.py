"""Tests for odds conversion, vig removal and EV math."""

import math

import pytest

from src.utils.novig_calc import (
    ADDITIVE,
    american_to_decimal,
    american_to_implied,
    break_even_probability,
    calculate_true_probability,
    decimal_to_american,
    dfs_leg_decimal_odds,
    expected_value,
    implied_to_american,
    remove_vig,
)


@pytest.mark.parametrize(
    ("american", "decimal"),
    [(100, 2.0), (-100, 2.0), (150, 2.5), (-150, 1 + 100 / 150), (-110, 1 + 100 / 110), (300, 4.0), (-400, 1.25)],
)
def test_american_to_decimal(american, decimal):
    assert american_to_decimal(american) == pytest.approx(decimal)


@pytest.mark.parametrize("american", [150, -150, -110, 300, -400, 100])
def test_round_trip(american):
    expected = 100 if abs(american) == 100 else american
    assert decimal_to_american(american_to_decimal(american)) == pytest.approx(expected)


def test_even_money_is_plus_100():
    assert decimal_to_american(2.0) == pytest.approx(100)


@pytest.mark.parametrize("bad", [0, 50, -50, 99.9, -99])
def test_invalid_american_odds_rejected(bad):
    with pytest.raises(ValueError):
        american_to_decimal(bad)


def test_invalid_decimal_odds_rejected():
    with pytest.raises(ValueError):
        decimal_to_american(1.0)


def test_implied_probability():
    assert american_to_implied(-110) == pytest.approx(110 / 210)
    assert american_to_implied(150) == pytest.approx(0.4)
    assert american_to_implied(-100) == pytest.approx(0.5)


def test_implied_to_american():
    assert implied_to_american(0.4) == pytest.approx(150)
    assert implied_to_american(0.6) == pytest.approx(-150)
    with pytest.raises(ValueError):
        implied_to_american(1.0)


def test_symmetric_market_devigs_to_fifty_fifty():
    over, under = calculate_true_probability(-110, -110)
    assert over == pytest.approx(0.5)
    assert under == pytest.approx(0.5)


def test_two_way_multiplicative():
    over, under = calculate_true_probability(-150, 130)
    q_over, q_under = 150 / 250, 100 / 230
    assert over == pytest.approx(q_over / (q_over + q_under))
    assert over + under == pytest.approx(1.0)
    assert over > under


def test_n_way_multiplicative_sums_to_one():
    implied = [american_to_implied(o) for o in (200, 250, 120)]
    fair = remove_vig(implied)
    assert sum(fair) == pytest.approx(1.0)
    assert fair == pytest.approx([q / sum(implied) for q in implied])


def test_additive_removes_equal_share():
    implied = [0.55, 0.50]
    fair = remove_vig(implied, ADDITIVE)
    assert fair == pytest.approx([0.525, 0.475])
    assert sum(fair) == pytest.approx(1.0)


def test_additive_rejects_negative_result():
    with pytest.raises(ValueError):
        remove_vig([0.9, 0.3, 0.02], ADDITIVE)


def test_remove_vig_rejects_bad_input():
    with pytest.raises(ValueError):
        remove_vig([0.5])
    with pytest.raises(ValueError):
        remove_vig([0.5, 0.0])
    with pytest.raises(ValueError):
        remove_vig([0.5, 0.5], "unknown")


def test_expected_value():
    assert expected_value(0.5, 2.0) == pytest.approx(0.0)
    assert expected_value(0.6, 2.0) == pytest.approx(0.2)
    assert expected_value(0.4, 2.0) == pytest.approx(-0.2)


def test_dfs_leg_odds_and_break_even():
    leg = dfs_leg_decimal_odds(3.0, 2)
    assert leg == pytest.approx(math.sqrt(3))
    assert break_even_probability(leg) == pytest.approx(1 / math.sqrt(3))
    assert expected_value(break_even_probability(leg), leg) == pytest.approx(0.0)
    with pytest.raises(ValueError):
        dfs_leg_decimal_odds(3.0, 0)
    with pytest.raises(ValueError):
        dfs_leg_decimal_odds(1.0, 2)
    with pytest.raises(ValueError):
        break_even_probability(1.0)


def test_worked_example_from_readme():
    over, under = calculate_true_probability(-170, 140)
    assert over == pytest.approx(0.6018, abs=1e-4)
    assert under == pytest.approx(0.3982, abs=1e-4)
    ev = expected_value(over, dfs_leg_decimal_odds(3.0, 2))
    assert ev == pytest.approx(0.0423, abs=1e-4)
