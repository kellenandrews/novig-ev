"""FastAPI app exposing league metadata and ranked opportunities as JSON."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from src.api.http_client import UpstreamError
from src.core.prop_comparer import PropComparer
from src.utils.league_mapper import LEAGUES, get_league

PLATFORMS = ("prizepicks", "underdog")

app = FastAPI(title="NoVIG EV+", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    """Return a liveness check."""
    return {"status": "ok"}


@app.get("/api/leagues")
def leagues() -> list[dict[str, Any]]:
    """Return every supported league and its identifier on each platform."""
    return [
        {
            "key": league.sportsbook_key,
            "sport": league.sport,
            "prizepicks": league.prizepicks,
            "underdog": league.underdog,
        }
        for league in sorted(LEAGUES.values(), key=lambda item: item.sportsbook_key)
    ]


@app.get("/api/opportunities")
def opportunities(
    league: str = Query(..., description="The Odds API sport key, e.g. basketball_nba"),
    platform: Literal["all", "prizepicks", "underdog"] = "all",
    variation: float = Query(0.0, ge=0.0, le=5.0),
    include_non_standard: bool = False,
    max_games: int | None = Query(None, ge=1),
) -> dict[str, Any]:
    """Scan a league and return +EV DFS picks ranked by expected value.

    Raises:
        HTTPException: 404 for an unknown league, 502 if the sportsbook is
            unreachable or misconfigured.
    """
    selected = get_league(league)
    if selected is None:
        raise HTTPException(status_code=404, detail=f"Unknown league: {league}")

    platforms = PLATFORMS if platform == "all" else (platform,)
    comparer = PropComparer()
    try:
        result = comparer.scan(
            selected,
            platforms=platforms,
            variation=variation,
            include_non_standard=include_non_standard,
            max_games=max_games,
        )
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None

    return {
        "league": league,
        "break_even_prob": 1.0 / comparer.leg_decimal_odds,
        "sportsbook_props": result.sportsbook_count,
        "dfs_props": result.dfs_counts,
        "errors": result.errors,
        "opportunities": [opportunity.to_dict() for opportunity in result.opportunities],
    }
