# Routing: BGP, OSPF and IS-IS

This page shows how routing sessions appear in the standard MIBs and which objects are worth alerting on.


:::info
**In short:** since 0.142.0, BGP, OSPF, OSPFv3 and IS-IS are served by the routing daemons themselves. Alert on `bgpPeerState` other than 6, `ospfNbrState` other than 8 and `isisISAdjState` other than 3. For IPv6 BGP, use the BGP4V2-MIB.

:::

# The routing MIBs

From version 0.142.0 on, routing sessions appear in the standard MIBs, served by the very daemons that run them. What the NMS reads is the daemon's state, not a copy of it.

| MIB | OID | What it returns |
|-----|-----|-----------------|
| BGP4-MIB | `.1.3.6.1.2.1.15` | each neighbor: session state, remote AS, updates, last error |
| OSPF-MIB | `.1.3.6.1.2.1.14` | neighbors and their states, interfaces, LSDB size |
| OSPFV3-MIB | `.1.3.6.1.2.1.191` | the same, for OSPFv3 |
| ISIS-MIB | `.1.3.6.1.2.1.138` | adjacencies and circuits |
| BGP4V2-MIB | `.1.3.6.1.3.5.1` | each BGP neighbor, **IPv4 and IPv6** (including *unnumbered* ones, via link-local): state, remote AS, errors and prefix counters per family. From 0.144.5 on |

Nothing needs to be configured beyond `snmp enabled yes`: the commit turns on the link between the routing daemons and the agent.

# What to alert on

| Object | Alert when | Meaning |
|--------|------------|---------|
| `bgpPeerState` (`.1.3.6.1.2.1.15.3.1.2.<neighbor address>`) | other than 6 | BGP session out of *established* |
| `ospfNbrState` | other than 8 | OSPF neighbor out of *full* |
| `ospfv3NbrState` (`.1.3.6.1.2.1.191.1.9.1.8`) | other than 8 | OSPFv3 neighbor out of *full* |
| `isisISAdjState` | other than 3 | IS-IS adjacency out of *up* |
| `bgp4V2PeerState` (`.1.3.6.1.3.5.1.1.2.1.13.1.<type>.<address>`, type 1 = IPv4, 2 = IPv6) | other than 6 | IPv6 (or IPv4) BGP session out of *established* |

The first four were checked by the product's tests on a real session (the OSPFv3 one from version 0.142.1 on). The BGP4-MIB only knows IPv4 neighbors; for an IPv6 neighbor, use `bgp4V2PeerState`.

# The routing table size

From version 0.142.1 on, the routing table size also answers: `inetCidrRouteNumber` (`.1.3.6.1.2.1.4.24.6.0`) counts IPv4 and IPv6 routes. (`ipCidrRouteNumber`, the old IPv4-only version, is not answered by the box's net-snmp.)

A sudden drop in this number is a session that went down taking its routes with it.

The table itself is left out on purpose: with the full internet table it is close to a million rows, and an NMS walking it would weigh on the box at every query.

# When you turn SNMP off


:::info
**When SNMP is turned off**, the routing daemons keep looking for the agent until the next time FRR (the routing software) restarts. FRR does not allow undoing this link while it is running, and `commit` warns about it. In that interval, the FRR log records a connection attempt every 15 seconds per daemon. At the next FRR start (a reboot, for example), the link goes away.

:::

# Next step

[NAT, VRRP and LACP](/s/wiki-en/doc/nat-vrrp-and-lacp-pB8ZpStrmo)
