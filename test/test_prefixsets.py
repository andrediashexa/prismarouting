#!/usr/bin/env python3
"""
Traffic counted by named set of prefixes (#701): what a push is refused for,
the file the dataplane reads, the counters as the API and the screen carry
them, and the administrator-only change behind SetPrefixSets.

WHY THESE. The donut prisma-web draws is "share of the bytes": a screen that
overflowed 79 columns at a terabyte, a share that did not add up to 100% with
"other" in it, or a push that was half applied after one bad prefix would each
make the number wrong without making anything fail.
"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src", "prismash"))
import prefixsets as P  # noqa: E402
import apiserver as A  # noqa: E402
import tempfile  # noqa: E402

# prefix_sets_change() keeps what it accepts (#713): in a file of its own here, never
# in the box's.
A.PREFIX_SETS_PATH = os.path.join(tempfile.mkdtemp(), "prefix-sets.json")

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")
    else:
        print(f"  [ ok ] {msg}")


def refused(sets):
    try:
        P.check(sets)
    except ValueError as e:
        return str(e)
    return None


print("=== check(): what a push is refused for ===")
lines, n_sets, n = P.check([("YouTube", ["142.250.0.0/15", "2a00:1450::/32"]),
                            ("Empty", [])])
check(lines == ["YouTube 142.250.0.0/15", "YouTube 2a00:1450::/32",
                "Empty -"] and (n_sets, n) == (2, 2),
      f"the file is one `<set> <prefix>` a line, `-` for a set with none: "
      f"{lines}")
check("host bits" in (refused([("a", ["10.0.0.1/8"])]) or ""),
      "a prefix with bits beyond its length is refused, not masked")
check("host bits" in (refused([("a", ["2001:db8::1/32"])]) or ""),
      "and so is an IPv6 one")
check("a" in (refused([("a", ["10.0.0.0"])]) or ""),
      "a bare address is refused with the set named")
check(refused([("a b", ["10.0.0.0/8"])]) is not None, "a space in a name")
check(refused([("é", ["10.0.0.0/8"])]) is not None, "a non-ASCII name")
check(refused([("x" * 64, ["10.0.0.0/8"])]) is not None, "a 64-character name")
check(refused([("x" * 63, ["10.0.0.0/8"])]) is None, "a 63-character name")
check(refused([("other", [])]) is not None, "`other` is the row for no set")
check(refused([("a", []), ("a", [])]) == "set a: named twice", "a name twice")
check(refused([]) is not None, "an empty push is `clear`, not a push")
check(refused([("a", ["nonsense"])]) is not None, "text that is no prefix")
check(refused([("a", [None])]) is not None, "a prefix that is not text")
check(refused([(i, ["1.0.0.0/8"]) for i in (1,)]) is not None,
      "a name that is not text")
check(refused([(f"s{i}", []) for i in range(P.MAX_SETS + 1)]) is not None,
      f"more than {P.MAX_SETS} sets")
check(refused([(f"s{i}", []) for i in range(P.MAX_SETS)]) is None,
      f"{P.MAX_SETS} sets")

print("=== rows() and render() ===")
D = [{"name": "YouTube", "n_prefixes": 3, "bytes_in": 3 * 10**12,
      "bytes_out": 10**9, "packets_in": 9, "packets_out": 1,
      "loaded_at": 1797600000},
     {"name": "Netflix", "n_prefixes": 2, "bytes_in": 10**12,
      "bytes_out": 5 * 10**8, "packets_in": 3, "packets_out": 1,
      "loaded_at": 1797600000},
     {"name": "", "is_other": 1, "bytes_in": 2 * 10**11, "bytes_out": 10**10,
      "packets_in": 1, "packets_out": 1, "loaded_at": 1797600000}]
r = P.rows(D)
check(r["loaded"] and r["loaded_at"] == 1797600000 and len(r["sets"]) == 2,
      "loaded, with its time and two sets")
check(r["other"]["name"] == "other" and r["other"]["bytes_in"] == 2 * 10**11,
      "the traffic in no set is `other`, whatever name the dataplane gave")
off = P.rows([])
check(not off["loaded"] and off["loaded_at"] == 0 and off["sets"] == [],
      "no details is counting off, not an error")
check(P.rows(None)["loaded"] is False, "and so is no answer at all")
scr = P.render(r)
check(max(len(x) for x in scr) <= P.WIDTH,
      f"every row fits {P.WIDTH} columns at a terabyte: "
      f"{max(len(x) for x in scr)}")
check(scr[2].lstrip().startswith("YouTube") and
      scr[3].lstrip().startswith("Netflix"),
      "the sets come largest first")
check("71.4%" in scr[2] and "23.8%" in scr[3] and "4.8%" in scr[4],
      "the download shares add up (71.4 + 23.8 + 4.8): other is in the total")
big = P.rows([{"name": "n" * 63, "n_prefixes": 2000000,
               "bytes_in": 9 * 10**17, "bytes_out": 9 * 10**17,
               "loaded_at": 1}])
check(max(len(x) for x in P.render(big)) <= P.WIDTH,
      "the widest name, count and size still fit")
check(P.render(off)[0].startswith("no prefix sets loaded"),
      "counting off says so and says what to do")
zero = P.rows([{"name": "a", "n_prefixes": 1, "loaded_at": 1}])
check(all("%" not in x or "-" in x for x in P.render(zero)[2:]),
      "no traffic yet: a share is `-`, not a division by zero")

print("=== the API's reading and change ===")
f = A.prefix_sets_fields(r)
check(f["loaded"] and f["scope"] == P.SCOPE and
      f["sets"][0]["name"] == "YouTube" and f["other"]["name"] == "other",
      "the fields carry the sets, `other` and the scope")


class Sh:
    def __init__(self, caps, ok=True):
        self.caps, self.ok, self.pushed, self.cleared = caps, ok, None, 0

    def prefix_sets_push(self, sets):
        self.pushed = sets
        return (True, "") if self.ok else (False, "the dataplane refused")

    def prefix_sets_clear(self):
        self.cleared += 1
        return (True, "") if self.ok else (False, "the dataplane refused")

    def prefix_sets_counters(self):
        return r


import prismash  # noqa: E402
ADMIN = {prismash.CAP_ALL}
got = A.prefix_sets_change(Sh(set()), {"sets": [("a", ["10.0.0.0/8"])]})
check(got.get("code") == "denied", "not an administrator: denied")
sh = Sh(ADMIN)
got = A.prefix_sets_change(sh, {"sets": [("a", ["10.0.0.0/8"]),
                                         ("b", ["2001:db8::/32"])]})
check(got == {"sets": 2, "prefixes": 2} and len(sh.pushed) == 2,
      f"an administrator's push is counted and handed on: {got}")
sh = Sh(ADMIN)
got = A.prefix_sets_change(sh, {"sets": [("a", ["10.0.0.1/8"])]})
check(got.get("code") == "invalid" and sh.pushed is None,
      "a bad prefix is INVALID and nothing is handed to the dataplane")
sh = Sh(ADMIN)
got = A.prefix_sets_change(sh, {"sets": []})
check(got == {"sets": 0, "prefixes": 0} and sh.cleared == 1 and
      sh.pushed is None, "an empty list turns counting off")
got = A.prefix_sets_change(Sh(ADMIN, ok=False),
                           {"sets": [("a", ["10.0.0.0/8"])]})
check(got.get("code") == "unavailable", "a dataplane that refuses: unavailable")
got = A.prefix_sets_read(Sh(set()))
check(got["rows"] is r and "YouTube" in got["text"],
      "the reading carries the rows and the screen from one measurement")

import prefixsets as P2  # noqa: E402
print("=== the two figures a row is drawn from ===")
check(P2._share(1, 4).strip() == "25.0%" and P2._share(1, 0).strip() == "-",
      "a share is a percentage with one decimal, and a dash when the whole is nothing")
check(P2._human(999) == "999 B" and P2._human(1500) == "1.5 KB"
      and P2._human(2_000_000_000) == "2.0 GB",
      "a size is in decimal units, as a link's bytes are counted")

print()
print(f"{fail} FAILURES" if fail else "ALL TESTS PASSED")
sys.exit(1 if fail else 0)
