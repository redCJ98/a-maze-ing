"""The "42" pattern made of fully closed cells.

Each digit is drawn on a grid of 3 columns x 5 rows. There is one empty
column between the 4 and the 2, so the whole drawing is 7 x 5 cells.
It is placed at the centre of the maze.
"""

from __future__ import annotations

from typing import Set

from .directions import Point

PATTERN_WIDTH = 7
PATTERN_HEIGHT = 5

# One free cell is required around the drawing so that it can never split
# the maze into two disconnected pieces.
MIN_WIDTH = PATTERN_WIDTH + 2    # 9
MIN_HEIGHT = PATTERN_HEIGHT + 2  # 7

# Local coordinates (column, row) of the closed cells.
#   4:  X.X      2:  XXX
#       X.X          ..X
#       XXX          XXX
#       ..X          X..
#       ..X          XXX
_FOUR = (
    (0, 0), (2, 0),
    (0, 1), (2, 1),
    (0, 2), (1, 2), (2, 2),
    (2, 3),
    (2, 4),
)
_TWO = (
    (4, 0), (5, 0), (6, 0),
    (6, 1),
    (4, 2), (5, 2), (6, 2),
    (4, 3),
    (4, 4), (5, 4), (6, 4),
)


def pattern_fits(width: int, height: int) -> bool:
    """Tell whether the maze is big enough to draw the 42."""
    return width >= MIN_WIDTH and height >= MIN_HEIGHT


def pattern_cells(width: int, height: int) -> Set[Point]:
    """Cells (x, y) that make up the 42; empty set if it does not fit."""
    if not pattern_fits(width, height):
        return set()
    # Top-left corner of the drawing so that it ends up centred.
    origin_x = (width - PATTERN_WIDTH) // 2
    origin_y = (height - PATTERN_HEIGHT) // 2
    return {(origin_x + col, origin_y + row) for col, row in _FOUR + _TWO}
