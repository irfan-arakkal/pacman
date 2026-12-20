"""Tests for the maze generator."""

from collections import deque

import pytest

from voltmaze.generator import EAST, NORTH, SOUTH, WEST, MazeGenerator

ALL = NORTH | EAST | SOUTH | WEST
MOVES = ((0, -1, NORTH, SOUTH), (1, 0, EAST, WEST),
         (0, 1, SOUTH, NORTH), (-1, 0, WEST, EAST))


def _open_cells(grid: list[list[int]]) -> set[tuple[int, int]]:
    return {(x, y) for y, row in enumerate(grid)
            for x, value in enumerate(row) if value != ALL}


def _reachable(grid: list[list[int]]) -> set[tuple[int, int]]:
    start = min(_open_cells(grid), key=lambda c: (c[1], c[0]))
    seen = {start}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for dx, dy, wall, _ in MOVES:
            nxt = (x + dx, y + dy)
            if not grid[y][x] & wall and nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def _open_walls(grid: list[list[int]]) -> int:
    return sum(1 for row in grid for value in row
               for bit in (EAST, SOUTH) if not value & bit)


@pytest.mark.parametrize("size", [(2, 2), (9, 7), (18, 13), (30, 30)])
def test_shape_and_walls_agree(size: tuple[int, int]) -> None:
    width, height = size
    grid = MazeGenerator(width, height, perfect=False, seed=1).generate()
    assert len(grid) == height and all(len(r) == width for r in grid)
    for y, row in enumerate(grid):
        for x, value in enumerate(row):
            assert 0 <= value <= ALL
            for dx, dy, wall, back in MOVES:
                nx, ny = x + dx, y + dy
                if 0 <= nx < width and 0 <= ny < height:
                    assert bool(value & wall) == bool(grid[ny][nx] & back)
                else:
                    assert value & wall  # outer border stays closed


@pytest.mark.parametrize("seed", range(10))
def test_every_open_cell_is_connected(seed: int) -> None:
    grid = MazeGenerator(15, 10, perfect=False, seed=seed).generate()
    assert _reachable(grid) == _open_cells(grid)


def test_perfect_maze_is_a_tree() -> None:
    grid = MazeGenerator(15, 10, perfect=True, seed=3).generate()
    assert _open_walls(grid) == len(_open_cells(grid)) - 1


def test_imperfect_maze_has_loops() -> None:
    grid = MazeGenerator(15, 10, perfect=False, seed=3).generate()
    assert _open_walls(grid) > len(_open_cells(grid)) - 1


def test_42_pattern_only_when_it_fits() -> None:
    big = MazeGenerator(9, 7, seed=0).generate()
    small = MazeGenerator(8, 7, seed=0).generate()
    assert sum(v == ALL for row in big for v in row) == 20
    assert all(v != ALL for row in small for v in row)


def test_same_seed_same_maze() -> None:
    first = MazeGenerator(12, 9, perfect=False, seed=42).generate()
    second = MazeGenerator(12, 9, perfect=False, seed=42).generate()
    assert first == second


@pytest.mark.parametrize("size", [(1, 5), (5, 1), (0, 0)])
def test_too_small_is_rejected(size: tuple[int, int]) -> None:
    with pytest.raises(ValueError):
        MazeGenerator(*size)
