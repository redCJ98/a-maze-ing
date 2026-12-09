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

``` sh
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

## License

This project is released under the MIT License (see [`LICENSE.md`](LICENSE.md)). It explicitly allows using, copying, modifying, distributing and sublicensing the code, so the `mazegen` module can be reused in later projects.

## Advanced features and bonuses

- **Braided board without dead-ends** (`PERFECT=False`): every dead-end that can be opened is opened, so a chased player is never trapped. It can be checked with `python3 maze_analyzer.py maze.txt --max-dead-ends 0`.

> TODO: describe here every other bonus you implement (multiple algorithms,
> generation animation, extra display options...).

## Project management

### Roles

| Member | Role | Responsibilities |
| --- | --- | --- |
| `cjuan-bl` | Generator and packaging | `mazegen` package (`MazeGenerator`, "42" pattern, perfect and braided generation, BFS solver, seed), unit tests, pip package, `LICENSE.md` |
| `abarba-m` | Application and environment | Config parsing and validation, `a_maze_ing.py`, output file writer, display and user interactions, `Makefile`, `.gitignore`, error handling |
| Both | Shared | README, reviewing each other's code, checking output files with `maze_analyzer.py`, lint (flake8 / mypy) |

### Planning

1. **Contract first**: agree on the public API of `MazeGenerator` (inputs, `grid`, `solution`, errors) and write it down in `REPARTO.md`, so both parts can be developed in parallel.
2. **Parallel work**: one member builds the generator and the package; the other builds config, output and display against a fixed test grid until the real generator is ready.
3. **Integration**: connect both parts, run `maze_analyzer.py` on generated files in both modes, test error cases (bad config, missing file, impossible parameters).
4. **Closing**: lint, README, package build at the repository root, license.
5. **Bonuses**, once the mandatory part is solid.

> TODO: explain how this plan actually evolved (what changed, what took
> longer than expected).

### What worked well and what could be improved

> TODO: fill in at the end of the project with your real experience.
> Examples of points to consider: did the API contract make parallel work
> possible? Did the analyzer catch problems early? What would you do
> differently (earlier integration, more tests, clearer commit history)?

### Tools used

- **Python 3.10+**, with `venv` for isolation and `make` to automate tasks.
- **flake8** and **mypy** for code style and static typing.
- **pytest** for the generator's unit tests (not part of the submission).
- **`maze_analyzer.py`** (provided with the subject) to validate the output files.
- **`build` / setuptools** to create the `mazegen` package.
- **git** for version control and collaboration.
- **Claude (Anthropic)** as an AI assistant; see [Use of AI](#use-of-ai).

## Resources

- <https://docs.python.org/es/3/library/enum.html#enum.IntFlag>
- <https://flake8.pycqa.org/en/latest/user/configuration.html>
- <https://docs.pytest.org/en/stable/>

### Use of AI

AI was used:

- As a socratic tutor to assist in algorithm generation, error handling and README formatting.
- To develop some unit tests to prove the mazegen module.
- To help with the docstrings and module descriptions.
