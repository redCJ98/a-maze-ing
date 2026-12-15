"""Terminal ASCII rendering for a generated maze."""

from mazegen import Direction, MazeGenerator


def render_maze(maze: MazeGenerator, show_solution: bool = True) -> str:
    """Return an ASCII representation of walls, entry, exit, and solution."""
    solution = set(maze.solution_cells()) if show_solution else set()
    output: list[str] = []

    for y in range(maze.height):
        top: list[str] = []
        for x in range(maze.width):
            top.append("+" + ("---" if maze.has_wall((x, y), Direction.NORTH)
                              else "   "))
        top.append("+")
        output.append("".join(top))

        row: list[str] = []
        for x in range(maze.width):
            left = "|" if maze.has_wall((x, y), Direction.WEST) else " "
            point = (x, y)
            if point == maze.entry:
                marker = " E "
            elif point == maze.exit:
                marker = " X "
            elif point in maze.pattern:
                marker = " # "
            elif point in solution:
                marker = " . "
            else:
                marker = "   "
            row.append(left + marker)
        row.append("|" if maze.has_wall((maze.width - 1, y), Direction.EAST)
                   else " ")
        output.append("".join(row))

    bottom: list[str] = []
    for x in range(maze.width):
        bottom.append("+" + ("---" if maze.has_wall((x, maze.height - 1),
                                                    Direction.SOUTH)
                             else "   "))
    bottom.append("+")
    output.append("".join(bottom))
    return "\n".join(output)


def display_maze(maze: MazeGenerator, show_solution: bool = True) -> None:
    """Print the maze to standard output."""
    print(render_maze(maze, show_solution))


def print_maze(maze: MazeGenerator, show_solution: bool = True) -> None:
    """Compatibility alias for display_maze."""
    display_maze(maze, show_solution)
