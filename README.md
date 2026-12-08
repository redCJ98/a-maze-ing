*This project has been created as part of the 42 curriculum by abarba-m, cjuan-bl*

# A-Maze-ing

## Description

A-Maze-ing generates a maze from a configuration file, writes it to a file using a hexadecimal wall encoding, and displays it (walls, entry, exit and shortest path). The generation logic lives in a standalone, reusable module (`mazegen`) so it can be imported by future projects.

Two modes are supported:

- **Perfect** (`PERFECT=True`): a spanning tree, exactly one path between any two cells.
- **Playable board** (`PERFECT=False`, default): fully connected, with the corners and the centre open, several independent loops, and no real dead-ends (Pac-Man-like board).

In both modes the maze has closed outer borders, coherent walls between neighbouring cells, no open area larger than 2 cells wide (never a 3x3), and a "42" drawn with fully closed cells at the centre. If the maze is too small for the "42" (minimum 9x7), the pattern is omitted and a warning is printed.

## Instructions

Requirements: Python 3.10 or later.

```bash
make install     # install dependencies (flake8, mypy)
make run         # python3 a_maze_ing.py config.txt
make debug       # run with pdb
make lint        # flake8 + mypy
make lint-strict # flake8 + mypy --strict
make clean       # remove __pycache__, .mypy_cache...
```

Or directly:

```bash
python3 a_maze_ing.py config.txt
```

The program never crashes on bad input: an invalid configuration, a missing file or impossible parameters (entry outside the maze, entry equal to exit...) produce a clear error message.

## Configuration file

One `KEY=VALUE` pair per line. Lines starting with `#` are ignored.

| Key | Description | Example |
| --- | --- | --- |
| WIDTH | Maze width (cells) | `WIDTH=20` |
| HEIGHT | Maze height (cells) | `HEIGHT=15` |
| ENTRY | Entry coordinates `x,y` | `ENTRY=0,0` |
| EXIT | Exit coordinates `x,y` | `EXIT=19,14` |
| OUTPUT_FILE | Output filename | `OUTPUT_FILE=maze.txt` |
| PERFECT | Perfect maze? (`True` / `False`) | `PERFECT=True` |

Optional key:

| Key | Description | Example |
| --- | --- | --- |
| SEED | Integer seed for reproducible mazes. If absent, a random seed is used. | `SEED=42` |

Coordinates are `x,y`: `x` is the column and `y` the row, with `0,0` at the top-left corner. A default `config.txt` is provided in the repository:

```
# Default configuration
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=19,14
OUTPUT_FILE=maze.txt
PERFECT=True
SEED=42
```

## Output file format

One hexadecimal digit per cell, one row per line. Bit 0 = North, 1 = East, 2 = South, 3 = West; a bit set to 1 means the wall is closed (so `F` is a fully closed cell, like the cells of the "42"). After an empty line come three lines: entry coordinates, exit coordinates and the shortest path from entry to exit using `N`, `E`, `S`, `W`. Every line ends with `\n`.

## Visual representation

> TODO (display part): which renderer is used (terminal ASCII or MiniLibX),
> and the list of keys / controls:
>
> | Key | Action |
> | --- | --- |
> | ... | Re-generate a new maze |
> | ... | Show / hide the shortest path |
> | ... | Change wall colours |
> | ... | (optional) change the colour of the "42" |

## Algorithm

**Generation**: recursive backtracker (randomised depth-first search), implemented iteratively with a stack so large mazes do not hit Python's recursion limit. It carves a spanning tree over every cell except those of the "42", which are treated as already visited and stay closed.

**Non-perfect mode**: the spanning tree is then *braided*. Every dead-end gets one of its walls removed (preferring a neighbour that is also a dead-end, which fixes two at once). Any removal that would create a 3x3 open area is undone and another wall is tried. Every removal creates a loop, so the result has many independent routes. Dead-ends that cannot be fixed because every closed wall faces the border or the "42" are tolerated by the subject. On very small grids there may not be room for two independent loops; `count_loops()` lets you check.

**Solution**: breadth-first search, which always returns a shortest path.

### Why this algorithm

The recursive backtracker produces long, winding corridors with few short dead-ends, which makes visually interesting mazes, and it is simple to reason about. Starting from a spanning tree makes the perfect mode correct by construction (no loops), and braiding is a controlled way to build the playable mode from it while keeping every cell connected.

## Reusable module: `mazegen`

Everything reusable is in the `mazegen` package, with no dependency besides the standard library. The class is `MazeGenerator` (`mazegen/generator.py`).

| File | Content |
| --- | --- |
| `directions.py` | `Direction` (wall bits, opposite, step, letter) and the `Point` type |
| `pattern.py` | Cells of the "42" and the minimum size to draw it |
| `solver.py` | Breadth-first shortest path and path-to-cells conversion |
| `generator.py` | `MazeGenerator` and `MazeGenerationError` |

### Build and install

The built package (`.whl` and `.tar.gz`) must be at the root of the repository:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install build
python -m build                  # creates dist/mazegen-1.0.0-*
cp dist/mazegen-1.0.0* .         # copy both files to the repository root
pip install mazegen-1.0.0-py3-none-any.whl
```

### Basic usage

```python
from mazegen import Direction, MazeGenerationError, MazeGenerator
 
try:
    maze = MazeGenerator(
        width=20,
        height=15,
        entry=(0, 0),
        exit_cell=(19, 14),   # default: bottom-right corner
        perfect=True,         # False -> braided "playable" board
        seed=42,              # same seed -> same sequence of mazes
    )
except MazeGenerationError as err:
    print(f"Error: {err}")
else:
    maze.generate()           # build a maze; call again for a new one
 
    maze.grid[y][x]           # wall bitmask of cell (x, y): N=1 E=2 S=4 W=8
    maze.has_wall((0, 0), Direction.NORTH)
    maze.solution             # shortest path, e.g. "EESSSW..."
    maze.solution_cells()     # same path as a list of (x, y)
    maze.pattern              # set of (x, y) cells of the "42"
    maze.warnings             # e.g. "42 omitted: maze too small"
    maze.to_hex_lines()       # one hex string per row (output file body)
    maze.count_loops()        # independent loops (0 = perfect)
    maze.count_dead_ends()    # real dead-ends
```

Custom parameters are passed to the constructor: size (`width`, `height`), `entry`, `exit_cell`, `perfect` and `seed`. With a fixed `seed`, the first `generate()` always gives the same maze, and later calls give new mazes that are also reproducible from the same starting seed. Invalid parameters raise `MazeGenerationError` (a subclass of `ValueError`).

The maze structure (`grid`) uses the same bit encoding as the output file, but the file format (rows, entry, exit, path) is built by the application, not by the module.

## Project management

> TODO: fill in with your real information.
>
> - **Roles**: who did what (e.g. generator + packaging / application, config,
>   output and display).
> - **Planning**: how you planned it at the start and how it evolved.
> - **What worked well / what could be improved.**
> - **Tools used** (e.g. git, flake8, mypy, pytest, an editor, an AI assistant).

## Resources

> TODO: add the references you actually used. Examples to start from:
>
> - Jamis Buck, *Mazes for Programmers*.
> - Articles on maze generation algorithms (recursive backtracker, spanning
>   trees and perfect mazes).
> - Python documentation: `typing`, `enum`, `collections.deque`.
> - Documentation of flake8, mypy and pytest.

### Use of AI

> - 
> 
> 
> 
