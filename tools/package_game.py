"""Package the game as a program that runs without Python: a folder holding the game, its art and its libraries.

    python tools/package_game.py            # dist/Against the Current/
    python tools/package_game.py --check    # and sail the finished program, to prove it runs

PyInstaller builds for the system it runs on, so the Windows version is built on Windows
(.github/workflows/windows.yml does it on GitHub). A folder, not a single file: it starts at once, and Steam
only sends players the files that changed. Needs `pip install -r requirements-package.txt`.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from __version__ import __version__  # noqa: E402

NAME = "Against the Current"
DIST, WORK = ROOT / "dist", ROOT / "build"
CARRIED = (("assets", "assets"), ("data", "data"), ("maps", "maps"), ("map.txt", "."), ("LICENSE", "."))
LIBRARIES = ("pygame-ce", "numpy")  # shipped with the game, so their licences go with it

VERSION_INFO = """VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}),
  kids=[StringFileInfo([StringTable("040904B0", [
          StringStruct("FileDescription", "{name}"), StringStruct("ProductName", "{name}"),
          StringStruct("FileVersion", "{version}"), StringStruct("ProductVersion", "{version}"),
          StringStruct("OriginalFilename", "{name}.exe")])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])])])
"""


def program(folder=None):
    """The finished program's own file."""
    return (folder or DIST / NAME) / (f"{NAME}.exe" if sys.platform == "win32" else NAME)


def version_info():
    """What Windows shows under the program's Properties."""
    numbers = tuple(int(part) for part in __version__.split(".")) + (0,)
    return VERSION_INFO.format(numbers=numbers, version=__version__, name=NAME)


def gather_licences(folder):
    """Copy the licence texts of Python and the libraries the game carries into folder."""
    folder.mkdir(parents=True, exist_ok=True)
    for library in LIBRARIES:
        for file in metadata.files(library) or ():
            if not any(word in file.name.lower() for word in ("licen", "lgpl", "copying")):
                continue
            source = Path(file.locate())
            if source.is_file():
                shutil.copyfile(source, folder / "-".join((library, *file.parts[1:])))
    for source in (Path(sys.base_prefix) / "LICENSE.txt",
                   Path(os.__file__).with_name("LICENSE.txt")):  # Windows, then Linux and the Mac
        if source.is_file():
            shutil.copyfile(source, folder / "python-LICENSE.txt")
            break


def build():
    """Run PyInstaller. Returns the finished folder."""
    WORK.mkdir(exist_ok=True)
    command = [sys.executable, "-m", "PyInstaller", str(ROOT / "main.py"), "--noconfirm", "--clean", "--windowed",
               "--name", NAME, "--icon", str(ROOT / "assets" / "icon.png"),
               "--distpath", str(DIST), "--workpath", str(WORK), "--specpath", str(WORK)]
    for source, place in CARRIED:
        command += ["--add-data", f"{ROOT / source}{os.pathsep}{place}"]
    if sys.platform == "win32":
        details = WORK / "version_info.txt"
        details.write_text(version_info(), encoding="utf-8")
        command += ["--version-file", str(details)]
    subprocess.run(command, check=True, cwd=ROOT)
    folder = DIST / NAME
    gather_licences(folder / "licences")
    return folder


def check(folder, frames=400, windowed=False, picture=None, patience=420):
    """Sail the finished program on the benchmark's scripted voyage, with its saves and painted charts in a
    folder of their own. Raises SystemExit with the crash report unless it runs to the end. With picture, a
    path, the whole screen is photographed while the game is in its window."""
    with tempfile.TemporaryDirectory(prefix="atc-check-") as scratch:
        scratch = Path(scratch)
        env = {**os.environ, "AGAINST_THE_CURRENT_SAVES": str(scratch / "saves"),
               "AGAINST_THE_CURRENT_CACHE": str(scratch / "cache")}
        command = [str(program(folder)), "--benchmark", "--frames", str(frames), "--report", str(scratch)]
        command += ["--window", "1280x720"] if windowed else ["--headless"]
        game = subprocess.Popen(command, env=env, cwd=scratch)
        started, pictured = time.monotonic(), picture is None
        while game.poll() is None and time.monotonic() - started < patience:
            time.sleep(0.5)
            if not pictured and time.monotonic() - started > 25:
                from PIL import ImageGrab
                ImageGrab.grab().save(picture)
                pictured = True
        hung = game.poll() is None  # a crash in a windowed program waits behind its error box
        if hung:
            game.kill()
            game.wait()
        crash = scratch / "saves" / "crash.txt"
        reports = list(scratch.glob("benchmark-*.txt"))
        if crash.exists():
            raise SystemExit(f"The packaged game crashed.\n{crash.read_text(encoding='utf-8')}")
        if hung or game.returncode or not reports:
            raise SystemExit(f"The packaged game {'hung' if hung else f'stopped with code {game.returncode}'}.")
        report = reports[0].read_text(encoding="utf-8")
        if "frames; target" not in report:
            raise SystemExit(f"The packaged game timed no frames.\n{report}")
        print(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="sail the finished program without a window")
    parser.add_argument("--check-window", action="store_true", help="sail it in a window too")
    parser.add_argument("--picture", metavar="FILE", help="with --check-window, photograph the screen to this PNG")
    parser.add_argument("--no-build", action="store_true", help="check the folder built last time")
    options = parser.parse_args()
    folder = DIST / NAME if options.no_build else build()
    if not program(folder).exists():
        raise SystemExit(f"There is no packaged game at {program(folder)}.")
    if options.check:
        check(folder)
    if options.check_window:
        check(folder, windowed=True, picture=options.picture)
    size = sum(file.stat().st_size for file in folder.rglob("*") if file.is_file())
    print(f"{NAME} {__version__} is in {folder} ({size / 1e6:.0f} MB).")


if __name__ == "__main__":
    main()
