# The standard MIBs the box serves

What the agent serves in the standard MIBs: processor, memory, ports, routing, VRRP, LACP and more. This page is part of [Monitoring and SNMP](/s/wiki/doc/monitoring-and-snmp-GxrrkTSEJT).

## The box, the processor, the memory and the disks

From version 0.141.3 on, the NMS also reads what the box's own net-snmp already knows how to answer — before, this was out of view, and a query to the box did not even return its name:

| Group | OID | What it returns |
|-------|-----|-----------------|
| system (SNMPv2-MIB) | `.1.3.6.1.2.1.1` | `sysDescr` with the product and the installed version, `sysUpTime`, `sysName` |
| HOST-RESOURCES-MIB | `.1.3.6.1.2.1.25` | processors, memory and storage, running processes |
| UCD-SNMP-MIB | `.1.3.6.1.4.1.2021` | load, memory, and the disk table (`dskTable`) |

The disk table already comes with two thresholds: root, which warns with less than 10% free, and **the retention log filesystem** (`/var/log/prisma-routing`), which warns with less than 15% free. That is the one that matters: a full disk there is the log that keeps a year of connection records ceasing to write. In the NMS, alert on `dskErrorFlag` (`.1.3.6.1.4.1.2021.9.1.100`) equal to 1.

A worker core always shows 100% load: it does not sleep, it keeps polling the card. The real dataplane load is not that — it comes in a later SNMP stage.

## The dataplane ports, through the IF-MIB

From version 0.141.5 on, the box's `ifTable` and `ifXTable` are the **dataplane** ports — the ones that carry subscribers —, and not the ones Linux sees. Before, an NMS walking the IF-MIB saw only `lo` and the management card.

| Object | What it returns |
|--------|-----------------|
| `ifName`, `ifDescr` | the port name, the same as in the VTY |
| `ifAlias` | the `description` configured in the VTY |
| `ifHighSpeed`, `ifSpeed` | the link speed, as `show hardware-interfaces` reports it |
| `ifAdminStatus`, `ifOperStatus` | enabled in the configuration, and with link |
| `ifHCInOctets`, `ifHCOutOctets` and the packet ones | the 64-bit counters, summing all dataplane threads |

All dataplane ports are included, sub-interfaces too, and the physical cards that stay with Linux, such as the management one. The internal ones are left out: `local0` and the `tap` interfaces that link the dataplane to routing.

Each port's `ifIndex` is stored by name, so a port **keeps the same row** when the dataplane restarts — the NMS does not mix one port's history with another's.

## Routing: BGP, OSPF and IS-IS

From version 0.142.0 on, routing sessions appear in the standard MIBs, served by the very daemons that run them — what the NMS reads is the daemon's state, not a copy of it:

| MIB | OID | What it returns |
|-----|-----|-----------------|
| BGP4-MIB | `.1.3.6.1.2.1.15` | each neighbor: session state, remote AS, updates, last error |
| OSPF-MIB | `.1.3.6.1.2.1.14` | neighbors and their states, interfaces, LSDB size |
| OSPFV3-MIB | `.1.3.6.1.2.1.191` | the same, for OSPFv3 |
| ISIS-MIB | `.1.3.6.1.2.1.138` | adjacencies and circuits |
| BGP4V2-MIB | `.1.3.6.1.3.5.1` | each BGP neighbor, **IPv4 and IPv6** (including *unnumbered* ones, via link-local): state, remote AS, errors and prefix counters per family — from 0.144.5 on |

What is worth alerting on: `bgpPeerState` (`.1.3.6.1.2.1.15.3.1.2.<neighbor address>`) other than 6 (*established*), `ospfNbrState` other than 8 (*full*) and `isisISAdjState` other than 3 (*up*). The same goes for OSPFv3: `ospfv3NbrState` (`.1.3.6.1.2.1.191.1.9.1.8`) other than 8. All four were checked by the product's tests on a real session (the OSPFv3 one from version 0.142.1 on). The BGP4-MIB only knows IPv4 neighbors; for an IPv6 neighbor use `bgp4V2PeerState` (`.1.3.6.1.3.5.1.1.2.1.13.1.<type>.<address>`, type 1 = IPv4, 2 = IPv6), which must also be 6.

From version 0.142.1 on, the routing table size also answers: `inetCidrRouteNumber` (`.1.3.6.1.2.1.4.24.6.0`) counts IPv4 and IPv6 routes. (`ipCidrRouteNumber`, the old IPv4-only version, is not answered by the box's net-snmp.) The table itself is left out on purpose: with the full internet table it is close to a million rows, and an NMS walking it would weigh on the box at every query. A sudden drop in this number is a session that went down taking its routes with it.

Nothing needs to be configured beyond `snmp enabled yes`: the commit turns on the link between the routing daemons and the agent.


:::info
**When SNMP is turned off**, the routing daemons keep looking for the agent until the next time FRR restarts — FRR does not allow undoing this link while it is running — and `commit` warns about it. In that interval the FRR log records a connection attempt every 15 seconds per daemon. At the next FRR start (a reboot, for example) the link goes away.

:::

## Timeouts, through RFC 4008

`natDefTimeouts` at `.1.3.6.1.2.1.123.1.1` — six objects that map exactly onto this box's timeouts, so an existing NMS reads them without a custom template.

| OID under `.1.3.6.1.2.1.123.1.1` | RFC 4008 object | This box's timeout |
|--------------------------------|-----------------|--------------------|
| `.1.0`                         | `natBindDefIdleTimeout` | `port-holddown`    |
| `.2.0`                         | `natUdpDefIdleTimeout` | `udp`              |
| `.3.0`                         | `natIcmpDefIdleTimeout` | `icmp`             |
| `.4.0`                         | `natOtherDefIdleTimeout` | `gre`              |
| `.5.0`                         | `natTcpDefIdleTimeout` | `tcp-established`  |
| `.6.0`                         | `natTcpDefNegTimeout` | `tcp-transitory`   |

The rest of RFC 4008 is per interface or per *binding*: this box tracks neither of these, and per *binding* would mean walking the session table, something no `show` here is allowed to do.

## CGNAT in the IETF standard MIB: NATV2-MIB

From version 0.144.2 on the box also serves the **NATV2-MIB** (RFC 7659, `.1.3.6.1.2.1.234`), the MIB the IETF defined for NAT and CGNAT — an NMS that already knows it reads the pools without a template from us. Each pool appears as a NAT instance, with its name, filtering type, port range, subscribers and ports in use right now, refused ports and public address ranges.

Only the aggregate numbers: there is no table with one row per subscriber or per session, which on a production box would be millions of rows. For the details the RFC does not cover — guaranteed capacity, occupancy, load per worker — the Prisma MIB, below, applies.

## VRRP in the IETF standard MIB: VRRPV3-MIB

From version 0.144.3 on the box also serves the **VRRPV3-MIB** (RFC 6527, `.1.3.6.1.2.1.207`) for the dataplane's VRRP virtual routers. Each router is a row indexed by the interface's ifIndex (the same as in the IF-MIB), by the VRID and by the address family (1 = IPv4, 2 = IPv6), with the state (initializing, backup, master), the priority, the virtual MAC, the advertisement interval, the preempt and accept modes and the virtual addresses.

To alert on a master change, follow `vrrpv3OperationsStatus`: the dataplane keeps no per-router counters, so the RFC's statistics table and notifications are not served.

## LACP in the IEEE standard MIB: IEEE8023-LAG-MIB

From version 0.144.4 on the box also serves the **IEEE8023-LAG-MIB** (IEEE 802.1AX, `.1.2.840.10006.300.43`) for the dataplane's LACP bundles. Each bundle and each member appears by the interface's ifIndex (the same as in the IF-MIB): the partner's system and priority, the keys, which bundle each member is attached to, the LACP state on both sides, the LACPDUs received, sent and invalid, and the state of the receive and mux machines.

To alert when a member leaves the bundle, follow `dot3adAggPortAttachedAggID` (goes to 0) or `dot3adAggPortDebugMuxState` (stops being `collectingDistributing`). The partner's administrative values, the conversation tables and DRNI are not served: the dataplane does not have them.

## Interface addresses: IP-MIB

From version 0.145.1 on the **IP-MIB** address tables (`ipAddrTable`, `ipAddressTable` and `ipAddressPrefixTable`) list the addresses of the dataplane interfaces, IPv4 and IPv6, **with the same ifIndex as the IF-MIB**. It is through that link that the NMS (Zabbix, for example) discovers which address is on which interface. Before, it saw the addresses of the Linux mirror interfaces, with a numbering that matched no IF-MIB port.

`ipForwarding` and `ipv6IpForwarding` answer 1 (*forwarding*): the box is a router. IPv6 link-local addresses are left out.

## Inventory and sensors: ENTITY-MIB and ENTITY-SENSOR-MIB

The box also serves the **ENTITY-MIB** (RFC 6933, `.1.3.6.1.2.1.47`) and the **ENTITY-SENSOR-MIB** (RFC 3433, `.1.3.6.1.2.1.99`), which every NMS reads without a template: the chassis, each port that has a cage, the module inside it and the module's diagnostics (DDM) as sensors. They are the same readings as `prTransceiver` and `show interface transceiver`, decoded by the same code.

The index (`entPhysicalIndex`) comes from the **port's ifIndex in the IF-MIB**, which does not change with a reboot or a new card — so a sensor's history in the NMS is not lost either:

| What | `entPhysicalIndex` |
|------|------------------|
| the chassis | 1                |
| the port | ifIndex × 1000   |
| the module in the port | ifIndex × 1000 + 1 |
| module temperature and voltage | \+ 2 and + 3     |
| bias, TX and RX of lane *n* | \+ 10*n* + 1, + 2 and + 3 |

On a port with ifIndex 1, for example: port 1000, module 1001, temperature 1002, voltage 1003, bias 1011, TX 1012 and RX 1013. The module carries manufacturer, model (*part number*), serial number, revision and manufacturing date (`entPhysicalMfgName`, `entPhysicalModelName`, `entPhysicalSerialNum`, `entPhysicalHardwareRev`, `entPhysicalMfgDate`), and `entAliasMappingIdentifier` links each port to its ifIndex.

The sensors use the RFC's units: temperature in hundredths of a degree, voltage in tenths of a millivolt, bias in microamperes, and **optical power in watts** — tenths of a microwatt, the module's own resolution. RFC 3433 has no dBm (the `dBm` some NMSs know comes from a Cisco MIB); in dBm, the power remains in `prXcvrLaneRxPower` and `prXcvrLaneTxPower`. The **module's own thresholds** are in the Prisma MIB, in `prSensorThresholdTable` (`.1.21`), with the same index and the same unit as the sensor, and `prSensorLevel` says where the reading is relative to them. RFC 3433 has no thresholds: it tells the NMS to write its own, and this box is read-only — and the thresholds are the ones written in the module.

**A card that does not read modules does not appear** — virtio, a TAP: there is no cage to show. An empty cage appears as a port without a module, and a module without DDM or a copper one appears without sensors. When a module is inserted, removed or replaced (another serial number in the same cage), `entLastChangeTime` changes and the box sends the ENTITY-MIB's own `entConfigChange` notification.

# See also

* [Monitoring and SNMP](/s/wiki/doc/monitoring-and-snmp-GxrrkTSEJT) — the page that brings this subject together
