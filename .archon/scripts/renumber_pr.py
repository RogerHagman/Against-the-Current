"""Bring a branch up to date with main when the only clashes are the version and the changelog, and give it
the next version number after main's (Roger: a workflow for this, no model needed).

Usage:
  renumber_pr.py <pr number>  an open PR: merge, renumber, test, push, retitle, put it on `next`
  renumber_pr.py --here       the branch checked out now, before its PR is opened (feature and
                              trace-sea run it): merge and renumber only if main has moved on; no push
  renumber_pr.py --all        every open PR that GitHub says clashes with main (the workflows run it
                              last, so PRs that clashed when another merged get fixed too)
Add --no-tests to skip the test suite.

Each fix: merges origin/main in (never a rebase or force-push); stops, untouched, on any conflict outside
__version__.py and CHANGELOG.md; reads the kind from the number the branch first took (X.Y.0 is a feature: main 0.56.2 -> 0.57.0;
anything else a fix: -> 0.56.3);
sets __version__.py; keeps both changelog sides, the branch's entry first and renumbered; runs the tests,
stopping before any push if they fail. Prints one line a step; exits non-zero when it stopped.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from changelog_merge import merge as merge_changelog  # noqa: E402

REPO = os.environ.get("ATC_REPO", "RogerHagman/Against-the-Current")
EASY = {"CHANGELOG.md", "__version__.py"}
VERSION = re.compile(r'__version__ = "(\d+)\.(\d+)\.(\d+)"')
TRAILER = "\n\nCo-Authored-By: Claude <noreply@anthropic.com>"


class Stop(Exception):
    pass


def run(*args, check=True):
    return subprocess.run(list(args), check=check, capture_output=True, text=True)


def git(*args, check=True):
    return run("git", *args, check=check)


def version_at(ref):
    return tuple(map(int, VERSION.search(git("show", f"{ref}:__version__.py").stdout).groups()))


def name(version):
    return ".".join(map(str, version))


def next_version(main, kind):
    major, minor, patch = main
    return (major, minor + 1, 0) if kind == "feature" else (major, minor, patch + 1)


def own_kind(ref):
    """The kind of the branch's own bump, by the number it first took: a feature always lands on X.Y.0 and a
    fix never does. It reads the first commit of the branch's own (not a merge, not on main) that changed
    __version__.py, because a catch-up merge moves the merge base and may already have renumbered it."""
    commits = git("log", "--reverse", "--no-merges", "--format=%H", f"origin/main..{ref}", "--",
                  "__version__.py").stdout.split()
    first = version_at(commits[0]) if commits else version_at(ref)
    return "feature" if first[2] == 0 else "fix"


def catch_up(label, tests=True):
    """Merge origin/main into HEAD and renumber; commits. Returns (old, new) names, or None when HEAD
    already has main and a higher number. Raises Stop, leaving HEAD as it was, when it can't."""
    git("fetch", "-q", "origin", "main")
    mine = version_at("HEAD")
    main = version_at("origin/main")
    behind = git("merge-base", "--is-ancestor", "origin/main", "HEAD", check=False).returncode != 0
    if not behind and mine > main:
        return None
    kind = own_kind("HEAD")
    new = next_version(main, kind)
    old_name, new_name = name(mine), name(new)
    start = git("rev-parse", "HEAD").stdout.strip()
    base = git("merge-base", "HEAD", "origin/main").stdout.strip()
    if behind and git("merge", "--no-edit", "--no-commit", "--no-ff", "origin/main", check=False).returncode != 0:
        conflicted = set(git("diff", "--name-only", "--diff-filter=U").stdout.split())
        if not conflicted <= EASY:
            git("merge", "--abort", check=False)
            raise Stop("conflicts beyond the version and changelog, in " + ", ".join(sorted(conflicted - EASY)))
    print(f"{label}: merged main ({name(main)}); a {kind}: {old_name} -> {new_name}")
    main_text = git("show", "origin/main:__version__.py").stdout  # main's file, so no clash marks survive
    Path("__version__.py").write_text(VERSION.sub(f'__version__ = "{new_name}"', main_text, count=1))
    # The changelog by whole entries: main's as it stands, this branch's new entry on top, renumbered.
    show = lambda ref: git("show", f"{ref}:CHANGELOG.md").stdout
    Path("CHANGELOG.md").write_text(merge_changelog(show(base), show(start), show("origin/main"),
                                                    (old_name, new_name)), encoding="utf-8")
    git("add", "-A")
    if tests:
        python = ".venv/bin/python" if Path(".venv/bin/python").exists() else sys.executable
        result = run(python, "-m", "pytest", "-q", "-p", "no:cacheprovider", check=False)
        lines = result.stdout.strip().splitlines()
        print(f"{label}: tests: " + (lines[-1] if lines else "no output"))
        if result.returncode != 0:
            git("merge", "--abort", check=False)
            git("reset", "-q", "--hard", start)
            raise Stop("tests failed after the merge; nothing changed")
    git("commit", "-q", "-m", f"Merge main; renumber to {new_name}" + TRAILER)
    return old_name, new_name


def fix_pr(number, tests=True):
    pr = json.loads(run("gh", "api", f"repos/{REPO}/pulls/{number}").stdout)
    if pr["state"] != "open":
        raise Stop(f"PR {number} is {pr['state']}")
    branch = pr["head"]["ref"]
    git("fetch", "-q", "origin", branch)
    git("checkout", "-q", "--detach", f"origin/{branch}")  # detached: it may be checked out in another worktree
    done = catch_up(f"PR {number}", tests)
    if done is None:
        print(f"PR {number}: already up to date with main")
        return
    old_name, new_name = done
    git("push", "-q", "origin", f"HEAD:{branch}")
    title = pr["title"].replace(old_name, new_name) if old_name in pr["title"] else f"{new_name}: {pr['title']}"
    run("gh", "api", "-X", "PATCH", f"repos/{REPO}/pulls/{number}", "-f", f"title={title}")
    print(f"PR {number}: pushed, titled {title!r}")
    git("fetch", "-q", "origin", branch)
    print(f"PR {number}: " + run(sys.executable, str(Path(__file__).resolve().parent / "to_next.py"), f"origin/{branch}",
                                    check=False).stdout.strip())


def clashing_prs():
    numbers = []
    for page in range(1, 6):
        listed = json.loads(run("gh", "api", f"repos/{REPO}/pulls?state=open&per_page=100&page={page}").stdout)
        numbers += [pr["number"] for pr in listed]
        if len(listed) < 100:
            break
    found = []
    for number in numbers:
        state = json.loads(run("gh", "api", f"repos/{REPO}/pulls/{number}").stdout).get("mergeable_state")
        if state == "dirty":
            found.append(number)
    return found


def main(args):
    tests = "--no-tests" not in args
    args = [arg for arg in args if arg != "--no-tests"]
    if args == ["--here"]:
        try:
            done = catch_up("this branch", tests)
        except Stop as stop:
            sys.exit(f"stopped: {stop}")
        print("up to date with main" if done is None else f"renumbered {done[0]} -> {done[1]}")
        return
    if args == ["--all"]:
        back = git("rev-parse", "HEAD").stdout.strip()
        found = clashing_prs()
        if not found:
            print("no open PR clashes with main")
        for number in found:
            try:
                fix_pr(number, tests)
            except Stop as stop:
                print(f"PR {number}: stopped: {stop}")
            except subprocess.CalledProcessError as error:  # e.g. another run pushed it first
                print(f"PR {number}: stopped: {' '.join(error.cmd[:3])} failed: {(error.stderr or '').strip()[:200]}")
        git("checkout", "-q", "--detach", back, check=False)
        return  # a PR it couldn't fix is reported, not a failed run
    try:
        fix_pr(args[0], tests)
    except Stop as stop:
        sys.exit(f"stopped: {stop}")


if __name__ == "__main__":
    main(sys.argv[1:])
