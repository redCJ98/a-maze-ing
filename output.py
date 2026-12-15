"""Writing maze output files."""

from pathlib import Path

from mazegen import MazeGenerator


def write_maze(path: str | Path, maze: MazeGenerator) -> None:
    """Write the hexadecimal grid and metadata in the documented format."""
    output_path = Path(path)
    lines = maze.to_hex_lines()
    lines.extend([
        "",
        f"{maze.entry[0]},{maze.entry[1]}",
        f"{maze.exit[0]},{maze.exit[1]}",
        maze.solution,
    ])
    try:
        output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as err:
        raise OSError(f"Cannot write output file '{output_path}': {err}")


def write_output(path: str | Path, maze: MazeGenerator) -> None:
    """Compatibility alias for write_maze."""
    write_maze(path, maze)
