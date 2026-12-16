"""Command-line entry point for the A-Maze-ing application."""

import sys

from config import ConfigError, parse_config
from display import display_maze
from mazegen import MazeGenerationError, MazeGenerator
from output import write_maze


def run(config_path: str = "config.txt") -> int:
    """Generate, write, and display one maze using a config file."""
    try:
        config = parse_config(config_path)
        maze = MazeGenerator(
            width=config.width,
            height=config.height,
            entry=config.entry,
            exit_cell=config.exit,
            perfect=config.perfect,
            seed=config.seed,
            algorithm=config.algorithm,
        )
        maze.generate()

        for warning in maze.warnings:
            print(f"Warning: {warning}")

        write_maze(config.output_file, maze)
        print(f"Maze written to {config.output_file}")
        display_maze(maze)
        return 0
    except (ConfigError, MazeGenerationError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def main() -> int:
    config_path = sys.argv[1] if len(sys.argv) > 1 else "config.txt"
    if len(sys.argv) > 2:
        print(f"Usage: {sys.argv[0]} [config.txt]", file=sys.stderr)
        return 1
    return run(config_path)


if __name__ == "__main__":
    raise SystemExit(main())
