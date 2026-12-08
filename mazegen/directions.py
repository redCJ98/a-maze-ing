"""Direcciones de las paredes y su geometría.

Este módulo es la "base" del paquete: define qué bit del dígito
hexadecimal corresponde a cada pared y cómo moverse a la celda vecina.
No depende de ningún otro módulo del paquete.
"""

from __future__ import annotations

from enum import IntFlag
from typing import Dict, Tuple

# Una posición en el laberinto: (x, y). x = columna, y = fila.
# El origen (0, 0) es la esquina superior izquierda y la y crece hacia abajo.
Point = Tuple[int, int]


class Direction(IntFlag):
    """Una pared de la celda. El valor entero es el bit del fichero."""

    NORTH = 1   # bit 0
    EAST = 2    # bit 1
    SOUTH = 4   # bit 2
    WEST = 8    # bit 3

    @property
    def opposite(self) -> "Direction":
        """La misma pared vista desde la celda vecina."""
        return _OPPOSITE[self]

    @property
    def step(self) -> Point:
        """Desplazamiento (dx, dy) hacia la celda vecina."""
        return _STEP[self]

    @property
    def letter(self) -> str:
        """Letra usada en la ruta de la solución: N, E, S o W."""
        return _LETTER[self]


_OPPOSITE: Dict[Direction, Direction] = {
    Direction.NORTH: Direction.SOUTH,
    Direction.SOUTH: Direction.NORTH,
    Direction.EAST: Direction.WEST,
    Direction.WEST: Direction.EAST,
}

_STEP: Dict[Direction, Point] = {
    Direction.NORTH: (0, -1),
    Direction.EAST: (1, 0),
    Direction.SOUTH: (0, 1),
    Direction.WEST: (-1, 0),
}

_LETTER: Dict[Direction, str] = {
    Direction.NORTH: "N",
    Direction.EAST: "E",
    Direction.SOUTH: "S",
    Direction.WEST: "W",
}

# Tupla fija con las 4 direcciones: más segura que iterar el IntFlag,
# cuyo comportamiento cambia entre versiones de Python.
DIRECTIONS: Tuple[Direction, ...] = (
    Direction.NORTH,
    Direction.EAST,
    Direction.SOUTH,
    Direction.WEST,
)

# Celda con las cuatro paredes cerradas (0xF).
ALL_WALLS: int = int(
    Direction.NORTH | Direction.EAST | Direction.SOUTH | Direction.WEST
)
