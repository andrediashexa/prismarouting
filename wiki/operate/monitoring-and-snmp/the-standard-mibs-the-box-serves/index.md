# The standard MIBs the box serves

This page shows what the SNMP agent serves in the **standard MIBs**, the ones any NMS already knows without a template: processor, memory, ports, routing, NAT, VRRP, LACP and sensors. It is part of [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT).


:::info
**In short:** a **MIB** is the "dictionary" that says which number (OID) matches which piece of information. The box serves the standard MIBs for the dataplane ports, routing, NAT, VRRP, LACP and the optical modules. Nothing needs to be configured beyond `snmp enabled yes`.

:::

# What is served

| Subject | MIBs | Since | Page |
|---------|------|-------|------|
| the box, processor, memory and disks | SNMPv2-MIB, HOST-RESOURCES-MIB, UCD-SNMP-MIB | 0\.141.3 | [The box, the ports and the addresses](/s/wiki-en/doc/the-box-the-ports-and-the-addresses-9kw6dlYbee) |
| the dataplane ports | IF-MIB | 0\.141.5 | [The box, the ports and the addresses](/s/wiki-en/doc/the-box-the-ports-and-the-addresses-9kw6dlYbee) |
| the interface addresses | IP-MIB | 0\.145.1 | [The box, the ports and the addresses](/s/wiki-en/doc/the-box-the-ports-and-the-addresses-9kw6dlYbee) |
| BGP, OSPF, OSPFv3, IS-IS and the routing table size | BGP4-MIB, OSPF-MIB, OSPFV3-MIB, ISIS-MIB, BGP4V2-MIB | 0\.142.0 | [Routing: BGP, OSPF and IS-IS](/s/wiki-en/doc/routing-bgp-ospf-and-is-is-XBXszYnnvV) |
| CGNAT timeouts and pools | RFC 4008, NATV2-MIB | NATV2: 0.144.2 | [NAT, VRRP and LACP](/s/wiki-en/doc/nat-vrrp-and-lacp-pB8ZpStrmo) |
| VRRP and LACP | VRRPV3-MIB, IEEE8023-LAG-MIB | 0\.144.3 and 0.144.4 | [NAT, VRRP and LACP](/s/wiki-en/doc/nat-vrrp-and-lacp-pB8ZpStrmo) |
| chassis, caged ports, modules and sensors | ENTITY-MIB, ENTITY-SENSOR-MIB | —     | [Inventory and sensors](/s/wiki-en/doc/inventory-and-sensors-oMv9RQ5GHU) |

What has no standard OID (pools in detail, drops, connection records, the box's state) is in [The Prisma MIB: CGNAT, records and the box](/s/wiki-en/doc/the-prisma-mib-cgnat-records-and-the-box-LNyhuhtcwu).

# What is worth alerting on, in the standard MIBs

| Condition | Object | Why |
|-----------|--------|-----|
| retention log disk filling up | `dskErrorFlag` (`.1.3.6.1.4.1.2021.9.1.100`) equal to 1 | a full disk in `/var/log/prisma-routing` is the log of a year of connection records ceasing to write |
| IPv4 BGP neighbor down | `bgpPeerState` (`.1.3.6.1.2.1.15.3.1.2.<neighbor address>`) other than 6 (*established*) | session down |
| IPv6 BGP neighbor down | `bgp4V2PeerState` (`.1.3.6.1.3.5.1.1.2.1.13.1.<type>.<address>`, type 1 = IPv4, 2 = IPv6) other than 6 | the BGP4-MIB only knows IPv4 neighbors |
| OSPF neighbor down | `ospfNbrState` other than 8 (*full*) | incomplete adjacency |
| OSPFv3 neighbor down | `ospfv3NbrState` (`.1.3.6.1.2.1.191.1.9.1.8`) other than 8 | same, for OSPFv3 |
| IS-IS adjacency down | `isisISAdjState` other than 3 (*up*) | adjacency down |
| routes disappearing | sudden drop in `inetCidrRouteNumber` (`.1.3.6.1.2.1.4.24.6.0`) | a session that went down taking its routes with it |
| VRRP master change | `vrrpv3OperationsStatus` | role switch in HA |
| member leaving the bundle | `dot3adAggPortAttachedAggID` goes to 0, or `dot3adAggPortDebugMuxState` stops being `collectingDistributing` | the bundle lost a leg |


:::info
A **worker** core (the core dedicated to forwarding packets) always shows 100% load: it does not sleep, it keeps polling the card. Do not alert on that. The real dataplane load is not that, and it comes in a later SNMP stage.

:::

# See also

* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) — the page that brings this subject together
