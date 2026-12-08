"""Búsqueda del camino más corto entre dos celdas (BFS)."""

from __future__ import annotations

from collections import deque
from typing import Deque, Dict, List, Optional

from .directions import DIRECTIONS, Direction, Point


def shortest_path(grid: List[List[int]], start: Point, goal: Point) -> str:
    """Camino más corto de *start* a *goal* como cadena de N/E/S/W.

    Recorre el laberinto en anchura (BFS): la primera vez que llega a
    *goal* ha usado el menor número de pasos posible. Devuelve una cadena
    vacía si no hay camino.
    """
    height = len(grid)
    width = len(grid[0]) if grid else 0
    # Para cada celda visitada guardamos de dónde venimos y con qué paso.
    came_from: Dict[Point, Optional[tuple[Point, Direction]]] = {start: None}
    queue: Deque[Point] = deque([start])
    while queue:
        x, y = queue.popleft()
        if (x, y) == goal:
            break
        for side in DIRECTIONS:
            nx, ny = x + side.step[0], y + side.step[1]
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            if grid[y][x] & side or (nx, ny) in came_from:
                continue  # pared cerrada o celda ya visitada
            came_from[(nx, ny)] = ((x, y), side)
            queue.append((nx, ny))
    if goal not in came_from:
        return ""
    # Reconstruimos el camino hacia atrás, de la meta al inicio.
    letters: List[str] = []
    current: Point = goal
    while True:
        link = came_from[current]
        if link is None:
            break
        current, side = link
        letters.append(side.letter)
    return "".join(reversed(letters))


def path_to_cells(start: Point, path: str) -> List[Point]:
    """Convierte una ruta "NESW..." en la lista de celdas que atraviesa.

    Útil para que el visualizador pinte la solución. Incluye la celda
    inicial y la final.
    """
    by_letter = {side.letter: side for side in DIRECTIONS}
    cells: List[Point] = [start]
    x, y = start
    for letter in path:
        dx, dy = by_letter[letter].step
        x, y = x + dx, y + dy
        cells.append((x, y))
    return cells
