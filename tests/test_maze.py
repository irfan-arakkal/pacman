"""Tests for the maze adapter and level layout."""

import random
from typing import Any

import pytest

from voltmaze.level import build_layout
from voltmaze.maze import MazeError, cells_to_maze, load_maze


def test_cells_to_tiles() -> None:
    # Two cells side by side with the wall between them open.
    maze = cells_to_maze([[1 | 4 | 8, 1 | 2 | 4]])
    assert (maze.width, maze.height) == (5, 3)
    assert not maze.is_wall((1, 1))
    assert not maze.is_wall((2, 1))
    assert not maze.is_wall((3, 1))
    assert maze.is_wall((0, 0))
    assert maze.is_wall((-1, 1))


def test_closed_cells_stay_walls() -> None:
    maze = cells_to_maze([[15, 15]])
    assert maze.floor_tiles() == []


@pytest.mark.parametrize("cells", [[], [[]], [[1], [1, 2]], [["x"]]])
def test_malformed_grids(cells: Any) -> None:
    with pytest.raises(MazeError):
        cells_to_maze(cells)


def test_seed_is_reproducible() -> None:
    assert load_maze(10, 8, 42) == load_maze(10, 8, 42)


def test_generator_errors_are_wrapped() -> None:
    with pytest.raises(MazeError):
        load_maze(1, 1, 0)


@pytest.mark.parametrize("seed", range(20))
def test_layout_is_fully_reachable(seed: int) -> None:
    maze = load_maze(12, 9, seed)
    layout = build_layout(maze, 10_000, random.Random(seed))
    reachable = maze.distances_from(layout.start)
    for tile in (*layout.cells, *layout.cores, *layout.corners):
        assert tile in reachable
    assert layout.start not in layout.cells
    assert len(layout.cores) == 4


def test_cell_limit() -> None:
    layout = build_layout(load_maze(12, 9, 1), 15, random.Random(1))
    assert len(layout.cells) == 15
