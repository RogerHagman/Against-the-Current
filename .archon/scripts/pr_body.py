"""Write a PR body from what the run already has, with no model call (Roger: code where code will do).

Usage: pr_body.py <out file> <section file>...
Each section file holds "## Heading" on its first line and the text under it. The body starts with the
newest CHANGELOG entry (what the player gets) and the files changed (git diff --stat against
origin/main), then the sections in the order given. Empty sections are left out. Test and run
commands never go in a PR body (Roger's rule); nothing here writes any."""
import subprocess
import sys
from pathlib import Path


def newest_entry(changelog="CHANGELOG.md"):
    lines, inside = [], False
    for line in Path(changelog).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = True
            lines.append(line.removeprefix("## "))
            continue
        if inside:
            lines.append(line)
    return "\n".join(lines).strip()


def files_changed():
    stat = subprocess.run(["git", "diff", "--stat", "origin/main...HEAD"], capture_output=True, text=True).stdout
    return stat.strip()


def main(out, *sections):
    parts = [newest_entry(), "## Files changed\n\n```\n" + files_changed() + "\n```"]
    for name in sections:
        text = Path(name).read_text(encoding="utf-8").strip()
        heading, _, body = text.partition("\n")
        if body.strip():
            parts.append(heading + "\n\n" + body.strip())
    Path(out).write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    print("written")


if __name__ == "__main__":
    main(*sys.argv[1:])
