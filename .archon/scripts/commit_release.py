"""Run the whole test suite, then commit everything as a release.

Usage: commit_release.py
The message is "<version>: <title of the top CHANGELOG entry>", then that entry's bullets, then the
Co-Authored-By line. A red suite commits nothing and exits non-zero, which stops the workflow.
Prints the commit hash and the test result line.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

env = dict(os.environ, SDL_VIDEODRIVER="dummy")
tests = subprocess.run([".venv/bin/python", "-m", "pytest", "-q"], env=env, capture_output=True, text=True)
result = (tests.stdout.strip().splitlines() or ["no output"])[-1]
if tests.returncode != 0:
    print("tests failed, nothing committed:\n" + "\n".join(tests.stdout.strip().splitlines()[-15:]))
    sys.exit(1)
version = re.search(r'__version__ = "([^"]+)"', Path("__version__.py").read_text()).group(1)
entry = re.search(r"^## (.+?)\n(.*?)(?=^## |\Z)", Path("CHANGELOG.md").read_text(), re.S | re.M)
title = entry.group(1).split(":", 1)[-1].strip()
body = entry.group(2).strip()
message = f"{version}: {title}\n\n{body}\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n"
subprocess.run(["git", "add", "-A"], check=True)
subprocess.run(["git", "commit", "-q", "-F", "-"], input=message, text=True, check=True)
head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
print(f"{head} {version}: {title}\n{result}")
