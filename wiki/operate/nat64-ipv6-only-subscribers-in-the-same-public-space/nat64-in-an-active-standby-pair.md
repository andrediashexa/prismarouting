# NAT64 in an active/standby pair

This page shows what a NAT64 pool needs on top when it runs on an active/standby pair of boxes: an IPv6 gateway that follows the master box.


:::info
**In short:** the pair works as with IPv4. Nothing is synchronized between the boxes. The difference is that you need an IPv6 virtual router in VRRP, with the link-local first.

:::

# What already works as with IPv4

Nothing is synchronized between the boxes. In a deterministic pool, both put the same prefix on the same public address and the same block, because the block is computed from the configuration.

`subscriber-length` and `nat64-prefix` are part of the pair's mapping comparison. So `show cgnat ha` and the commit refusal on a diverging pair see both.

# The IPv6 gateway that follows the master

**VRRP** is the protocol in which two boxes share a "virtual" gateway address: whichever is master answers for it. An IPv6 address under a `vrrp <vrid>` on the subscribers' interface builds that id's IPv6 virtual router. It uses the IPv4 one's priority, tracking and preempt:

```
interface enp2s0
 ipv6 address 2001:db8:ffff::2/64
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 address fe80::1
 vrrp 1 address 2001:db8:ffff::1
 vrrp 1 priority 200
 vrrp 1 track enp1s0 decrement 150
 exit
```

Watch out for:

* **The link-local first** (RFC 5798). It is what the subscribers, or the BNG in front of them, point their route at. `commit check` refuses an IPv6 router with no link-local.
* **The box's router advertisements are not the virtual router's.** A subscriber that takes its default route from an advertisement points at the box's own link-local, which does not move in a switchover. Point at the virtual link-local.
* **Tracking is per family.** An IPv4 router tracking an IPv6-only subscriber side never sees it up, and `commit check` warns. Give that side an IPv4 address or track something else.
* On a pair whose virtual routers are all IPv4, `commit check` warns about each NAT64 pool: the IPv6 subscribers' gateway would not follow the master.

# What happens in a switchover

Measured in the lab with an IPv6-only subscriber: translated traffic came back between 2.8 and 4.0 seconds after a pulled uplink cable, a stopped dataplane and a killed dataplane. It always came back on the same public address and on a port of the same block.

Open connections drop, as with IPv4: a UDP flow comes back on a new port of the same block; a TCP connection is reset.


:::info
**A** `**mode bpa**` **NAT64 pool in a pair has no such measurement.** As with an IPv4 BPA pool, the new master allocates from scratch. So the subscriber's block, and possibly the address, changes in a switchover.

:::

# See also

* [Setting up an active/standby pair](/s/wiki-en/doc/setting-up-an-activestandby-pair-YclNlmh15V): the pair's step by step
* [NAT64 — IPv6-only subscribers in the same public space](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV)
