# Checking the first boot

This page says what to look at on the first boot without the medium to know that the installation is valid.

# What the console should show

* The self-test report, **without any** `**[FAIL]**` **line**.
* Among the lines, `binary API registered, so pools can be configured`. Without it, the box routes and answers, but no pool can be created.
* If you answered with a management card: a `managed on <card>` line with the address below it. That is how you reach the box without going back to the console. If you answered `none`: the `[info] no management network was asked for at install time` line.
* `the dataplane runs in a container on this box` and `backplane: 128.0.0.0/8 in VRF prisma-bp, out of the main table`.

## What the backplane line means

The installed box runs the dataplane, routing, the management plane (where the VTY lives) and the CGNAT records exporter in containers. The management plane talks to the system over an internal network on `128.0.0.0/8`, which sits in its own routing table (a VRF, a routing table kept separate from the main one). That is why real addresses in `128.x` remain reachable, by the box and by subscribers.

# What to check in the VTY

* `show version` answers with the version of Prisma Routing, the dataplane and routing.
* You can log in with the password set during installation.


:::info
Each version's medium is installed to disk and booted without the medium before it is published. Booting the live image proves it boots, not that it produces an appliance that works.

:::

# How to know it worked


:::success
Self-test **without** `[FAIL]` and `show version` answering: the installation is valid. "Ready" alone is not enough: it is the binary API line that says a pool can be created. The next step is [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).

:::
