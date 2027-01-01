# The other show commands

This page brings together the `show` commands that have no page of their own, grouped by subject. Use it as a quick reference to find the right command. It is part of [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm).


:::info
**In short:** the list is split into three pages by subject (configuration and interfaces; system and versions; routing, PPPoE and integrations). Three commands with richer output have a page of their own: `show system load`, `show traffic by-set` and `capture`. What the box itself does not answer is passed to FRR's `vtysh`, so the full FRR syntax applies after the first word.

:::

# An example

```
prisma> show configuration compare
```

It shows the differences between the candidate (what you typed and have not applied yet) and the configuration in effect, or `no differences`. It is the command for "what am I about to apply?".

# Guide to the pages

| Page | What it answers |
|------|-----------------|
| [The other show commands: configuration and interfaces](/s/wiki-en/doc/the-other-show-commands-configuration-and-interfaces-CHhJQrRUnb) | The candidate configuration and the one in effect, rollback, interfaces, cards, LACP and tunnels |
| [The other show commands: system and versions](/s/wiki-en/doc/the-other-show-commands-system-and-versions-tTNUpcGLYp) | CPU, memory, card settings, management, load, tuning, logging, uptime, version and license |
| [The other show commands: routing, PPPoE and integrations](/s/wiki-en/doc/the-other-show-commands-routing-pppoe-and-integrations-Ro6Dc4wkCy) | Routes, BGP, OSPF, IS-IS, BFD, policies, NAT64, PPPoE, RADIUS, SNMP and the event log |
| [show system load: how far from the limit](/s/wiki-en/doc/show-system-load-how-far-from-the-limit-2icq09kusg) | How loaded forwarding is, per worker, and how much more it can carry |
| [show traffic by-set: traffic by content](/s/wiki-en/doc/show-traffic-by-set-traffic-by-content-zprO8oiS3i) | How much of the traffic belongs to each set of prefixes (YouTube, Netflix…) |
| [capture: one subscriber's packets](/s/wiki-en/doc/capture-one-subscribers-packets-kfdgJZa7sh) | How to capture a subscriber's traffic for a few seconds and read the summary per port |

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the page that brings this subject together
