"""Wall directions and their geometry.

This module is the "base" of the package: it defines which bit of the
hexadecimal digit corresponds to each wall and how to move to the
neighbouring cell. It does not depend on any other module of the package.
"""

from __future__ import annotations

from enum import IntFlag
from typing import Dict, Tuple

# A position in the maze: (x, y). x = column, y = row.
# The origin (0, 0) is the top-left corner and y grows downwards.
Point = Tuple[int, int]


class Direction(IntFlag):
    """A wall of a cell. The integer value is the bit used in the file."""

    NORTH = 1   # bit 0
    EAST = 2    # bit 1
    SOUTH = 4   # bit 2
    WEST = 8    # bit 3

    @property
    def opposite(self) -> "Direction":
        """The same wall seen from the neighbouring cell."""
        return _OPPOSITE[self]

    @property
    def step(self) -> Point:
        """Offset (dx, dy) to the neighbouring cell on this side."""
        return _STEP[self]

    @property
    def letter(self) -> str:
        """Letter used in the solution path: N, E, S or W."""
        return _LETTER[self]


_OPPOSITE: Dict[Direction, Direction] = {
    Direction.NORTH: Direction.SOUTH,
    Direction.SOUTH: Direction.NORTH,
    Direction.EAST: Direction.WEST,
    Direction.WEST: Direction.EAST,
}

_STEP: Dict[Direction, Point] = {
    Direction.NORTH: (0, -1),
    Direction.EAST: (1, 0),
    Direction.SOUTH: (0, 1),
    Direction.WEST: (-1, 0),
}

_LETTER: Dict[Direction, str] = {
    Direction.NORTH: "N",
    Direction.EAST: "E",
    Direction.SOUTH: "S",
    Direction.WEST: "W",
}

# Fixed tuple with the 4 directions: safer than iterating over the IntFlag,
# whose behaviour changes between Python versions.
DIRECTIONS: Tuple[Direction, ...] = (
    Direction.NORTH,
    Direction.EAST,
    Direction.SOUTH,
    Direction.WEST,
)

# Cell with all four walls closed (0xF).
ALL_WALLS: int = int(
    Direction.NORTH | Direction.EAST | Direction.SOUTH | Direction.WEST
)
