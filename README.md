*This project has been created as part of the 42 curriculum by abarba-m, cjuan-bl*

# A-Maze-ing

## Description

A-Maze-ing generates a maze from a configuration file, writes it to a file using a hexadecimal wall encoding, and displays it (walls, entry, exit and shortest path). The generation logic lives in a standalone, reusable module (`mazegen`) so it can be imported by future projects.

Two modes are supported:

- **Perfect** (`PERFECT=True`): a spanning tree, exactly one path between any two cells.
- **Playable board** (`PERFECT=False`, default): fully connected, with the corners and the centre open, several independent loops, and no real dead-ends (Pac-Man-like board).

In both modes the maze has closed outer borders, coherent walls between neighbouring cells, no open area larger than 2 cells wide (never a 3x3), and a "42" drawn with fully closed cells at the centre. If the maze is too small for the "42" (minimum 9x7), the pattern is omitted and a warning is printed.

## Instructions

Requirements: Python 3.10 or later and [uv](https://docs.astral.sh/uv/) (install it with `curl -LsSf https://astral.sh/uv/install.sh | sh`).

```bash
make install     # uv sync: create .venv, install the project + dev tools
make run         # uv run python a_maze_ing.py config.txt
make gui         # the same maze in a graphical window (tkinter)
make debug       # run with pdb
make lint        # flake8 + mypy
make lint-strict # flake8 + mypy --strict
make build       # build the mazegen package and copy it to the root
make clean       # remove __pycache__, .mypy_cache...
make fclean      # clean + remove .venv, dist, build
```

`make install` runs `uv sync`: it creates the virtual environment (`.venv`) and installs the project in editable mode from `pyproject.toml`, together with the development tools of its `dev` extra (flake8, mypy, pytest, build). The exact versions are pinned in `uv.lock`, which is committed. The other rules use `uv run`, so they always work inside that environment.

The application itself only needs the standard library, so it can also be run directly:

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
| ALGORITHM | Algorithm that carves the maze: `dfs` (default) or `prim`. | `ALGORITHM=prim` |

Coordinates are `x,y`: `x` is the column and `y` the row, with `0,0` at the top-left corner. A default `config.txt` is provided in the repository:

``` sh
WIDTH=50
HEIGHT=40
ENTRY=4,2
EXIT=43,37
OUTPUT_FILE=maze.txt
PERFECT=False
# Optional keys:
# SEED=42
# ALGORITHM=dfs
```

## Output file format

One hexadecimal digit per cell, one row per line. Bit 0 = North, 1 = East, 2 = South, 3 = West; a bit set to 1 means the wall is closed (so `F` is a fully closed cell, like the cells of the "42"). After an empty line come three lines: entry coordinates, exit coordinates and the shortest path from entry to exit using `N`, `E`, `S`, `W`. Every line ends with `\n`.

## Visual representation

On a terminal the program opens an interactive interface (`ui.py`) drawn with ANSI colours. The screen is cleared when it starts and every change is redrawn in place, which also makes the animations possible. The maze is drawn in colour: walls, entry (green), exit (red), shortest path (gold) and the "42" as a solid block. Two rows of the maze share one line of text (half-block characters), so the default 20x15 maze fits in a standard 80x24 terminal. A bigger maze needs a bigger window: if it does not fit, the interface says so and skips the animations.

Type the number of an option (or `q`) and press Enter:

| Option | Action |
| --- | --- |
| `1` | New maze: a new random seed with the same settings. The output file is rewritten |
| `2` | Show / hide the shortest path |
| `3` | Change the wall colour |
| `4` | Change the colour of the "42" |
| `5` | Watch the generation: replays how the current maze is carved (`Ctrl+C` skips it) |
| `6` | Watch the solution drawn step by step |
| `7` | Show / hide the statistics |
| `8` | Set the seed: builds the maze that seed gives |
| `9` | Switch algorithm: the same seed with the next algorithm, to compare |
| `10` | Switch between the braided to the perfect mode of the maze |
| `q` | Quit |

The seed shown in the title always reproduces the maze on screen: put it in `SEED=` (and the algorithm in `ALGORITHM=`) to get the same maze again.

When the output is not a terminal (pipes, files), or `TERM=dumb` or `NO_COLOR` is set, the maze is printed once as plain ASCII instead: `E` entry, `X` exit, `.` path and `#` for the "42".

### Graphical window (tkinter)

`make gui` (or `python3 gui.py [config.txt]`) opens the same maze in a window, with the same settings, generator and output file as the terminal interface. It needs [tkinter](https://docs.python.org/3/library/tkinter.html), which comes with most Python installations (on Debian/Ubuntu: `sudo apt install python3-tk`; if it is missing, the program says so).

The maze is drawn on a canvas and scales with the window. The right panel has the controls:

| Control | Action | Key |
| --- | --- | --- |
| New maze | A new random seed with the same settings. The output file is rewritten | `N` |
| Algorithm | Rebuild the same seed with another algorithm, to compare them | |
| Perfect maze | Switch between the perfect maze and the braided board | |
| Seed + Set | Build the maze that a seed gives (`Enter` also works) | |
| Show path | Show / hide the shortest path | `P` |
| Wall colour... / "42" colour... | Open a colour picker for the walls and for the "42" | |
| Watch generation | Replay how the maze is carved: the walls come down one by one and a white square marks the cell being carved | `G` |
| Watch solution | The shortest path grows from the entry to the exit | `S` |
| Speed | How fast both animations run | |

The statistics (size, algorithm, mode, seed, entry and exit, path length, loops, dead-ends) are shown under the maze, and the last message below them. Starting any action while an animation is running finishes the animation first, so the maze is never left half built. `Q` or `Esc` closes the window.

## Algorithm

**Generation**: the perfect maze is a spanning tree carved over every cell except those of the "42", which are never opened. Four algorithms are available (key `ALGORITHM`, default `dfs`):

| Algorithm | How it works | Look of the maze |
| --- | --- | --- |
| `dfs` | Recursive backtracker (randomised depth-first search), iterative with a stack so large mazes do not hit Python's recursion limit | Long, winding corridors, few branches |
| `prim` | Randomised Prim: grows from the entry picking random walls of the frontier | Many short branches |

Every algorithm only decides *which wall to open next*; the braiding, the "42" and the solver are shared, so they all work in both modes.

**Non-perfect mode**: the spanning tree is then *braided*. Every dead-end gets one of its walls removed (preferring a neighbour that is also a dead-end, which fixes two at once). Any removal that would create a 3x3 open area is undone and another wall is tried. Every removal creates a loop, so the result has many independent routes. Dead-ends that cannot be fixed because every closed wall faces the border or the "42" are tolerated by the subject. On very small grids there may not be room for two independent loops; `count_loops()` lets you check.

**Solution**: breadth-first search, which always returns a shortest path.

### Why these algorithms

The default, the recursive backtracker, produces long, winding corridors with few short dead-ends, which makes visually interesting mazes, and it is simple to reason about. Starting from a spanning tree makes the perfect mode correct by construction (no loops), and braiding is a controlled way to build the playable mode from it while keeping every cell connected. The prim algorithm gives very different textures on top of the same machinery, which also shows that the generator is easy to extend: a new algorithm is one function that yields walls to open.

## Reusable module: `mazegen`

Everything reusable is in the `mazegen` package, with no dependency besides the standard library. The class is `MazeGenerator` (`mazegen/generator.py`).

| File | Content |
| --- | --- |
| `directions.py` | `Direction` (wall bits, opposite, step, letter) and the `Point` type |
| `pattern.py` | Cells of the "42" and the minimum size to draw it |
| `solver.py` | Breadth-first shortest path and path-to-cells conversion |
| `algorithms.py` | The carving algorithms (`dfs`, `prim`) |
| `generator.py` | `MazeGenerator` and `MazeGenerationError` |

### Build and install

The built package (`.whl` and `.tar.gz`) must be at the root of the repository:

```bash
uv build                         # creates dist/mazegen-1.1.0-* (wheel and sdist)
cp dist/mazegen-1.1.0* .         # copy both files to the repository root
```

`make build` does the build and the copy to the root in one step. To try the built package in a clean environment:

```bash
uv venv /tmp/try
uv pip install --python /tmp/try/bin/python mazegen-1.1.0-py3-none-any.whl
/tmp/try/bin/python -c "import mazegen; print(mazegen.__version__)"
```

Without uv, the standard tools work too:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install build
python -m build                  # creates dist/mazegen-1.1.0-*
pip install dist/mazegen-1.1.0-py3-none-any.whl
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
        algorithm="dfs",      # "dfs" or "prim"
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

    # To animate the generation, iterate over the steps instead:
    for point, side in maze.generate_steps():
        ...                   # a wall was just opened; maze.grid is updated
```

Custom parameters are passed to the constructor: size (`width`, `height`), `entry`, `exit_cell`, `perfect`, `seed` and `algorithm` (the available names are in `mazegen.ALGORITHM_NAMES`). With a fixed `seed`, the first `generate()` always gives the same maze, and later calls give new mazes that are also reproducible from the same starting seed. Invalid parameters raise `MazeGenerationError` (a subclass of `ValueError`).

The maze structure (`grid`) uses the same bit encoding as the output file, but the file format (rows, entry, exit, path) is built by the application, not by the module.

## License

This project is released under the MIT License (see [`LICENSE.md`](LICENSE.md)). It explicitly allows using, copying, modifying, distributing and sublicensing the code, so the `mazegen` module can be reused in later projects.

## Advanced features and bonuses

- **Braided board without dead-ends** (`PERFECT=False`): every dead-end that can be opened is opened, so a chased player is never trapped. It can be checked with `python3 maze_analyzer.py maze.txt --max-dead-ends 0`.

- **Multiple generation algorithms**: `dfs` and `prim`, selected with the `ALGORITHM` key of the config file (or `algorithm=` in `MazeGenerator`). See the table in the [algorithm section](#algorithm).
- **Colours** (options 3, 4): separate colours for the walls and for the "42".
- **Generation animation** (option 5): the maze is drawn while it is carved, wall by wall, including the walls that the braiding opens afterwards. It uses `MazeGenerator.generate_steps()`, which yields every wall as it is opened.
- **Solution animation** (option 6): the shortest path is drawn cell by cell.
- **Statistics** (option 7): seed, size, algorithm, mode, entry and exit, path length, independent loops and dead-ends.
- **Graphical window** (`make gui`): the same features in a tkinter window, with colour pickers, a speed slider and keyboard shortcuts. See [Graphical window](#graphical-window-tkinter).
- **Change current seed** (option 8): allows to change the seed of the maze that is being displayed.
- **Change algorithm** (option 9): changes to the next carving algorithm (in this case, between `dfs` and `prim`)
- **Perfect/braided** (option 10): toggles the perfect key of the config to alternate between the braided and single solution mode.

## Project management

### Roles

| Member | Role | Responsibilities |
| --- | --- | --- |
| `cjuan-bl` | Generator and packaging | `mazegen` package (`MazeGenerator`, "42" pattern, perfect and braided generation, BFS solver, seed), unit tests, pip package, `LICENSE.md`, ui with options |
| `abarba-m` | Application and environment | Config parsing and validation, `a_maze_ing.py`, output file writer, display and user interactions, `Makefile`, `.gitignore`, error handling |
| Both | Shared | README, reviewing each other's code, checking output files with `maze_analyzer.py`, lint (flake8 / mypy) |

### Planning

1. **Contract first**: agree on the public API of `MazeGenerator` (inputs, `grid`, `solution`, errors) and write it down in `REPARTO.md` (not present on the deliverable), so both parts can be developed in parallel.
2. **Parallel work**: one member builds the generator and the package; the other builds config, output and display against a fixed test grid until the real generator is ready.
3. **Integration**: connect both parts, run `maze_analyzer.py` on generated files in both modes, test error cases (bad config, missing file, impossible parameters).
4. **Closing**: lint, README, package build at the repository root, license.
5. **Bonuses**, once the mandatory part is solid and works fine, we gathered some ideas from other peers that already did this project.

### What worked well and what could be improved

Since we worked on different sides of the project (even though our distribution is kind of the most common), it worked to have a common data contract to keep the same input-output for our functions (now the hints make sense, finally).
What also worked fine is to work on different paces: while one was working on the maze generator, the other one was busy and then this last person took it and carried on the visuals. This allowed us to work on the same branch, which takes me to what could have been improved:
We should have worked on 2 different branches and work on the merges and pull requests onto the main branch, but it wasn't of need because of how we both were busy at some point.

### Tools used

- **Python 3.10+**, **uv** (virtual environment, dependencies, lock file and package build) and `make` to automate tasks.
- **flake8** and **mypy** for code style and static typing.
- **pytest** for the generator's unit tests (not part of the submission).
- **`maze_analyzer.py`** (provided with the subject) to validate the output files.
- **setuptools** (through `uv build`) to create the `mazegen` package.
- **git** for version control and collaboration.
- **Claude (Anthropic)** as an AI assistant; see [Use of AI](#use-of-ai).

## Resources

- <https://docs.python.org/es/3/library/enum.html#enum.IntFlag>
- <https://flake8.pycqa.org/en/latest/user/configuration.html>
- <https://docs.pytest.org/en/stable/>
- <https://alg0.dev/maze-pathfinding/>
- <https://www.algosome.com/articles/maze-generation-depth-first.html>
- <https://medium.com/swlh/solving-mazes-with-depth-first-search-e315771317ae>
- <https://dev.to/frydayfreebie/dynamic-maze-generation-using-prims-algorithm-1o7g>

### Use of AI

AI was used:

- As a socratic tutor to assist in algorithm generation, error handling and README formatting.
- To develop some unit tests to prove the mazegen module.
- To help with the docstrings and module descriptions.
