*This project has been created as part of the 42 curriculum by abarba-m, cjuan-bl*

# A-Maze-ing

## Description

A-Maze-ing generates a maze from a configuration file, writes it to a file using a hexadecimal wall encoding, and displays it (walls, entry, exit and shortest path). The generation logic lives in a standalone, reusable module (`mazegen`) so it can be imported by future projects.

Two modes are supported:

- **Perfect** (`PERFECT=True`): a spanning tree, exactly one path between any two cells.
- **Playable board** (`PERFECT=False`, default): fully connected, with the corners and the centre open, at least two independent loops, and as few dead-ends as possible (Pac-Man-like board).

In both modes the maze has closed outer borders, coherent walls between neighbours, no open area larger than 2 cells wide, and a "42" drawn with fully closed cells at the centre (omitted, with an error message, if the maze is too small: minimum 9x7).

## Instructions

> TODO: fill in once `a_maze_ing.py` and the Makefile exist.

```bash
make install   # install dependencies
make run       # python3 a_maze_ing.py config.txt
make debug     # run with pdb
make lint      # flake8 + mypy
make clean
```

## Configuration file

One `KEY=VALUE` pair per line. Lines starting with `#` are ignored.

| Key | Description | Example |
| --- | --- | --- |
| WIDTH | Maze width (cells) | `WIDTH=20` |
| HEIGHT | Maze height (cells) | `HEIGHT=15` |
| ENTRY | Entry coordinates `x,y` | `ENTRY=0,0` |
| EXIT | Exit coordinates `x,y` | `EXIT=19,14` |
| OUTPUT_FILE | Output filename | `OUTPUT_FILE=maze.txt` |
| PERFECT | Perfect maze? | `PERFECT=True` |

Optional keys (planned): `SEED` (reproducibility), `ALGORITHM` (`dfs` or `prim`).

## Output file format

One hexadecimal digit per cell, one row per line. Bit 0 = North, 1 = East, 2 = South, 3 = West; a bit set to 1 means the wall is closed. After an empty line: entry coordinates, exit coordinates and the shortest path (`N`, `E`, `S`, `W`). Every line ends with `\n`.

## Algorithm

**Generation**: recursive backtracker (randomised depth-first search) by default; randomised Prim is also available (`algorithm="prim"`). Both carve a spanning tree over every cell except those of the "42".

**Non-perfect mode**: the spanning tree is then *braided*: every dead-end gets one of its walls removed (preferring a neighbour that is also a dead-end), skipping any removal that would create a 3x3 open area. If fewer than two independent loops exist afterwards, extra walls are removed under the same rule. The only dead-ends left are the ones forced by the pockets of the "42".

**Solution**: breadth-first search, which always returns a shortest path.

### Why this algorithm

The recursive backtracker produces long, winding corridors with few short dead-ends, which makes visually interesting mazes, and it is simple to reason about. Starting from a spanning tree makes the perfect mode trivially correct (no loops by construction) and braiding gives a controlled way to build the playable mode. Prim is kept as an alternative with a very different texture (many short branches).

## Reusable module: `mazegen`

Everything reusable is in the `mazegen` package (`mazegen/generator.py`, class `MazeGenerator`), with no dependency besides the standard library.

Build and install:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install build
python -m build            # creates dist/mazegen-1.0.0-py3-none-any.whl
pip install dist/mazegen-1.0.0-py3-none-any.whl
```

Basic usage:

```python
from mazegen import MazeGenerator, MazeError

try:
    maze = MazeGenerator(
        width=20,
        height=15,
        entry=(0, 0),
        exit=(19, 14),
        perfect=True,      # False -> braided "playable" board
        seed=42,           # same seed -> same maze
        algorithm="dfs",   # or "prim"
    )
except MazeError as err:
    print(f"Error: {err}")
else:
    maze.grid[y][x]        # wall bitmask of cell (x, y): N=1 E=2 S=4 W=8
    maze.has_wall(0, 0, "N")
    maze.solution          # shortest path, e.g. "EESSSW..."
    maze.solution_cells    # same path as a list of (x, y)
    maze.pattern_cells     # cells of the "42"
    maze.pattern_42_applied  # False if the maze was too small
    maze.to_output_string()  # content of the output file
    maze.regenerate()      # new random maze, same parameters
```

## Project management

> TODO: roles, planning and how it evolved, what worked / could be improved,
> tools used.

## Resources

> TODO: add references (e.g. Jamis Buck's *Mazes for Programmers*, graph
> theory articles on spanning trees, Python docs for typing / mypy / flake8).

**Use of AI**:

- To make this README, tbh.
