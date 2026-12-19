# League mapping

Each platform identifies leagues differently. `src/utils/league_mapper.py` is the
source of truth; this table mirrors it.

- The Odds API uses `sport_league` keys (`basketball_nba`).
- PrizePicks uses short league codes. All soccer is `SOCCER`; hockey leagues other than the NHL are `OHOCKEY`.
- Underdog uses sport ids. All soccer is `FIFA`.

Because PrizePicks and Underdog group several competitions under one code, a scan of
`soccer_epl` compares EPL sportsbook props against every soccer line on the DFS side.
Only players who appear in both sets can match, so lines from other competitions are
simply left unmatched.

Only leagues whose sport has player-prop markets in `src/utils/market_mapper.py`
(basketball, ice hockey, soccer) are listed.

| The Odds API key | PrizePicks | Underdog |
|---|---|---|
| `basketball_euroleague` | BASKETBALL | BASKETBALL |
| `basketball_nba` | NBA | NBA |
| `basketball_nbl` | AUSNBL | - |
| `basketball_ncaab` | CBB | CBB |
| `basketball_wncaab` | WCBB | WCBB |
| `icehockey_ahl` | OHOCKEY | - |
| `icehockey_liiga` | OHOCKEY | - |
| `icehockey_nhl` | NHL | NHL |
| `icehockey_sweden_hockey_league` | OHOCKEY | - |
| `soccer_argentina_primera_division` | SOCCER | FIFA |
| `soccer_austria_bundesliga` | SOCCER | FIFA |
| `soccer_belgium_first_div` | SOCCER | FIFA |
| `soccer_brazil_campeonato` | SOCCER | FIFA |
| `soccer_chile_campeonato` | SOCCER | FIFA |
| `soccer_conmebol_copa_libertadores` | SOCCER | FIFA |
| `soccer_conmebol_copa_sudamericana` | SOCCER | FIFA |
| `soccer_denmark_superliga` | SOCCER | FIFA |
| `soccer_efl_champ` | SOCCER | FIFA |
| `soccer_england_efl_cup` | SOCCER | FIFA |
| `soccer_england_league1` | SOCCER | FIFA |
| `soccer_england_league2` | SOCCER | FIFA |
| `soccer_epl` | SOCCER | FIFA |
| `soccer_fa_cup` | SOCCER | FIFA |
| `soccer_fifa_world_cup` | SOCCER | FIFA |
| `soccer_france_ligue_one` | SOCCER | FIFA |
| `soccer_france_ligue_two` | SOCCER | FIFA |
| `soccer_germany_bundesliga` | SOCCER | FIFA |
| `soccer_germany_bundesliga2` | SOCCER | FIFA |
| `soccer_germany_liga3` | SOCCER | FIFA |
| `soccer_greece_super_league` | SOCCER | FIFA |
| `soccer_italy_serie_a` | SOCCER | FIFA |
| `soccer_italy_serie_b` | SOCCER | FIFA |
| `soccer_mexico_ligamx` | SOCCER | FIFA |
| `soccer_netherlands_eredivisie` | SOCCER | FIFA |
| `soccer_poland_ekstraklasa` | SOCCER | FIFA |
| `soccer_portugal_primeira_liga` | SOCCER | FIFA |
| `soccer_spain_la_liga` | SOCCER | FIFA |
| `soccer_spain_segunda_division` | SOCCER | FIFA |
| `soccer_spl` | SOCCER | FIFA |
| `soccer_switzerland_superleague` | SOCCER | FIFA |
| `soccer_turkey_super_league` | SOCCER | FIFA |
| `soccer_uefa_champs_league` | SOCCER | FIFA |
| `soccer_uefa_europa_conference_league` | SOCCER | FIFA |
| `soccer_uefa_europa_league` | SOCCER | FIFA |
| `soccer_usa_mls` | SOCCER | FIFA |

## Adding a league

1. Add a `League(...)` entry to `LEAGUES` in `src/utils/league_mapper.py`.
2. If it is a new sport, add its over/under markets to `MARKETS_BY_SPORT` in `src/utils/market_mapper.py`.
3. If the platforms name a stat differently, add the names to `STAT_TYPE_MAP` in `src/utils/stat_normalizer.py`.
