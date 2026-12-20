# Risk analysis

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Generator changes or is replaced later | Low | Medium | Single adapter function (`maze._generate_cells`); unit tests on the generator and the tile conversion |
| Generator crashes or returns bad data | Medium | High | All its exceptions become `MazeError`; grid shape and values validated; game returns to menu |
| Generated maze has isolated parts | Medium | Medium | Only the largest connected area is used for spawns and pickups |
| Reviewer edits config with bad values | High | High | Every key validated, clamped or defaulted with a log line; tests cover it |
| Packaged build fails on the reviewer's machine | Medium | High | Smoke-test `dist/` before each upload; build script is reproducible (`make package`) |
| Highscore file unwritable or corrupt | Low | Medium | Errors logged, game keeps running; atomic write |
| Unable to explain code at the defense | TODO | High | Walk through every module together; rehearse small live modifications |
| TODO (team availability, deadlines...) | | | |
