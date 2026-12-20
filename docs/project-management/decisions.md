# Decisions log

| Date | Decision | Alternatives | Reason |
|---|---|---|---|
| 2026-12-20 | pygame-ce as the graphics library, using only calls with an MLX equivalent | MLX binding, arcade | Ships wheels for recent Python, has type stubs for mypy, simple loop like MLX |
| 2026-12-20 | Own theme (robot, drones, energy cells) | | Original look and name |
| 2026-12-20 | Rules (session.py) independent from pygame | Logic inside screens | Testable without a window; easier changes during the defense |
| 2026-12-20 | Cell maze -> (2W+1)x(2H+1) tile grid | Movement on cell walls | Simple collisions, standard maze-chase corridors |
| 2026-12-20 | Drone AI = BFS distance + per-drone random "wander" | Fixed targets, A* | Simple to explain, distinct behaviour per drone, cheap |
| 2026-12-20 | Time out = lose a life, timer restarts, progress kept | Restart level, game over | Fair, and the timer still matters |
| 2026-12-20 | Highscores in JSON next to the config, written atomically | SQLite, pickle | No dependency, readable, cannot be corrupted half-written |
| 2026-12-20 | Invalid JSON is fatal, invalid values are repaired | Defaults for everything | You can't guess what a broken file meant; values can be fixed safely |
| 2026-12-20 | Keep the assigned wheel in `vendor/` and install it from `requirements.txt` | Install from the other group's repository | Same file every time; works offline; reviewers can reinstall it with one command |
| 2026-12-20 | Default levels at least 14x10 cells; seed at least 1 | Smaller first levels; seed 0 allowed | The package only draws "42" from 14x10; its seed 0 means random |
| 2026-12-20 | Restore the global `random` state and log the package's `print` output | Leave as is | The package must stay unmodified, but must not affect the rest of the game or the terminal |
