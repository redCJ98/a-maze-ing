"""Graphical interface (tkinter) for A-Maze-ing.

Run it with ``python3 gui.py [config.txt]`` or ``make gui``.

How it works
------------
The maze is drawn on a ``Canvas``, which keeps a list of *items* (lines,
rectangles, circles...). Changing a few items is cheap, so nothing is
redrawn from scratch unless it has to be:

* Every wall is a line item, kept in ``wall_items``. While the maze is
  being carved, the only thing done per step is deleting the line of the
  wall that was just opened.
* The shortest path is a single line item that grows during its animation.
* Colours are changed with ``itemconfigure`` on a *tag* ("wall",
  "pattern", "path"), which updates every item with that tag at once.
* Animations never freeze the window. A method does a little work and asks
  tkinter to call it again a few milliseconds later (``root.after``), so
  the window keeps answering to clicks and to resizing in between.
"""

try:
    import tkinter as tk
    from tkinter import colorchooser, ttk
except ImportError:
    raise SystemExit(
        "tkinter is not available. Install it first:\n"
        "  Debian/Ubuntu: sudo apt install python3-tk\n"
        "  macOS (Homebrew): brew install python-tk"
    )

import random
import sys
from collections.abc import Callable, Iterator
from dataclasses import replace

from config import Config, ConfigError, parse_config
from mazegen import ALGORITHM_NAMES, Direction, MazeGenerationError
from mazegen import MazeGenerator, Point, Step
from output import write_maze

# --- Look ---------------------------------------------------------------- #
BACKGROUND = "#0f172a"
WALL = "#60a5fa"
PATTERN = "#f472b6"
PATH = "#fbbf24"
ENTRY = "#34d399"
EXIT = "#f87171"
HEAD = "#f8fafc"
MARGIN = 16                 # free pixels around the maze

# --- Animation speed ------------------------------------------------------ #
FRAME_MS = 15               # milliseconds between frames
FRAMES_AT_SPEED_ONE = 600   # how many frames an animation takes at speed 1

# A wall of the maze: the line between two cells.
#   (x, y, "E") is the wall on the east side of cell (x, y),
#   (x, y, "S") the wall on its south side.
# The west and north walls of a cell are the east and south walls of its
# neighbour, so every wall has exactly one key. x = -1 / y = -1 are the
# outer west / north borders.
WallKey = tuple[int, int, str]


def wall_key(point: Point, side: Direction) -> WallKey:
    """The unique key of the wall on side *side* of cell *point*."""
    x, y = point
    if side == Direction.EAST:
        return x, y, "E"
    if side == Direction.SOUTH:
        return x, y, "S"
    if side == Direction.WEST:
        return x - 1, y, "E"
    return x, y - 1, "S"


class MazeApp:
    """The window: a canvas with the maze and a panel of controls."""

    def __init__(
        self,
        root: tk.Tk,
        config: Config,
        maze: MazeGenerator,
        build: Callable[[Config], MazeGenerator],
    ) -> None:
        """Create the window for an already generated *maze*.

        Args:
            root: the tkinter main window.
            config: the configuration the maze was built from.
            maze: the maze shown first (already generated).
            build: function that creates a (not yet generated) maze from
                a configuration; used every time a new maze is needed.
        """
        self.root = root
        self.config = config
        self.maze = maze
        self.build = build
        self.wall_colour = WALL
        self.pattern_colour = PATTERN
        # Canvas items.
        self.wall_items: dict[WallKey, int] = {}
        self.head_item: int | None = None
        self.path_item: int | None = None
        # Geometry of the drawing (computed from the canvas size).
        self.cell = 1.0
        self.origin = (0.0, 0.0)
        # Animation state.
        self._job: str | None = None
        self._steps: Iterator[Step] | None = None
        self._per_tick = 1
        self._path_cells: list[Point] = []
        self._path_end = 0
        self._path_animating = False
        self._resize_job: str | None = None
        # Variables tied to widgets.
        self.show_path = tk.BooleanVar(root, True)
        self.perfect_var = tk.BooleanVar(root, config.perfect)
        self.algorithm_var = tk.StringVar(root, config.algorithm)
        self.seed_var = tk.StringVar(root, str(config.seed))
        self.speed = tk.IntVar(root, 5)
        self.stats = tk.StringVar(root)       # statistics line
        self.status = tk.StringVar(
            root, f"Maze written to {config.output_file}"
        )
        self._build_widgets()
        self._update_stats()
        self.root.update_idletasks()
        # The window must never be smaller than the control panel (or the
        # last controls would be cut off) nor than the statistics line.
        bars = (
            self.stats_bar.winfo_reqheight()
            + self.status_bar.winfo_reqheight()
        )
        self.root.minsize(820, self.panel.winfo_reqheight() + bars)
        self.redraw()

    # ------------------------------------------------------------------ #
    # Window
    # ------------------------------------------------------------------ #
    def _build_widgets(self) -> None:
        """Create the canvas, the control panel and the status bar."""
        root = self.root
        root.title("A-Maze-ing")
        style = ttk.Style(root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            root, width=780, height=620, bg=BACKGROUND, highlightthickness=0
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", self._on_resize)

        panel = self.panel = ttk.Frame(root, padding=10)
        panel.grid(row=0, column=1, sticky="ns")
        self._maze_controls(panel)
        self._look_controls(panel)
        self._animation_controls(panel)
        # Two lines under everything: the statistics and the last message.
        self.stats_bar = ttk.Label(
            root, textvariable=self.stats, anchor="w", padding=(8, 4, 8, 0)
        )
        self.stats_bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.status_bar = ttk.Label(
            root, textvariable=self.status, anchor="w", padding=(8, 2, 8, 4)
        )
        self.status_bar.grid(row=2, column=0, columnspan=2, sticky="ew")

        root.bind("<Key>", self._on_key)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def _maze_controls(self, panel: ttk.Frame) -> None:
        """Controls that build a different maze."""
        box = ttk.LabelFrame(panel, text="Maze", padding=6)
        box.pack(fill="x", pady=(0, 8))
        ttk.Button(box, text="New maze  (N)", command=self.new_maze).pack(
            fill="x"
        )
        ttk.Label(box, text="Algorithm").pack(anchor="w", pady=(8, 0))
        combo = ttk.Combobox(
            box, state="readonly", values=ALGORITHM_NAMES,
            textvariable=self.algorithm_var,
        )
        combo.pack(fill="x")
        combo.bind("<<ComboboxSelected>>", lambda _event: self.on_algorithm())
        ttk.Checkbutton(
            box, text="Perfect maze", variable=self.perfect_var,
            command=self.on_mode,
        ).pack(anchor="w", pady=(8, 0))
        ttk.Label(box, text="Seed").pack(anchor="w", pady=(8, 0))
        row = ttk.Frame(box)
        row.pack(fill="x")
        entry = ttk.Entry(row, textvariable=self.seed_var, width=12)
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda _event: self.set_seed())
        ttk.Button(row, text="Set", width=5, command=self.set_seed).pack(
            side="left", padx=(4, 0)
        )

    def _look_controls(self, panel: ttk.Frame) -> None:
        """Controls that change how the maze looks."""
        box = ttk.LabelFrame(panel, text="Appearance", padding=6)
        box.pack(fill="x", pady=(0, 8))
        ttk.Checkbutton(
            box, text="Show path  (P)", variable=self.show_path,
            command=self.toggle_path,
        ).pack(anchor="w")
        ttk.Button(
            box, text="Wall colour...", command=self.choose_wall_colour
        ).pack(fill="x", pady=(8, 0))
        ttk.Button(
            box, text="\"42\" colour...", command=self.choose_pattern_colour
        ).pack(fill="x", pady=(4, 0))

    def _animation_controls(self, panel: ttk.Frame) -> None:
        """Controls for the two animations and their speed."""
        box = ttk.LabelFrame(panel, text="Animation", padding=6)
        box.pack(fill="x", pady=(0, 8))
        ttk.Button(
            box, text="Watch generation  (G)", command=self.watch_generation
        ).pack(fill="x")
        ttk.Button(
            box, text="Watch solution  (S)", command=self.watch_solution
        ).pack(fill="x", pady=(4, 0))
        ttk.Label(box, text="Speed").pack(anchor="w", pady=(8, 0))
        tk.Scale(
            box, from_=1, to=10, orient="horizontal", variable=self.speed
        ).pack(fill="x")

    def _on_key(self, event: "tk.Event[tk.Misc]") -> None:
        """Keyboard shortcuts (ignored while typing in a text box)."""
        if isinstance(event.widget, (tk.Entry, ttk.Entry)):
            return
        key = event.keysym.lower()
        if key == "n":
            self.new_maze()
        elif key == "p":
            self.show_path.set(not self.show_path.get())
            self.toggle_path()
        elif key == "g":
            self.watch_generation()
        elif key == "s":
            self.watch_solution()
        elif key in ("q", "escape"):
            self.close()

    def _on_resize(self, event: "tk.Event[tk.Misc]") -> None:
        """Redraw when the window changes size (once it stops changing)."""
        if self._resize_job is not None:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(60, self._resized)

    def _resized(self) -> None:
        self._resize_job = None
        self.redraw()

    def close(self) -> None:
        """Close the window, stopping any animation first."""
        for job in (self._job, self._resize_job):
            if job is not None:
                self.root.after_cancel(job)
        self._job = self._resize_job = None
        self.root.destroy()

    # ------------------------------------------------------------------ #
    # Drawing
    # ------------------------------------------------------------------ #
    def _layout(self) -> None:
        """Compute the cell size and centre the maze in the canvas."""
        width = max(self.canvas.winfo_width(), 50)
        height = max(self.canvas.winfo_height(), 50)
        cell = min(
            (width - 2 * MARGIN) / self.maze.width,
            (height - 2 * MARGIN) / self.maze.height,
        )
        self.cell = max(cell, 1.0)
        self.origin = (
            (width - self.cell * self.maze.width) / 2,
            (height - self.cell * self.maze.height) / 2,
        )

    def _centre(self, point: Point) -> tuple[float, float]:
        """Pixel coordinates of the centre of a cell."""
        return (
            self.origin[0] + (point[0] + 0.5) * self.cell,
            self.origin[1] + (point[1] + 0.5) * self.cell,
        )

    def redraw(self) -> None:
        """Draw everything again from the current state of the maze."""
        self._layout()
        canvas = self.canvas
        canvas.delete("all")
        self.wall_items = {}
        self.head_item = self.path_item = None
        size, (ox, oy) = self.cell, self.origin
        for x, y in self.maze.pattern:
            canvas.create_rectangle(
                ox + x * size, oy + y * size,
                ox + (x + 1) * size, oy + (y + 1) * size,
                fill=self.pattern_colour, outline="", tags="pattern",
            )
        self._draw_walls()
        self._draw_path(self._visible_path())
        radius = self.cell * 0.36
        ends = ((self.maze.entry, ENTRY), (self.maze.exit, EXIT))
        for point, colour in ends:
            cx, cy = self._centre(point)
            canvas.create_oval(
                cx - radius, cy - radius, cx + radius, cy + radius,
                fill=colour, outline="", tags="end",
            )

    def _wall_keys(self) -> Iterator[WallKey]:
        """Every wall of the maze, including the outer borders."""
        for y in range(self.maze.height):
            for x in range(-1, self.maze.width):
                yield x, y, "E"
        for x in range(self.maze.width):
            for y in range(-1, self.maze.height):
                yield x, y, "S"

    def _is_closed(self, key: WallKey) -> bool:
        """True if that wall is closed (all closed before generation)."""
        x, y, kind = key
        if not self.maze.grid:
            return True
        if kind == "E":
            return x < 0 or self.maze.has_wall((x, y), Direction.EAST)
        return y < 0 or self.maze.has_wall((x, y), Direction.SOUTH)

    def _draw_walls(self) -> None:
        """Draw a line for every closed wall."""
        size, (ox, oy) = self.cell, self.origin
        thickness = max(1.0, size * 0.14)
        for key in self._wall_keys():
            if not self._is_closed(key):
                continue
            x, y, kind = key
            if kind == "E":
                x1, y1 = ox + (x + 1) * size, oy + y * size
                x2, y2 = x1, y1 + size
            else:
                x1, y1 = ox + x * size, oy + (y + 1) * size
                x2, y2 = x1 + size, y1
            self.wall_items[key] = self.canvas.create_line(
                x1, y1, x2, y2, fill=self.wall_colour, width=thickness,
                capstyle=tk.PROJECTING, tags="wall",
            )

    def _visible_path(self) -> list[Point]:
        """The cells of the path that must be on screen right now."""
        if self._path_animating:
            return self._path_cells[:self._path_end]
        if self.show_path.get() and self.maze.solution:
            return self.maze.solution_cells()
        return []

    def _draw_path(self, cells: list[Point]) -> None:
        """Create or update the line that follows the path."""
        if len(cells) < 2:
            if self.path_item is not None:
                self.canvas.delete(self.path_item)
                self.path_item = None
            return
        coords = [value for cell in cells for value in self._centre(cell)]
        if self.path_item is None:
            self.path_item = self.canvas.create_line(
                *coords, fill=PATH, width=max(2.0, self.cell * 0.3),
                capstyle=tk.ROUND, joinstyle=tk.ROUND, tags="path",
            )
            self.canvas.tag_raise("end")   # entry and exit stay on top
        else:
            self.canvas.coords(self.path_item, *coords)

    def _open_wall_item(self, step: Step) -> None:
        """A wall was opened while carving: remove its line."""
        point, side = step
        item = self.wall_items.pop(wall_key(point, side), None)
        if item is not None:
            self.canvas.delete(item)
        # A small square marks the cell the carving just reached.
        size, (ox, oy) = self.cell, self.origin
        x, y = point[0] + side.step[0], point[1] + side.step[1]
        inset = size * 0.3
        coords = (
            ox + x * size + inset, oy + y * size + inset,
            ox + (x + 1) * size - inset, oy + (y + 1) * size - inset,
        )
        if self.head_item is None:
            self.head_item = self.canvas.create_rectangle(
                *coords, fill=HEAD, outline="", tags="head"
            )
        else:
            self.canvas.coords(self.head_item, *coords)

    # ------------------------------------------------------------------ #
    # Actions
    # ------------------------------------------------------------------ #
    def new_maze(self) -> None:
        """Build a different maze: a new random seed, same settings."""
        self._create(replace(self.config, seed=_random_seed()), False)

    def on_algorithm(self) -> None:
        """The algorithm was changed: same seed, to compare them."""
        name = self.algorithm_var.get()
        self._create(replace(self.config, algorithm=name), False)

    def on_mode(self) -> None:
        """Switch between the perfect maze and the braided board."""
        perfect = self.perfect_var.get()
        self._create(replace(self.config, perfect=perfect), False)

    def set_seed(self) -> None:
        """Build the maze that the typed seed gives."""
        try:
            seed = int(self.seed_var.get().strip())
        except ValueError:
            self.status.set("The seed must be an integer.")
            self._sync_controls()
            return
        self._create(replace(self.config, seed=seed), False)

    def toggle_path(self) -> None:
        """Show or hide the shortest path."""
        self._finish_animation()
        self._draw_path(self._visible_path())

    def choose_wall_colour(self) -> None:
        """Pick the colour of the walls."""
        colour = self._ask_colour("Wall colour", self.wall_colour)
        if colour is not None:
            self.wall_colour = colour
            self.canvas.itemconfigure("wall", fill=colour)

    def choose_pattern_colour(self) -> None:
        """Pick the colour of the \"42\"."""
        colour = self._ask_colour("\"42\" colour", self.pattern_colour)
        if colour is not None:
            self.pattern_colour = colour
            self.canvas.itemconfigure("pattern", fill=colour)

    def _ask_colour(self, title: str, current: str) -> str | None:
        """Open the colour picker; None if it was cancelled."""
        return colorchooser.askcolor(
            color=current, title=title, parent=self.root
        )[1]

    def watch_generation(self) -> None:
        """Replay how the current maze is carved (same seed, same maze)."""
        self._create(self.config, True)

    def watch_solution(self) -> None:
        """Draw the shortest path step by step."""
        self._finish_animation()
        self.show_path.set(True)
        self._path_cells = self.maze.solution_cells()
        self._path_end = 1
        self._path_animating = True
        self._per_tick = self._steps_per_tick(len(self._path_cells))
        self.redraw()
        self.status.set("Solving...")
        self._job = self.root.after(FRAME_MS, self._tick_solution)

    # ------------------------------------------------------------------ #
    # Creating mazes and animations
    # ------------------------------------------------------------------ #
    def _create(self, config: Config, animate: bool) -> None:
        """Build a maze from *config*, with or without animation."""
        self._finish_animation()
        try:
            maze = self.build(config)
        except MazeGenerationError as err:
            self.status.set(f"Error: {err}")
            self._sync_controls()
            return
        self.config, self.maze = config, maze
        self._sync_controls()
        if animate:
            self._start_generation()
        else:
            maze.generate()
            self._finalize()

    def _finalize(self) -> None:
        """The maze is complete: draw it, show its data, write the file."""
        self.redraw()
        self._update_stats()
        mode = "perfect" if self.config.perfect else "braided"
        try:
            write_maze(self.config.output_file, self.maze)
        except OSError as err:
            self.status.set(f"Error: {err}")
            return
        self.status.set(
            f"{mode} {self.config.algorithm} maze, seed {self.config.seed}, "
            f"written to {self.config.output_file}."
        )

    def _steps_per_tick(self, total: int) -> int:
        """How many steps to do per frame, so the speed slider is honoured."""
        frames = max(10, round(FRAMES_AT_SPEED_ONE / self.speed.get()))
        return max(1, -(-total // frames))

    def _start_generation(self) -> None:
        """Begin carving the maze a few walls per frame."""
        maze = self.maze
        cells = maze.width * maze.height - len(maze.pattern)
        self._steps = maze.generate_steps()
        self._per_tick = self._steps_per_tick(cells)
        self.redraw()                 # the grid is still empty: all closed
        self._update_stats()
        self.status.set("Carving the maze...")
        self._job = self.root.after(FRAME_MS, self._tick_generation)

    def _tick_generation(self) -> None:
        """One frame of the generation animation."""
        self._job = None
        steps = self._steps
        if steps is None:
            return
        for _ in range(self._per_tick):
            step = next(steps, None)
            if step is None:
                self._steps = None
                self._finalize()
                return
            self._open_wall_item(step)
        self._job = self.root.after(FRAME_MS, self._tick_generation)

    def _tick_solution(self) -> None:
        """One frame of the solution animation."""
        self._job = None
        self._path_end = min(
            len(self._path_cells), self._path_end + self._per_tick
        )
        self._draw_path(self._path_cells[:self._path_end])
        if self._path_end < len(self._path_cells):
            self._job = self.root.after(FRAME_MS, self._tick_solution)
            return
        self._path_animating = False
        self.status.set(f"Shortest path: {len(self.maze.solution)} steps.")

    def _finish_animation(self) -> None:
        """Stop any animation, leaving the maze complete.

        A generation that is cut is finished at once (without drawing
        it), so there is never a half-built maze.
        """
        if self._job is not None:
            self.root.after_cancel(self._job)
            self._job = None
        steps, self._steps = self._steps, None
        if steps is not None:
            for _ in steps:
                pass
            self._finalize()
        if self._path_animating:
            self._path_animating = False
            self.redraw()

    # ------------------------------------------------------------------ #
    # Information shown in the panel
    # ------------------------------------------------------------------ #
    def _sync_controls(self) -> None:
        """Make the widgets show the current configuration."""
        self.algorithm_var.set(self.config.algorithm)
        self.perfect_var.set(self.config.perfect)
        self.seed_var.set("" if self.config.seed is None
                          else str(self.config.seed))

    def _update_stats(self) -> None:
        """Fill the statistics line (it is shorter while carving)."""
        maze = self.maze
        mode = "perfect" if maze.perfect else "braided"
        parts = [
            f"{maze.width}x{maze.height}",
            self.config.algorithm,
            mode,
            f"seed {self.config.seed}",
            f"{maze.entry} \u2192 {maze.exit}",
        ]
        if maze.solution:
            parts += [
                f"path {len(maze.solution)} steps",
                f"loops {maze.count_loops()}",
                f"dead-ends {maze.count_dead_ends()}",
            ]
        parts += [f"WARNING: {warning}" for warning in maze.warnings]
        self.stats.set(" \u00b7 ".join(parts))


def _random_seed() -> int:
    """A new random seed."""
    return random.randrange(2 ** 32)


def main(argv: list[str]) -> int:
    """Open the window for the maze that a config file describes."""
    from a_maze_ing import build_maze   # (it also builds the terminal UI)

    if len(argv) > 2:
        print(f"Usage: {argv[0]} [config.txt]", file=sys.stderr)
        return 1
    try:
        config = parse_config(argv[1] if len(argv) > 1 else "config.txt")
        if config.seed is None:
            config = replace(config, seed=_random_seed())
        maze = build_maze(config)
        maze.generate()
        write_maze(config.output_file, maze)
        root = tk.Tk()
    except (ConfigError, MazeGenerationError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except tk.TclError as exc:
        print(f"Error: cannot open a window ({exc}).", file=sys.stderr)
        return 1
    MazeApp(root, config, maze, build_maze)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
