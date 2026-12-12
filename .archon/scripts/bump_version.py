"""Set __version__.py to the next version after origin/main's.

Usage: bump_version.py feature|fix
A feature raises the middle number and resets the last (0.45.4 -> 0.46.0); a fix raises the last
(0.45.4 -> 0.45.5). Prints the new version. Used by the feature Archon workflow.
"""
import re
import subprocess
import sys
from pathlib import Path

kind = sys.argv[1].strip().lower() if len(sys.argv) > 1 else ""
if kind not in ("feature", "fix"):
    sys.exit(f"kind must be feature or fix, got {kind!r}")
main = subprocess.run(["git", "show", "origin/main:__version__.py"], check=True,
                      capture_output=True, text=True).stdout
major, minor, patch = map(int, re.search(r'__version__ = "(\d+)\.(\d+)\.(\d+)"', main).groups())
new = f"{major}.{minor + 1}.0" if kind == "feature" else f"{major}.{minor}.{patch + 1}"
path = Path("__version__.py")
path.write_text(re.sub(r'__version__ = "[^"]+"', f'__version__ = "{new}"', path.read_text(), count=1))
print(new)
