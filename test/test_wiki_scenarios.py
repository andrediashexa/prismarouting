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

TWO PARTS OF A BLOCK ARE NOT READ HERE, and a green run does not vouch for
them. What follows the `! routing` line is handed to FRR whole and FRR is a
stub, so a BGP or route-map line is not checked (the route-maps and BGP of the
pages in #719 were fed once to a real FRR in the lab image, and accepted); and
the Linux half of a commit (`ip link`, a VRF device, the BNG container) is a
command that succeeds. Both are what a lab is for.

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


def blocks_of(text):
    """
    Every fenced block of the section that opens at a 'complete configuration'
    heading, up to the next heading of the same or a higher level. A scenario
    that needs one configuration per box (a pair) puts each under its own
    sub-heading and each is loaded on its own. [] if the page has no such
    section.
    """
    for h in HEADINGS:
        m = re.search(r"^(#+) " + re.escape(h) + r"\s*$", text, re.M)
        if not m:
            continue
        rest = text[m.end():]
        end = re.search(r"^#{1,%d} " % len(m.group(1)), rest, re.M)
        rest = rest[:end.start()] if end else rest
        return [b for b in re.findall(r"^```[^\n]*\n(.*?)^```", rest,
                                      re.M | re.S)]
    return []


def cards_of(block):
    # Cards the box has before the file is loaded. A tunnel (tun<n>) is
    # made BY the load, and giving it to the box first
    # would skip the very path being read.
    return sorted(n for n in set(re.findall(r"^interface (\S+)", block, re.M))
                  if not n.startswith("tun"))


#: What a load prints when it refuses, or leaves something out.
REFUSED = ("refusing to load", "error:", "not understood", "does not have",
           "pending")

scenarios = []
for rel in pages():
    text = open(os.path.join(WIKI, rel), encoding="utf-8").read()
    for i, b in enumerate(blocks_of(text), start=1):
        scenarios.append((rel if i == 1 else f"{rel} (block {i})", b))

print(f"=== {len(scenarios)} configuration block(s) on scenario pages ===")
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

# A translation is a translation of the PT page, not a second configuration. The
# blocks a reader copies must be the ones the Portuguese page has, byte for byte:
# a translator who "fixed" an address or a description produced a scenario that
# nothing else here would catch, because it would still load (#721).
print()
print("=== the English and Spanish blocks are the Portuguese ones ===")
_by_lang = {}
for rel, block in scenarios:
    top = rel.split(os.sep)[0]
    lang = {"exemplos-de-configuracao": "pt", "configuration-examples": "en",
            "ejemplos-de-configuracion": "es"}.get(top)
    if lang:
        _by_lang.setdefault(lang, []).append(block)
for _lang in ("en", "es"):
    check(sorted(_by_lang.get(_lang, [])) == sorted(_by_lang.get("pt", [])),
          f"{_lang}: {len(_by_lang.get(_lang, []))} block(s), the same as the "
          f"{len(_by_lang.get('pt', []))} Portuguese ones")

print()
print(f"{fail} FAILURES" if fail else "ALL TESTS PASSED")
sys.exit(1 if fail else 0)
