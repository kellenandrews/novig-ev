"""Odds conversion, vig removal and expected-value math.

All probabilities in this module are fractions in ``[0, 1]``. American odds
are integers or floats such as ``-110`` or ``+150``; decimal odds include the
returned stake, so ``+100`` is ``2.0``.

Vig removal ("no-vig") turns a bookmaker's overround prices into fair
probabilities that sum to exactly 1. Two standard methods are provided:

* multiplicative (proportional): ``p_i = q_i / sum(q)``
* additive: ``p_i = q_i - (sum(q) - 1) / n``

where ``q_i`` are the implied probabilities of the ``n`` mutually exclusive
outcomes of one market.
"""

from __future__ import annotations

from typing import Sequence

MULTIPLICATIVE = "multiplicative"
ADDITIVE = "additive"


def american_to_decimal(odds: float) -> float:
    """Convert American odds to decimal odds.

    Args:
        odds: American odds. Valid values satisfy ``abs(odds) >= 100``;
            ``+100`` and ``-100`` both mean even money.

    Returns:
        Decimal odds, always greater than 1.

    Raises:
        ValueError: If ``abs(odds) < 100``, which is not a valid American price.
    """
    odds = float(odds)
    if abs(odds) < 100:
        raise ValueError(f"Invalid American odds: {odds}")
    if odds > 0:
        return 1.0 + odds / 100.0
    return 1.0 + 100.0 / abs(odds)


def decimal_to_american(decimal_odds: float) -> float:
    """Convert decimal odds to American odds.

    Even money (``2.0``) is returned as ``+100``.

    Args:
        decimal_odds: Decimal odds, must be greater than 1.

    Returns:
        American odds (positive for ``decimal_odds >= 2``, negative otherwise).

    Raises:
        ValueError: If ``decimal_odds <= 1``.
    """
    if decimal_odds <= 1.0:
        raise ValueError(f"Invalid decimal odds: {decimal_odds}")
    if decimal_odds >= 2.0:
        return (decimal_odds - 1.0) * 100.0
    return -100.0 / (decimal_odds - 1.0)


def american_to_implied(odds: float) -> float:
    """Return the implied probability (including vig) of an American price.

    Args:
        odds: American odds, ``abs(odds) >= 100``.

    Returns:
        Implied probability ``1 / decimal_odds``.
    """
    return 1.0 / american_to_decimal(odds)


def implied_to_american(probability: float) -> float:
    """Convert a probability to the American odds that imply it.

    Args:
        probability: Probability strictly between 0 and 1.

    Returns:
        American odds for that probability.

    Raises:
        ValueError: If ``probability`` is not in ``(0, 1)``.
    """
    if not 0.0 < probability < 1.0:
        raise ValueError(f"Probability must be in (0, 1): {probability}")
    return decimal_to_american(1.0 / probability)


def remove_vig(implied: Sequence[float], method: str = MULTIPLICATIVE) -> list[float]:
    """Normalize implied probabilities of one market so they sum to 1.

    Works for two-way (over/under) and n-way markets.

    Args:
        implied: Implied probabilities of every mutually exclusive outcome.
        method: ``"multiplicative"`` (default) scales each probability by the
            overround; ``"additive"`` subtracts an equal share of the overround
            from each outcome.

    Returns:
        Fair probabilities in the same order as ``implied``.

    Raises:
        ValueError: If fewer than two outcomes are given, any probability is
            outside ``(0, 1)``, the method is unknown, or the additive method
            would produce a non-positive probability.
    """
    if len(implied) < 2:
        raise ValueError("A market needs at least two outcomes")
    if any(not 0.0 < q < 1.0 for q in implied):
        raise ValueError(f"Implied probabilities must be in (0, 1): {list(implied)}")

    total = sum(implied)
    if method == MULTIPLICATIVE:
        return [q / total for q in implied]
    if method == ADDITIVE:
        share = (total - 1.0) / len(implied)
        fair = [q - share for q in implied]
        if any(p <= 0.0 for p in fair):
            raise ValueError("Additive vig removal produced a non-positive probability")
        return fair
    raise ValueError(f"Unknown vig removal method: {method}")


def calculate_true_probability(
    over_odds: float, under_odds: float, method: str = MULTIPLICATIVE
) -> tuple[float, float]:
    """Return the fair (no-vig) probabilities of a two-way over/under market.

    Args:
        over_odds: American odds of the over.
        under_odds: American odds of the under.
        method: Vig removal method, see :func:`remove_vig`.

    Returns:
        ``(over_probability, under_probability)`` as fractions summing to 1.
    """
    over_fair, under_fair = remove_vig(
        [american_to_implied(over_odds), american_to_implied(under_odds)], method
    )
    return over_fair, under_fair


def expected_value(probability: float, decimal_odds: float) -> float:
    """Return the expected profit per unit staked.

    ``EV = p * (d - 1) - (1 - p) = p * d - 1``.

    Args:
        probability: Probability the bet wins.
        decimal_odds: Decimal odds paid on a win (stake included).

    Returns:
        Expected return per 1 unit staked; ``0.05`` means +5%.
    """
    return probability * decimal_odds - 1.0


def break_even_probability(decimal_odds: float) -> float:
    """Return the win probability at which a bet has zero EV.

    Args:
        decimal_odds: Decimal odds, must be greater than 1.

    Returns:
        ``1 / decimal_odds``.

    Raises:
        ValueError: If ``decimal_odds <= 1``.
    """
    if decimal_odds <= 1.0:
        raise ValueError(f"Invalid decimal odds: {decimal_odds}")
    return 1.0 / decimal_odds


def dfs_leg_decimal_odds(payout_multiplier: float, picks: int) -> float:
    """Return the effective decimal odds of one leg of an all-or-nothing DFS entry.

    An entry of ``picks`` independent legs that pays ``payout_multiplier``
    times the stake when every leg wins is equivalent to a parlay, so each leg
    is priced at ``payout_multiplier ** (1 / picks)``. For a 2-pick entry
    paying 3x that is ``sqrt(3) = 1.732``, a break-even of 57.7% per leg.

    Args:
        payout_multiplier: Total payout multiple (stake included) when all legs win.
        picks: Number of legs in the entry.

    Returns:
        Decimal odds of a single leg.

    Raises:
        ValueError: If ``picks < 1`` or ``payout_multiplier <= 1``.
    """
    if picks < 1:
        raise ValueError("picks must be at least 1")
    if payout_multiplier <= 1.0:
        raise ValueError("payout_multiplier must be greater than 1")
    return payout_multiplier ** (1.0 / picks)
