"""Game rules: one play-through from level 1 until victory or defeat.

This module has no pygame dependency, so the rules can be unit tested.
The UI calls :meth:`GameSession.update` every frame and reads the public
attributes to draw the game.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, auto

from voltmaze.config import GameConfig
from voltmaze.entities import Direction, Drone, Player
from voltmaze.level import LevelLayout, build_layout
from voltmaze.maze import Maze, Tile, load_maze

MazeFactory = Callable[[int, int, int | None], Maze]

READY_TIME = 1.5
LEVEL_CLEAR_TIME = 2.0
HIT_DISTANCE = 0.6
FRIGHTENED_SPEED_FACTOR = 0.55
BOOST_FACTOR = 1.8
DRONE_SPEEDUP_PER_LEVEL = 0.04
DRONE_WANDER = (0.05, 0.2, 0.35, 0.5)


class Phase(Enum):
    """What the session is currently doing."""

    READY = auto()
    PLAYING = auto()
    LEVEL_CLEAR = auto()
    WON = auto()
    LOST = auto()


@dataclass
class Cheats:
    """Review helpers, toggled from the keyboard during a game."""

    invincible: bool = False
    frozen: bool = False
    boost: bool = False
    used: bool = False

    def labels(self) -> list[str]:
        """Short names of the cheats currently switched on."""
        names = []
        if self.invincible:
            names.append("INVINCIBLE")
        if self.frozen:
            names.append("FROZEN")
        if self.boost:
            names.append("BOOST")
        return names


class GameSession:
    """State and rules of one game.

    Args:
        config: Validated game settings.
        maze_factory: Function building a maze from width, height and
            seed; the external generator by default.
        rng: Random source for random levels and drone choices.

    Raises:
        MazeError: If the first level cannot be generated.
    """

    def __init__(self, config: GameConfig,
                 maze_factory: MazeFactory = load_maze,
                 rng: random.Random | None = None) -> None:
        self.config = config
        self.maze_factory = maze_factory
        self.rng = rng if rng is not None else random.Random()
        self.cheats = Cheats()
        self.score = 0
        self.lives = config.lives
        self.level_index = 0
        self.phase = Phase.READY
        self.phase_timer = READY_TIME
        self.time_left = 0.0
        self.frightened_left = 0.0
        self.player = Player((0, 0), config.player_speed)
        self.drones: list[Drone] = []
        self.cells: set[Tile] = set()
        self.cores: set[Tile] = set()
        self.layout = self._load_level()

    # ----------------------------------------------------------- levels

    @property
    def level_count(self) -> int:
        """Total number of levels in the game."""
        return len(self.config.levels)

    @property
    def maze(self) -> Maze:
        """The maze of the current level."""
        return self.layout.maze

    @property
    def seconds_left(self) -> int:
        """Remaining level time, rounded up for display."""
        return max(0, math.ceil(self.time_left))

    def _load_level(self) -> LevelLayout:
        """Generate the current level and put everyone in place.

        The first level always uses the configured seed; later levels
        use a random seed so every game is different.
        """
        level = self.config.levels[self.level_index]
        seed = (self.config.seed if self.level_index == 0
                else self.rng.randrange(1, 2**31))
        maze = self.maze_factory(level.width, level.height, seed)
        layout = build_layout(maze, self.config.pacgum, random.Random(seed))
        self.layout = layout
        self.cells = set(layout.cells)
        self.cores = set(layout.cores)
        self.time_left = float(level.max_time)
        speed = self.config.ghost_speed * (
            1.0 + DRONE_SPEEDUP_PER_LEVEL * self.level_index)
        self.drones = [Drone(home, speed, wander, self.rng)
                       for home, wander in zip(layout.corners, DRONE_WANDER)]
        self._reset_positions()
        return layout

    def _reset_positions(self) -> None:
        """Send everyone back to their spawn and wait a moment."""
        self.player.place(self.layout.start)
        for drone in self.drones:
            drone.place(drone.home)
            drone.frightened = False
            drone.respawn_timer = 0.0
        self.frightened_left = 0.0
        self.phase = Phase.READY
        self.phase_timer = READY_TIME

    def _finish_level(self) -> None:
        """Called when the current level has been cleared."""
        if self.level_index + 1 >= self.level_count:
            self.phase = Phase.WON
        else:
            self.phase = Phase.LEVEL_CLEAR
            self.phase_timer = LEVEL_CLEAR_TIME

    # ------------------------------------------------------- game rules

    def steer(self, direction: Direction) -> None:
        """Forward a direction key to the player."""
        self.player.steer(direction)

    @property
    def is_over(self) -> bool:
        """True once the game is won or lost."""
        return self.phase in (Phase.WON, Phase.LOST)

    def lose_life(self) -> None:
        """Remove a life and respawn, or end the game on the last one."""
        self.lives -= 1
        if self.lives <= 0:
            self.lives = 0
            self.phase = Phase.LOST
        else:
            self._reset_positions()

    def _eat(self, tile: Tile) -> None:
        """Collect whatever lies on a tile the player reached."""
        if tile in self.cells:
            self.cells.discard(tile)
            self.score += self.config.points_per_pacgum
        elif tile in self.cores:
            self.cores.discard(tile)
            self.score += self.config.points_per_super_pacgum
            self.frighten_drones()

    def frighten_drones(self) -> None:
        """Make every active drone edible for the configured time."""
        self.frightened_left = self.config.frightened_time
        for drone in self.drones:
            if drone.active and not drone.frightened:
                drone.frightened = True
                drone.reverse()

    def _update_drones(self, dt: float) -> None:
        """Move the drones and handle respawns."""
        chase_map = self.maze.distances_from(self.player.tile)
        for drone in self.drones:
            if not drone.active:
                drone.respawn_timer -= dt
                if drone.active:
                    drone.place(drone.home)
                    drone.frightened = False
                continue
            if self.cheats.frozen:
                continue
            drone.distance_map = chase_map
            speed = drone.speed * (FRIGHTENED_SPEED_FACTOR
                                   if drone.frightened else 1.0)
            drone.advance(dt, self.maze, speed)

    def _check_collisions(self) -> None:
        """Resolve contact between the player and the drones."""
        px, py = self.player.position
        for drone in self.drones:
            if not drone.active:
                continue
            dx, dy = drone.position
            if math.hypot(px - dx, py - dy) > HIT_DISTANCE:
                continue
            if drone.frightened:
                drone.frightened = False
                drone.respawn_timer = self.config.ghost_respawn_time
                self.score += self.config.points_per_ghost
            elif not self.cheats.invincible:
                self.lose_life()
                return

    def update(self, dt: float) -> None:
        """Advance the game by ``dt`` seconds.

        Raises:
            MazeError: If the next level cannot be generated.
        """
        if self.phase in (Phase.READY, Phase.LEVEL_CLEAR):
            self.phase_timer -= dt
            if self.phase_timer > 0:
                return
            if self.phase == Phase.LEVEL_CLEAR:
                self.level_index += 1
                self._load_level()
                return
            self.phase = Phase.PLAYING
        if self.phase != Phase.PLAYING:
            return

        self.time_left -= dt
        if self.time_left <= 0:
            # Running out of time costs a life and restarts the timer;
            # the energy cells already collected stay collected.
            self.time_left = float(
                self.config.levels[self.level_index].max_time)
            self.lose_life()
            return

        if self.frightened_left > 0:
            self.frightened_left -= dt
            if self.frightened_left <= 0:
                self.frightened_left = 0.0
                for drone in self.drones:
                    drone.frightened = False

        speed = self.player.speed * (BOOST_FACTOR if self.cheats.boost
                                     else 1.0)
        self._eat(self.player.tile)
        for tile in self.player.advance(dt, self.maze, speed):
            self._eat(tile)
        if not self.cells and not self.cores:
            self._finish_level()
            return

        self._update_drones(dt)
        self._check_collisions()

    # ----------------------------------------------------------- cheats

    def toggle_cheat(self, name: str) -> None:
        """Switch a cheat on or off: invincible, frozen or boost."""
        self.cheats.used = True
        setattr(self.cheats, name, not getattr(self.cheats, name))

    def cheat_skip_level(self) -> None:
        """Win the current level immediately."""
        if self.phase in (Phase.READY, Phase.PLAYING):
            self.cheats.used = True
            self.cells.clear()
            self.cores.clear()
            self._finish_level()

    def cheat_extra_life(self) -> None:
        """Give the player one more life."""
        if not self.is_over:
            self.cheats.used = True
            self.lives += 1

    def cheat_frighten(self) -> None:
        """Make all drones edible without eating a power core."""
        if not self.is_over:
            self.cheats.used = True
            self.frighten_drones()
