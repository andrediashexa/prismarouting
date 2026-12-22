#!/usr/bin/env python3
"""
The prefix sets survive a dataplane restart (#713): what a push leaves on
disk, what a clear removes, what a restore does and when it must do nothing,
and what the keeper says about it.

WHY THESE. On 2026-12-22 the first production box was rebooted three times and
the content view stayed empty for hours: the sets lived only in the dataplane's
memory, and nothing re-sent them. The failures this guards are the quiet ones:
a restore that overwrote a client's NEWER push with the kept one, a restore
that ran when the client had turned counting off, a restore that stopped the
dataplane from forwarding, and a keeper that wrote an event every ten seconds
for as long as the dataplane stayed down.
"""
import json
import os
import stat
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src", "prismash"))
import apiserver as A  # noqa: E402
import prismash  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")
    else:
        print(f"  [ ok ] {msg}")


class Sh:
    """The dataplane as the Shell shows it: a table that a restart empties."""

    def __init__(self, caps=None, loaded=False, ok=True, down=False):
        self.caps = caps if caps is not None else {prismash.CAP_ALL}
        self.table = [("seed", ["10.0.0.0/8"])] if loaded else None
        self.ok, self.down = ok, down
        self.pushes = 0

    def prefix_sets_counters(self):
        if self.down:
            raise OSError("no dataplane")
        return {"loaded": self.table is not None}

    def prefix_sets_push(self, sets):
        self.pushes += 1
        if not self.ok:
            return False, "the dataplane refused the sets"
        self.table = list(sets)
        return True, ""

    def prefix_sets_clear(self):
        self.table = None
        return True, ""


D = tempfile.mkdtemp()
A.PREFIX_SETS_PATH = os.path.join(D, "prefix-sets.json")
P = A.PREFIX_SETS_PATH
SETS = [("a", ["10.0.0.0/8"]), ("b", ["2001:db8::/32", "192.0.2.0/24"])]

print("=== a push is kept, whole, and only the root can read it ===")
sh = Sh()
got = A.prefix_sets_change(sh, {"sets": SETS})
check(got == {"sets": 2, "prefixes": 3} and os.path.exists(P),
      f"an accepted push leaves the document on disk: {got}")
check(stat.S_IMODE(os.stat(P).st_mode) == 0o600, "mode 600")
doc = json.load(open(P))
check([tuple(x) for x in doc["sets"]] == [(n, p) for n, p in SETS]
      and set(doc) == {"saved", "sets"},
      "names and prefixes and the time, and nothing else")
kept, why = A.prefix_sets_kept()
check(kept == SETS and why == "", "prefix_sets_kept() reads it back as pushed")
check(A.prefix_sets_keep([("c", ["198.51.100.0/24"])]) is True
      and A.prefix_sets_kept()[0] == [("c", ["198.51.100.0/24"])],
      "a second keep replaces the first whole")
check(A.prefix_sets_keep(SETS, os.path.join(D, "no", "such", "dir", "x"))
      is False, "a disk that refuses is False, not an exception")

print("=== a push the dataplane refuses is not kept ===")
os.unlink(P)
got = A.prefix_sets_change(Sh(ok=False), {"sets": SETS})
check(got.get("code") == "unavailable" and not os.path.exists(P),
      "refused by the dataplane: nothing on disk")
got = A.prefix_sets_change(Sh(), {"sets": [("a", ["10.0.0.1/8"])]})
check(got.get("code") == "invalid" and not os.path.exists(P),
      "refused by the check: nothing on disk")
got = A.prefix_sets_change(Sh(caps=set()), {"sets": SETS})
check(got.get("code") == "denied" and not os.path.exists(P),
      "not an administrator: nothing on disk")

print("=== a clear forgets ===")
A.prefix_sets_change(Sh(), {"sets": SETS})
check(os.path.exists(P), "kept again")
got = A.prefix_sets_change(Sh(loaded=True), {"sets": []})
check(got == {"sets": 0, "prefixes": 0} and not os.path.exists(P),
      "counting turned off removes the file, so a restart loads nothing")
A.prefix_sets_forget()
check(True, "forgetting what is not there raises nothing")

print("=== prefix_sets_kept(): what it refuses ===")
check(A.prefix_sets_kept() == (None, ""), "nothing kept: (None, '')")
open(P, "w").write("{not json")
k, why = A.prefix_sets_kept()
check(k is None and "cannot be read" in why, f"unreadable: {why}")
open(P, "w").write(json.dumps({"sets": [["a", ["10.0.0.1/8"]]]}))
k, why = A.prefix_sets_kept()
check(k is None and "refused" in why, f"a file edited into a bad prefix: {why}")
open(P, "w").write(json.dumps({"nothing": 1}))
k, why = A.prefix_sets_kept()
check(k is None and "refused" in why, "a document with no sets")
A.prefix_sets_forget()

print("=== prefix_sets_restore() ===")
check(A.prefix_sets_restore(Sh()) == {"state": "none"}, "nothing kept: none")
A.prefix_sets_keep(SETS)
sh = Sh()
got = A.prefix_sets_restore(sh)
check(got == {"state": "restored", "sets": 2, "prefixes": 3}
      and sh.table == SETS, f"a dataplane with no table gets the kept sets: {got}")
sh = Sh(loaded=True)
got = A.prefix_sets_restore(sh)
check(got == {"state": "loaded"} and sh.pushes == 0,
      "a dataplane that has a table is left alone (a client's newer push stands)")
got = A.prefix_sets_restore(Sh(down=True))
check(got["state"] == "failed" and "cannot be read" in got["why"],
      f"a dataplane that cannot be read: failed, and it did not raise: {got}")
sh = Sh(ok=False)
got = A.prefix_sets_restore(sh)
check(got["state"] == "failed" and "refused" in got["why"],
      "a dataplane that refuses: failed, not an exception")
open(P, "w").write("{")
check(A.prefix_sets_restore(Sh())["state"] == "failed",
      "a kept document that cannot be loaded is a failure, said once, and the dataplane forwards")
A.prefix_sets_forget()

print("=== the keeper says it once ===")
said = []
rec = lambda sev, text: said.append((sev, text))  # noqa: E731
last = A.prefix_sets_keeper_step(
    lambda: {"state": "restored", "sets": 2, "prefixes": 3}, rec, "x")
check(last == "" and said and said[-1][0] == "notice"
      and "2 sets, 3 prefixes" in said[-1][1], f"restored: a notice, and the failure is forgotten: {said[-1]}")
said.clear()
last = A.prefix_sets_keeper_step(
    lambda: {"state": "failed", "why": "the dataplane cannot be read (x)"}, rec, "")
check(last == "the dataplane cannot be read (x)" and len(said) == 1
      and said[0][0] == "warning", "the first failure is said")
last = A.prefix_sets_keeper_step(
    lambda: {"state": "failed", "why": "the dataplane cannot be read (x)"},
    rec, last)
check(len(said) == 1, "the same failure ten seconds later is not said again")
last = A.prefix_sets_keeper_step(lambda: {"state": "failed", "why": "other"},
                                 rec, last)
check(len(said) == 2, "a different reason is said")
for state in ("none", "loaded"):
    n = len(said)
    last = A.prefix_sets_keeper_step(lambda s=state: {"state": s}, rec, "old")
    check(last == "" and len(said) == n, f"{state}: silent")


def boom():
    raise RuntimeError("the worker is gone")


said.clear()
last = A.prefix_sets_keeper_step(boom, rec, "")
check(last == "the worker is gone" and said[0][0] == "warning",
      "a worker that cannot be asked is a failure said once, not a crash")

print("=== the lock ===")
with A.prefix_sets_lock():
    inside = True
check(inside, "prefix_sets_lock() can be taken and given back")
with A.prefix_sets_lock(os.path.join(D, "no", "dir", "x")):
    inside = True
check(inside, "with nowhere to lock it does not stop the push")

print()
print(f"{fail} FAILURES" if fail else "ALL TESTS PASSED")
sys.exit(1 if fail else 0)
