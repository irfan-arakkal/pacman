"""Moving characters: the player robot and the security drones.

Characters move from tile centre to tile centre. ``tile`` is the tile
they last stood on, ``direction`` the way they are heading and
``progress`` how far (0 to 1) they are towards the next tile. A new
direction is only chosen when standing exactly on a tile centre.
"""

from __future__ import annotations

import random
from enum import Enum

from voltmaze.maze import Maze, Tile

EPSILON = 1e-9


class Direction(Enum):
    """The four movement directions, as (dx, dy) tile offsets."""

    UP = (0, -1)
    RIGHT = (1, 0)
    DOWN = (0, 1)
    LEFT = (-1, 0)

    @property
    def opposite(self) -> Direction:
        """The direction pointing the other way."""
        dx, dy = self.value
        return Direction((-dx, -dy))

    def step(self, tile: Tile) -> Tile:
        """Return the tile next to ``tile`` in this direction."""
        return (tile[0] + self.value[0], tile[1] + self.value[1])


class Mover:
    """Common movement logic for anything that walks the maze.

    Args:
        tile: Starting tile.
        speed: Speed in tiles per second.
    """

    def __init__(self, tile: Tile, speed: float) -> None:
        self.tile = tile
        self.speed = speed
        self.direction: Direction | None = None
        self.progress = 0.0

    @property
    def position(self) -> tuple[float, float]:
        """Exact position in tile units (tile centres are integers)."""
        if self.direction is None:
            return (float(self.tile[0]), float(self.tile[1]))
        dx, dy = self.direction.value
        return (self.tile[0] + dx * self.progress,
                self.tile[1] + dy * self.progress)

    def place(self, tile: Tile) -> None:
        """Put the character on a tile centre, standing still."""
        self.tile = tile
        self.direction = None
        self.progress = 0.0

    def reverse(self) -> None:
        """Turn around on the spot, even between two tiles."""
        if self.direction is None:
            return
        if self.progress > 0.0:
            self.tile = self.direction.step(self.tile)
            self.progress = 1.0 - self.progress
        self.direction = self.direction.opposite

    def choose_direction(self, maze: Maze) -> Direction | None:
        """Pick where to go from the current tile centre.

        Args:
            maze: The maze being walked.

        Returns:
            The direction to take, or None to stand still.
        """
        raise NotImplementedError

    def advance(self, dt: float, maze: Maze,
                speed: float | None = None) -> list[Tile]:
        """Move along the maze for ``dt`` seconds.

        Args:
            dt: Elapsed time in seconds.
            maze: The maze being walked.
            speed: Speed to use instead of :attr:`speed`, if given.

        Returns:
            Every tile whose centre was reached during the move, so that
            fast movers never skip a pickup.
        """
        remaining = (self.speed if speed is None else speed) * dt
        entered: list[Tile] = []
        while remaining > EPSILON:
            if self.progress <= EPSILON:
                self.progress = 0.0
                self.direction = self.choose_direction(maze)
                if self.direction is None:
                    break
            assert self.direction is not None
            step = min(remaining, 1.0 - self.progress)
            self.progress += step
            remaining -= step
            if self.progress >= 1.0 - EPSILON:
                self.tile = self.direction.step(self.tile)
                self.progress = 0.0
                entered.append(self.tile)
        return entered


class Player(Mover):
    """The maintenance robot steered by the player.

    The last key pressed is remembered in :attr:`wanted` and applied at
    the first tile centre where that way is open, so turns can be
    pressed slightly early.
    """

    def __init__(self, tile: Tile, speed: float) -> None:
        super().__init__(tile, speed)
        self.wanted: Direction | None = None
        self.facing = Direction.RIGHT

    def steer(self, direction: Direction) -> None:
        """Register a direction key press."""
        self.wanted = direction
        if self.direction is not None and direction == self.direction.opposite:
            self.reverse()
            self.facing = direction

    def place(self, tile: Tile) -> None:
        """Respawn on a tile, forgetting any pending turn."""
        super().place(tile)
        self.wanted = None

    def choose_direction(self, maze: Maze) -> Direction | None:
        """Take the wanted turn if possible, else keep going straight."""
        for option in (self.wanted, self.direction):
            if option is not None and not maze.is_wall(
                    option.step(self.tile)):
                self.facing = option
                return option
        return None


class Drone(Mover):
    """A security drone that hunts the player.

    At each tile centre it moves to the neighbouring tile that is
    closest to the player (or farthest when frightened), using a
    distance map computed by the game. With probability :attr:`wander`
    it picks a random corridor instead, which gives each drone its own
    personality. Drones never turn back unless at a dead end.

    Args:
        home: Corner tile where the drone starts and respawns.
        speed: Speed in tiles per second.
        wander: Chance (0 to 1) of a random choice at each junction.
        rng: Random source.
    """

    def __init__(self, home: Tile, speed: float, wander: float,
                 rng: random.Random) -> None:
        super().__init__(home, speed)
        self.home = home
        self.wander = wander
        self.rng = rng
        self.frightened = False
        self.respawn_timer = 0.0
        self.distance_map: dict[Tile, int] = {}

    @property
    def active(self) -> bool:
        """True while the drone is in the maze (not waiting to respawn)."""
        return self.respawn_timer <= 0.0

    def choose_direction(self, maze: Maze) -> Direction | None:
        """Pick the next corridor according to the chase rules."""
        options = [d for d in Direction
                   if not maze.is_wall(d.step(self.tile))]
        if self.direction is not None and len(options) > 1:
            options = [d for d in options if d != self.direction.opposite]
        if not options:
            return None
        if not self.distance_map or self.rng.random() < self.wander:
            return self.rng.choice(options)

        unknown = len(self.distance_map) + 1

        def score(direction: Direction) -> int:
            return self.distance_map.get(direction.step(self.tile), unknown)

        scores = {d: score(d) for d in options}
        target = max(scores.values()) if self.frightened \
            else min(scores.values())
        best = [d for d in options if scores[d] == target]
        return self.rng.choice(best)
