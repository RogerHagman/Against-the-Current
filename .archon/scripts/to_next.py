"""Merge a branch into Roger's test branch `next`, which only moves forward (never force-pushed).

Usage: to_next.py <branch>
A conflict in __version__.py keeps the higher number; a conflict in CHANGELOG.md keeps both
sides, the branch's entry first (newest first). Any other conflict aborts the merge.
Prints "next updated" or why not, and always ends back on <branch>.
Safe for runs side by side: each Archon run has its own worktree, so this merges on a detached HEAD
(a shared local branch name would clash between worktrees) and, if another run pushed `next` first,
fetches and merges again, up to three times.
"""
import re
import subprocess
import sys
from pathlib import Path

EASY = {"CHANGELOG.md", "__version__.py"}
BLOCK = re.compile(r"<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n", re.S)


def git(*args, check=True):
    return subprocess.run(["git", *args], check=check, capture_output=True, text=True)


def main(branch):
    try:
        for _ in range(3):
            result = attempt(branch)
            if not result.startswith("push refused"):
                return result
        return result
    finally:
        git("checkout", branch, check=False)


def attempt(branch):
    git("fetch", "origin", "next")
    git("checkout", "--detach", "origin/next")
    if git("merge", "--no-edit", branch, check=False).returncode != 0:
        conflicted = set(git("diff", "--name-only", "--diff-filter=U").stdout.split())
        if not conflicted <= EASY:
            git("merge", "--abort")
            return "conflict in " + ", ".join(sorted(conflicted - EASY))
        if "__version__.py" in conflicted:
            # Keep the higher number: next may already hold a later release than this branch.
            def ver(side):
                text = git("show", f"{side}:__version__.py").stdout
                return tuple(map(int, re.search(r'"(\d+)\.(\d+)\.(\d+)"', text).groups()))
            git("checkout", "--theirs" if ver(branch) >= ver("HEAD") else "--ours", "__version__.py")
        if "CHANGELOG.md" in conflicted:
            path = Path("CHANGELOG.md")
            # ours = next, theirs = the branch: the branch's new entry goes on top.
            path.write_text(BLOCK.sub(lambda m: m.group(2) + "\n" + m.group(1), path.read_text()))
        git("add", *sorted(conflicted))
        git("commit", "--no-edit")
    pushed = git("push", "origin", "HEAD:next", check=False)
    return "next updated" if pushed.returncode == 0 else "push refused: " + pushed.stderr.strip()


if __name__ == "__main__":
    print(main(sys.argv[1]))
