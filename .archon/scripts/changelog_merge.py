"""Merge two CHANGELOG.md versions by whole entries, not by git's line hunks (which can hand one side's
bullets to the other's heading when both added an entry at the top).

merge(base, ours, theirs, rename=None): theirs as it stands, with the entries ours added since base
(by heading) on top, newest first. rename=(old, new) renumbers ours' entry headings "## old" -> "## new".
"""


def split(text):
    """(preamble, [entries]), each entry starting at its "## " heading."""
    head, *rest = ("\n" + text).split("\n## ")
    return head.lstrip("\n"), ["## " + entry for entry in rest]


def heading(entry):
    return entry.split("\n", 1)[0]


def merge(base, ours, theirs, rename=None):
    known = {heading(entry) for entry in split(base)[1]}
    known |= {heading(entry) for entry in split(theirs)[1]}
    added = [entry for entry in split(ours)[1] if heading(entry) not in known]
    if rename:
        old, new = rename
        added = [entry.replace(f"## {old}", f"## {new}", 1) if entry.startswith(f"## {old}") else entry
                 for entry in added]
    preamble, entries = split(theirs)
    body = [entry.rstrip("\n") + "\n" for entry in added + entries]
    return preamble.rstrip("\n") + "\n\n" + "\n".join(body)
