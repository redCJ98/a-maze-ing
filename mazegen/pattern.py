"""El patrón "42" formado por celdas completamente cerradas.

Cada cifra se dibuja en una cuadrícula de 3 columnas x 5 filas.
Entre el 4 y el 2 hay una columna vacía, así que el dibujo total mide
7 x 5 celdas. Se coloca centrado en el laberinto.
"""

from __future__ import annotations

from typing import Set

from .directions import Point

PATTERN_WIDTH = 7
PATTERN_HEIGHT = 5

# Se exige 1 celda libre alrededor del dibujo para que nunca corte el
# laberinto en dos trozos desconectados.
MIN_WIDTH = PATTERN_WIDTH + 2    # 9
MIN_HEIGHT = PATTERN_HEIGHT + 2  # 7

# Coordenadas locales (columna, fila) de las celdas cerradas.
#   4:  X.X      2:  XXX
#       X.X          ..X
#       XXX          XXX
#       ..X          X..
#       ..X          XXX
_FOUR = (
    (0, 0), (2, 0),
    (0, 1), (2, 1),
    (0, 2), (1, 2), (2, 2),
    (2, 3),
    (2, 4),
)
_TWO = (
    (4, 0), (5, 0), (6, 0),
    (6, 1),
    (4, 2), (5, 2), (6, 2),
    (4, 3),
    (4, 4), (5, 4), (6, 4),
)


def pattern_fits(width: int, height: int) -> bool:
    """Indica si el laberinto es lo bastante grande para dibujar el 42."""
    return width >= MIN_WIDTH and height >= MIN_HEIGHT


def pattern_cells(width: int, height: int) -> Set[Point]:
    """Celdas (x, y) que forman el 42; conjunto vacío si no cabe."""
    if not pattern_fits(width, height):
        return set()
    # Esquina superior izquierda del dibujo para dejarlo centrado.
    origin_x = (width - PATTERN_WIDTH) // 2
    origin_y = (height - PATTERN_HEIGHT) // 2
    return {(origin_x + col, origin_y + row) for col, row in _FOUR + _TWO}
