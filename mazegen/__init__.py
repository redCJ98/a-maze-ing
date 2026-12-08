"""mazegen: generador de laberintos reutilizable.

Uso mínimo::

    from mazegen import MazeGenerator

    gen = MazeGenerator(width=20, height=15, entry=(0, 0),
                        exit_cell=(19, 14), perfect=True, seed=42)
    gen.generate()
    gen.grid            # List[List[int]]: bits de paredes por celda
    gen.solution        # "SSEENN...": camino más corto
    gen.to_hex_lines()  # filas en hexadecimal (formato del fichero)

Parámetros personalizados: tamaño (``width``/``height``), ``seed`` para
reproducir, ``perfect`` para elegir el modo.
"""

from .directions import Direction, Point
from .generator import MazeGenerationError, MazeGenerator

__all__ = ["MazeGenerator", "MazeGenerationError", "Direction", "Point"]
__version__ = "1.0.0"
