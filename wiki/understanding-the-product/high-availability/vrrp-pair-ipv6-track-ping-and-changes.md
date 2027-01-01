# VRRP pair: IPv6, track, ping and changes

This page gathers the virtual router rules that catch people most often in practice: IPv6 and NAT64, `track`, pinging the virtual address, the switchover time and what happens when you change a router.


:::info
**In short:** IPv6 goes under the same `vrid`; `track` must take the priority below the peer's; monitor the box's own address, not the virtual one; and changing a virtual router that already exists causes two switchovers.

:::

# IPv6 and a NAT64 pool in the pair

An IPv6 address under the same `vrrp <vrid>` (a link-local first, then the global one) builds that id's IPv6 virtual router beside the IPv4 one. It has the same priority, the same `track` and the same preempt.

That is what makes a NAT64 pool fail over: the IPv6 subscribers' gateway follows the box that holds the public addresses.

* The IPv6 virtual MAC is `00:00:5e:00:02:<vrid>`.
* `commit check` refuses an IPv6 router with no link-local.
* `commit check` warns when a pair has a NAT64 pool and no IPv6 router.

# `track`: the failure the rest does not cover

A box with its uplink pulled stays alive and keeps advertising. It holds the gateway address and reaches nothing. With `track`, the priority drops by the decrement and the peer takes over.

* Choose the decrement so that the drop takes the priority **below** the other one's (200 − 150 = 50, below 100).
* A router sees a tracked interface as up only when it has an address of the router's family.
* For the IPv6 router, the box enables IPv6 on the tracked interface by itself.
* For IPv4, the tracked interface needs an IPv4 address, and `commit check` warns when it has none.

# The virtual address does not answer ping

A box that does not own the address does not answer ICMP for it. This is the RFC 5798 default (section 6.4.3).

* Monitoring should ping each box's **own** address: that is what tells you whether that box is alive.
* The virtual address only tells you which of the two holds it.
* Forwarding **through** it works normally.

# Timing, preempt and changes

* **Advertisement interval:** not configurable. It is the RFC default of one second, which puts a switchover at around three and a half seconds. It must be the same on both boxes, and a per-box setting would be a per-box way to get it wrong.
* **Preempt on:** the configured priority decides. A box that comes back takes the service back: the pair ends up where the configuration says, not where the last failure left it.
* `**commit check**`**:** refuses what `commit` could not apply: a virtual router without an address, and a `track` or a `vrrp` on an interface the dataplane does not have.


:::warning
**Changing a virtual router is a switchover, not a tweak.** A virtual router is not edited in place. Any field changed on a router that already exists makes the box stop advertising while it is rebuilt. The peer takes over the address and preempt gives it back: two elections, a few seconds apart, and connections in progress drop in both. `commit` tells you this before applying. Creating a new router costs nothing, because there is no address to lose.

:::

# Next step

* [What the acceptance test measures](/s/wiki-en/doc/what-the-acceptance-test-measures-oNQi3ljD6I)
