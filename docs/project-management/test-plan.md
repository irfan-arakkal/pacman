# Acceptance test plan

Automated: `make test` (pytest, 59 tests), `make lint`, `make lint-strict`.

| # | Feature | Steps | Expected | Result |
|---|---|---|---|---|
| 1 | Arguments | Run with 0 or 2 arguments | Usage message, exit 2, no traceback | pass |
| 2 | Missing / non-JSON / invalid file | Run with each | One-line error, exit 1 | pass |
| 3 | Faulty values | `lives: -3`, `seed: "abc"`, `levels: "x"` | Warnings logged, game starts | pass |
| 4 | Comments | `#` and `//` lines in config | Ignored | pass |
| 5 | Menu | Navigate all entries | Start, Highscores, Instructions, Exit work | pass |
| 6 | Level 1 seed | Start twice | Same maze both times | pass |
| 7 | Later levels | Skip with F2 | Different mazes each game | pass |
| 8 | Pickups and score | Eat cell, core, scared drone | +10, +50, +200 (default config) | pass |
| 9 | Lives | Touch a drone | -1 life, respawn in the middle | pass |
| 10 | Game over | Lose all lives | Game over screen with final score | pass |
| 11 | Victory | F2 through 10 levels | Victory screen, score kept | pass |
| 12 | Timer | Wait for time out | -1 life, timer restarts | pass |
| 13 | Pause | P during play | Pause menu: Resume / Main Menu | pass |
| 14 | Highscores | Enter name `Ada 42!x` | Saved as `Ada 42x`, shown in menu | pass |
| 15 | Cheats F1 to F6 | Press each | Effect visible, label in HUD | pass |
| 16 | Package | `make package`, run `dist/voltmaze/voltmaze config.json` | Game starts | pass (Linux) |
| 17 | Assigned generator | `make install`, start a game, skip levels with F2 | "42" visible in every level; same level 1 each game; no generator output in the terminal | pass |
| 18 | itch.io install | Install and launch the Restricted build with the itch app | Game starts | todo |

## Bugs found and fixed

| Date | Bug | Fix |
|---|---|---|
| 2026-12-20 | Entry script was `main.py`; the subject requires `pac-man.py` | Renamed it and updated the Makefile, spec and README |
| 2026-12-20 | The assigned package reseeds the global `random` module and prints to stdout | Adapter saves/restores the random state and logs the output |
| 2026-12-20 | The assigned package treats seed 0 as random | Seeds start at 1 (config and random levels) |
| 2026-12-20 | First levels (9x7) too small for the "42" pattern | Default levels start at 14x10 |
| TODO | | |
