"""NoVIG EV+ command-line entry point.

Subcommands:
    scan     Scan one league and print +EV DFS picks ranked by EV.
    leagues  List supported leagues and their platform identifiers.
    serve    Run the JSON API used by the React frontend.
"""

from __future__ import annotations

import argparse
import sys

from src.api.http_client import UpstreamError
from src.core.prop_comparer import PropComparer
from src.utils.league_mapper import LEAGUES, get_league


def list_leagues() -> None:
    """Print every supported league grouped by sport."""
    current_sport = None
    for key in sorted(LEAGUES):
        league = LEAGUES[key]
        if league.sport != current_sport:
            current_sport = league.sport
            print(f"\n{current_sport.upper()}")
        print(f"  {key:42} PrizePicks: {league.prizepicks or '-':10} Underdog: {league.underdog or '-'}")


def run_scan(args: argparse.Namespace) -> int:
    """Run a league scan and print a ranked table.

    Args:
        args: Parsed ``scan`` arguments.

    Returns:
        Process exit code.
    """
    league = get_league(args.league)
    if league is None:
        print(f"Unknown league '{args.league}'. Run 'python main.py leagues' to list them.", file=sys.stderr)
        return 1

    platforms = ("prizepicks", "underdog") if args.platform == "all" else (args.platform,)
    comparer = PropComparer()
    try:
        result = comparer.scan(
            league,
            platforms=platforms,
            variation=args.variation,
            include_non_standard=args.include_non_standard,
            max_games=args.max_games,
        )
    except UpstreamError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"League: {league.sportsbook_key}  break-even per leg: {1 / comparer.leg_decimal_odds:.1%}")
    print(f"Sportsbook two-way props: {result.sportsbook_count}")
    for platform, count in result.dfs_counts.items():
        print(f"{platform} lines: {count}")
    for platform, message in result.errors.items():
        print(f"{platform} unavailable: {message}", file=sys.stderr)

    if not result.opportunities:
        print("\nNo +EV picks found.")
        return 0

    print(f"\n{'Platform':11} {'Player':26} {'Stat':16} {'Side':6} {'DFS':>6} {'Book':>6} {'Fair':>7} {'EV':>7}")
    for opp in result.opportunities[: args.limit]:
        print(
            f"{opp.platform:11} {opp.player[:26]:26} {opp.stat[:16]:16} {opp.side.upper():6} "
            f"{opp.dfs_line:6g} {opp.sportsbook_line:6g} {opp.fair_prob:7.1%} {opp.ev:+7.1%}"
        )
    return 0


def run_server(args: argparse.Namespace) -> int:
    """Start the FastAPI server with uvicorn.

    Args:
        args: Parsed ``serve`` arguments.

    Returns:
        Process exit code.
    """
    import uvicorn

    uvicorn.run("src.web.api:app", host=args.host, port=args.port, reload=args.reload)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Return the argument parser for all subcommands."""
    parser = argparse.ArgumentParser(description="Find +EV DFS picks using no-vig sportsbook probabilities.")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="scan one league")
    scan.add_argument("league", help="The Odds API sport key, e.g. basketball_nba")
    scan.add_argument("--platform", choices=("all", "prizepicks", "underdog"), default="all")
    scan.add_argument("-v", "--variation", type=float, default=0.0, help="max line difference (default 0: exact)")
    scan.add_argument(
        "--include-non-standard",
        action="store_true",
        help="also match demon/goblin/combo/alternate lines, which pay differently",
    )
    scan.add_argument("--max-games", type=int, default=None, help="cap the number of events fetched")
    scan.add_argument("--limit", type=int, default=50, help="rows to print (default 50)")
    scan.set_defaults(func=run_scan)

    leagues = sub.add_parser("leagues", help="list supported leagues")
    leagues.set_defaults(func=lambda _args: list_leagues() or 0)

    serve = sub.add_parser("serve", help="run the JSON API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--reload", action="store_true")
    serve.set_defaults(func=run_server)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and dispatch to a subcommand."""
    args = build_parser().parse_args(argv)
    if getattr(args, "variation", 0.0) < 0:
        print("--variation must be non-negative", file=sys.stderr)
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
