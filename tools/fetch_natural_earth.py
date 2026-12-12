"""Fetch the Natural Earth 1:10m layers tools/trace_sea.py traces from (public domain, naturalearthdata.com).

    python tools/fetch_natural_earth.py [folder]

Into $NATURAL_EARTH or ~/.cache/natural-earth by default: ne_10m_land, ne_10m_minor_islands and ne_10m_reefs,
each unpacked into its own folder. Layers already there are left alone.
"""
import io
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

LAYERS = ("ne_10m_land", "ne_10m_minor_islands", "ne_10m_reefs")
SOURCE = "https://naciscdn.org/naturalearth/10m/physical/{}.zip"


def fetch(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for layer in LAYERS:
        target = folder / layer
        if (target / f"{layer}.shp").exists():
            print(f"{layer}: already here")
            continue
        with urllib.request.urlopen(SOURCE.format(layer), timeout=120) as response:
            data = response.read()
        target.mkdir(exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for member in archive.infolist():
                name = Path(member.filename).name
                if name and not member.is_dir():  # flat: no folders, no paths out of the target
                    (target / name).write_bytes(archive.read(member))
        print(f"{layer}: {len(data) // 1024} KB -> {target}")


if __name__ == "__main__":
    fetch(Path(sys.argv[1] if len(sys.argv) > 1 else
               os.environ.get("NATURAL_EARTH") or Path.home() / ".cache" / "natural-earth"))
