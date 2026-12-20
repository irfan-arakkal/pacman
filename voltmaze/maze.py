"""Adapter between the external maze generator and the game.

This is the only module that knows the generator's interface. The
generator describes a maze as cells with walls between them; the game
works on a grid of square tiles that are either wall or floor. A maze of
``W x H`` cells becomes ``(2W + 1) x (2H + 1)`` tiles: each cell is a
floor tile at odd coordinates, and the tile between two cells is floor
when the wall between them is open.

The generator is the assigned A-Maze-ing package ``mazegenerator``
(version 2.1.0, ``vendor/mazegenerator-2.1.0-py3-none-any.whl``), used
as-is. Only :func:`_generate_cells` calls it.
"""

from __future__ import annotations

import contextlib
import io
import logging
import random
from collections import deque
from dataclasses import dataclass

logger = logging.getLogger(__name__)

Tile = tuple[int, int]

# Wall bits used by the generator's cells (bit 0 = north ... bit 3 = west).
NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8
CLOSED = NORTH | EAST | SOUTH | WEST

DIRECTIONS: tuple[Tile, ...] = ((0, -1), (1, 0), (0, 1), (-1, 0))


class MazeError(Exception):
    """Raised when a maze cannot be generated or is unusable."""


@dataclass(frozen=True)
class Maze:
    """A grid of tiles.

    Attributes:
        walls: ``walls[y][x]`` is True when the tile is a wall.
    """

    walls: tuple[tuple[bool, ...], ...]

    @property
    def width(self) -> int:
        """Number of tile columns."""
        return len(self.walls[0])

    @property
    def height(self) -> int:
        """Number of tile rows."""
        return len(self.walls)

    def is_wall(self, tile: Tile) -> bool:
        """Tell whether a tile blocks movement (outside counts as wall)."""
        x, y = tile
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.walls[y][x]
        return True

    def floor_tiles(self) -> list[Tile]:
        """List every floor tile, row by row."""
        return [(x, y) for y in range(self.height)
                for x in range(self.width) if not self.walls[y][x]]

    def neighbors(self, tile: Tile) -> list[Tile]:
        """List the floor tiles directly next to a tile."""
        x, y = tile
        return [(x + dx, y + dy) for dx, dy in DIRECTIONS
                if not self.is_wall((x + dx, y + dy))]

    def distances_from(self, start: Tile) -> dict[Tile, int]:
        """Compute walking distances from a tile with a breadth-first search.

        Args:
            start: The tile to measure from.

        Returns:
            The distance in steps to every reachable floor tile.
        """
        if self.is_wall(start):
            return {}
        distances = {start: 0}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for nxt in self.neighbors(current):
                if nxt not in distances:
                    distances[nxt] = distances[current] + 1
                    queue.append(nxt)
        return distances


def _generate_cells(width: int, height: int,
                    seed: int | None) -> list[list[int]]:
    """Call the assigned generator and return its raw cell grid.

    The package is adapted to, never changed:

    * it takes ``size=(width, height)`` and builds the maze in its
      constructor; the grid is read from its ``maze`` property;
    * ``PERFECT`` is always False, so the maze has loops;
    * its seed 0 means "random", so a missing seed is passed as 0;
    * it reseeds Python's global ``random`` module, so the global state
      is saved before the call and restored after it;
    * it reports problems with ``print``, so its output is captured and
      logged as warnings instead of going to the terminal.

    Args:
        width: Maze width in cells.
        height: Maze height in cells.
        seed: Seed (1 or more) for a reproducible maze, or None for a
            random one.

    Returns:
        ``height`` rows of ``width`` wall bitmasks.

    Raises:
        MazeError: If the package is missing or the generator fails.
    """
    try:
        from mazegenerator import MazeGenerator
    except ImportError:
        raise MazeError("the maze generator package 'mazegenerator' is "
                        "not installed (run 'make install')") from None
    state = random.getstate()
    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output):
            generator = MazeGenerator(size=(width, height), perfect=False,
                                      seed=seed if seed is not None else 0)
        cells: list[list[int]] = generator.maze
    except Exception as exc:  # third-party code may raise anything
        raise MazeError(f"the maze generator failed: {exc}") from None
    finally:
        random.setstate(state)
        for line in output.getvalue().splitlines():
            if line.strip():
                logger.warning("Maze generator: %s", line.strip())
    if (not isinstance(cells, list) or len(cells) != height
            or any(not isinstance(row, list) or len(row) != width
                   for row in cells)):
        raise MazeError(f"the maze generator could not build a "
                        f"{width}x{height} maze")
    return cells


def cells_to_maze(cells: list[list[int]]) -> Maze:
    """Convert a grid of wall bitmasks into a grid of tiles.

    Cells with all four walls closed (such as the "42" pattern) stay
    solid walls so that no unreachable pocket is created.

    Args:
        cells: Rows of wall bitmasks, all of the same length.

    Returns:
        The tile maze.

    Raises:
        MazeError: If the grid is empty, ragged or holds non-integers.
    """
    if not isinstance(cells, list) or not cells:
        raise MazeError("the maze generator returned an empty maze")
    width = len(cells[0]) if isinstance(cells[0], list) else 0
    if width == 0 or any(not isinstance(row, list) or len(row) != width
                         for row in cells):
        raise MazeError("the maze generator returned a malformed grid")

    tiles = [[True] * (2 * width + 1) for _ in range(2 * len(cells) + 1)]
    for cy, row in enumerate(cells):
        for cx, value in enumerate(row):
            if isinstance(value, bool) or not isinstance(value, int):
                raise MazeError(f"invalid cell value {value!r} at "
                                f"({cx}, {cy})")
            if value & CLOSED == CLOSED:
                continue
            tx, ty = 2 * cx + 1, 2 * cy + 1
            tiles[ty][tx] = False
            if not value & EAST and cx + 1 < width:
                tiles[ty][tx + 1] = False
            if not value & SOUTH and cy + 1 < len(cells):
                tiles[ty + 1][tx] = False
    return Maze(tuple(tuple(row) for row in tiles))


def load_maze(width: int, height: int, seed: int | None) -> Maze:
    """Generate a maze with the external package.

    Args:
        width: Maze width in cells.
        height: Maze height in cells.
        seed: Seed for a reproducible maze, or None for a random one.

    Returns:
        The tile maze.

    Raises:
        MazeError: If generation fails or the result is unusable.
    """
    return cells_to_maze(_generate_cells(width, height, seed))
