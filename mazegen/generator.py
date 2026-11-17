"""Reusable maze generator.

A cell is a 4-bit integer where a set bit means a closed wall:
North=1, East=2, South=4, West=8. Coordinates are (x, y) with (0, 0) at
the top-left corner.
"""

from __future__ import annotations

import random
import sys
from collections import deque

Coord = tuple[int, int]

NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8
ALL_WALLS = NORTH | EAST | SOUTH | WEST

# letter -> (wall bit, dx, dy, opposite wall bit)
DIRECTIONS: dict[str, tuple[int, int, int, int]] = {
    "N": (NORTH, 0, -1, SOUTH),
    "E": (EAST, 1, 0, WEST),
    "S": (SOUTH, 0, 1, NORTH),
    "W": (WEST, -1, 0, EAST),
}

PATTERN_42: tuple[str, ...] = (
    "X.X.XXX",
    "X.X...X",
    "XXX.XXX",
    "..X.X..",
    "..X.XXX",
)

ALGORITHMS: tuple[str, ...] = ("dfs", "prim")


class MazeError(ValueError):
    """Raised when the maze parameters are invalid or impossible."""


class MazeGenerator:
    """Generate and solve a maze, perfect or braided, with a "42".

    Example:
        >>> maze = MazeGenerator(20, 15, seed=42, perfect=True)
        >>> maze.generate()
        >>> maze.solution  # doctest: +SKIP

    Args:
        width: Number of columns (at least 2).
        height: Number of rows (at least 2).
        entry: Entry cell (x, y). Defaults to the top-left corner.
        exit_: Exit cell (x, y). Defaults to the bottom-right corner.
        seed: Seed for reproducibility. Random if None.
        perfect: True for a single path between any two cells. False for
            a playable board: connected, with loops and no dead-ends.
        with_pattern: Draw the "42" with fully closed cells.
        algorithm: "dfs" (recursive backtracker) or "prim".

    Raises:
        MazeError: If a parameter is invalid.
    """

    def __init__(
        self,
        width: int,
        height: int,
        entry: Coord | None = None,
        exit_: Coord | None = None,
        seed: int | None = None,
        perfect: bool = False,
        with_pattern: bool = True,
        algorithm: str = "dfs",
    ) -> None:
        """Validate the parameters and prepare an empty maze."""
        if not isinstance(width, int) or not isinstance(height, int):
            raise MazeError("WIDTH and HEIGHT must be integers")
        if width < 2 or height < 2:
            raise MazeError("WIDTH and HEIGHT must be at least 2")
        if algorithm not in ALGORITHMS:
            raise MazeError(
                f"unknown algorithm '{algorithm}' "
                f"(choose from {', '.join(ALGORITHMS)})"
            )
        self.width: int = width
        self.height: int = height
        self.entry: Coord = entry if entry is not None else (0, 0)
        self.exit: Coord = (
            exit_ if exit_ is not None else (width - 1, height - 1)
        )
        for name, cell in (("ENTRY", self.entry), ("EXIT", self.exit)):
            if not self._in_bounds(*cell):
                raise MazeError(f"{name} {cell} is outside the maze")
        if self.entry == self.exit:
            raise MazeError("ENTRY and EXIT must be different")
        self.seed: int = (
            seed if seed is not None else random.randrange(2 ** 32)
        )
        self.perfect: bool = perfect
        self.with_pattern: bool = with_pattern
        self.algorithm: str = algorithm

        self._rng: random.Random = random.Random(self.seed)
        self._grid: list[list[int]] = []
        self._pattern: set[Coord] = set()
        self._solution: str = ""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def generate(self) -> None:
        """Generate the maze and its solution from the current seed.

        Calling it twice with the same seed gives the same maze.
        """
        self._rng = random.Random(self.seed)
        self._grid = [
            [ALL_WALLS] * self.width for _ in range(self.height)
        ]
        self._pattern = self._place_pattern()
        if self.algorithm == "prim":
            visited = self._carve_prim()
        else:
            visited = self._carve_dfs()
        free = self.width * self.height - len(self._pattern)
        if len(visited) != free:
            raise MazeError("some cells are unreachable")
        if not self.perfect:
            self._braid()
            self._ensure_loops(2)
        self._solution = self._bfs(self.entry, self.exit)

    def regenerate(self, seed: int | None = None) -> None:
        """Generate a new maze with a new seed (random if None)."""
        self.seed = seed if seed is not None else random.randrange(2 ** 32)
        self.generate()

    @property
    def grid(self) -> list[list[int]]:
        """Copy of the wall grid: grid[y][x] is a 4-bit integer."""
        return [row[:] for row in self._grid]

    @property
    def solution(self) -> str:
        """Shortest path from entry to exit as a string of N/E/S/W."""
        return self._solution

    @property
    def pattern_cells(self) -> frozenset[Coord]:
        """Cells that draw the "42" (empty if it did not fit)."""
        return frozenset(self._pattern)

    @property
    def centre(self) -> Coord:
        """Centre cell of the maze."""
        return (self.width // 2, self.height // 2)

    def solution_cells(self) -> list[Coord]:
        """Cells walked by the solution, entry and exit included."""
        x, y = self.entry
        cells = [(x, y)]
        for letter in self._solution:
            _, dx, dy, _ = DIRECTIONS[letter]
            x, y = x + dx, y + dy
            cells.append((x, y))
        return cells

    def to_hex_rows(self) -> list[str]:
        """Return one hexadecimal string per row."""
        return ["".join(f"{c:X}" for c in row) for row in self._grid]

    def to_output_string(self) -> str:
        """Return the content of the output file."""
        lines = self.to_hex_rows()
        lines += [
            "",
            f"{self.entry[0]},{self.entry[1]}",
            f"{self.exit[0]},{self.exit[1]}",
            self._solution,
        ]
        return "\n".join(lines) + "\n"

    def loops(self) -> int:
        """Return the number of independent loops (0 if perfect)."""
        free = self.width * self.height - len(self._pattern)
        return self._count_edges() - free + 1

    def dead_ends(self) -> list[Coord]:
        """Return the cells with one opening that could be removed.

        Pockets of the "42" are not counted: all their walls belong to
        the pattern or to the border.
        """
        return [
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if (x, y) not in self._pattern
            and self._wall_count(x, y) == 3
            and self._closed_neighbours(x, y)
        ]

    # ------------------------------------------------------------------
    # Grid helpers
    # ------------------------------------------------------------------
    def _in_bounds(self, x: int, y: int) -> bool:
        """Return True if (x, y) is inside the maze."""
        return 0 <= x < self.width and 0 <= y < self.height

    def _wall_count(self, x: int, y: int) -> int:
        """Return the number of closed walls of a cell."""
        return bin(self._grid[y][x]).count("1")

    def _open(self, x: int, y: int, letter: str) -> None:
        """Remove the wall between a cell and its neighbour."""
        bit, dx, dy, opposite = DIRECTIONS[letter]
        self._grid[y][x] &= ~bit
        self._grid[y + dy][x + dx] &= ~opposite

    def _close(self, x: int, y: int, letter: str) -> None:
        """Rebuild the wall between a cell and its neighbour."""
        bit, dx, dy, opposite = DIRECTIONS[letter]
        self._grid[y][x] |= bit
        self._grid[y + dy][x + dx] |= opposite

    def _count_edges(self) -> int:
        """Count the open passages between neighbouring cells."""
        edges = 0
        for y in range(self.height):
            for x in range(self.width):
                if not self._grid[y][x] & EAST and x + 1 < self.width:
                    edges += 1
                if not self._grid[y][x] & SOUTH and y + 1 < self.height:
                    edges += 1
        return edges

    def _neighbours(self, x: int, y: int) -> list[tuple[str, Coord]]:
        """Return the in-bounds neighbours that are not part of the 42."""
        result = []
        for letter, (_, dx, dy, _) in DIRECTIONS.items():
            nx, ny = x + dx, y + dy
            if self._in_bounds(nx, ny) and (nx, ny) not in self._pattern:
                result.append((letter, (nx, ny)))
        return result

    def _closed_neighbours(self, x: int, y: int) -> list[tuple[str, Coord]]:
        """Return the neighbours separated from (x, y) by a wall."""
        return [
            (letter, cell)
            for letter, cell in self._neighbours(x, y)
            if self._grid[y][x] & DIRECTIONS[letter][0]
        ]

    # ------------------------------------------------------------------
    # "42" pattern
    # ------------------------------------------------------------------
    def _place_pattern(self) -> set[Coord]:
        """Return the cells of the "42", centred and shifted if needed.

        It is shifted when it would cover the entry, the exit, the
        centre or a corner. If it does not fit, an error is printed and
        the maze is generated without it.
        """
        if not self.with_pattern:
            return set()
        rows, cols = len(PATTERN_42), len(PATTERN_42[0])
        max_x = self.width - cols - 1
        max_y = self.height - rows - 1
        if max_x < 1 or max_y < 1:
            print(
                "Error: maze too small to draw the 42 pattern "
                f"(needs at least {cols + 2}x{rows + 2}); omitted.",
                file=sys.stderr,
            )
            return set()
        forbidden = {
            self.entry, self.exit, self.centre,
            (0, 0), (self.width - 1, 0),
            (0, self.height - 1), (self.width - 1, self.height - 1),
        }
        ideal_x = (self.width - cols) // 2
        ideal_y = (self.height - rows) // 2
        offsets = sorted(
            ((ox, oy)
             for ox in range(1, max_x + 1)
             for oy in range(1, max_y + 1)),
            key=lambda o: abs(o[0] - ideal_x) + abs(o[1] - ideal_y),
        )
        for ox, oy in offsets:
            cells = {
                (ox + c, oy + r)
                for r, line in enumerate(PATTERN_42)
                for c, char in enumerate(line)
                if char == "X"
            }
            if cells.isdisjoint(forbidden):
                return cells
        print(
            "Error: no free place for the 42 pattern (entry, exit or "
            "centre are in the way); omitted.",
            file=sys.stderr,
        )
        return set()

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------
    def _carve_dfs(self) -> set[Coord]:
        """Carve a spanning tree with a recursive backtracker."""
        visited = {self.entry}
        stack = [self.entry]
        while stack:
            x, y = stack[-1]
            options = [
                o for o in self._neighbours(x, y) if o[1] not in visited
            ]
            if not options:
                stack.pop()
                continue
            letter, nxt = self._rng.choice(options)
            self._open(x, y, letter)
            visited.add(nxt)
            stack.append(nxt)
        return visited

    def _carve_prim(self) -> set[Coord]:
        """Carve a spanning tree with randomised Prim."""
        visited = {self.entry}
        frontier: list[tuple[Coord, str, Coord]] = [
            (self.entry, letter, cell)
            for letter, cell in self._neighbours(*self.entry)
        ]
        while frontier:
            i = self._rng.randrange(len(frontier))
            frontier[i], frontier[-1] = frontier[-1], frontier[i]
            (x, y), letter, cell = frontier.pop()
            if cell in visited:
                continue
            self._open(x, y, letter)
            visited.add(cell)
            frontier.extend(
                (cell, other, nxt)
                for other, nxt in self._neighbours(*cell)
                if nxt not in visited
            )
        return visited

    # ------------------------------------------------------------------
    # Braiding (non-perfect mode)
    # ------------------------------------------------------------------
    def _is_open_3x3(self, bx: int, by: int) -> bool:
        """Return True if the 3x3 block at (bx, by) has no inner wall."""
        if (bx < 0 or by < 0 or bx + 2 >= self.width
                or by + 2 >= self.height):
            return False
        for dy in range(3):
            for dx in range(2):
                if self._grid[by + dy][bx + dx] & EAST:
                    return False
        for dy in range(2):
            for dx in range(3):
                if self._grid[by + dy][bx + dx] & SOUTH:
                    return False
        return True

    def _creates_open_3x3(self, x: int, y: int, nx: int, ny: int) -> bool:
        """Return True if the passage (x, y)-(nx, ny) forms a 3x3 area."""
        for bx in range(min(x, nx) - 2, max(x, nx) + 1):
            for by in range(min(y, ny) - 2, max(y, ny) + 1):
                if self._is_open_3x3(bx, by):
                    return True
        return False

    def _try_open(self, x: int, y: int, letter: str) -> bool:
        """Open a wall unless it creates a 3x3 open area."""
        _, dx, dy, _ = DIRECTIONS[letter]
        self._open(x, y, letter)
        if self._creates_open_3x3(x, y, x + dx, y + dy):
            self._close(x, y, letter)
            return False
        return True

    def _braid(self) -> None:
        """Remove dead-ends by opening one wall next to each."""
        while True:
            dead = self.dead_ends()
            self._rng.shuffle(dead)
            dead_set = set(dead)
            progress = False
            for x, y in dead:
                if self._wall_count(x, y) != 3:
                    continue
                options = self._closed_neighbours(x, y)
                self._rng.shuffle(options)
                options.sort(key=lambda o: 0 if o[1] in dead_set else 1)
                for letter, _ in options:
                    if self._try_open(x, y, letter):
                        progress = True
                        break
            if not progress:
                return

    def _ensure_loops(self, minimum: int) -> None:
        """Open extra walls until there are at least minimum loops."""
        loops = self.loops()
        if loops >= minimum:
            return
        candidates = [
            (x, y, letter)
            for y in range(self.height)
            for x in range(self.width)
            if (x, y) not in self._pattern
            for letter, _ in self._closed_neighbours(x, y)
        ]
        self._rng.shuffle(candidates)
        for x, y, letter in candidates:
            if loops >= minimum:
                return
            if (self._grid[y][x] & DIRECTIONS[letter][0]
                    and self._try_open(x, y, letter)):
                loops += 1

    # ------------------------------------------------------------------
    # Solving
    # ------------------------------------------------------------------
    def _bfs(self, start: Coord, goal: Coord) -> str:
        """Return a shortest path from start to goal as N/E/S/W."""
        previous: dict[Coord, tuple[Coord, str] | None] = {start: None}
        queue: deque[Coord] = deque([start])
        while queue:
            x, y = queue.popleft()
            if (x, y) == goal:
                break
            for letter, (bit, dx, dy, _) in DIRECTIONS.items():
                nxt = (x + dx, y + dy)
                if self._grid[y][x] & bit or nxt in previous:
                    continue
                previous[nxt] = ((x, y), letter)
                queue.append(nxt)
        if goal not in previous:
            raise MazeError("no path between entry and exit")
        letters: list[str] = []
        step = previous[goal]
        while step is not None:
            cell, letter = step
            letters.append(letter)
            step = previous[cell]
        return "".join(reversed(letters))
