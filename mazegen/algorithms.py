"""Spanning-tree algorithms used to carve the maze.

Every algorithm is a *generator function*: it does not touch the maze
grid, it only **yields the walls to open**, one at a time, as
``(point, side)`` pairs meaning "open the wall on side ``side`` of cell
``point``" (the neighbour's opposite wall is opened by the caller).

Keeping the algorithms free of any grid state has two advantages:

* ``MazeGenerator`` can plug any of them in without changes, and the
  braiding and the "42" pattern are reused as they are.
* Yielding wall by wall is exactly what the generation animation needs.

All of them build a *spanning tree* over the cells that are not blocked
(the "42" cells are blocked), so the result is always a perfect maze:
connected, with exactly one path between any two cells.

=========  ====================================================
Name       Look of the maze
=========  ====================================================
dfs        Long, winding corridors with few branches.
prim       Many short branches growing from the entry.
kruskal    Many short branches spread evenly over the grid.
wilson     Unbiased: every possible perfect maze is equally likely.
=========  ====================================================
"""

import random
from collections.abc import Callable, Iterator

from .directions import DIRECTIONS, Direction, Point

# One wall to open: the cell and the side of that cell.
Step = tuple[Point, Direction]

# Signature shared by every algorithm:
# (width, height, start, blocked cells, random generator) -> steps.
CarveAlgorithm = Callable[
    [int, int, Point, set[Point], random.Random], Iterator[Step]
]


def _neighbour(point: Point, side: Direction) -> Point:
    """Neighbouring cell of *point* in direction *side*."""
    return point[0] + side.step[0], point[1] + side.step[1]


def _inside(point: Point, width: int, height: int) -> bool:
    """True if *point* is within a ``width`` x ``height`` grid."""
    return 0 <= point[0] < width and 0 <= point[1] < height


def carve_dfs(
    width: int,
    height: int,
    start: Point,
    blocked: set[Point],
    rng: random.Random,
) -> Iterator[Step]:
    """Recursive backtracker (randomised depth-first search).

    From the current cell, move to a random unvisited neighbour opening
    the wall between them; when there is none, backtrack. Iterative, with
    an explicit stack, so big mazes do not hit the recursion limit.
    """
    # Blocked cells count as "already visited": they are never opened.
    visited: set[Point] = set(blocked)
    visited.add(start)
    stack: list[Point] = [start]
    while stack:
        current = stack[-1]
        options = [
            side for side in DIRECTIONS
            if _inside(_neighbour(current, side), width, height)
            and _neighbour(current, side) not in visited
        ]
        if not options:
            stack.pop()  # dead-end: backtrack
            continue
        side = rng.choice(options)
        nxt = _neighbour(current, side)
        visited.add(nxt)
        stack.append(nxt)
        yield current, side


def carve_prim(
    width: int,
    height: int,
    start: Point,
    blocked: set[Point],
    rng: random.Random,
) -> Iterator[Step]:
    """Randomised Prim: grow the maze from the start by random walls.

    Keep a *frontier* of walls that separate a cell already in the maze
    from one that is not. Take a random wall from the frontier; if the
    cell behind it is still outside, open it and add that cell's walls to
    the frontier.
    """
    visited: set[Point] = set(blocked)
    visited.add(start)
    frontier: list[Step] = []

    def add_walls(cell: Point) -> None:
        """Add the walls of *cell* that lead to unvisited cells."""
        for side in DIRECTIONS:
            target = _neighbour(cell, side)
            if _inside(target, width, height) and target not in visited:
                frontier.append((cell, side))

    add_walls(start)
    while frontier:
        # Random pick in O(1): swap the chosen wall with the last, pop it.
        index = rng.randrange(len(frontier))
        frontier[index], frontier[-1] = frontier[-1], frontier[index]
        cell, side = frontier.pop()
        target = _neighbour(cell, side)
        if target in visited:
            continue  # another wall already reached that cell
        visited.add(target)
        add_walls(target)
        yield cell, side


def carve_kruskal(
    width: int,
    height: int,
    start: Point,
    blocked: set[Point],
    rng: random.Random,
) -> Iterator[Step]:
    """Randomised Kruskal: open walls in random order, never closing a loop.

    Every cell starts in its own group. Walls are visited in random order;
    a wall is opened only if the cells on both sides belong to different
    groups, and then the two groups are merged (union-find). The *start*
    cell is not needed by this algorithm.
    """
    cells = [
        (x, y) for y in range(height) for x in range(width)
        if (x, y) not in blocked
    ]
    walls: list[Step] = []
    for cell in cells:
        # Only East and South: every wall between two cells appears once.
        for side in (Direction.EAST, Direction.SOUTH):
            other = _neighbour(cell, side)
            if _inside(other, width, height) and other not in blocked:
                walls.append((cell, side))
    rng.shuffle(walls)

    parent: dict[Point, Point] = {cell: cell for cell in cells}

    def find(cell: Point) -> Point:
        """Representative of the group of *cell* (path halving)."""
        while parent[cell] != cell:
            parent[cell] = parent[parent[cell]]
            cell = parent[cell]
        return cell

    missing = len(cells) - 1  # unions still needed to link everything
    for cell, side in walls:
        if missing == 0:
            break
        root_a = find(cell)
        root_b = find(_neighbour(cell, side))
        if root_a != root_b:
            parent[root_a] = root_b
            missing -= 1
            yield cell, side


def carve_wilson(
    width: int,
    height: int,
    start: Point,
    blocked: set[Point],
    rng: random.Random,
) -> Iterator[Step]:
    """Wilson's algorithm: loop-erased random walks.

    The maze starts as just the *start* cell. Pick a cell outside it and
    walk randomly until the walk touches the maze, remembering only the
    *last* exit taken from each cell (which erases the loops). Then follow
    those exits from the origin and add that path to the maze. It samples
    every possible perfect maze with the same probability.
    """
    in_maze: set[Point] = {start}
    origins = [
        (x, y) for y in range(height) for x in range(width)
        if (x, y) not in blocked and (x, y) != start
    ]
    rng.shuffle(origins)
    for origin in origins:
        if origin in in_maze:
            continue
        # 1. Random walk until it reaches the maze.
        exits: dict[Point, Direction] = {}
        cell = origin
        while cell not in in_maze:
            options = [
                side for side in DIRECTIONS
                if _inside(_neighbour(cell, side), width, height)
                and _neighbour(cell, side) not in blocked
            ]
            exits[cell] = rng.choice(options)
            cell = _neighbour(cell, exits[cell])
        # 2. Follow the stored exits and add the path to the maze.
        cell = origin
        while cell not in in_maze:
            side = exits[cell]
            in_maze.add(cell)
            yield cell, side
            cell = _neighbour(cell, side)


# Name used in the config file and in ``MazeGenerator(algorithm=...)``.
ALGORITHMS: dict[str, CarveAlgorithm] = {
    "dfs": carve_dfs,
    "prim": carve_prim,
}

ALGORITHM_NAMES: tuple[str, ...] = tuple(ALGORITHMS)
