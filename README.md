# NoVIG EV+

NoVIG EV+ finds daily-fantasy (DFS) pick'em lines that are mispriced relative to sportsbook odds. It pulls player-prop prices from a sportsbook, removes the bookmaker's margin to get a fair probability for each outcome, joins those props to the same player, stat and line on PrizePicks and Underdog Fantasy, and ranks the matches by expected return per pick.

It is a Python backend (CLI and FastAPI JSON API) with a React frontend.

## The math

### Odds to implied probability

American odds convert to decimal odds `d` (stake included):

- positive odds `+A`: `d = 1 + A / 100`
- negative odds `-A`: `d = 1 + 100 / A`

`+100` and `-100` are both even money (`d = 2.0`). Odds with `|A| < 100` are rejected as invalid. The implied probability is `q = 1 / d`.

### Removing the vig

A sportsbook's implied probabilities for one market add up to more than 1; the excess is its margin (the vig or overround). Removing it gives fair probabilities that sum to 1. `src/utils/novig_calc.py` implements two standard methods for markets with any number of outcomes:

- multiplicative (default): `p_i = q_i / sum(q)`
- additive: `p_i = q_i - (sum(q) - 1) / n`

### Expected value of a DFS pick

A DFS entry of `k` picks that pays `M` times the stake when every pick wins is priced like a parlay, so each pick is worth decimal odds `d = M^(1/k)`. The expected return per unit staked on one pick is

```
EV = p * d - 1
```

and the break-even probability is `1 / d`. The defaults (`DFS_PAYOUT_MULTIPLIER=3.0`, `DFS_PICKS=2`, a 2-pick entry paying 3x) give `d = sqrt(3) = 1.732` and a break-even of 57.7% per pick. Set the two variables to match the entry type you play. This treats the picks as independent, which is an approximation for picks from the same game.

### Worked example

A sportsbook lists a player's assists at 5.5: over `-170`, under `+140`.

1. Implied: over `170 / 270 = 0.6296`, under `100 / 240 = 0.4167`. Sum `1.0463`, so the vig is 4.6%.
2. Fair (multiplicative): over `0.6296 / 1.0463 = 0.6018`, under `0.3982`.
3. The same player has assists 5.5 on PrizePicks. With the default 2-pick, 3x entry: `EV = 0.6018 * 1.732 - 1 = +4.2%` on the over.

A pick at 55% would have `EV = 0.55 * 1.732 - 1 = -4.7%` and would not be reported.

### Matching rules

- Props are joined on normalized player name and canonical stat. Names are compared without accents, punctuation, case or generational suffixes (`Nikola Jokić` = `Nikola Jokic`, `Jaren Jackson Jr.` = `Jaren Jackson`). Stat names from all three sources map to one key (`player_threes`, `3-PT Made`, `three_points_made` all become `threes`).
- By default only identical lines match. With `--variation X`, each DFS line is paired with the closest sportsbook line within `X`, and a side is only evaluated if the DFS line is at least as favourable as the sportsbook line (over: DFS line at or below the book's; under: at or above). The book's fair probability then understates the pick's chance rather than overstating it.
- Lines that pay differently from a standard pick are skipped unless `--include-non-standard` is passed: PrizePicks demons, goblins and two-player combos, and Underdog alternate lines or lines with a payout multiplier other than 1.0.

## Architecture

```
API clients            normalization / matching        calculation              web API           UI
src/api/               src/utils/, src/core/           src/utils/novig_calc.py  src/web/api.py    frontend/
  sportsbook_api.py      stat_normalizer.py              odds conversion          /api/leagues      React + Vite
  prizepicks_api.py      name_normalizer.py              vig removal              /api/opportunities
  underdog_api.py        league_mapper.py                EV, break-even
  http_client.py         market_mapper.py
                         optimal_propper.py (pair over/under, de-vig)
                         prop_comparer.py   (join, evaluate, rank)
```

1. **API clients** (`src/api/`) fetch raw data. `http_client.get_json` sets a timeout on every request, turns network errors and non-2xx responses into `UpstreamError` (with the query string, and so the API key, left out of the message) and can cache responses on disk.
   - The Odds API: list a league's upcoming events, then request player-prop odds for each event from one bookmaker.
   - PrizePicks and Underdog: each serves one public JSON feed of current pick'em lines. The clients join that feed's players to their lines and convert each line to a `DFSProp`.
2. **Normalization** (`src/utils/`) maps league ids, stat names and player names to shared keys.
3. **Pricing** (`src/core/optimal_propper.py`) groups each market's outcomes by player and line, keeps groups with exactly one over and one under, and de-vigs them into `SportsbookProp`s.
4. **Matching and ranking** (`src/core/prop_comparer.py`) hash-joins DFS props to sportsbook props, evaluates EV for each valid side and sorts by EV. A failing DFS platform is reported alongside the results rather than aborting the scan.
5. **Web API** (`src/web/api.py`, FastAPI) serves the league list and scan results as JSON.
6. **UI** (`frontend/`) lists leagues and shows each pick with its fair probability, break-even and EV.

Supported leagues are listed in [docs/LEAGUE_MAPPING.md](docs/LEAGUE_MAPPING.md).

## Setup

Requires Python 3.10+ and Node 18+. Odds data comes from [The Odds API](https://the-odds-api.com); its free tier is enough to try a league or two, but each event scanned costs credits.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env
```

Then set `ODDS_API_KEY` in `.env`. The other variables are optional:

| Variable | Default | Meaning |
|---|---|---|
| `ODDS_API_KEY` | (none) | The Odds API key |
| `ODDS_BOOKMAKER` | `fanduel` | Bookmaker whose prices are de-vigged |
| `DFS_PAYOUT_MULTIPLIER` | `3.0` | Payout of a winning DFS entry |
| `DFS_PICKS` | `2` | Picks in that entry |
| `MIN_EV` | `0.0` | Minimum EV per pick to report |
| `HTTP_TIMEOUT` | `15` | Request timeout, seconds |
| `REQUEST_DELAY` | `0.5` | Pause between per-event odds calls, seconds |
| `MAX_DAYS_AHEAD` | `14` | Skip events further out |
| `NOVIG_CACHE_DIR` | (empty) | Cache responses here; empty disables caching |
| `NOVIG_CACHE_TTL` | `300` | Cache lifetime, seconds |

## Run

Everything starts from `main.py`:

```bash
python main.py leagues
python main.py scan basketball_nba
python main.py scan basketball_nba --platform underdog --variation 0.5 --max-games 3
python main.py serve
```

With the API running on port 8000, start the frontend in another terminal. The Vite dev server proxies `/api` to the backend.

```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:3000.

## Tests

```bash
pytest
```

The tests cover odds conversion (including even money and invalid odds), two-way and n-way vig removal, EV and break-even, over/under pairing from raw sportsbook data, name and stat normalization, the matcher (exact lines, tolerance, line direction, non-standard lines), feed parsing for both DFS platforms, HTTP error handling and the API endpoints. They do not call any external service.

## Limitations

- Prices come from one bookmaker at a time; a sharper book or a consensus of books would give better fair probabilities.
- EV assumes picks in an entry are independent.
- The PrizePicks and Underdog feeds are undocumented and can change without notice.

## License

MIT. See [LICENSE](LICENSE).
