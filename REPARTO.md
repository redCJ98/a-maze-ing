# A-Maze-ing: reparto del trabajo

Dos personas, dos bloques que se unen por un **contrato** (la API de
`MazeGenerator`). Con el contrato fijado, cada uno trabaja sin esperar al otro.

## Carlos: núcleo `mazegen` (el cerebro)

| Entregable | Detalle |
| --- | --- |
| `mazegen/` | Clase `MazeGenerator`: rejilla, patrón 42, generación, solución |
| Modo perfecto | Backtracker iterativo (árbol de expansión) |
| Modo no perfecto | Perfecto + eliminación de callejones (>= 2 bucles, sin 3x3 abierto) |
| Semilla | Reproducible con `seed` |
| Paquete pip | `pyproject.toml`, `mazegen-1.0.0-py3-none-any.whl` y `.tar.gz` en la raíz |
| `LICENSE.md` | Licencia que permita reutilizar y distribuir el generador |
| Tests | `tests/` (no se entregan) |

## Adri: aplicación (`a_maze_ing.py`) y entorno

| Entregable | Detalle |
| --- | --- |
| `config.py` | Leer `config.txt` (`KEY=VALUE`, ignorar `#`), validar claves obligatorias y tipos, errores claros |
| `config.txt` | Configuración por defecto en el repo |
| `a_maze_ing.py` | Programa principal: config -> `MazeGenerator` -> fichero -> visualización |
| `output.py` | Escribir el fichero: filas hex, línea vacía, entrada, salida, solución (todo con `\n`) |
| `display.py` | Render ASCII (o MLX): paredes, entrada, salida, camino, 42 visible |
| Interacciones | Regenerar, mostrar/ocultar camino, cambiar color de paredes (opcional: color del 42) |
| `Makefile` | `install`, `run`, `debug`, `clean`, `lint` (y `lint-strict` opcional) |
| `.gitignore` | Artefactos de Python |
| Errores | Nunca crashear: config inválida, fichero inexistente, parámetros imposibles |

## Compartido

- **README.md**: primera línea en cursiva `This project has been created as part of the 42 curriculum by <login1>, <login2>`. A escribe: algoritmo elegido, por qué, parte reutilizable. B escribe: formato del config, Instructions, usage. Ambos: roles, planificación, qué fue bien/mal, herramientas, uso de IA.
- **Pruebas cruzadas**: B pasa `maze_analyzer.py` sobre cada fichero generado.
- **Estándares**: flake8, mypy, type hints, docstrings.

## Contrato entre los dos

```python
from mazegen import MazeGenerator, MazeGenerationError
 
gen = MazeGenerator(width, height, entry=(x, y), exit_cell=(x, y),
                    perfect=True, seed=None)   # lanza MazeGenerationError
gen.generate()               # genera; otra llamada = laberinto nuevo
 
gen.grid                     # List[List[int]], grid[y][x], bit=1 pared cerrada
                             # N=1, E=2, S=4, W=8
gen.to_hex_lines()           # List[str], una por fila (formato del fichero)
gen.solution                 # str "NESW", camino más corto
gen.solution_cells()         # List[(x, y)] para pintar el camino
gen.pattern                  # Set[(x, y)] celdas del 42
gen.warnings                 # List[str] (p. ej. 42 omitido por tamaño)
gen.has_wall((x, y), Direction.NORTH)   # bool
```

Reglas del contrato:

1. Las coordenadas son siempre `(x, y)`: x = columna, y = fila, origen arriba a la izquierda.
2. `MazeGenerationError` (subclase de `ValueError`) = parámetros inválidos; B la captura y muestra el mensaje.
3. B imprime `gen.warnings` por consola (el subject pide mensaje de error si el 42 no cabe).
4. `perfect` y `seed` salen del config (claves `PERFECT`, `SEED`; `SEED` opcional).
5. Para regenerar, B llama a `gen.generate()` otra vez (sigue siendo reproducible desde la semilla inicial).
6. La estructura de la solución se pinta con `gen.solution_cells()` (es un método, con paréntesis).
7. `gen.to_hex_lines()` solo devuelve las filas del laberinto. B añade a mano, tras una línea vacía, la entrada (`x,y`), la salida (`x,y`) y `gen.solution`, todo con `\n`.

## Cómo probar que funciona (para Adri)

Todo se ejecuta desde la **raíz del repo**. Los tests no se entregan ni se puntúan, son solo para nosotros.

### 1. Preparar el entorno

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pytest flake8 mypy
```

### 2. Tests del generador

```bash
python3 -m pytest -q tests
```

Debe terminar con `24 passed`. Qué comprueban:

| Test | Qué garantiza |
| --- | --- |
| `test_coherent_and_bordered` | Paredes compartidas coherentes, bordes exteriores cerrados y solución encontrada (20 semillas x 5 tamaños x 2 modos) |
| `test_perfect_has_no_loops` | En modo perfecto no hay bucles |
| `test_playable_mode` | En modo no perfecto hay al menos 2 bucles y como mucho 2 callejones reales |
| `test_seed_reproducible` | Misma semilla = mismo laberinto; semilla distinta = laberinto distinto |
| `test_regenerate_differs` | Llamar otra vez a `generate()` da un laberinto nuevo |
| `test_small_maze_warns` | Un laberinto pequeño omite el 42 y deja un aviso en `warnings` |
| `test_bad_endpoints` | Entrada/salida inválidas lanzan `MazeGenerationError` |

Si un test falla, `-x` para en el primero y `-k nombre` ejecuta uno solo:

```bash
python3 -m pytest -x -q tests
python3 -m pytest -q tests -k seed
```

### 3. Lint

```bash
flake8 .
mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs
mypy mazegen --strict   # opcional
```

No debe haber ningún error (lo mismo que hará `make lint`).

### 4. Analizar el fichero de salida real

Cuando `a_maze_ing.py` ya genere un fichero, se lo pasamos al analizador oficial:

```bash
python3 a_maze_ing.py config.txt
python3 maze_analyzer.py maze.txt
python3 maze_analyzer.py maze.txt --max-dead-ends 0   # exige cero callejones (bonus)
```

Qué debe responder el veredicto (`Verdict:`) en cada modo:

| `PERFECT` en el config | Veredicto esperado |
| --- | --- |
| `True` | `PERFECT maze: a single path, no loop` |
| `False` | `Pac-Man-USABLE ...` (con `--max-dead-ends 0`, `bonus-grade`) |

Además, la línea `Wall coherence` debe poner `OK`. Si sale `INCOHERENT`, el fallo está en cómo se escribe el fichero (comprobad que se escribe `to_hex_lines()` tal cual, sin transformar nada).

### 5. Prueba manual rápida de errores (parte de B)

Probad estos casos, y que cada uno dé un mensaje claro, **sin traza de error**:

- `config.txt` que no existe.
- Falta una clave obligatoria (por ejemplo `WIDTH`).
- `WIDTH=abc` o `ENTRY=1;2`.
- `ENTRY` fuera del laberinto, o igual que `EXIT`.
- Un laberinto pequeño (`WIDTH=5`, `HEIGHT=5`): debe generar sin el 42 e imprimir el aviso.
- `ENTRY` sobre una celda del 42: en 20x15, `ENTRY=10,7` debe dar `entry (10, 7) falls on the '42' pattern.`

## Plan de bonus

El subject solo cita tres ejemplos (sin callejones, varios algoritmos, animación de generación) y dice "como por ejemplo", así que otros bonus razonables también pueden valer. Confirmad en la hoja de evaluación o con el staff que cuentan, y recordad que normalmente los bonus solo se puntúan si la parte obligatoria está perfecta: **primero lo obligatorio**.

| # | Bonus | Quién | Esfuerzo | Notas |
| --- | --- | --- | --- | --- |
| 1 | Tablero sin callejones (braided) | A | Hecho | `maze_analyzer.py maze.txt --max-dead-ends 0` debe dar `bonus-grade` |
| 2 | Varios algoritmos de generación | A | Bajo-medio | Parámetro `algorithm` (`dfs`, `prim`, `kruskal`, `wilson`...) y clave `ALGORITHM` en el config. El braiding y el 42 se reutilizan tal cual |
| 3 | Animación durante la generación | A + B | Medio | A: método `generate_steps()` que va devolviendo cada pared abierta. B: pinta un fotograma por paso con una pausa corta |
| 4 | Animación de la solución | B | Bajo | Pintar el camino celda a celda en vez de de golpe |
| 5 | Panel de estadísticas y temas de color | B | Bajo | Mostrar semilla, tamaño, longitud de la solución, bucles (`count_loops()`) y callejones (`count_dead_ends()`); varios temas de color de paredes y del 42 |
| 6 | Modo jugable | B | Medio | Mover un jugador con las flechas de la entrada a la salida, con contador de pasos |
| 7 | Segundo visualizador (MLX junto al ASCII) | B | Alto | Solo si sobra tiempo: depende de que MLX funcione en vuestros equipos |

**Propuesta para llegar a 5**: 1 (hecho) + 2 + 3 + 5 + 6, con el 4 como repuesto barato por si algún evaluador no cuenta uno de los otros. Orden recomendado: 2, 5, 4, 3, 6, por relación valor/esfuerzo. Cada bonus que terminéis se describe en la sección *Advanced features and bonuses* del README, que el subject lo exige.

## Orden sugerido

1. Día 1: acordar el contrato y crear el repo con la estructura.
2. B puede avanzar ya contra un *stub* de `MazeGenerator` (una rejilla fija) mientras A termina.
3. Integrar, pasar el analizador, lint, README y paquete.
