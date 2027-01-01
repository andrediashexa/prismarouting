# Running the pair day to day

This page gathers the routine care for an active/standby pair that is already built.


:::info
**In short:** identical, versioned configuration, `peer.conf` always copied again, `show cgnat ha` after every change and monitoring on each box's **own** address.

:::

# Routine care

* **Keep the configuration of both boxes identical and versioned.** Copy the `peer.conf` again whenever you change the peer: the `commit` refusal only sees what the file says, and the file has an age.
* **Check with** `**show cgnat ha**` **after every change.** It shows the role of each virtual router, the virtual MAC, the priority the box is **advertising** and whether the two map the same way. The advertised priority is not the configured one when something tracked is down: a box advertising less than it was configured with has a cable out, not a VRRP problem.
* **To look at a single port**, `show interface <name>` tells you whether that port is holding the service address or waiting.
* **At boot**, the console self-test tells you whether the virtual routers in the saved file are actually in the dataplane, and how many are holding an address and how many are on standby. A `vrrp` the dataplane refused does not appear in `show running-config`; without that self-test line, the peer would be left alone with nobody knowing.
* **To take the box that holds the service into maintenance**, follow the recipe *Doing maintenance on a box that is part of a pair*, in [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip): lower the priority, check on both boxes, do the work, restore.
* **Treat a switchover as a window:** subscribers come back on the same addresses, but connections in progress drop.
* **Monitor each box's own address**, not the virtual one.
* **If you run BPA (dynamic mode)**, remember that the block is **not** reproducible by formula: there, the failover really does change the subscriber's block.

# See also

* [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL) — the overview
* [Build an active/standby pair](/s/wiki-en/doc/setting-up-an-activestandby-pair-YclNlmh15V) — the steps, in order, with what to check at each one
