"""The MazeGenerator class: builds the maze and exposes its structure."""

import random
from collections.abc import Iterator

from .algorithms import ALGORITHMS, Step
from .directions import ALL_WALLS, DIRECTIONS, Direction, Point
from .pattern import MIN_HEIGHT, MIN_WIDTH, pattern_cells, pattern_fits
from .solver import path_to_cells, shortest_path


class MazeGenerationError(ValueError):
    """Invalid parameters, or a maze that cannot be generated."""


class MazeGenerator:
    """Generate a random, reproducible maze.

    Two modes, depending on ``perfect``:

    * ``perfect=True``: a single path between any two cells (spanning
      tree, no loops).
    * ``perfect=False``: Pac-Man-like board. It starts from a perfect maze
      and removes dead-ends by opening walls, which creates loops
      (alternative routes) without producing open areas of 3x3.

    The perfect maze is carved by one of several algorithms, chosen with
    ``algorithm``: ``"dfs"`` (default), ``"prim"``, ``"kruskal"`` or
    ``"wilson"`` (see ``mazegen.ALGORITHM_NAMES``).

    Basic example::

        gen = MazeGenerator(20, 15, entry=(0, 0), exit_cell=(19, 14),
                            perfect=True, seed=42)
        gen.generate()
        print("\\n".join(gen.to_hex_lines()))
        print(gen.solution)   # e.g. "SSEENN..."

    Public attributes after ``generate()``:

    * ``grid[y][x]``: 4-bit integer per cell (a bit set to 1 = closed
      wall; N=1, E=2, S=4, W=8).
    * ``solution``: shortest path entry -> exit ("NESW").
    * ``pattern``: set of (x, y) cells of the "42" drawing.
    * ``warnings``: warnings (e.g. the 42 was omitted because of size).

    To watch the maze being built (animation), iterate over
    ``generate_steps()`` instead of calling ``generate()``.
    """

    def __init__(
        self,
        width: int,
        height: int,
        entry: Point = (0, 0),
        exit_cell: Point | None = None,
        perfect: bool = True,
        seed: int | None = None,
        algorithm: str = "dfs",
    ) -> None:
        """Validate the parameters and prepare the generator.

        It does not generate a maze yet: call ``generate()`` for that.

        Args:
            width: number of columns (cells).
            height: number of rows.
            entry: (x, y) coordinates of the entry.
            exit_cell: (x, y) coordinates of the exit; the bottom-right
                corner by default.
            perfect: True for a perfect maze.
            seed: seed; the same seed gives the same sequence of mazes.
                With None a random seed is used.
            algorithm: algorithm that carves the perfect maze: "dfs",
                "prim", "kruskal" or "wilson" (case-insensitive).

        Raises:
            MazeGenerationError: if any parameter is not valid.
        """
        self._check_size(width, height)
        self.width = width
        self.height = height
        self.entry: Point = entry
        self.exit: Point = (
            exit_cell if exit_cell is not None else (width - 1, height - 1)
        )
        self.perfect = perfect
        self.seed = seed
        self.algorithm: str = self._check_algorithm(algorithm)
        # A single random generator per object: calling generate() several
        # times gives different mazes that are still reproducible.
        self._rng = random.Random(seed)
        self.warnings: list[str] = []
        self.pattern: set[Point] = pattern_cells(width, height)
        if not pattern_fits(width, height):
            self.warnings.append(
                f"The '42' pattern was omitted: the maze is too small "
                f"(minimum {MIN_WIDTH}x{MIN_HEIGHT})."
            )
        self._check_endpoints()
        self.grid: list[list[int]] = []
        self.solution: str = ""

    # ------------------------------------------------------------------ #
    # Validation
    # ------------------------------------------------------------------ #
    @staticmethod
    def _check_size(width: object, height: object) -> None:
        """Check that the size values are valid integers (at least 2)."""
        for name, value in (("width", width), ("height", height)):
            if not isinstance(value, int) or isinstance(value, bool):
                raise MazeGenerationError(f"{name} must be an integer.")
            if value < 2:
                raise MazeGenerationError(f"{name} must be at least 2.")

    @staticmethod
    def _check_algorithm(algorithm: object) -> str:
        """Return the normalised algorithm name, or raise if unknown."""
        if isinstance(algorithm, str) and algorithm.lower() in ALGORITHMS:
            return algorithm.lower()
        names = ", ".join(ALGORITHMS)
        raise MazeGenerationError(
            f"unknown algorithm {algorithm!r}; choose one of: {names}."
        )

    def _check_endpoints(self) -> None:
        """Entry and exit: inside the maze, different, not on the 42."""
        for name, point in (("entry", self.entry), ("exit", self.exit)):
            if not self._inside(point):
                raise MazeGenerationError(
                    f"{name} {point} is outside the maze "
                    f"({self.width}x{self.height})."
                )
            if point in self.pattern:
                raise MazeGenerationError(
                    f"{name} {point} falls on the '42' pattern."
                )
        if self.entry == self.exit:
            raise MazeGenerationError("entry and exit must be different.")

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def generate(self) -> None:
        """Generate a new maze and compute its solution."""
        for _ in self.generate_steps():
            pass

    def generate_steps(self) -> Iterator[Step]:
        """Generate a new maze, yielding every wall as it is opened.

        Each step is ``(point, side)``: the wall on side ``side`` of cell
        ``point`` has just been opened (and so has the opposite wall of
        its neighbour). ``grid`` is updated in place, so after each step
        it shows the maze built so far: a display can redraw it to
        animate the generation. The solution is computed once the
        iterator is exhausted; ``generate()`` simply consumes it.

        Nothing happens until the iterator is advanced, and the maze is
        only complete (and ``solution`` set) after the last step.
        """
        # 1. Everything closed: every cell with its 4 walls (0xF).
        self.grid = [
            [ALL_WALLS] * self.width for _ in range(self.height)
        ]
        self.solution = ""
        # 2. Carve corridors forming a perfect maze, with the chosen
        #    algorithm. The algorithm only says which wall to open next.
        carve = ALGORITHMS[self.algorithm]
        for point, side in carve(
            self.width, self.height, self.entry, self.pattern, self._rng
        ):
            self._open_wall(point, side)
            yield point, side
        # 3. If it must not be perfect, turn it into a board with loops.
        if not self.perfect:
            yield from self._braid_steps()
        # 4. Shortest path from the entry to the exit.
        self.solution = shortest_path(self.grid, self.entry, self.exit)

    def to_hex_lines(self) -> list[str]:
        """One hexadecimal string per row, ready for the output file."""
        return ["".join(f"{cell:X}" for cell in row) for row in self.grid]

    def solution_cells(self) -> list[Point]:
        """Cells (x, y) of the solution, from the entry to the exit."""
        return path_to_cells(self.entry, self.solution)

    def has_wall(self, point: Point, side: Direction) -> bool:
        """True if the cell *point* has its *side* wall closed."""
        x, y = point
        return bool(self.grid[y][x] & side)

    def count_dead_ends(self) -> int:
        """Count "real" dead-ends: one exit and at least one openable wall.

        Dead-ends enclosed between the 42 and the border are not counted:
        they cannot be fixed and the subject tolerates them.
        """
        return sum(
            1 for p in self._cells()
            if self._is_dead_end(p) and self._openable_sides(p)
        )

    def count_loops(self) -> int:
        """Independent routes: edges - nodes + 1 (0 = perfect maze)."""
        nodes = self.width * self.height - len(self.pattern)
        edges = 0
        for x, y in self._cells():
            # Only East and South are counted, so that every corridor is
            # counted once instead of twice.
            for side in (Direction.EAST, Direction.SOUTH):
                if self._inside((x + side.step[0], y + side.step[1])):
                    edges += not self.grid[y][x] & side
        return edges - nodes + 1

    # ------------------------------------------------------------------ #
    # Internal grid helpers
    # ------------------------------------------------------------------ #
    def _inside(self, point: Point) -> bool:
        """True if *point* is within the bounds of the maze."""
        return 0 <= point[0] < self.width and 0 <= point[1] < self.height

    def _cells(self) -> list[Point]:
        """All cells (x, y), row by row."""
        return [(x, y) for y in range(self.height) for x in range(self.width)]

    def _neighbour(self, point: Point, side: Direction) -> Point:
        """Neighbouring cell of *point* in direction *side*."""
        return point[0] + side.step[0], point[1] + side.step[1]

    def _open_wall(self, point: Point, side: Direction) -> None:
        """Open the wall between *point* and its neighbour, in BOTH cells.

        This is the only way walls are modified: that way the data is
        always coherent (the shared wall is encoded the same way by both
        cells).
        """
        nx, ny = self._neighbour(point, side)
        self.grid[point[1]][point[0]] &= ~int(side)
        self.grid[ny][nx] &= ~int(side.opposite)

    def _close_wall(self, point: Point, side: Direction) -> None:
        """Close the wall between *point* and its neighbour (both cells)."""
        nx, ny = self._neighbour(point, side)
        self.grid[point[1]][point[0]] |= int(side)
        self.grid[ny][nx] |= int(side.opposite)

    def _openable_sides(self, point: Point) -> list[Direction]:
        """Closed walls of *point* that face a normal cell.

        The outer border and the cells of the 42 are excluded.
        """
        return [
            side for side in DIRECTIONS
            if self.grid[point[1]][point[0]] & side
            and self._inside(self._neighbour(point, side))
            and self._neighbour(point, side) not in self.pattern
        ]

    def _is_dead_end(self, point: Point) -> bool:
        """True if the cell has exactly one open wall."""
        if point in self.pattern:
            return False
        closed = bin(self.grid[point[1]][point[0]]).count("1")
        return closed == 3

    # ------------------------------------------------------------------ #
    # Board with loops (non-perfect mode)
    # ------------------------------------------------------------------ #
    def _braid_steps(self) -> Iterator[Step]:
        """Remove dead-ends by opening one wall in each of them.

        Opening a wall in a dead-end connects it with another area, which
        creates a loop. Doing it for all of them leaves none (the "no
        dead-ends" bonus) and gives many alternative routes.
        """
        dead_ends = [p for p in self._cells() if self._is_dead_end(p)]
        self._rng.shuffle(dead_ends)
        for point in dead_ends:
            # A neighbour may already have fixed it earlier.
            if self._is_dead_end(point):
                side = self._remove_dead_end(point)
                if side is not None:
                    yield point, side

    def _remove_dead_end(self, point: Point) -> Direction | None:
        """Open a wall of *point* without creating a 3x3 open area.

        Returns the side that was opened, or None if no wall could be
        opened (the dead-end stays).
        """
        candidates = self._openable_sides(point)
        self._rng.shuffle(candidates)
        # Prefer connecting with another dead-end: fixes two at once.
        candidates.sort(
            key=lambda s: not self._is_dead_end(self._neighbour(point, s))
        )
        for side in candidates:
            self._open_wall(point, side)
            if self._makes_open_block(point, side):
                self._close_wall(point, side)  # undo: it would be a 3x3
                continue
            return side
        return None

    def _makes_open_block(self, point: Point, side: Direction) -> bool:
        """True if the wall just opened leaves a 3x3 block fully open.

        A 3x3 block is "open" if the 12 inner walls between its 9 cells
        are all open. Only the blocks containing the two cells that were
        just joined need to be checked.
        """
        other = self._neighbour(point, side)
        min_x, max_x = sorted((point[0], other[0]))
        min_y, max_y = sorted((point[1], other[1]))
        for left in range(max_x - 2, min_x + 1):
            for top in range(max_y - 2, min_y + 1):
                if self._block_is_open(left, top):
                    return True
        return False

    def _block_is_open(self, left: int, top: int) -> bool:
        """True if the 3x3 block with corner (left, top) is fully open."""
        if left < 0 or top < 0:
            return False
        if left + 3 > self.width or top + 3 > self.height:
            return False
        for y in range(top, top + 3):
            for x in range(left, left + 3):
                walls = self.grid[y][x]
                if x < left + 2 and walls & Direction.EAST:
                    return False
                if y < top + 2 and walls & Direction.SOUTH:
                    return False
        return True
