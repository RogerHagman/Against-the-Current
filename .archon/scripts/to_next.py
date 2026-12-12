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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from changelog_merge import merge as merge_changelog  # noqa: E402

EASY = {"CHANGELOG.md", "__version__.py"}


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
            # By whole entries (changelog_merge), not git's hunks: next as it stands, with the entries the
            # branch added on top.
            show = lambda ref: git("show", f"{ref}:CHANGELOG.md").stdout
            base = git("merge-base", "HEAD", branch).stdout.strip()
            Path("CHANGELOG.md").write_text(merge_changelog(show(base), show(branch), show("HEAD")))
        git("add", *sorted(conflicted))
        git("commit", "--no-edit")
    pushed = git("push", "origin", "HEAD:next", check=False)
    return "next updated" if pushed.returncode == 0 else "push refused: " + pushed.stderr.strip()


if __name__ == "__main__":
    print(main(sys.argv[1]))
