*This activity has been created as part of the 42 curriculum by <login1>[, <login2>].*

# Voltmaze

## Description

Voltmaze is a maze-chase arcade game written in Python with pygame. You
steer a small maintenance robot through a circuit-board maze, collect
every energy cell before the timer runs out, and avoid four security
drones. Power cores in the corners overload the drones for a few seconds
so the robot can knock them out.

Mazes are not written by hand. They come from the game's own maze
generator (see [Maze Generation](#maze-generation)). The game has
10 levels by default, a persistent top-10 highscore table, a pause menu
and a cheat mode for reviewers.

## Instructions

Requirements: Python 3.10 or later, and `make`.

```sh
make install          # create .venv and install dependencies
make run              # python pac-man.py config.json
make run CONFIG=other.json
make debug            # run under pdb
make lint             # flake8 + mypy (required flags)
make lint-strict      # flake8 + mypy --strict
make test             # unit tests (pytest)
make package          # standalone build in dist/ (PyInstaller)
make clean
```

The game takes exactly one argument, a `.json` configuration file:
`python3 pac-man.py config.json`.

### Controls

| Action | Keys |
|---|---|
| Move | Arrow keys, WASD or ZQSD |
| Pause / resume | P or Esc |
| Menus | Arrow keys + Enter |
| Cheat: invincible (drones cannot hurt you) | F1 or 1 |
| Cheat: skip level (win it immediately) | F2 or 2 |
| Cheat: freeze drones | F3 or 3 |
| Cheat: extra life | F4 or 4 |
| Cheat: speed boost (x1.8) | F5 or 5 |
| Cheat: scare drones (as if a power core was eaten) | F6 or 6 |

Active cheats are shown under the HUD. The window pauses itself when it
loses focus.

### Rules

- Energy cell (pacgum): `points_per_pacgum`. Power core (super-pacgum,
  one in each corner): `points_per_super_pacgum`, and it makes the
  drones edible for `frightened_time` seconds. Knocking out an edible
  drone: `points_per_ghost`. The drone then returns to its corner after
  `ghost_respawn_time` seconds.
- Touching a drone that is not edible costs a life, and everyone goes
  back to their starting spots.
- When the level timer reaches zero, you lose a life and the timer
  restarts. The cells you already collected stay collected.
- Clear a level by collecting every cell and core. Score and lives carry
  over to the next level. Clearing the last level wins the game; losing
  the last life ends it. Either way, you can enter a name for the
  highscores, then the game returns to the main menu.

## Configuration

The file is JSON with comments: a line whose first non-blank characters
are `#` or `//` is ignored. Unknown keys are ignored. A missing, mistyped
or out-of-range value is replaced by its default or clamped into range,
and the game logs a warning and carries on. The game only refuses to start
(with a one-line error, never a traceback) when the file is missing, is
not a `.json` file, cannot be read, or is not valid JSON.

| Key | Default | Range | Meaning |
|---|---|---|---|
| `highscore_filename` | `"highscores.json"` | non-empty string | Highscore file; a relative path is relative to the config file |
| `lives` | 3 | 1 to 99 | Starting lives |
| `pacgum` | 200 | 1 to 10000 | Maximum number of energy cells per level (all corridors if fewer) |
| `points_per_pacgum` | 10 | 0 or more | Points for a cell |
| `points_per_super_pacgum` | 50 | 0 or more | Points for a power core |
| `points_per_ghost` | 200 | 0 or more | Points for an edible drone |
| `seed` | 42 | 0 to 2^31-1 | Seed of level 1 (later levels are random) |
| `level_max_time` | 90 | 10 to 3600 | Default time limit per level, in seconds |
| `frightened_time` | 7 | 1 to 60 | Seconds the drones stay edible |
| `ghost_respawn_time` | 5 | 1 to 60 | Seconds before a knocked-out drone comes back |
| `player_speed` | 6 | 1 to 20 | Robot speed, in tiles per second |
| `ghost_speed` | 4.5 | 1 to 20 | Drone speed on level 1 (+4% per level) |
| `levels` (or `level`) | 10 levels, 9x7 to 18x13 | list | Each entry: `width`, `height` (cells, 5 to 30), optional `level_max_time` |

Invalid level entries are skipped. If fewer than 10 valid levels remain,
the list is filled up with the default levels, because the game needs at
least 10. `config.json` at the root is a commented example.

## Highscore

The table lives in a JSON file (`highscore_filename`):
`{"scores": [{"name": "ADA", "score": 1200}, ...]}`.

- It is loaded when the game starts and saved when a player confirms a
  name on the victory or game-over screen.
- It keeps the 10 best scores, best first. On a tie the older score stays
  ahead.
- Names are 1 to 10 characters, letters, digits and spaces only. The name
  field only accepts those characters, and an empty name is saved as
  `PLAYER`. Scores are non-negative integers.
- A missing file gives an empty table. A corrupt file, or invalid entries
  in it, are logged and skipped. If the file cannot be written, the game
  logs the problem and keeps running.
- Saving writes to a temporary file and then renames it over the old one,
  so a crash in the middle of saving cannot corrupt the table.

**Why this design:** a plain JSON file in the game folder needs no extra
dependency, is easy to inspect and edit during a review, and travels with
the packaged build. A JSON file also lets you see a corrupt table and fix
it.

## Maze Generation

The generator describes the maze as cells, each with a bitmask of closed
walls (1 = north, 2 = east, 4 = south, 8 = west). It lives in
`voltmaze/generator.py`:

- A randomized depth-first search ("recursive backtracker") carves a
  perfect maze, where exactly one path joins any two cells.
- When the maze is at least 9 x 7 cells, a "42" pattern of fully closed
  cells is left in the middle.
- With `perfect=False`, which the game always uses, up to a quarter as
  many extra walls as there are cells are knocked down. That leaves
  loops in the maze, and loops are what make a chase playable: without
  them a drone could trap the robot in any dead end.
- The same seed always gives the same maze.

`voltmaze/maze.py` is the adapter, the only code that knows the
generator:

1. `_generate_cells()` creates the generator with width, height,
   `perfect=False` and the seed, and returns its grid. Any exception from
   the generator becomes a `MazeError`. The game shows that
   error and returns to the menu instead of crashing.
2. `cells_to_maze()` turns a W x H cell grid into a
   (2W+1) x (2H+1) tile grid. Each cell becomes a floor tile, and each
   open wall becomes a floor tile between two cells. Fully closed cells,
   such as the "42" pattern, stay solid.
3. `level.build_layout()` keeps the largest connected area, so every
   pickup can be reached. It puts the robot on the tile closest to the
   centre and one power core and one drone in each corner, then spreads
   the energy cells over the remaining corridors.

Level 1 always uses `seed`. Later levels get a random seed. To swap in
a different generator, adapt `_generate_cells()` to its import, its
constructor arguments, how it returns the grid, and its wall-bit order.
Nothing else needs to change.

## Implementation

- **Movement** works tile by tile. A character stores the tile it last
  stood on, its direction and its progress (0 to 1) towards the next
  tile. It can only choose a new direction on a tile centre, so nothing
  ever clips into a wall. The robot remembers the last key pressed and
  turns at the first junction where that way is open. A reverse key takes
  effect at once. `advance()` returns every tile centre it crosses, so a
  fast robot cannot skip cells.
- **Drone AI**: once per frame the game runs a breadth-first search from
  the robot's tile. At each junction a drone moves to the neighbouring
  tile with the smallest distance to the robot, or the largest when
  frightened. It never turns back except at a dead end. Each drone has a
  different "wander" chance (5 %, 20 %, 35 % or 50 %) of picking a random
  corridor instead, so they spread out rather than form a queue.
  Frightened drones move at 55 % speed.
- **Collisions** compare exact positions: within 0.6 tiles is a hit.
  Each frame's time step is capped at 50 ms so a stalled frame cannot
  make characters pass through each other.
- **Robustness**: the configuration is repaired rather than rejected.
  Generator and file errors are turned into messages. `pac-man.py` keeps a
  last-resort handler so no traceback is ever shown.

## General Software Architecture

```
pac-man.py           command line, config loading, last-resort error handling
voltmaze/
  config.py          JSON-with-comments loader, validation -> GameConfig
  generator.py       MazeGenerator: cell maze with wall bitmasks, loops, "42"
  maze.py            adapter to the maze generator -> Maze (tile grid, BFS)
  level.py           LevelLayout: spawn points, corners, pickups
  entities.py        Direction, Mover (tile movement) -> Player, Drone
  session.py         GameSession: rules, scoring, lives, timer, cheats
  highscores.py      HighScoreTable: load / add / save top 10
  theme.py           colours, fonts, text helper
  render.py          LevelRenderer + HUD (pygame drawing only)
  screens.py         Screen subclasses: menu, highscores, help, game,
                     pause, end screen with name entry
  app.py             App: window, main loop, current screen
tests/               pytest suite for config, highscores, maze, rules
packaging/           build script, itch.io manifest, in-package help
voltmaze.spec        PyInstaller specification
```

`App` owns the window and one current `Screen`. Screens switch by calling
`app.switch()`. `GameScreen` holds a `GameSession`, which owns a `Player`,
four `Drone`s and the current `LevelLayout`. The session builds levels
through a maze factory: the real generator in the game, and a fixed test
maze in the unit tests. The rules (`session.py` and the modules below it)
never import pygame. That is why they can be tested without a window,
and why the pygame code stays limited to drawing and input.

The pygame calls used (window, fill, rectangles, lines, polygons,
circles, blitting images and text, keyboard events, frame clock) all have
MLX equivalents, as the subject requires.

## Packaging

`make package` builds `dist/voltmaze/` with PyInstaller (`voltmaze.spec`)
and zips it. The folder holds the executable, `config.json`, a short
`PLAYING.txt` (controls, cheats, configuration) and an `.itch.toml` that
tells the itch app to launch `voltmaze config.json`. To upload as a free,
restricted build:
`butler push dist/voltmaze <user>/voltmaze:linux`.

## Project Management

See [`docs/project-management/`](docs/project-management/) for the
planning, progress tracking, risk analysis, decisions log and acceptance
test plan.

## Resources

- pygame-ce documentation: https://pyga.me/docs/
- PyInstaller manual: https://pyinstaller.org/en/stable/
- itch.io butler documentation: https://itch.io/docs/butler/
- Breadth-first search: https://en.wikipedia.org/wiki/Breadth-first_search
- Maze generation algorithms:
  https://en.wikipedia.org/wiki/Maze_generation_algorithm
- mypy documentation: https://mypy.readthedocs.io/
- PEP 257 (docstrings) and PEP 8 (style)

### Use of AI

TODO: describe precisely how AI was used. For example: "Claude (an AI
assistant) generated the initial version of the code, tests, packaging
script and this README; we reviewed, tested and modified X, Y, Z."
List which parts you rewrote or checked yourselves.
