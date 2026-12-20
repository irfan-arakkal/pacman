# Risk analysis

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Assigned A-Maze-ing package has a different interface | High (it did: `size` tuple, `maze` property, seed 0 = random, global `random` reseed, `print` output) | Medium | Single adapter function (`maze._generate_cells`) handles every difference; unit tests on the adapter and the tile conversion |
| Generator crashes or returns bad data | Medium | High | All its exceptions become `MazeError`; grid shape and values validated; game returns to menu |
| Generated maze has isolated parts | Medium | Medium | Only the largest connected area is used for spawns and pickups |
| Reviewer edits config with bad values | High | High | Every key validated, clamped or defaulted with a log line; tests cover it |
| Packaged build fails on the reviewer's machine | Medium | High | Smoke-test `dist/` before each upload; build script is reproducible (`make package`) |
| Highscore file unwritable or corrupt | Low | Medium | Errors logged, game keeps running; atomic write |
| Unable to explain code at the defense | Medium | High | Walk through every module together; rehearse small live modifications (change a score, a speed, a cheat key) |
| Assigned A-Maze-ing package arrives late | Medium (it did) | High | Game ran on a stand-in with the same interface until it arrived; only `maze._generate_cells` changed |
| Team member unavailable before the deadline | Low | Medium | Code split into small modules with tests; each member can run, build and explain the whole project |
| itch.io upload or install fails | Low | High | Upload early as an unlisted build; test install with the itch app on a second machine |
