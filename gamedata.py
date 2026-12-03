"""The game's tunable data: goods, ports, ships and the economy, read from the TOML files in data/.

Those files are meant to be edited by hand. Each explains its fields at the top; tests/test_data.py
checks that they hang together.
"""
import tomllib
from pathlib import Path

DATA = Path(__file__).parent / "data"


def load(name):
    """One data file, as nested dicts and lists. A mistake in it names the file and the line."""
    path = DATA / f"{name}.toml"
    try:
        with path.open("rb") as file:
            return tomllib.load(file)
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"data/{name}.toml: {error}") from None


ECONOMY = load("economy")
