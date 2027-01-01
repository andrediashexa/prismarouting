# Three routing traps

This page gathers three routing problems that give no obvious error anywhere. Read it when an adjacency does not come up or a BGP session drops for no apparent reason.

# 1. Inherited MTU stalls OSPF

The **MTU** is the largest packet an interface accepts. The `linux_cp` TAP (the copy of the port that Linux and FRR see) comes with the MTU of the dataplane interface: 1500, the box's default since 0.152.1, or 9000 on a box installed before it.

An interface that inherits this value without the other side agreeing leaves the OSPF adjacency stuck in Exchange.

**What to do:** set it with `mtu` inside the `interface` block. It changes the dataplane interface **and** its TAP, together.

The same goes for OSPFv3: it also compares MTU before completing the adjacency, and stalls the same way, with no log saying why. `commit check` warns when the two halves of the interface disagree. `ipv6 ospf6 mtu-ignore` is the way out when the two sides cannot be made equal.

# 2. IS-IS does not run over IP

IS-IS runs directly over the link, not over IP. That changes what must be right for the adjacency to come up, and a diagnosis done by IP address does not see the problem.

# 3. CGNAT eating its own control plane

The **control plane** is the box's own traffic: BGP sessions, OSPF and IS-IS adjacencies.


:::warning
**If a public pool contains a peering address, the BGP session drops intermittently with nothing obvious anywhere.**

BGP sessions and OSPF/IS-IS adjacencies terminate on **the box's own** addresses. `bpa-out2in` runs on the `ip4-unicast` arc, before `ip4-lookup` and therefore before `ip4-local` decides the packet is local — that is, CGNAT sees the BGP packet first.

:::

Two defenses, both mandatory in the product:


1. Creating a pool **is refused** when the public set contains an address configured on a local interface. The error names the address and the interface.
2. An address configured **after** the pool cannot be refused. It is reported at error level in `show logging` — an operator reads that, not the VPP process's stderr.

In practice, pool addresses are normally **not** interface addresses: they reach the box through a route from the upstream, not through local configuration.

# See also

* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the overview
* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — `mtu` and the OSPF and IS-IS lines on the port
