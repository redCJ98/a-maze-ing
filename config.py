"""Configuration parsing for a-maze-ing."""

from dataclasses import dataclass
from pathlib import Path


class ConfigError(ValueError):
    """Raised when the configuration file is invalid."""


@dataclass(frozen=True)
class Config:
    width: int
    height: int
    entry: tuple[int, int]
    exit: tuple[int, int]
    output_file: str
    perfect: bool
    seed: int | None = None
    algorithm: str = "dfs"


def _integer(name: str, value: str) -> int:
    try:
        return int(value)
    except ValueError:
        raise ConfigError(f"{name} must be an integer.")


def _point(name: str, value: str) -> tuple[int, int]:
    parts = value.split(",")
    if len(parts) != 2:
        raise ConfigError(f"{name} must use the format x,y.")
    try:
        return int(parts[0].strip()), int(parts[1].strip())
    except ValueError:
        raise ConfigError(f"{name} must use the format x,y.")


def _boolean(name: str, value: str) -> bool:
    normalized = value.lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise ConfigError(f"{name} must be True or False.")


def parse_config(path: str | Path) -> Config:
    """Read and validate a KEY=VALUE configuration file."""
    config_path = Path(path)
    try:
        text = config_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise ConfigError(f"Cannot read config file '{config_path}': {err}")

    values: dict[str, str] = {}
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ConfigError(
                f"Invalid line {line_number} in '{config_path}': "
                f"expected KEY=VALUE."
            )
        key, value = line.split("=", 1)
        key = key.strip().upper()
        value = value.strip()
        if not key:
            raise ConfigError(
                f"Invalid line {line_number} in '{config_path}': empty key."
            )
        if key in values:
            raise ConfigError(f"Duplicate key '{key}' in '{config_path}'.")
        values[key] = value

    required = ("WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE", "PERFECT")
    missing = [key for key in required if key not in values]
    if missing:
        raise ConfigError("Missing required key(s): " + ", ".join(missing))

    if not values["OUTPUT_FILE"]:
        raise ConfigError("OUTPUT_FILE cannot be empty.")

    return Config(
        width=_integer("WIDTH", values["WIDTH"]),
        height=_integer("HEIGHT", values["HEIGHT"]),
        entry=_point("ENTRY", values["ENTRY"]),
        exit=_point("EXIT", values["EXIT"]),
        output_file=values["OUTPUT_FILE"],
        perfect=_boolean("PERFECT", values["PERFECT"]),
        seed=_integer("SEED", values["SEED"]) if "SEED" in values else None,
        algorithm=values.get("ALGORITHM", "dfs").lower(),
    )
