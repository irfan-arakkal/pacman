"""Place the player, drones and energy cells on a generated maze."""

from __future__ import annotations

import random
from dataclasses import dataclass

from voltmaze.maze import Maze, MazeError, Tile

MIN_PLAYABLE_TILES = 9


@dataclass(frozen=True)
class LevelLayout:
    """Where everything starts on one level.

    Attributes:
        maze: The tile maze.
        start: Player spawn, the floor tile closest to the middle.
        corners: Drone homes and power core spots, one per maze corner,
            in the order top-left, top-right, bottom-left, bottom-right.
        cells: Tiles holding a small energy cell (pacgum).
        cores: Tiles holding a power core (super-pacgum).
    """

    maze: Maze
    start: Tile
    corners: tuple[Tile, Tile, Tile, Tile]
    cells: frozenset[Tile]
    cores: frozenset[Tile]


def _largest_region(maze: Maze) -> set[Tile]:
    """Return the biggest group of floor tiles connected to each other."""
    remaining = set(maze.floor_tiles())
    best: set[Tile] = set()
    while remaining:
        seed = next(iter(remaining))
        region = set(maze.distances_from(seed))
        remaining -= region
        if len(region) > len(best):
            best = region
    return best


def _closest(tiles: set[Tile], target: tuple[float, float]) -> Tile:
    """Pick the tile nearest to a point (ties broken by position)."""
    return min(tiles, key=lambda t: (abs(t[0] - target[0])
                                     + abs(t[1] - target[1]), t[1], t[0]))


def build_layout(maze: Maze, max_cells: int,
                 rng: random.Random) -> LevelLayout:
    """Decide the starting positions and pickups for a level.

    Only tiles connected to the player's start are used, so every
    pickup can be reached.

    Args:
        maze: The tile maze.
        max_cells: Maximum number of small energy cells to place.
        rng: Random source used to choose cell tiles when there are
            more free tiles than ``max_cells``.

    Returns:
        The level layout.

    Raises:
        MazeError: If the maze has too few connected floor tiles.
    """
    region = _largest_region(maze)
    if len(region) < MIN_PLAYABLE_TILES:
        raise MazeError("the generated maze has too few corridors")

    start = _closest(region, ((maze.width - 1) / 2, (maze.height - 1) / 2))
    right, bottom = maze.width - 1, maze.height - 1
    corners = (
        _closest(region, (0, 0)),
        _closest(region, (right, 0)),
        _closest(region, (0, bottom)),
        _closest(region, (right, bottom)),
    )
    cores = frozenset(corners) - {start}
    free = sorted(region - cores - {start}, key=lambda t: (t[1], t[0]))
    if len(free) > max_cells:
        free = rng.sample(free, max_cells)
    return LevelLayout(maze, start, corners, frozenset(free), cores)
