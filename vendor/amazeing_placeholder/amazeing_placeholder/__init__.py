"""Placeholder for the A-Maze-ing package assigned by another group.

This stand-in only exists until the real package is available. It mimics
the usual A-Maze-ing output: a grid of cells where each cell is an
integer whose bits mark closed walls (1 = north, 2 = east, 4 = south,
8 = west), with a closed "42" pattern drawn in the middle when the maze
is large enough. With ``perfect=False`` extra walls are opened so that
the maze contains loops.

Voltmaze must not depend on anything here beyond what
``voltmaze/maze.py`` uses, so swapping in the real package only means
updating that adapter.
"""

from __future__ import annotations

import random

NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8
ALL_WALLS = NORTH | EAST | SOUTH | WEST

_PATTERN_42 = (
    "X.X.XXX",
    "X.X...X",
    "XXX.XXX",
    "..X.X..",
    "..X.XXX",
)

_MOVES = (
    (0, -1, NORTH, SOUTH),
    (1, 0, EAST, WEST),
    (0, 1, SOUTH, NORTH),
    (-1, 0, WEST, EAST),
)

__all__ = ["MazeGenerator", "NORTH", "EAST", "SOUTH", "WEST"]


class MazeGenerator:
    """Generate a rectangular maze of cells.

    Args:
        width: Number of cells per row (at least 2).
        height: Number of rows (at least 2).
        perfect: When True the maze has exactly one path between any two
            cells; when False some extra walls are removed.
        seed: Seed for the random generator, or None for a random maze.
    """

    def __init__(self, width: int, height: int, perfect: bool = True,
                 seed: int | None = None) -> None:
        if width < 2 or height < 2:
            raise ValueError("maze must be at least 2x2 cells")
        self.width = width
        self.height = height
        self.perfect = perfect
        self.seed = seed
        self.grid: list[list[int]] = []

    def _pattern_cells(self) -> set[tuple[int, int]]:
        """Return the cells covered by the "42" pattern, if it fits."""
        pattern_w, pattern_h = len(_PATTERN_42[0]), len(_PATTERN_42)
        if self.width < pattern_w + 2 or self.height < pattern_h + 2:
            return set()
        left = (self.width - pattern_w) // 2
        top = (self.height - pattern_h) // 2
        return {(left + x, top + y)
                for y, row in enumerate(_PATTERN_42)
                for x, char in enumerate(row) if char == "X"}

    def generate(self) -> list[list[int]]:
        """Build the maze.

        Returns:
            ``height`` rows of ``width`` wall bitmasks, also stored in
            :attr:`grid`.
        """
        rng = random.Random(self.seed)
        grid = [[ALL_WALLS] * self.width for _ in range(self.height)]
        blocked = self._pattern_cells()

        def inside(x: int, y: int) -> bool:
            return (0 <= x < self.width and 0 <= y < self.height
                    and (x, y) not in blocked)

        start = (0, 0)
        visited = {start}
        stack = [start]
        while stack:
            x, y = stack[-1]
            options = [(x + dx, y + dy, wall, back)
                       for dx, dy, wall, back in _MOVES
                       if inside(x + dx, y + dy)
                       and (x + dx, y + dy) not in visited]
            if not options:
                stack.pop()
                continue
            nx, ny, wall, back = rng.choice(options)
            grid[y][x] &= ~wall
            grid[ny][nx] &= ~back
            visited.add((nx, ny))
            stack.append((nx, ny))

        if not self.perfect:
            openings = (self.width * self.height) // 4
            for _ in range(openings):
                x = rng.randrange(self.width)
                y = rng.randrange(self.height)
                if not inside(x, y):
                    continue
                dx, dy, wall, back = rng.choice(_MOVES)
                if inside(x + dx, y + dy):
                    grid[y][x] &= ~wall
                    grid[y + dy][x + dx] &= ~back

        self.grid = grid
        return grid
