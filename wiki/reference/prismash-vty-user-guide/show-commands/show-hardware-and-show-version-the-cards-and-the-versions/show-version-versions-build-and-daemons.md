# show version: versions, build and daemons

This page shows how to read `show version`: the versions, which build the dataplane is using right now and which routing daemons are up. The box sends you here when a `show bgp`, a `show ospf` or a `show isis` does not answer, and when a `commit` refuses a routing instance.


:::info
**In short:** the screen names the running daemons and the stopped ones, one by one. If `plugin:` differs from the first line, the box was upgraded and the dataplane still runs the old build until a reboot or `system dataplane restart`.

:::

# Example

```
prisma> show version
Prisma Routing 0.67.0 (a1b2c3d)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
  api:       one connection (vpp_papi)
  routing:   FRRouting 10.7.1
  daemons:   running  bgpd mgmtd ospfd staticd zebra
             stopped  isisd ospf6d
             a stopped daemon takes the configuration that needs it and reaches
             nothing; enable it in /etc/frr/daemons and restart frr
```

# How to read each line

| Line | What it means | Normal vs. problem |
|------|---------------|--------------------|
| `Prisma Routing` | The version of what is installed on disk | The suffix in parentheses identifies the tree the build came from. Ending in `-dirty`, it is **not** a published version (below) |
| `dataplane:` | The VPP version |                    |
| `plugin:` | The version of the **dataplane loaded right now**, read from the box itself | Normal: same as the first line. Different: a reboot is missing after an upgrade (below) |
| `api:` | How this session talks to the dataplane | `one connection (vpp_papi)` is normal. `vat2, a process per message` works, is much slower per message, and comes with the reason below it |
| `routing:` | The FRR version |                    |
| `daemons:` | The routing daemons running and stopped, by name | A stopped daemon gets the configuration that depends on it and reaches nothing |
| `uptime:` | After the daemons: how long the box and the dataplane have been up |                    |

# The stopped daemons

The daemons line says what to do: enable the daemon in `/etc/frr/daemons` and restart `frr`.

* If the stopped one is one that FRR brings up on its own, the message is different. In that case FRR has not finished coming up, and editing `/etc/frr/daemons` changes nothing.
* The stopped ones appear **by name**, not as a gap in the list of running ones. Whoever lands here came from a message that named **one** daemon, and searching for a word that is not there is exactly how you reach the wrong conclusion.

## When FRR does not answer

The screen says so, and not "no daemon running":

```
  daemons:   FRR is not answering, so which daemons are running is not known
             this box's routing control plane is down rather than idle:
             'systemctl status frr' and its journal say why
```

These are different failures, with different fixes:

| What happens | Fix |
|--------------|-----|
| FRR does not answer: the control plane is down | Bring FRR up (`systemctl status frr` and the journal say why it went down) |
| FRR answers with nothing up: the daemons were never enabled | Edit `/etc/frr/daemons` |

Reading the first as the second sends you to edit a file on a box that would not have read it.

# Which build is really forwarding

The `plugin:` line is the version of the **dataplane loaded right now**. The first line, `Prisma Routing`, is the version of what is on disk. Almost always the two are the same, and the box says nothing more.

They split at a predictable moment: **between an upgrade and the next boot**. An upgrade replaces the dataplane on disk and **does not restart** the running dataplane, on purpose, because restarting it drops every session on the box. Until the reboot, the VTY, the self-test and the collector are already the new version, while the part that translates packets is still the old one. The screen says so:

```
prisma> show version
Prisma Routing 0.68.0 (9f8e7d6)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
             this is the build the dataplane was loaded with at the last boot,
             and it is not the Prisma Routing build above. An upgrade replaces
             bpa_plugin.so on disk and does not restart the dataplane, so until
             this box is rebooted, or 'system dataplane restart' is run, it
             goes on translating with the old one - and both of those end every
             session it is carrying.
```

It is not a fault, it is a state, and it is a state that **you choose when to end**.


:::warning
Restarting the dataplane, by reboot or by the command the message itself names, loads the new version and **drops every translated session** the moment the command is given. That is why the box informs and does not act on its own: it is a maintenance window, not a routine task.

:::

**The** `**-dirty**` **suffix.** If the suffix in parentheses ends in `-dirty`, that build is **not** a published version: it came from a tree with uncommitted changes. This must be visible before any investigation starts down the wrong path.

## When the dataplane does not answer

The line says so, and not "no plugin":

```
  plugin:    the dataplane is not answering, so its build is not known
             this box is not forwarding at all rather than forwarding with an
             old build: 'systemctl status vpp' and its journal say why the
             dataplane is silent
```

If the dataplane answers while up **without the CGNAT plugin loaded**, the message is different, because the fix is different: then the box forwards and translates nothing.

# What this screen does not check

The comparison above is between **two** files: the one on disk and the one the dataplane loaded. The `Prisma Routing` line is a statement about some thirty files, and the other twenty-eight are not checked here, on purpose. `show version` is run all the time, and redoing the check every time would be costly just to say that all is well.

The **boot self-test** checks them all, once per boot, against the list the install left on the box. If any file is not of the version the box reports, that is where it shows up, with the file name. The [Operation and diagnostics](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX) page describes that line and what to do with it.

# See also

* [show hardware and show version](/s/wiki-en/doc/show-hardware-and-show-version-the-cards-and-the-versions-n70eYTDJRD) — the overview
* [The other show commands: system and versions](/s/wiki-en/doc/the-other-show-commands-system-and-versions-tTNUpcGLYp) — `show system uptime` and the other system commands
