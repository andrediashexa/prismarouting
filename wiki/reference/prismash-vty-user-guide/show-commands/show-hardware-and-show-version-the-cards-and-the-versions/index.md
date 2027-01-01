# show hardware and show version: the cards and the versions

This page explains two screens you open before any other on a new or unfamiliar box: `show hardware`, with the network cards the box has, and `show version`, with the versions of what is installed and running. It is part of [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm).


:::info
**In short:** `show interface` answers for the dataplane, and on a new box it comes back empty. `show hardware` answers which physical cards **Linux** sees, and marks the one that carries the default route (the path the box is reached over). `show version` gives the versions, which build the dataplane is using right now and which routing daemons are running or stopped.

:::

# An example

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

* The first line is the version installed on disk, and `plugin:` is the version of the dataplane loaded right now. Here they are the same: that is normal.
* `daemons:` lists the ones running and the ones stopped. Here `isisd` and `ospf6d` are stopped: an IS-IS or OSPFv3 configuration would reach nothing.

# Page guide

| Page | What it answers |
|------|-----------------|
| [show hardware: reading the list of cards](/s/wiki-en/doc/show-hardware-reading-the-list-of-cards-fV2OCh6vG2) | The columns, the MAC, each card's driver and what the box will do with it, and the line about what the dataplane already has |
| [show hardware: the default route and the cards the dataplane takes](/s/wiki-en/doc/show-hardware-the-default-route-and-the-cards-the-dataplane-takes-HuFYNEdUh5) | Which card carries the default route, which ones the dataplane will claim and what happens to management |
| [show version: versions, build and daemons](/s/wiki-en/doc/show-version-versions-build-and-daemons-vCABtwhgsV) | Which daemons are up, which build is really forwarding and what the screen does not check |

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the page that gathers this subject
* [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd) — how to hand the first card to the dataplane
