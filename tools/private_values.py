#!/usr/bin/env python3
"""
Values that must never be published, looked for in the tree and in a push.

  private_values.py push     what tools/git-hooks/pre-push runs: reads git's
                             ref lines on stdin, exits 1 on a value

THE LIST IS NOT IN THIS REPOSITORY. It is ~/.prisma-private-values, mode 600,
or the file PRISMA_PRIVATE_VALUES names: one `kind<TAB>value` a line, where a
value ending in a dot is an address prefix. Up to 0.162.10 the test held
SHA-256 of each value instead. That hid nothing: an AS number is one of a few
hundred thousand and the first two octets of an address one of 65,536, so
hashing every candidate finds them in seconds.

A finding names the KIND and the place, never the value: the output of a test
is pasted into issues.
"""
import os
import re
import subprocess
import sys

DEFAULT = "~/.prisma-private-values"


def path():
    """The list's file, whether or not it is there."""
    return os.path.expanduser(os.environ.get("PRISMA_PRIVATE_VALUES", DEFAULT))


def load(name=None):
    """[(kind, compiled pattern)] from the list; [] when there is no list."""
    out = []
    try:
        with open(name or path(), encoding="utf-8") as f:
            for line in f:
                kind, tab, value = line.rstrip("\n").partition("\t")
                value = value.strip()
                if line.startswith("#") or not tab or not value:
                    continue
                end = r"(?=\d)" if value.endswith(".") else r"(?![A-Za-z0-9])"
                start = r"(?<![\d.])" if value.endswith(".") else r"(?<![A-Za-z0-9])"
                out.append((kind, re.compile(
                    (start + re.escape(value) + end).encode(), re.I)))
    except FileNotFoundError:
        return []
    return out


def found(data, values):
    """The kinds of value in `data` (bytes), sorted, each once."""
    return sorted({k for k, p in values if p.search(data)})


def git(*args, **kw):
    """git's stdout as bytes; raises when it fails."""
    return subprocess.run(["git", *args], capture_output=True, check=True,
                          **kw).stdout


def objects(shas):
    """
    [(sha, path)] of what pushing `shas` would add: every object reachable
    from them and from no remote branch or tag already fetched. An annotated
    tag is not in rev-list's walk by itself, so it is named too.
    """
    seen = {}
    for line in git("rev-list", "--objects", *shas, "--not", "--remotes"
                    ).splitlines():
        sha, _, name = line.partition(b" ")
        seen[sha.decode()] = name.decode(errors="replace")
    for sha in shas:
        seen.setdefault(sha, "")
    return list(seen.items())


def scan(objs, values, limit=10):
    """
    {'<type> <short sha> <path>': kinds} for the objects that hold a value,
    the first `limit` of them. Read one at a time: a branch cut before the
    rewrite adds thousands of objects, gigabytes once unpacked, and the first
    findings already refuse it.
    """
    bad = {}
    with subprocess.Popen(["git", "cat-file", "--batch"], bufsize=-1,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
        for sha, name in objs:
            p.stdin.write(sha.encode() + b"\n")
            p.stdin.flush()
            _, kind, size = p.stdout.readline().split()
            data = p.stdout.read(int(size) + 1)
            kinds = [] if kind == b"tree" else found(data, values)
            if kinds:
                bad[f"{kind.decode()} {sha[:8]} {name}".rstrip()] = kinds
                if len(bad) >= limit:
                    break
    return bad


def push(lines, values):
    """What a push of git's `<ref> <sha> <remote ref> <sha>` lines would leak."""
    shas = [w[1] for w in (l.split() for l in lines)
            if len(w) == 4 and set(w[1]) != {"0"}]
    return scan(objects(shas), values) if shas else {}


def main(argv):
    """0 for a clean push, 1 for a refused one, 2 for a wrong call."""
    if argv[1:] != ["push"]:
        print(__doc__)
        return 2
    values = load()
    if not values:
        print(f"note: {path()} is not here, so this push was NOT checked for "
              "private values", file=sys.stderr)
        return 0
    bad = push(sys.stdin.read().splitlines(), values)
    for where, kinds in bad.items():
        print(f"error: {where}: {', '.join(kinds)}", file=sys.stderr)
    if bad:
        print("error: push refused: private values in what it would publish. "
              "A branch cut\n       before 2026-12-28 carries the old history: "
              "rebase it onto master.", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
