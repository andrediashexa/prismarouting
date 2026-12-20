#!/usr/bin/env python3
"""
No tracked file outside the released CHANGELOG sections names the first
production customer: its trade name, its AS number, its management network or
its public ranges (#710).

WHY. `appliance/build-iso.sh` copies docs/ into the medium, so a customer's
addresses in a document are published inside every ISO an operator downloads,
and the repository is the place a contributor pastes from. The GitHub issues
were scrubbed on 2026-12-19; the files were not.

THE VALUES ARE NOT IN THIS FILE. A check that greps for them would put them
back in the repository, so it keeps SHA-256 of what it looks for - the lower
case word, the AS number, and the first two octets of an address - and hashes
every word and every address prefix it reads. A value that is not in the list
cannot be found by reading it; adding one means hashing it with sha256sum.

WHAT IT DOES NOT READ. CHANGELOG.md: its released sections describe what a
tag shipped and tools/release-gate.sh refuses an edit to them, so the
occurrences there are a decision about that rule and not about this check.
"""
import hashlib
import os
import re
import subprocess
import sys

HASHES = {
    "e22a6418f1d77f0207fc4b1bf362fb7a55f34c2b3a9d861ce8023d68bbc21cf3": "a trade name",
    "7f76ea3256d7a2ebf6ab333dcc349e5899d6689276ef85b0fe72f369d65af7e9": "an AS number",
    "e4a074287e2a7a0ec0188382017624b2d7f8d126cf5bff192adb27ce4bd83cc4": "a management network",
    "61fae01a14c0847b876ab7a3a4652ff1e83f2841202d2f4354e157bd2b7d7642": "a public range",
}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {"CHANGELOG.md", os.path.join("test", "test_no_customer_values.py")}
fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print("  FAIL:", msg)
    else:
        print("  [ ok ]", msg)


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def found(text):
    """The kinds of customer value in `text`: [(kind, token-position)]."""
    out = []
    for m in re.finditer(r"[A-Za-z0-9]+", text):
        k = HASHES.get(digest(m.group(0).lower()))
        if k:
            out.append(k)
    for m in re.finditer(r"\b(\d{1,3})\.(\d{1,3})\.\d{1,3}\.\d{1,3}\b", text):
        k = HASHES.get(digest(m.group(1) + "." + m.group(2)))
        if k:
            out.append(k)
    return out


print("=== the detector itself ===")
check(found("a box on 192.0.2.1 in AS 64496") == [],
      "documentation values are not flagged")
_probe = "x" + "y"
check(found(_probe) == [], "an ordinary word is not flagged")

print("=== the tracked files ===")
files = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True,
                       check=True).stdout.decode().split("\0")
bad = {}
for f in files:
    if not f or f in SKIP:
        continue
    try:
        text = open(os.path.join(ROOT, f), encoding="utf-8").read()
    except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
        continue
    kinds = found(text)
    if kinds:
        bad[f] = sorted(set(kinds))
check(not bad, "no tracked file carries a customer's value"
      + ("" if not bad else ": " + "; ".join(f"{f} ({', '.join(k)})"
                                              for f, k in sorted(bad.items()))))

print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
