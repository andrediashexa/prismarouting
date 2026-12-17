#!/usr/bin/env python3
"""
schedule.py (#666): the moment a `commit at` or `system reboot at` names, the
slot that keeps it on disk across the session that typed it, and the decision
of when it is due, late or still to come.
"""
import os
import sys
import tempfile
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src", "prismash"))
import schedule as S  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")
    else:
        print(f"  [ ok ] {msg}")


# Wednesday 2026-12-16 15:00 local.
NOW = time.mktime((2026, 12, 16, 15, 0, 0, 0, 0, -1))


def at(*w):
    got, why = S.parse_when(list(w), NOW)
    return (S.stamp(got) if got else None), why


print("=== the moment ===")
check(at("03:00") == ("2026-12-17 03:00", None),
      "03:00 at 15:00 is tomorrow's: today's has passed")
check(at("16:30") == ("2026-12-16 16:30", None), "16:30 is today's")
check(at("15:00")[0] == "2026-12-17 15:00",
      "the minute it is now is not 'in a minute': tomorrow's")
check(at("tomorrow", "04:15") == ("2026-12-17 04:15", None), "tomorrow 04:15")
check(at("today", "23:59") == ("2026-12-16 23:59", None), "today 23:59")
check(at("friday", "04:30") == ("2026-12-18 04:30", None), "the next friday")
check(at("wednesday", "16:00") == ("2026-12-16 16:00", None),
      "wednesday at a time still ahead is today")
check(at("wednesday", "14:00") == ("2026-12-23 14:00", None),
      "wednesday at a time that has passed is the week after")
check(at("2026-12-20", "01:00") == ("2026-12-20 01:00", None), "a date")
check(at("in", "90", "minutes") == ("2026-12-16 16:30", None), "in 90 minutes")
check(at("in", "2", "hours") == ("2026-12-16 17:00", None), "in 2 hours")
check(at("FRIDAY", "04:30")[0] == "2026-12-18 04:30", "case does not matter")

print("=== the helpers ===")
check(S._hhmm("03:00") == (3, 0) and S._hhmm("3:00") == (3, 0)
      and S._hhmm("24:00") is None and S._hhmm("03:5") is None
      and S._hhmm("0300") is None, "_hhmm: HH:MM, minutes in two digits")
check(S.stamp(S._at(time.localtime(NOW), (3, 0), 1)) == "2026-12-17 03:00"
      and S.stamp(S._at(time.localtime(NOW), (3, 0), 20)) == "2027-01-05 03:00",
      "_at: a day ahead, across the month's end")
check(S._bounded(NOW + 30, NOW)[0] is None
      and S._bounded(NOW + 3600, NOW) == (NOW + 3600, None)
      and S._bounded(NOW + 31 * 86400, NOW)[0] is None,
      "_bounded: not under a minute, not past the horizon")

print("=== what is refused, and why ===")
for words, part in ((("25:00",), "not a time"), (("3:5",), "not a time"),
                    (("noon",), "not a time"),
                    (("2026-12-16", "10:00"), "passed"),
                    (("2027-03-01", "01:00"), "30 days"),
                    (("in", "x", "hours"), "whole number"),
                    (("in", "5"), "whole number"),
                    (("in", "0", "minutes"), "passed"),
                    (("someday", "10:00"), "not a day"),
                    ((), "needed"),
                    (("a", "b", "c", "d"), "<HH:MM>")):
    got, why = S.parse_when(list(words), NOW)
    check(got is None and part in why, f"{' '.join(words) or '(nothing)'}: {why}")

print("=== a slot is a file ===")
d = tempfile.mkdtemp()
slot = S.Slot(d, "commit")
check(slot.read() is None, "nothing pending reads as None")
slot.arm(NOW + 3600, "ana", S.config_hash("running"), "hostname a\nmtu 1500\n")
p = slot.read()
check(p["when"] == NOW + 3600 and p["by"] == "ana"
      and p["base"] == S.config_hash("running")
      and p["body"] == "hostname a\nmtu 1500\n" and p["kind"] == "commit",
      f"what was armed is read back whole: {p}")
check(not os.path.exists(slot.path + ".new")
      and oct(os.stat(slot.path).st_mode & 0o777) == "0o660",
      "written whole, renamed into place, readable by the role's group only")
slot.clear()
slot.clear()
check(slot.read() is None, "clear removes it, and clearing nothing is fine")
open(slot.path, "w").write("# prisma-routing scheduled commit\n# when soon\nx\n")
check(slot.read()["when"] == 0.0 and S.due(slot.read(), NOW) == "late",
      "a file that cannot be parsed is read as long past, never as nothing "
      "pending - and long past is dropped and said, not applied")
open(slot.path, "w").write("garbage\n")
check(slot.read() is not None, "and a file with no header is still pending")
check(S.Slot("/nonexistent/x", "reboot").read() is None,
      "a directory this account cannot read answers None, as the banner needs")

print("=== when it is due ===")
pend = {"kind": "reboot", "when": NOW, "by": "ana", "base": "-", "body": ""}
check(S.due(pend, NOW - 1) == "wait", "before its moment: wait")
check(S.due(pend, NOW) == "run" and S.due(pend, NOW + 15) == "run",
      "at its moment and on the next poll: run")
check(S.due(pend, NOW + S.LATE_SECONDS) == "run"
      and S.due(pend, NOW + S.LATE_SECONDS + 1) == "late",
      "past the allowance a box that was off does not catch up")

print("=== the screen ===")
check(S.rows([]) == ["nothing is scheduled"], "nothing says so")
r = S.rows([{"kind": "reboot", "when": NOW + 7200, "by": "ana"},
            {"kind": "commit", "when": NOW + 3660, "by": "b" * 40}], NOW)
check(r[0].startswith("commit") and "in 1h01m" in r[0] and r[1].startswith(
    "system reboot") and "in 2h00m" in r[1], f"soonest first, in h and m: {r}")
check(max(len(x) for x in r) <= 79, "no row past 79, at the widest account")
check(S.config_hash("a") != S.config_hash("a\n") and len(S.config_hash("")) == 64,
      "a hash of the text, so one more newline is a different configuration")

print()
if fail:
    print(f"{fail} FAILURES")
    sys.exit(1)
print("ALL TESTS PASSED")
