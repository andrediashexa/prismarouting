# NAT, VRRP and LACP

This page shows how the CGNAT timeouts and pools, the VRRP routers and the LACP bundles appear in the IETF and IEEE standard MIBs.


:::info
**In short:** timeouts come out through RFC 4008, pools through the NATV2-MIB (aggregate numbers only), VRRP through the VRRPV3-MIB and LACP through the IEEE8023-LAG-MIB. An NMS that already knows these MIBs reads everything without a template.

:::

# Timeouts, through RFC 4008

`natDefTimeouts`, at `.1.3.6.1.2.1.123.1.1`, are six objects that map exactly onto this box's timeouts. An existing NMS reads them without a custom template.

| OID under `.1.3.6.1.2.1.123.1.1` | RFC 4008 object | This box's timeout |
|--------------------------------|-----------------|--------------------|
| `.1.0`                         | `natBindDefIdleTimeout` | `port-holddown`    |
| `.2.0`                         | `natUdpDefIdleTimeout` | `udp`              |
| `.3.0`                         | `natIcmpDefIdleTimeout` | `icmp`             |
| `.4.0`                         | `natOtherDefIdleTimeout` | `gre`              |
| `.5.0`                         | `natTcpDefIdleTimeout` | `tcp-established`  |
| `.6.0`                         | `natTcpDefNegTimeout` | `tcp-transitory`   |

The rest of RFC 4008 is per interface or per *binding* (each individual mapping). This box tracks neither of these, and per *binding* would mean walking the session table, something no `show` here is allowed to do.

# CGNAT in the NATV2-MIB

From version 0.144.2 on, the box also serves the **NATV2-MIB** (RFC 7659, `.1.3.6.1.2.1.234`), the MIB the IETF defined for NAT and CGNAT. An NMS that already knows it reads the pools without a template from us.

Each pool appears as a NAT instance, with:

* its name and filtering type;
* the port range;
* the subscribers and ports in use right now;
* the refused ports;
* the public address ranges.

Only the aggregate numbers: there is no table with one row per subscriber or per session, which on a production box would be millions of rows. For what the RFC does not cover (guaranteed capacity, occupancy, load per worker), use the [Prisma MIB](/s/wiki-en/doc/the-prisma-mib-cgnat-records-and-the-box-LNyhuhtcwu).

# VRRP in the VRRPV3-MIB

**VRRP** is the protocol that lets two boxes share a service address, with one active and the other on standby. From version 0.144.3 on, the box serves the **VRRPV3-MIB** (RFC 6527, `.1.3.6.1.2.1.207`) for the dataplane's VRRP virtual routers.

Each router is a row indexed by the interface's ifIndex (the same as in the IF-MIB), by the VRID and by the address family (1 = IPv4, 2 = IPv6). The row carries the state (initializing, backup, master), the priority, the virtual MAC, the advertisement interval, the preempt and accept modes and the virtual addresses.

To alert on a master change, follow `vrrpv3OperationsStatus`. The dataplane keeps no per-router counters, so the RFC's statistics table and notifications are not served.

# LACP in the IEEE8023-LAG-MIB

**LACP** joins several physical ports into a **bundle**, a single logical port. From version 0.144.4 on, the box serves the **IEEE8023-LAG-MIB** (IEEE 802.1AX, `.1.2.840.10006.300.43`) for the dataplane's LACP bundles.

Each bundle and each member appears by the interface's ifIndex (the same as in the IF-MIB): the partner's system and priority, the keys, which bundle each member is attached to, the LACP state on both sides, the LACPDUs received, sent and invalid, and the state of the receive and mux machines.

To alert when a member leaves the bundle, follow `dot3adAggPortAttachedAggID` (goes to 0) or `dot3adAggPortDebugMuxState` (stops being `collectingDistributing`).

The partner's administrative values, the conversation tables and DRNI are not served: the dataplane does not have them.

# Next step

[Inventory and sensors](/s/wiki-en/doc/inventory-and-sensors-oMv9RQ5GHU)
