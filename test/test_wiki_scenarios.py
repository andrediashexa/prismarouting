#!/usr/bin/env python3
"""
Every complete configuration the wiki offers as an example is one the VTY
loads (#718).

A page that says "paste this block" is a promise that the box takes it. The
step-by-step pages keep that promise line by line, because a prompt line in a
transcript is typed at the command tree (test_doc_commands.py); a block of
configuration pasted whole is not a prompt line and nothing read it. So the
block under the heading *A configuração completa* (or its English and Spanish
names) on each scenario page is loaded into a Shell the way the box loads its
saved file at boot, `Shell.load`, and the page is refused if that refuses a
line.

WHAT THIS REACHES, said plainly because it is less than "the box takes it": the
VTY's own reading of the text - a statement it does not understand, a prefix
with host bits, a card it does not have, a next hop on no connected network,
a pool that would be refused. It does NOT reach a real VPP or a real FRR, so
a value only the dataplane can refuse (a pool larger than its memory) passes
here, and it says nothing about any output the page shows. The labs are where
a box takes a configuration for real.

THE CHECK MUST BE ABLE TO FAIL. A line the VTY does not know is appended to
every block and the load MUST refuse it: a reader that accepted anything would
hold every page green and mean nothing.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenario_fixture as fx   # noqa: E402

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
WIKI = os.path.join(REPO, "wiki")

HEADINGS = ("A configuração completa", "The complete configuration",
            "La configuración completa")

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")
    else:
        print(f"  [ ok ] {msg}")


def pages():
    for d, _dirs, files in os.walk(WIKI):
        for f in sorted(files):
            if f.endswith(".md"):
                yield os.path.relpath(os.path.join(d, f), WIKI)


def block_of(text):
    """The first fenced block after a 'complete configuration' heading."""
    for h in HEADINGS:
        m = re.search(r"^#+ " + re.escape(h) + r"\s*$", text, re.M)
        if m:
            f = re.search(r"^```[^\n]*\n(.*?)^```", text[m.end():],
                          re.M | re.S)
            return f.group(1) if f else None
    return None


def cards_of(block):
    return sorted(set(re.findall(r"^interface (\S+)", block, re.M)))


#: What a load prints when it refuses, or leaves something out.
REFUSED = ("refusing to load", "error:", "not understood", "does not have",
           "pending")

scenarios = []
for rel in pages():
    text = open(os.path.join(WIKI, rel), encoding="utf-8").read()
    b = block_of(text)
    if b is not None:
        scenarios.append((rel, b))

print(f"=== {len(scenarios)} scenario page(s) with a complete configuration ===")
check(len(scenarios) >= 2,
      "the wiki has scenario pages to read, so a pass is not vacuous")

for rel, block in scenarios:
    print(f"--- {rel}")
    cards = cards_of(block)
    out = fx.load(block, cards)
    bad = [w for w in REFUSED if w in out]
    check(not bad, f"the VTY loads the block ({len(block.splitlines())} lines, "
                   f"cards {', '.join(cards)}): {out[:240] if bad else 'clean'}")
    out2 = fx.load("this-is-not-a-statement\n" + block, cards)
    check(any(w in out2 for w in REFUSED),
          "and the same block with a line the VTY does not know is refused, "
          "so this check can fail")
    check(not re.search(r"^(configure|commit|save)\b", block, re.M),
          "the block holds configuration only: `configure`, `commit` and "
          "`save` are the page's steps, not part of what is loaded")

print()
print(f"{fail} FAILURES" if fail else "ALL TESTS PASSED")
sys.exit(1 if fail else 0)
