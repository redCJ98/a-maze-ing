"""mazegen: reusable maze generator.

Minimal usage::

    from mazegen import MazeGenerator

    gen = MazeGenerator(width=20, height=15, entry=(0, 0),
                        exit_cell=(19, 14), perfect=True, seed=42)
    gen.generate()
    gen.grid            # list[list[int]]: wall bits per cell
    gen.solution        # "SSEENN...": shortest path
    gen.to_hex_lines()  # rows in hexadecimal (output file format)

Custom parameters: size (``width``/``height``), ``seed`` to reproduce a
maze, ``perfect`` to choose the mode and ``algorithm`` to choose how the
maze is carved (see ``ALGORITHM_NAMES``). To animate the generation,
iterate over ``gen.generate_steps()``.
"""

from .algorithms import ALGORITHM_NAMES, Step
from .directions import Direction, Point
from .generator import MazeGenerationError, MazeGenerator

__all__ = [
    "MazeGenerator",
    "MazeGenerationError",
    "Direction",
    "Point",
    "Step",
    "ALGORITHM_NAMES",
]
__version__ = "1.0.0"
