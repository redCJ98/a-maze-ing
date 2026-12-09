"""Generator tests (not submitted; used for local checking)."""


import pytest

from mazegen import Direction, MazeGenerationError, MazeGenerator

SIZES: list[tuple[int, int]] = [(9, 7), (20, 15), (21, 15), (30, 30), (12, 8)]


def build(w: int, h: int, perfect: bool, seed: int) -> MazeGenerator:
    gen = MazeGenerator(w, h, (0, 0), (w - 1, h - 1), perfect, seed)
    gen.generate()
    return gen


@pytest.mark.parametrize("perfect", [True, False])
@pytest.mark.parametrize("size", SIZES)
def test_coherent_and_bordered(size: tuple[int, int], perfect: bool) -> None:
    for seed in range(20):
        gen = build(*size, perfect, seed)
        for y in range(gen.height):
            for x in range(gen.width):
                cell = gen.grid[y][x]
                if x + 1 < gen.width:
                    east = bool(cell & Direction.EAST)
                    assert east == bool(gen.grid[y][x + 1] & Direction.WEST)
                if y + 1 < gen.height:
                    south = bool(cell & Direction.SOUTH)
                    assert south == bool(gen.grid[y + 1][x] & Direction.NORTH)
        assert all(gen.grid[0][x] & Direction.NORTH for x in range(gen.width))
        assert all(gen.grid[-1][x] & Direction.SOUTH for x in range(gen.width))
        assert all(r[0] & Direction.WEST for r in gen.grid)
        assert all(r[-1] & Direction.EAST for r in gen.grid)
        assert gen.solution


@pytest.mark.parametrize("size", SIZES)
def test_perfect_has_no_loops(size: tuple[int, int]) -> None:
    for seed in range(20):
        assert build(*size, True, seed).count_loops() == 0


@pytest.mark.parametrize("size", [(9, 7), (20, 15), (30, 30)])
def test_playable_mode(size: tuple[int, int]) -> None:
    for seed in range(20):
        gen = build(*size, False, seed)
        assert gen.count_loops() >= 2
        assert gen.count_dead_ends() <= 2


def test_seed_reproducible() -> None:
    assert build(20, 15, True, 7).grid == build(20, 15, True, 7).grid
    assert build(20, 15, True, 7).grid != build(20, 15, True, 8).grid


def test_regenerate_differs() -> None:
    gen = build(20, 15, True, 1)
    first = [row[:] for row in gen.grid]
    gen.generate()
    assert gen.grid != first


def test_small_maze_warns() -> None:
    gen = build(5, 5, True, 1)
    assert gen.warnings and not gen.pattern


@pytest.mark.parametrize("entry,exit_", [((0, 0), (0, 0)), ((-1, 0), (3, 3)),
                                         ((0, 0), (99, 3))])
def test_bad_endpoints(entry: tuple[int, int], exit_: tuple[int, int]) -> None:
    with pytest.raises(MazeGenerationError):
        MazeGenerator(10, 10, entry, exit_)
