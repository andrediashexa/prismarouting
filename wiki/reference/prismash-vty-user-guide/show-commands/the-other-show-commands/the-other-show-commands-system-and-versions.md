# The other show commands: system and versions

This page lists the `show` commands that describe the machine: CPU, memory, cards, management, load, uptime and versions. Use it to check that the box is tuned the way you configured it, and what applies at this boot.


:::info
**In short:** several of these commands show two things side by side: **the configured** (what applies from the next boot) and **what is in effect** at this boot. When the two differ, a boot is still missing.

:::

# Example

```
prisma> show system uptime
```

It shows since when the box, the dataplane (VPP) and routing (FRR) have been up, and why the dataplane last started, on the `started by:` line.

# CPU, memory and cards

| Command | Shows |
|---------|-------|
| `show system cpu` | Which cores do what: the configured and what is in effect |
| `show system cpu cores` | Each logical CPU, one per line: socket, core, NUMA node, HT siblings, the plane it serves at this boot (control plane, main thread, worker N or none) and how busy it is, with steal separately, measured over one second |
| `show system memory` | RAM per role: the configured and what is in effect |
| `show system hardware` | The cards' settings: the SFP+ modules `ixgbe` does not list and the receive and transmit ring, with what the installed card takes; the configured, which applies from the next boot, and what this boot has |

**How to read** `**show system cpu cores**`**:** a CPU where a VPP thread polls is marked `polling`. It appears close to 100% busy no matter what it forwards. On a worker, VPP's own busy appears alongside, and that is the real load.

Some terms: a **worker** is a dataplane thread that forwards packets. **Polling** means the worker asks the card all the time whether a packet has arrived, which is why the CPU always looks full. **Steal** is the time the hypervisor took away from the virtual machine.

# Load and tuning

| Command | Shows |
|---------|-------|
| `show system load [seconds <1-60>]` | How loaded forwarding is, per dataplane worker, over a window of a few seconds (5 by default). See [show system load](/s/wiki-en/doc/show-system-load-how-far-from-the-limit-2icq09kusg) |
| `show system tuning advice [seconds <1-60>] [host-topology]` | This box's tuning judged from what it has and measures over a window of a few seconds (5 by default): each finding with the measurement, the threshold and why, and what to change, on the box and, on a virtual machine, on the host. It changes nothing |
| `show traffic by-set` | Traffic counted by the sets of prefixes the API client defined. See [show traffic by-set](/s/wiki-en/doc/show-traffic-by-set-traffic-by-content-zprO8oiS3i) |

# Management and logging

| Command | Shows |
|---------|-------|
| `show system management` | Which VRF the box's management is in: the configured and what the host has in effect (the rules, the services that answer in that VRF and the interfaces in it). The step by step is in [Management in a VRF of its own](/s/wiki-en/doc/management-in-a-vrf-of-its-own-tTlK811qdt) |
| `show system logging` | Where the box's event log goes: each syslog destination configured in `system` > `logging` and whether the watcher is managing to deliver (`sending`, `not reached: <reason>`), with how many events it has sent |

# Uptime, versions and license

| Command | Shows |
|---------|-------|
| `show system uptime` | Since when the box, the dataplane (VPP) and routing (FRR) have been up, the reason for the last boot when it was recorded (`system reboot by <account>`; otherwise `not recorded`) and when the version was installed |
| `show version` | The versions of Prisma Routing, VPP and FRR, **which build the loaded dataplane is**, **which routing daemons are running** and an `uptime` line with the box's and the dataplane's time. See [show hardware and show version](/s/wiki-en/doc/show-hardware-and-show-version-the-cards-and-the-versions-n70eYTDJRD) |
| `show license` | The software license: free (GPL-3.0-or-later), with no key to buy and no license needed to run it, where the code is, and the link for anyone who wants to make a donation to the maintainer |

**How to read** `**show system uptime**`**:** a dataplane newer than the box appears as `restarted after the boot`. Since 0.151.14, the `started by:` line says **why**, as the box recorded it:

* the boot;
* a `system dataplane restart`;
* an upgrade;
* or `nothing recorded: unexpected`, when nothing on the box asked for it. This is the case to investigate.

# See also

* [The other show commands](/s/wiki-en/doc/the-other-show-commands-YB5CK9t6oP) — the guide to these pages
