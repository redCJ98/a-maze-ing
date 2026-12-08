"""Shortest path search between two cells (BFS)."""

from collections import deque

from .directions import DIRECTIONS, Direction, Point


def shortest_path(grid: list[list[int]], start: Point, goal: Point) -> str:
    """Shortest path from *start* to *goal* as a string of N/E/S/W.

    It walks the maze breadth-first (BFS): the first time it reaches
    *goal* it has used the fewest possible steps. Returns an empty
    string if there is no path.
    """
    height = len(grid)
    width = len(grid[0]) if grid else 0
    # For every visited cell we store where we came from and which step.
    came_from: dict[Point, tuple[Point, Direction] | None] = {start: None}
    queue: deque[Point] = deque([start])
    while queue:
        x, y = queue.popleft()
        if (x, y) == goal:
            break
        for side in DIRECTIONS:
            nx, ny = x + side.step[0], y + side.step[1]
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            if grid[y][x] & side or (nx, ny) in came_from:
                continue  # closed wall or cell already visited
            came_from[(nx, ny)] = ((x, y), side)
            queue.append((nx, ny))
    if goal not in came_from:
        return ""
    # Rebuild the path backwards, from the goal to the start.
    letters: list[str] = []
    current: Point = goal
    while True:
        link = came_from[current]
        if link is None:
            break
        current, side = link
        letters.append(side.letter)
    return "".join(reversed(letters))


def path_to_cells(start: Point, path: str) -> list[Point]:
    """Convert a "NESW..." path into the list of cells it goes through.

    Handy for the display to draw the solution. Includes the first and
    the last cell.
    """
    by_letter = {side.letter: side for side in DIRECTIONS}
    cells: list[Point] = [start]
    x, y = start
    for letter in path:
        dx, dy = by_letter[letter].step
        x, y = x + dx, y + dy
        cells.append((x, y))
    return cells
