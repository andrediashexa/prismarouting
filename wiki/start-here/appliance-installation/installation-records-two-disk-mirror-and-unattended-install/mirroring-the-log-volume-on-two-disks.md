# Mirroring the log volume on two disks

This page explains the mirror of the log volume on a second disk: why it exists, what it protects and how to follow its state.


:::info
**In short:** only the log volume is mirrored, not the system. If one disk dies, the records are still on the other. The default is not to mirror.

:::

# Why mirror

With a single disk, a single hardware failure loses **what is on that volume**. That is not the same as being down: an outage ends with a reinstall, and this loss does not end.

* The configuration trail is the dated proof of what the box was configured to do. In deterministic mode, it is half of the answer to a court order; the algorithm is the other half.
* The spill is records the collector **has not received yet**. A disk that takes them with it opens a hole in someone else's year of retention, and nothing on this box can rebuild it.

# The installer's question

When the machine has a second disk, the installer asks:

```
  This machine has another disk. The log volume - the configuration
  trail, and the records the collector has not received yet - can be
  kept on BOTH, so that one disk failing does not take it with it,
  which is a loss no reinstall undoes.
  The system is NOT mirrored: a dead system disk is a reinstall, and
  what is on the survivor can still be read on another machine.
  EVERYTHING ON THE DISK YOU CHOOSE IS DESTROYED.
  a) /dev/sdc         932G  WD Black 1TB
  none) one disk, no mirror   <- default

Mirror the log volume onto which disk [none]:
```


:::warning
**The default is** `**none**`**, and an empty Enter accepts the default.** A second disk inside the machine is not authorization to destroy what is on it. The final confirmation repeats **both** disks, because both are erased by the same `yes`.

:::

The second disk is refused when:

* it is the target disk;
* it is the boot medium;
* it is a partition instead of a whole disk;
* it is smaller than the size requested for the log volume (a mirror is the size of its smallest disk).

A box with **a single disk** is not asked, gets no array at all, and its self-test does not mention a mirror. Nothing changes for those with one disk.

# Why the volume, and not the system

The asymmetry is the mirror's reason for existing. Both sides were measured on a box that was installed and then powered on with one of the disks removed:

| Disk that dies | What was observed |
|----------------|-------------------|
| The mirror     | The box comes up normally. The volume stays mounted on the array running on one leg, what was written before the failure is still there, and the self-test says `[FAIL] the records mirror is DEGRADED: 1 of 2 disks` without anyone logged in |
| The system     | The machine does not get to load anything: it stays in the firmware. It is a reinstall. **The content of the surviving disk was read on another machine**, with that box powered off |

# What the self-test says afterwards

The boot self-test reports the mirror state at **every** boot. A mirror nobody watches silently becomes one disk, and then none.

| Line in the self-test | Meaning |
|-----------------------|---------|
| `[ ok ] records mirrored on 2 disks (...)` | Both disks, up to date |
| `[ ok ] ... synchronising 20.0%` | Both disks, still copying. Already protected |
| `[warn] the records mirror is REBUILDING` | Disk replaced, copy in progress |
| `[FAIL] the records mirror is DEGRADED` | **A disk died.** The next failure loses the year |
| `[FAIL] ... installed with a records mirror and is not using it` | The box was installed with a mirror and is not using any |

Right after installation the mirror is still synchronizing, in the background. The box can already be used: writes go to both disks from the first instant.

# How to know it worked

The self-test shows `[ ok ] records mirrored on 2 disks (...)` or, right after installation, `[ ok ] ... synchronising`.

# Next step

[Unattended installation](/s/wiki-en/doc/unattended-installation-Fp8qzFWaqE)
