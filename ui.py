"""Interactive terminal interface: ANSI colours, menu and animations.

How the screen is drawn
-----------------------
The terminal understands *escape sequences*: text that starts with
``ESC [`` (written ``\\x1b[``) and is not printed but obeyed. The ones
used here:

=================  ==========================================
``\\x1b[2J\\x1b[H``  clear the screen and move the cursor to the top
``\\x1b[H``         move the cursor to the top-left corner
``\\x1b[K``         erase from the cursor to the end of the line
``\\x1b[J``         erase from the cursor to the end of the screen
``\\x1b[38;5;Nm``   text colour N (0-255);  ``48;5;N`` = background
``\\x1b[0m``        back to the default colours
``\\x1b[?25l/h``    hide / show the cursor
=================  ==========================================

To redraw (animation, menu) the screen is **not** cleared each time, which
makes it flicker. The cursor goes back to the top and the new frame is
written over the old one, erasing what is left at the end of each line and
at the end of the screen. The screen is cleared only once, at the start.

How the maze is drawn
---------------------
The maze becomes a canvas of ``(2*H+1) x (2*W+1)`` positions: cell
``(x, y)`` sits at row ``2*y+1`` and column ``2*x+1``, and the positions
between two cells are the wall or the passage that separates them. Each
position is one coloured "pixel". Two pixels, one above the other, fit in
one character: the upper half block ``▀`` painted with the top colour as
text colour and the bottom colour as background. Pixels are square, and a
20x15 maze takes only 41 columns x 16 lines.
"""

import os
import random
import re
import shutil
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import TextIO

from config import Config
from mazegen import ALGORITHM_NAMES, Direction, MazeGenerationError
from mazegen import MazeGenerator, Point
from output import write_maze

# --- Escape sequences -------------------------------------------------- #
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME = "\x1b[H"
ERASE_LINE_END = "\x1b[K"
ERASE_BELOW = "\x1b[J"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
YELLOW = "\x1b[33m"
CYAN = "\x1b[36m"
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

# --- What every canvas position can be --------------------------------- #
WALL, FLOOR, PATH, ENTRY, EXIT, PATTERN = range(6)

# Colours the user can cycle through: (name, 256-colour code).
WALL_COLOURS: tuple[tuple[str, int], ...] = (
    ("blue", 27), ("purple", 93), ("green", 34), ("red", 160),
    ("orange", 208), ("grey", 245), ("pink", 205), ("cyan", 44),
)
PATTERN_COLOURS: tuple[tuple[str, int], ...] = (
    ("pink", 213), ("cyan", 51), ("orange", 208), ("white", 255),
    ("lime", 118), ("purple", 135),
)
FIXED_COLOURS = {FLOOR: 16, PATH: 220, ENTRY: 46, EXIT: 196}

# --- Animation speed ---------------------------------------------------- #
GENERATION_FRAMES = 120   # about how many frames the generation shows
SOLUTION_FRAMES = 80      # about how many frames the solution shows
FRAME_DELAY = 0.02        # seconds between frames


def interactive_supported() -> bool:
    """True if the terminal can show the interactive interface."""
    return (
        sys.stdin.isatty()
        and sys.stdout.isatty()
        and os.environ.get("TERM") != "dumb"
        and "NO_COLOR" not in os.environ
    )


# ---------------------------------------------------------------------- #
# Drawing the maze
# ---------------------------------------------------------------------- #
def build_canvas(
    maze: MazeGenerator, path: Sequence[Point] = ()
) -> list[list[int]]:
    """Turn the maze into a canvas of WALL / FLOOR / PATH... positions.

    *path* is the list of cells to paint as the solution (it can be only
    the beginning of it, to animate it).
    """
    rows, cols = 2 * maze.height + 1, 2 * maze.width + 1
    canvas = [[WALL] * cols for _ in range(rows)]
    if not maze.grid:
        return canvas
    for y in range(maze.height):
        for x in range(maze.width):
            row, col = 2 * y + 1, 2 * x + 1
            canvas[row][col] = FLOOR
            if x + 1 < maze.width and not maze.has_wall(
                (x, y), Direction.EAST
            ):
                canvas[row][col + 1] = FLOOR
            if y + 1 < maze.height and not maze.has_wall(
                (x, y), Direction.SOUTH
            ):
                canvas[row + 1][col] = FLOOR
    for x, y in maze.pattern:
        canvas[2 * y + 1][2 * x + 1] = PATTERN
        if (x + 1, y) in maze.pattern:
            canvas[2 * y + 1][2 * x + 2] = PATTERN
        if (x, y + 1) in maze.pattern:
            canvas[2 * y + 2][2 * x + 1] = PATTERN
    for (xa, ya), (xb, yb) in zip(path, path[1:]):
        canvas[ya + yb + 1][xa + xb + 1] = PATH
    for x, y in path:
        canvas[2 * y + 1][2 * x + 1] = PATH
    canvas[2 * maze.entry[1] + 1][2 * maze.entry[0] + 1] = ENTRY
    canvas[2 * maze.exit[1] + 1][2 * maze.exit[0] + 1] = EXIT
    return canvas


def canvas_to_lines(
    canvas: list[list[int]], palette: dict[int, int]
) -> list[str]:
    """Colour the canvas: two canvas rows per text line (half blocks)."""
    lines: list[str] = []
    for top_index in range(0, len(canvas), 2):
        top = canvas[top_index]
        bottom = canvas[top_index + 1] if top_index + 1 < len(canvas) else None
        parts: list[str] = []
        last: tuple[int, int | None] | None = None
        for col, code in enumerate(top):
            fg = palette[code]
            bg = palette[bottom[col]] if bottom is not None else None
            if (fg, bg) != last:
                background = "\x1b[49m" if bg is None else f"\x1b[48;5;{bg}m"
                parts.append(f"\x1b[38;5;{fg}m{background}")
                last = (fg, bg)
            parts.append("▀")
        lines.append("".join(parts) + RESET)
    return lines


def _terminal_size() -> tuple[int, int]:
    """(columns, rows) of the terminal."""
    size = shutil.get_terminal_size()
    return size.columns, size.lines


@dataclass
class MenuItem:
    """One option of the menu: its text and what it does."""

    label: str
    action: Callable[[], None]


# ---------------------------------------------------------------------- #
# The interface
# ---------------------------------------------------------------------- #
class MazeUI:
    """Menu loop, colours, statistics and animations around one maze.

    Everything that touches the outside world is injected (output stream,
    input function, sleep function and terminal size) so it can be tested
    without a real terminal.

    To add an option to the menu, write a method and add one
    ``MenuItem("text", self.method)`` to ``self.menu``: the numbers are
    assigned automatically.
    """

    def __init__(
        self,
        config: Config,
        maze: MazeGenerator,
        build: Callable[[Config], MazeGenerator],
        out: TextIO | None = None,
        ask: Callable[[str], str] = input,
        sleep: Callable[[float], None] = time.sleep,
        size: Callable[[], tuple[int, int]] = _terminal_size,
    ) -> None:
        """Prepare the interface for an already generated *maze*.

        Args:
            config: the configuration the maze was built from.
            maze: the maze that is shown first (already generated).
            build: function that creates a (not yet generated) maze from
                a configuration; used every time a new maze is needed.
            out: where to write (standard output by default).
            ask: function that reads one line from the user.
            sleep: function that waits some seconds (animations).
            size: function that returns the terminal (columns, rows).
        """
        self.config = config
        self.maze = maze
        self.build = build
        self.out = out if out is not None else sys.stdout
        self.ask = ask
        self.sleep = sleep
        self.size = size
        self.show_path = True
        self.show_stats = True
        self.wall_index = 0
        self.pattern_index = 0
        self.status = f"Maze written to {config.output_file}"
        self.menu: list[MenuItem] = [
            MenuItem("New maze", self.new_maze),
            MenuItem("Show/hide path", self.toggle_path),
            MenuItem("Wall colour", self.next_wall_colour),
            MenuItem("\"42\" colour", self.next_pattern_colour),
            MenuItem("Watch generation", self.watch_generation),
            MenuItem("Watch solution", self.watch_solution),
            MenuItem("Show/hide stats", self.toggle_stats),
            MenuItem("Set seed", self.set_seed),
            MenuItem("Switch algorithm", self.next_algorithm),
            MenuItem("Perfect/braided", self.toggle_perfect),
        ]

    # -- main loop ------------------------------------------------------ #
    def run(self) -> None:
        """Clear the screen and run the menu until the user quits."""
        self._write(CLEAR_SCREEN)
        try:
            while True:
                self._draw()
                if not self._handle(self.ask("> ")):
                    break
        except (EOFError, KeyboardInterrupt):
            self._write("\n")
        finally:
            self._write(SHOW_CURSOR + RESET)

    def _handle(self, text: str) -> bool:
        """Run the chosen option. Returns False when the user quits."""
        choice = text.strip().lower()
        if choice in ("q", "quit", "exit"):
            return False
        self.status = ""
        if choice.isdigit() and 1 <= int(choice) <= len(self.menu):
            self.menu[int(choice) - 1].action()
        elif choice:
            self.status = f"Unknown option '{text.strip()}'."
        return True

    # -- menu actions --------------------------------------------------- #
    def new_maze(self) -> None:
        """Build a different maze: a new random seed, same settings."""
        self._create(replace(self.config, seed=_random_seed()), False)

    def toggle_path(self) -> None:
        """Show or hide the shortest path."""
        self.show_path = not self.show_path
        self.status = "Path shown." if self.show_path else "Path hidden."

    def next_wall_colour(self) -> None:
        """Change the colour of the walls."""
        self.wall_index = (self.wall_index + 1) % len(WALL_COLOURS)
        self.status = f"Walls: {WALL_COLOURS[self.wall_index][0]}."

    def next_pattern_colour(self) -> None:
        """Change the colour of the \"42\"."""
        self.pattern_index = (self.pattern_index + 1) % len(PATTERN_COLOURS)
        self.status = f"\"42\": {PATTERN_COLOURS[self.pattern_index][0]}."

    def toggle_stats(self) -> None:
        """Show or hide the statistics panel."""
        self.show_stats = not self.show_stats

    def watch_generation(self) -> None:
        """Replay how the current maze is carved (same seed, same maze)."""
        self._create(self.config, True)

    def watch_solution(self) -> None:
        """Draw the shortest path step by step."""
        if not self._fits():
            self.status = "Terminal too small for the animation."
            return
        cells = self.maze.solution_cells()
        every = max(1, len(cells) // SOLUTION_FRAMES)
        ends = list(range(1, len(cells), every)) + [len(cells)]
        self._write(HIDE_CURSOR)
        try:
            for end in ends:
                self._paint(self._lines(cells[:end], "Solving...", False))
                self.sleep(FRAME_DELAY)
        except KeyboardInterrupt:
            pass
        finally:
            self._write(SHOW_CURSOR)
        self.show_path = True
        self.status = f"Shortest path: {len(self.maze.solution)} steps."

    def set_seed(self) -> None:
        """Ask for a seed and build the maze it gives."""
        text = self.ask("Seed (empty to cancel): ").strip()
        if not text:
            self.status = "Cancelled."
            return
        try:
            seed = int(text)
        except ValueError:
            self.status = "The seed must be an integer."
            return
        self._create(replace(self.config, seed=seed), False)

    def next_algorithm(self) -> None:
        """Rebuild the same seed with the next algorithm, to compare."""
        names = ALGORITHM_NAMES
        current = (
            names.index(self.config.algorithm)
            if self.config.algorithm in names else -1
        )
        chosen = names[(current + 1) % len(names)]
        self._create(replace(self.config, algorithm=chosen), False)

    def toggle_perfect(self) -> None:
        """Switch between the perfect maze and the braided board.

        The same seed and algorithm carve the same perfect maze first, and
        the braided board is that maze with extra walls opened (loops, no
        dead-ends), so the two can be compared directly.
        """
        self._create(
            replace(self.config, perfect=not self.config.perfect), False
        )

    # -- creating mazes ------------------------------------------------- #
    def _create(self, config: Config, animate: bool) -> None:
        """Build and generate a maze from *config*, and write the file."""
        try:
            maze = self.build(config)
        except MazeGenerationError as err:
            self.status = f"Error: {err}"
            return
        self.config, self.maze = config, maze
        if animate and self._fits():
            self._animate_generation()
        else:
            if animate:
                self.status = "Terminal too small for the animation. "
            maze.generate()
        try:
            write_maze(config.output_file, self.maze)
        except OSError as err:
            self.status += f"Error: {err}"
            return
        mode = "perfect" if config.perfect else "braided"
        self.status += (
            f"{mode} {config.algorithm} maze, seed {config.seed}, "
            f"written to {config.output_file}."
        )

    def _animate_generation(self) -> None:
        """Show the maze being carved, a few walls per frame."""
        maze = self.maze
        cells = maze.width * maze.height - len(maze.pattern)
        every = max(1, cells // GENERATION_FRAMES)
        steps = maze.generate_steps()
        self._write(HIDE_CURSOR)
        try:
            for count, _ in enumerate(steps, start=1):
                if count % every == 0:
                    text = f"Carving... {count} walls opened"
                    self._paint(self._lines([], text, False))
                    self.sleep(FRAME_DELAY)
        except KeyboardInterrupt:
            for _ in steps:
                pass
        finally:
            self._write(SHOW_CURSOR)
        if not maze.solution:
            self.maze = self.build(self.config)
            self.maze.generate()

    # -- building the screen -------------------------------------------- #
    def _palette(self) -> dict[int, int]:
        """Colour of each kind of canvas position."""
        return {
            WALL: WALL_COLOURS[self.wall_index][1],
            PATTERN: PATTERN_COLOURS[self.pattern_index][1],
            **FIXED_COLOURS,
        }

    def _path(self) -> list[Point]:
        """Cells of the solution to draw (none if hidden)."""
        return self.maze.solution_cells() if self.show_path else []

    def _header(self) -> str:
        """Title line with the main facts about the maze."""
        mode = "perfect" if self.maze.perfect else "braided"
        return (
            f"{BOLD} A-MAZE-ING{RESET}  {self.maze.width}x"
            f"{self.maze.height} · {self.config.algorithm} · {mode}"
            f" · seed {self.config.seed}"
        )

    def _stats(self) -> list[str]:
        """Statistics panel (one line; blank while the maze is built)."""
        maze = self.maze
        if not maze.solution:
            return [""]
        return [
            f" Entry {maze.entry} · exit {maze.exit}"
            f" · path {len(maze.solution)} steps"
            f" · loops {maze.count_loops()}"
            f" · dead-ends {maze.count_dead_ends()}"
        ]

    def _menu_lines(self) -> list[str]:
        """The options, in four columns (to save lines)."""
        labels = [
            f"{number}) {item.label}"
            for number, item in enumerate(self.menu, start=1)
        ] + ["q) Quit"]
        rows = [labels[i:i + 4] for i in range(0, len(labels), 4)]
        return [
            "".join(label.ljust(20) for label in row).rstrip()
            for row in rows
        ]

    def _lines(
        self, path: Sequence[Point], status: str, with_menu: bool
    ) -> list[str]:
        """All the lines of one screen, from the title to the status."""
        lines = [self._header()]
        lines += [f"{YELLOW} Warning: {w}{RESET}" for w in self.maze.warnings]
        lines += canvas_to_lines(
            build_canvas(self.maze, path), self._palette()
        )
        if with_menu:
            if self.show_stats:
                lines += self._stats()
            lines += self._menu_lines()
        columns = self.size()[0]
        status = status[:max(0, columns - 2)]
        lines.append(f"{CYAN} {status}{RESET}" if status else "")
        return lines

    def _fits(self) -> bool:
        """True if the full screen fits in the terminal."""
        lines = self._lines(self._path(), "", True)
        columns, rows = self.size()
        width = max(len(_ANSI.sub("", line)) for line in lines)
        return width <= columns and len(lines) + 2 <= rows

    def _draw(self) -> None:
        """Draw the full screen: maze, statistics, menu and status."""
        lines = self._lines(self._path(), self.status, True)
        if not self._fits():
            columns, rows = self.size()
            lines.append(
                f"{YELLOW} Terminal too small ({columns}x{rows}): "
                f"enlarge the window.{RESET}"
            )
        self._paint(lines)

    def _paint(self, lines: list[str]) -> None:
        """Write a frame over the previous one, without flicker."""
        body = "".join(line + ERASE_LINE_END + "\n" for line in lines)
        self._write(HOME + body + ERASE_BELOW)

    def _write(self, text: str) -> None:
        """Write to the output and send it to the terminal at once."""
        self.out.write(text)
        self.out.flush()


def _random_seed() -> int:
    """A new random seed."""
    return random.randrange(2 ** 32)
