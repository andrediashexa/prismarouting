"""
`commit at <when>` and `system reboot at <when>` (#666): an action the box
carries out by itself at a moment the operator named.

WHY THE BOX AND NOT THE SESSION. The operator who schedules a change for 03:00
is asleep at 03:00, and the session that typed it is long gone: the promise is
a file, as `commit confirmed`'s deadline is (#212), and a unit polls it. Two
slots, one `commit` and one `reboot`, so that what is pending can be read on
one screen and cancelled by one word.

AN ACTION IS NOT CARRIED OUT ON A BOX THAT CHANGED UNDER IT. A scheduled
commit records the running configuration it was written against; at the
moment, if the running configuration is not that one, somebody changed the box
in between and the commit would silently put the old candidate over their
work. It is refused, said, and the slot cleared.

A BOX THAT WAS OFF AT THE MOMENT DOES NOT CATCH UP. A reboot scheduled for 03:00
that finds the box coming up at 09:00 is not a reboot to do: it is the one the
box has just done. Past LATE_SECONDS the action is dropped, and the event says
so.

Pure: the Shell reads and acts, this parses, stores and decides.
"""
import hashlib
import os
import time

from system import is_number

#: How long after its moment an action may still be carried out. The unit
#: polls every 15 s, so this is the allowance for a busy dataplane, not for a
#: box that was off.
LATE_SECONDS = 600

#: The furthest ahead an action may be scheduled. A schedule outlives sessions
#: and upgrades; a month is a decision, a year is a forgotten file.
HORIZON_DAYS = 30

#: The soonest, so that "at 14:00" typed at 14:00 is refused as the mistake it
#: is rather than fired before the operator reads the answer.
MIN_SECONDS = 60

KINDS = ("commit", "reboot")

_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
         "sunday")

USAGE_WHEN = ("<HH:MM> | tomorrow <HH:MM> | <monday..sunday> <HH:MM> | "
              "<YYYY-MM-DD> <HH:MM> | in <n> minutes|hours")


def _hhmm(word):
    """(hour, minute) of `HH:MM`, or None."""
    h, sep, m = word.partition(":")
    if sep != ":" or not (is_number(h) and is_number(m)) or len(m) != 2 \
            or len(h) > 2:
        return None
    h, m = int(h), int(m)
    return (h, m) if h < 24 and m < 60 else None


def parse_when(words, now=None):
    """
    (epoch, None) for the moment `words` name, or (None, reason).

    `HH:MM` is the next such time, today if it is still ahead and tomorrow if
    it is not; a day name is the next such day, and the same day a week on
    when it is today and the time has passed. All in the box's own local time,
    which is what its clock and its `show clock` say.
    """
    now = time.time() if now is None else now
    local = time.localtime(now)
    if not words:
        return None, "a moment is needed: " + USAGE_WHEN
    w = [x.lower() for x in words]
    if w[0] == "in":
        if len(w) != 3 or not is_number(w[1]) or w[2] not in (
                "minute", "minutes", "hour", "hours"):
            return None, "in <n> minutes|hours: n is a whole number"
        return _bounded(now + int(w[1]) * (60 if w[2].startswith("minute")
                                           else 3600), now)
    if len(w) == 1:
        hm = _hhmm(w[0])
        if hm is None:
            return None, f"'{words[0]}' is not a time: " + USAGE_WHEN
        when = _at(local, hm, 0)
        if when <= now + MIN_SECONDS:
            when = _at(local, hm, 1)
        return _bounded(when, now)
    if len(w) == 2:
        hm = _hhmm(w[1])
        if hm is None:
            return None, f"'{words[1]}' is not a time: " + USAGE_WHEN
        day = w[0]
        if day == "today":
            return _bounded(_at(local, hm, 0), now)
        if day == "tomorrow":
            return _bounded(_at(local, hm, 1), now)
        if day in _DAYS:
            ahead = (_DAYS.index(day) - local.tm_wday) % 7
            when = _at(local, hm, ahead)
            if when <= now + MIN_SECONDS:
                when = _at(local, hm, ahead + 7)
            return _bounded(when, now)
        try:
            date = time.strptime(day, "%Y-%m-%d")
        except ValueError:
            return None, f"'{words[0]}' is not a day: " + USAGE_WHEN
        when = time.mktime((date.tm_year, date.tm_mon, date.tm_mday, hm[0],
                            hm[1], 0, 0, 0, -1))
        return _bounded(when, now)
    return None, USAGE_WHEN


def _at(local, hm, days):
    """The epoch of `hm` on the local day `days` after `local`'s."""
    return time.mktime((local.tm_year, local.tm_mon, local.tm_mday + days,
                        hm[0], hm[1], 0, 0, 0, -1))


def _bounded(when, now):
    if when < now + MIN_SECONDS:
        return None, "that moment has passed or is under a minute away"
    if when > now + HORIZON_DAYS * 86400:
        return None, f"more than {HORIZON_DAYS} days ahead"
    return when, None


def stamp(epoch):
    """`2026-12-17 03:00` in the box's local time."""
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(epoch))


def config_hash(text):
    """What a scheduled commit is bound to: the running configuration's text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Slot:
    """
    One pending action on disk: `kind`, when, who asked, and for a commit the
    configuration to apply and the hash of the one it was written against.
    Written whole and renamed into place, because the unit that reads it fires
    every few seconds and a half-written file is a configuration it would
    apply to itself.
    """

    def __init__(self, directory, kind):
        self.kind = kind
        self.path = os.path.join(directory, f"schedule-{kind}")

    def arm(self, when, who, base="", body="", umask=0o007):
        tmp = self.path + ".new"
        old = os.umask(umask)
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(tmp, "w") as fh:
                fh.write(f"# prisma-routing scheduled {self.kind}\n")
                fh.write(f"# when {int(when)}\n")
                fh.write(f"# by {who or '-'}\n")
                fh.write(f"# base {base or '-'}\n")
                fh.write(body)
            os.replace(tmp, self.path)
        finally:
            os.umask(old)

    def read(self):
        """{"kind", "when", "by", "base", "body"}, or None for nothing pending
        - and for a file this account cannot read, which the banner asks too.
        A file that cannot be parsed is pending and due, so the box acts on
        it (as ConfirmPending.read does) rather than dropping it."""
        try:
            with open(self.path) as fh:
                lines = fh.read().splitlines(True)
        except OSError:
            return None
        head, body = {}, []
        for line in lines:
            if line.startswith("# ") and not body:
                w = line[2:].split()
                if len(w) == 2:
                    head[w[0]] = w[1]
                continue
            body.append(line)
        try:
            when = float(head["when"])
        except (KeyError, ValueError):
            when = 0.0
        return {"kind": self.kind, "when": when, "by": head.get("by", "-"),
                "base": head.get("base", "-"), "body": "".join(body)}

    def clear(self):
        try:
            os.remove(self.path)
        except FileNotFoundError:
            pass


def due(pending, now=None):
    """
    "wait", "run" or "late" for one pending action: not yet, now, or past its
    moment by more than LATE_SECONDS (a box that was off, or a unit that was
    stopped) - which is dropped and not carried out.
    """
    now = time.time() if now is None else now
    if now < pending["when"]:
        return "wait"
    return "run" if now - pending["when"] <= LATE_SECONDS else "late"


def rows(pendings, now=None):
    """The `show schedule` rows for what is pending, each inside 79 columns."""
    now = time.time() if now is None else now
    if not pendings:
        return ["nothing is scheduled"]
    out = []
    for p in sorted(pendings, key=lambda p: p["when"]):
        left = max(0, int(p["when"] - now))
        h, m = divmod(left // 60, 60)
        what = "commit" if p["kind"] == "commit" else "system reboot"
        out.append(f"{what:<15}{stamp(p['when'])}  in {h}h{m:02d}m"
                   f"  by {p['by'][:24]}")
    return out
