"""Bring a PR up to date with main when the only clashes are the version and the changelog, and give it
the next version number after main's (Roger: a workflow for this, no model needed).

Usage: renumber_pr.py <pr number>
1. Fetches the PR's branch and merges origin/main into it (a merge, never a rebase or force-push).
2. Any conflict outside __version__.py and CHANGELOG.md stops it, untouched, with the files named.
3. The PR's kind is read from its own version against the one it branched from: a raised middle number
   is a feature (main 0.56.2 -> 0.57.0), a raised last number a fix (main 0.56.2 -> 0.56.3).
4. __version__.py gets the new number; CHANGELOG.md keeps both sides, the PR's entry first, renumbered.
5. Runs the test suite; on a failure it stops before pushing.
6. Commits, pushes the branch, retitles the PR (old number -> new) and puts it on `next`.
Prints what it did, one line a step. Exits non-zero when it stopped.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = os.environ.get("ATC_REPO", "RogerHagman/Against-the-Current")
EASY = {"CHANGELOG.md", "__version__.py"}
VERSION = re.compile(r'__version__ = "(\d+)\.(\d+)\.(\d+)"')
BLOCK = re.compile(r"<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n", re.S)
TRAILER = ("\n\nCo-Authored-By: Claude <noreply@anthropic.com>")


def run(*args, check=True):
    return subprocess.run(list(args), check=check, capture_output=True, text=True)


def git(*args, check=True):
    return run("git", *args, check=check)


def version_at(ref):
    text = git("show", f"{ref}:__version__.py").stdout
    return tuple(map(int, VERSION.search(text).groups()))


def name(version):
    return ".".join(map(str, version))


def next_version(main, kind):
    major, minor, patch = main
    return (major, minor + 1, 0) if kind == "feature" else (major, minor, patch + 1)


def kind_of(pr_version, base_version):
    return "feature" if pr_version[:2] > base_version[:2] else "fix"


def resolve_changelog(text, old, new):
    """Both sides of each clash, the PR's (ours) first with its heading renumbered."""
    def keep_both(match):
        ours = match.group(1).replace(f"## {old}", f"## {new}", 1)
        return ours.rstrip("\n") + "\n\n" + match.group(2)
    return BLOCK.sub(keep_both, text)


def stop(message):
    print(message)
    git("merge", "--abort", check=False)
    sys.exit(1)


def main(number, tests=True):
    pr = json.loads(run("gh", "api", f"repos/{REPO}/pulls/{number}").stdout)
    if pr["state"] != "open":
        sys.exit(f"PR {number} is {pr['state']}")
    branch = pr["head"]["ref"]
    git("fetch", "origin", "main", branch)
    git("checkout", "--detach", f"origin/{branch}")  # detached: the branch may be checked out in another worktree
    print(f"on {branch}")
    pr_version = version_at("HEAD")
    base = git("merge-base", "HEAD", "origin/main").stdout.strip()
    kind = kind_of(pr_version, version_at(base))
    main_version = version_at("origin/main")
    if pr_version > main_version and git("merge-base", "--is-ancestor", "origin/main", "HEAD", check=False).returncode == 0:
        print(f"already up to date with main at {name(pr_version)}: nothing to do")
        return
    new = next_version(main_version, kind)
    old_name, new_name = name(pr_version), name(new)
    if git("merge", "--no-edit", "origin/main", check=False).returncode != 0:
        conflicted = set(git("diff", "--name-only", "--diff-filter=U").stdout.split())
        if not conflicted <= EASY:
            stop("stopped: conflicts beyond the version and changelog, in " + ", ".join(sorted(conflicted - EASY)))
    print(f"merged main ({name(main_version)}); this is a {kind}: {old_name} -> {new_name}")
    path = Path("__version__.py")
    path.write_text(VERSION.sub(f'__version__ = "{new_name}"', path.read_text(), count=1))
    log = Path("CHANGELOG.md")
    text = resolve_changelog(log.read_text(encoding="utf-8"), old_name, new_name)
    if f"## {old_name}" in text and f"## {new_name}" not in text:  # no clash there: renumber the entry anyway
        text = text.replace(f"## {old_name}", f"## {new_name}", 1)
    if "<<<<<<<" in text:
        stop("stopped: CHANGELOG.md still has a clash it could not settle")
    log.write_text(text, encoding="utf-8")
    git("add", "-A")
    if tests:
        python = ".venv/bin/python" if Path(".venv/bin/python").exists() else sys.executable
        result = run(python, "-m", "pytest", "-q", "-p", "no:cacheprovider", check=False)
        tail = result.stdout.strip().splitlines()[-1] if result.stdout.strip() else "no output"
        if result.returncode != 0:
            print("tests: " + tail)
            sys.exit("stopped: tests failed, nothing pushed (the merge is left in the worktree to look at)")
        print("tests: " + tail)
    git("commit", "-q", "-m", f"Merge main into {branch}; renumber to {new_name}" + TRAILER)
    git("push", "-q", "origin", f"HEAD:{branch}")
    title = pr["title"].replace(old_name, new_name) if old_name in pr["title"] else f"{new_name}: {pr['title']}"
    run("gh", "api", "-X", "PATCH", f"repos/{REPO}/pulls/{number}", "-f", f"title={title}")
    print(f"pushed; PR {number} is now titled {title!r}")
    git("fetch", "origin", branch)
    print(run(sys.executable, ".archon/scripts/to_next.py", f"origin/{branch}", check=False).stdout.strip())


if __name__ == "__main__":
    main(sys.argv[1], tests="--no-tests" not in sys.argv)
