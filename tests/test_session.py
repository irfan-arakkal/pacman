"""Tests for the game rules, run without any window."""

import random

from voltmaze.config import GameConfig, LevelConfig
from voltmaze.entities import Direction
from voltmaze.maze import Maze, cells_to_maze
from voltmaze.session import READY_TIME, GameSession, Phase


def corridor_maze(width: int, height: int, seed: int | None) -> Maze:
    """A single horizontal corridor of ``width`` cells."""
    row = [1 | 4 | (8 if x == 0 else 0) | (2 if x == width - 1 else 0)
           for x in range(width)]
    return cells_to_maze([row])


def make(levels: int = 10, **kwargs: object) -> GameSession:
    config = GameConfig(levels=tuple(LevelConfig(7, 1, 90)
                                     for _ in range(levels)),
                        **kwargs)  # type: ignore[arg-type]
    return GameSession(config, corridor_maze, random.Random(0))


def start(session: GameSession) -> None:
    session.update(READY_TIME + 0.01)
    assert session.phase == Phase.PLAYING


def test_eating_cells_scores_points() -> None:
    session = make()
    for drone in session.drones:
        drone.respawn_timer = 1000.0
    start(session)
    session.steer(Direction.RIGHT)
    before = len(session.cells)
    session.update(0.2)
    assert len(session.cells) == before - 1
    assert session.score == 10


def test_core_frightens_and_drone_is_eaten() -> None:
    session = make()
    start(session)
    session.frighten_drones()
    drone = session.drones[0]
    assert drone.frightened
    drone.place(session.player.tile)
    session.update(0.01)
    assert not drone.active
    assert session.score >= 200


def test_touching_a_drone_costs_a_life() -> None:
    session = make()
    start(session)
    session.drones[0].place(session.player.tile)
    session.update(0.01)
    assert session.lives == 2
    assert session.phase == Phase.READY


def test_invincible_cheat() -> None:
    session = make()
    start(session)
    session.toggle_cheat("invincible")
    session.drones[0].place(session.player.tile)
    session.update(0.01)
    assert session.lives == 3


def test_game_over_after_last_life() -> None:
    session = make(lives=1)
    start(session)
    session.drones[0].place(session.player.tile)
    session.update(0.01)
    assert session.phase == Phase.LOST
    assert session.is_over


def test_timeout_costs_a_life() -> None:
    session = make()
    start(session)
    session.time_left = 0.001
    session.update(0.01)
    assert session.lives == 2
    assert session.time_left == 90


def test_skip_through_all_levels_wins() -> None:
    session = make(levels=10)
    for _ in range(9):
        session.cheat_skip_level()
        assert session.phase == Phase.LEVEL_CLEAR
        session.update(5.0)
    session.cheat_skip_level()
    assert session.phase == Phase.WON
    assert session.level_index == 9


def test_score_and_lives_kept_between_levels() -> None:
    session = make()
    session.score = 500
    session.cheat_extra_life()
    session.cheat_skip_level()
    session.update(5.0)
    assert session.level_index == 1
    assert session.score == 500
    assert session.lives == 4


def test_eaten_drone_respawns_at_home() -> None:
    session = make(ghost_respawn_time=1.0)
    start(session)
    session.toggle_cheat("invincible")
    drone = session.drones[0]
    drone.respawn_timer = 1.0
    session.update(1.01)
    assert drone.active
    assert drone.tile == drone.home
