"""La clase MazeGenerator: genera el laberinto y expone su estructura."""

from __future__ import annotations

import random
from typing import List, Optional, Set

from .directions import ALL_WALLS, DIRECTIONS, Direction, Point
from .pattern import MIN_HEIGHT, MIN_WIDTH, pattern_cells, pattern_fits
from .solver import path_to_cells, shortest_path


class MazeGenerationError(ValueError):
    """Parámetros inválidos o laberinto imposible de generar."""


class MazeGenerator:
    """Genera un laberinto aleatorio y reproducible.

    Dos modos, según ``perfect``:

    * ``perfect=True``: un único camino entre dos celdas cualesquiera
      (árbol de expansión, sin bucles).
    * ``perfect=False``: tablero tipo Pac-Man. Se parte de uno perfecto y
      se eliminan los callejones sin salida abriendo paredes, lo que crea
      bucles (rutas alternativas) sin generar zonas abiertas de 3x3.

    Ejemplo básico::

        gen = MazeGenerator(20, 15, entry=(0, 0), exit_cell=(19, 14),
                            perfect=True, seed=42)
        gen.generate()
        print("\\n".join(gen.to_hex_lines()))
        print(gen.solution)   # p. ej. "SSEENN..."

    Atributos públicos tras ``generate()``:

    * ``grid[y][x]``: entero de 4 bits por celda (bit a 1 = pared cerrada;
      N=1, E=2, S=4, W=8).
    * ``solution``: camino más corto entrada -> salida ("NESW").
    * ``pattern``: conjunto de celdas (x, y) del dibujo "42".
    * ``warnings``: avisos (p. ej. el 42 se omitió por tamaño).
    """

    def __init__(
        self,
        width: int,
        height: int,
        entry: Point = (0, 0),
        exit_cell: Optional[Point] = None,
        perfect: bool = True,
        seed: Optional[int] = None,
    ) -> None:
        """Valida los parámetros y prepara el generador (no genera aún).

        Args:
            width: número de columnas (celdas).
            height: número de filas.
            entry: coordenadas (x, y) de la entrada.
            exit_cell: coordenadas (x, y) de la salida; por defecto la
                esquina inferior derecha.
            perfect: True para un laberinto perfecto.
            seed: semilla; la misma semilla da la misma secuencia de
                laberintos. Con None se usa una semilla aleatoria.

        Raises:
            MazeGenerationError: si algún parámetro no es válido.
        """
        self._check_size(width, height)
        self.width = width
        self.height = height
        self.entry: Point = entry
        self.exit: Point = (
            exit_cell if exit_cell is not None else (width - 1, height - 1)
        )
        self.perfect = perfect
        self.seed = seed
        # Un único generador aleatorio por objeto: llamar varias veces a
        # generate() da laberintos distintos pero reproducibles.
        self._rng = random.Random(seed)
        self.warnings: List[str] = []
        self.pattern: Set[Point] = pattern_cells(width, height)
        if not pattern_fits(width, height):
            self.warnings.append(
                f"The '42' pattern was omitted: the maze is too small "
                f"(minimum {MIN_WIDTH}x{MIN_HEIGHT})."
            )
        self._check_endpoints()
        self.grid: List[List[int]] = []
        self.solution: str = ""

    # ------------------------------------------------------------------ #
    # Validación
    # ------------------------------------------------------------------ #
    @staticmethod
    def _check_size(width: object, height: object) -> None:
        """Comprueba que el tamaño son enteros positivos."""
        for name, value in (("width", width), ("height", height)):
            if not isinstance(value, int) or isinstance(value, bool):
                raise MazeGenerationError(f"{name} must be an integer.")
            if value < 2:
                raise MazeGenerationError(f"{name} must be at least 2.")

    def _check_endpoints(self) -> None:
        """Entrada y salida: dentro, distintas y fuera del dibujo 42."""
        for name, point in (("entry", self.entry), ("exit", self.exit)):
            if not self._inside(point):
                raise MazeGenerationError(
                    f"{name} {point} is outside the maze "
                    f"({self.width}x{self.height})."
                )
            if point in self.pattern:
                raise MazeGenerationError(
                    f"{name} {point} falls on the '42' pattern."
                )
        if self.entry == self.exit:
            raise MazeGenerationError("entry and exit must be different.")

    # ------------------------------------------------------------------ #
    # API pública
    # ------------------------------------------------------------------ #
    def generate(self) -> None:
        """Genera un laberinto nuevo y calcula su solución."""
        # 1. Todo cerrado: cada celda con sus 4 paredes (0xF).
        self.grid = [
            [ALL_WALLS] * self.width for _ in range(self.height)
        ]
        # 2. Abrimos pasillos formando un laberinto perfecto.
        self._carve_perfect()
        # 3. Si no es perfecto, lo convertimos en tablero con bucles.
        if not self.perfect:
            self._braid()
        # 4. Camino más corto de la entrada a la salida.
        self.solution = shortest_path(self.grid, self.entry, self.exit)

    def to_hex_lines(self) -> List[str]:
        """Una cadena hexadecimal por fila, lista para el fichero de salida."""
        return ["".join(f"{cell:X}" for cell in row) for row in self.grid]

    def solution_cells(self) -> List[Point]:
        """Celdas (x, y) de la solución, de la entrada a la salida."""
        return path_to_cells(self.entry, self.solution)

    def has_wall(self, point: Point, side: Direction) -> bool:
        """True si la celda *point* tiene cerrada la pared *side*."""
        x, y = point
        return bool(self.grid[y][x] & side)

    def count_dead_ends(self) -> int:
        """Callejones "reales": una sola salida y alguna pared abrible.

        Los callejones encerrados entre el 42 y el borde no se cuentan:
        no se pueden arreglar y el subject los tolera.
        """
        return sum(
            1 for p in self._cells()
            if self._is_dead_end(p) and self._openable_sides(p)
        )

    def count_loops(self) -> int:
        """Rutas independientes: aristas - nodos + 1 (0 = perfecto)."""
        nodes = self.width * self.height - len(self.pattern)
        edges = 0
        for x, y in self._cells():
            # Contamos sólo Este y Sur para no contar cada pasillo dos veces.
            for side in (Direction.EAST, Direction.SOUTH):
                if self._inside((x + side.step[0], y + side.step[1])):
                    edges += not self.grid[y][x] & side
        return edges - nodes + 1

    # ------------------------------------------------------------------ #
    # Utilidades internas de la rejilla
    # ------------------------------------------------------------------ #
    def _inside(self, point: Point) -> bool:
        """True si *point* está dentro de los límites del laberinto."""
        return 0 <= point[0] < self.width and 0 <= point[1] < self.height

    def _cells(self) -> List[Point]:
        """Todas las celdas (x, y), fila a fila."""
        return [(x, y) for y in range(self.height) for x in range(self.width)]

    def _neighbour(self, point: Point, side: Direction) -> Point:
        """Celda vecina de *point* en la dirección *side*."""
        return point[0] + side.step[0], point[1] + side.step[1]

    def _open_wall(self, point: Point, side: Direction) -> None:
        """Abre la pared entre *point* y su vecina, en AMBAS celdas.

        Es la única forma de modificar paredes: así los datos siempre
        son coherentes (la pared compartida se codifica igual en las dos).
        """
        nx, ny = self._neighbour(point, side)
        self.grid[point[1]][point[0]] &= ~int(side)
        self.grid[ny][nx] &= ~int(side.opposite)

    def _close_wall(self, point: Point, side: Direction) -> None:
        """Cierra la pared entre *point* y su vecina (en ambas celdas)."""
        nx, ny = self._neighbour(point, side)
        self.grid[point[1]][point[0]] |= int(side)
        self.grid[ny][nx] |= int(side.opposite)

    def _openable_sides(self, point: Point) -> List[Direction]:
        """Paredes cerradas de *point* que dan a una celda normal.

        Se excluyen el borde exterior y las celdas del 42.
        """
        return [
            side for side in DIRECTIONS
            if self.grid[point[1]][point[0]] & side
            and self._inside(self._neighbour(point, side))
            and self._neighbour(point, side) not in self.pattern
        ]

    def _is_dead_end(self, point: Point) -> bool:
        """True si la celda tiene exactamente una pared abierta."""
        if point in self.pattern:
            return False
        closed = bin(self.grid[point[1]][point[0]]).count("1")
        return closed == 3

    # ------------------------------------------------------------------ #
    # Paso 2: laberinto perfecto (backtracker recursivo, versión iterativa)
    # ------------------------------------------------------------------ #
    def _carve_perfect(self) -> None:
        """Abre pasillos con una búsqueda en profundidad aleatoria.

        Desde la entrada, avanza a una vecina aún no visitada abriendo la
        pared que las separa; si no quedan vecinas, retrocede. Cada celda
        se visita una sola vez, así que el resultado es un árbol de
        expansión: sin bucles y con pasillos largos y sinuosos. Se usa una
        pila en vez de recursión para no tropezar con el límite de
        recursión de Python en laberintos grandes.
        """
        # Las celdas del 42 cuentan como "ya visitadas": nunca se abren.
        visited: Set[Point] = set(self.pattern)
        visited.add(self.entry)
        stack: List[Point] = [self.entry]
        while stack:
            current = stack[-1]
            options = [
                side for side in DIRECTIONS
                if self._inside(self._neighbour(current, side))
                and self._neighbour(current, side) not in visited
            ]
            if not options:
                stack.pop()  # callejón: retrocedemos
                continue
            side = self._rng.choice(options)
            nxt = self._neighbour(current, side)
            self._open_wall(current, side)
            visited.add(nxt)
            stack.append(nxt)

    # ------------------------------------------------------------------ #
    # Paso 3: tablero con bucles (modo no perfecto)
    # ------------------------------------------------------------------ #
    def _braid(self) -> None:
        """Elimina callejones sin salida abriendo una pared en cada uno.

        Al abrir una pared en un callejón se conecta con otra zona, lo
        que crea un bucle. Si se hace con todos, no queda ninguno (el
        bonus "sin callejones") y hay muchas rutas alternativas.
        """
        dead_ends = [p for p in self._cells() if self._is_dead_end(p)]
        self._rng.shuffle(dead_ends)
        for point in dead_ends:
            # Puede que un vecino ya lo haya arreglado antes.
            if self._is_dead_end(point):
                self._remove_dead_end(point)

    def _remove_dead_end(self, point: Point) -> None:
        """Abre una pared de *point* sin crear una zona abierta de 3x3."""
        candidates = self._openable_sides(point)
        self._rng.shuffle(candidates)
        # Preferimos conectar con otro callejón: arreglamos dos de golpe.
        candidates.sort(
            key=lambda s: not self._is_dead_end(self._neighbour(point, s))
        )
        for side in candidates:
            self._open_wall(point, side)
            if self._makes_open_block(point, side):
                self._close_wall(point, side)  # deshacemos: queda 3x3
                continue
            return

    def _makes_open_block(self, point: Point, side: Direction) -> bool:
        """True si la pared recién abierta deja un bloque 3x3 abierto.

        Un bloque 3x3 está "abierto" si las 12 paredes interiores entre
        sus 9 celdas están abiertas. Sólo hay que mirar los bloques que
        contienen las dos celdas que acabamos de unir.
        """
        other = self._neighbour(point, side)
        min_x, max_x = sorted((point[0], other[0]))
        min_y, max_y = sorted((point[1], other[1]))
        for left in range(max_x - 2, min_x + 1):
            for top in range(max_y - 2, min_y + 1):
                if self._block_is_open(left, top):
                    return True
        return False

    def _block_is_open(self, left: int, top: int) -> bool:
        """True si el bloque 3x3 con esquina (left, top) está abierto."""
        if left < 0 or top < 0:
            return False
        if left + 3 > self.width or top + 3 > self.height:
            return False
        for y in range(top, top + 3):
            for x in range(left, left + 3):
                walls = self.grid[y][x]
                if x < left + 2 and walls & Direction.EAST:
                    return False
                if y < top + 2 and walls & Direction.SOUTH:
                    return False
        return True
