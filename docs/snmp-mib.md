# What the box serves over SNMP, object by object

The reference for whoever sets up the NMS: every MIB the box answers, every
object of its own MIB, where each value comes from and what is worth an
alarm. `docs/snmp-plan.md` is the plan this implements; the wiki page
*Monitoramento e SNMP* is the operator's version, in Portuguese.

## Getting the MIB into the NMS

The box's own objects are defined in **PRISMA-ROUTING-MIB**, served with SNMP
on and nothing else configured, and the box prints the file with its root
filled in:

```
show snmp mib
```

Save it as `PRISMA-ROUTING-MIB.txt` and load it in the NMS beside the standard
modules it imports (SNMPv2-SMI, SNMPv2-TC, SNMPv2-CONF, and ENTITY-MIB for
the sensors' thresholds since #496, which brings IANA-ENTITY-MIB and
UUID-TC-MIB), which every NMS already has.

**The root is the product's own IANA Private Enterprise Number, 67033**
(#554), assigned on 2026-10-02. From 0.143.4 (#508) to 0.149.12 the MIB was
served under 32473, IANA's "Example Enterprise Number for Documentation Use"
(RFC 5612), because the product had no number yet; the number first proposed,
666, belongs to Oki Electric Industry. The default is not written into a saved
configuration, so every box that did not name its own number moved to 67033
with the upgrade. The objects are numbered from the root, so nothing under it
moved: **a poller walking `.1.3.6.1.4.1.32473` walks `.1.3.6.1.4.1.67033`
instead**, with the same object numbers below it, and an NMS reloads the file
`show snmp mib` now prints (its `::= { enterprises 67033 }`).

The same number is the vendor of the product's RADIUS attributes (#607):
`Prisma-Rate-Limit-Down` and `-Up` under vendor 67033, whose dictionary
`show aaa radius dictionary` prints ([bng.md](bng.md) 0.6). That vendor is the
product's and does not follow `snmp enterprise-number`.

An operator may still name a number of its own with
`snmp enterprise-number <number>`, and `no snmp enterprise-number` goes back
to the product's.

## Zabbix (#514)

A Zabbix 7.0 template covers everything below: the dataplane's interfaces,
the CGNAT's totals, pools and workers, the connection records, HA, LACP, BGP,
OSPF, OSPFv3, IS-IS, the FIB's size, the control plane's CPU, memory and
disks, the box's own state - the tuning in effect, the boot self-test, the
configuration's commits and confirm window, the configuration trail's head
(#524) - the ports' transceivers (#590), the modules and their sensors in
ENTITY-MIB and ENTITY-SENSOR-MIB (#496), PPPoE's control plane and its
RADIUS servers (#597), the per-session shapers' totals (#610), and the box's
notifications. The box
prints it with its enterprise number filled in, the same way it prints the
MIB:

```
show snmp zabbix-template
```

Save the output as `prisma-routing-zabbix.json` and import it in Zabbix
(*Data collection* > *Templates* > *Import*). It is JSON, which Zabbix imports
exactly as it does YAML. Then give the host an SNMP interface - v2c with an
`snmp community` of the box, or v3 with an `snmp user` - and link
**Prisma Routing by SNMP**. v1 is refused by the box (#511).

**The macros** an operator may want to set on the host:

| Macro | Default | What it decides |
|---|---|---|
| `{$PRISMA.PEN}` | the box's number | the root the product's objects are read under: filled in by `show snmp zabbix-template` |
| `{$IFCONTROL:"<ifName>"}` | 1 | 0 silences "link down" for an interface that may be down |
| `{$IF.UTIL.MAX}` | 90 | percent of ifHighSpeed that raises "above its speed" |
| `{$IF.ERRORS.WARN}` | 2 | errors per second that raise "has errors" |
| `{$NET.IF.IFNAME.MATCHES}`, `{$NET.IF.IFNAME.NOT_MATCHES}` | `.*`, `^(local0\|tap[0-9]+)$` | which interfaces are discovered |
| `{$PRISMA.POOL.UTIL.WARN}`, `{$PRISMA.POOL.UTIL.CRIT}` | 80, 95 | a pool's block utilisation that raises a warning, a high |
| `{$PRISMA.WORKER.BLOCKS.FREE.WARN}`, `{$PRISMA.WORKER.BLOCKS.FREE.CRIT}` | 50, 10 | blocks free in a worker's slice at or below which a warning, a high is raised (#661); a slice is the pool's blocks over the workers, so raise them for a large pool |
| `{$PRISMA.SESSIONS.FIT.WARN}`, `{$PRISMA.SESSIONS.FIT.CRIT}` | 200000, 20000 | sessions still fitting in the CGNAT's memory that raise a warning, a high |
| `{$PRISMA.FIB.DROP.PCT}`, `{$PRISMA.FIB.MIN}` | 50, 100 | the FIB falling below this percent of its hourly maximum raises an average, on a table larger than the minimum |
| `{$MEMORY.UTIL.MAX}` | 90 | the control plane's memory |
| `{$BGP4V2.INDEX.MATCHES}` | `^[0-9]+\.2\.` | BGP4V2-MIB peers discovered: IPv6 only, since BGP4-MIB has the IPv4 ones |
| `{$SNMP.TIMEOUT}` | 5m | no answer for this long is "no SNMP data collection" |
| `{$PRISMA.XCVR.CONTROL:"<port>"}` | 1 | 0 silences a port's transceiver alarms - an empty cage, a port expected dark; a QSFP lane is `"<port> lane <n>"` (#590) |
| `{$PRISMA.XCVR.TEMP.MAX}` | 70 | a module's temperature, degrees C, that raises "temperature is high", beside the module's own high warning |
| `{$PRISMA.PPPOE.DROP.PCT}`, `{$PRISMA.PPPOE.MIN}` | 50, 10 | PPPoE sessions up falling below this percent of their hourly maximum raises a high, above the minimum (#597) |
| `{$PRISMA.SHAPER.BOX.DROPS.MAX}` | 0 | shaped packets dropped a second for want of the box's shaper buffers, sustained five minutes, that raise a high (#610) |
| `{$PRISMA.SHAPER.BUFFERS.WARN}` | 80 | percent of the box's shaper buffers held, sustained five minutes, that raises a warning (#610) |
| `{$PRISMA.XCVR.RX.MIN}`, `{$PRISMA.XCVR.RX.MAX}` | -40, 10 | RX power in dBm that raises "RX power is low" or "high", beside the module's own warnings: -40 is no light, so by default only the module's thresholds decide |

**What it alarms on** is the table in *What is worth an alarm* below, with
three decisions:

* **No trigger on CPU.** The dataplane's worker cores poll their cards at 100%
  by design; `hrProcessorLoad` is collected per core and not alarmed.
* **One alarm per event.** VRRP and the CGNAT are alarmed on the product's
  tables, which name the interface and the pool; the same routers and pools
  in VRRPV3-MIB and NATV2-MIB are collected without triggers. BGP is alarmed
  on BGP4-MIB for IPv4 and on BGP4V2-MIB for IPv6 only. The optics are
  alarmed on `prTransceiver`, whose rules carry the per-port macros; the
  same modules' sensors in ENTITY-SENSOR-MIB are collected without triggers,
  and ENTITY-MIB's module rule raises only "was replaced" (an information,
  closed by hand), which nothing else says.
* **A shut interface is not a down one.** "Link down" needs ifAdminStatus up,
  and ifAdminStatus is polled as often as ifOperStatus: polled every five
  minutes, it still said up when an operator had just shut an interface, and
  the alarm fired - measured on the lab below.

**Notifications** arrive as SNMP trap items when the box sends them to a
Zabbix server or proxy running Zabbix's SNMP trap receiver
(`snmp trap-host <its address> community <string>`): one item per
notification in *Notifications*, matched by name or OID, and a fallback for
anything else.

`ipCidrRouteNumber` is not in the template: the box's net-snmp answers it
with noSuchObject, and `inetCidrRouteNumber` counts both families.

**What was verified, and on what.** The template was imported into Zabbix
7.0.31 through its API and polled against a lab box - VPP with a pool, pg0
carrying traffic, a VRRP router and a bundle, snmpd with the agent - over
v2c: every discovery rule found its rows and 106 of 107 items got values, the
one left being `ipCidrRouteNumber`, since dropped. Taking pg0 down sent
`linkDown`, `linkUp` and `vrrpStateChange` to Zabbix's trap receiver, each
landing in its own item, and raised and cleared the VRRP triggers. Not
verified against a live Zabbix: SNMPv3; the routing tables, which that
lab box has no daemon for - `lab/routing.sh` and `lab/igp.sh` read their
OIDs from live daemons; and the two ENTITY rules (#496), whose sensor value
takes its units and its JavaScript divisor from LLD macros - the OIDs they
walk are walked through snmpd by `lab/transceiver.sh`; and `test/test_zabbix_template.py` holds every OID in
the template to the module that defines it and to the view snmpd.conf grants.
`tools/zabbix-template.py` writes the file; it is regenerated, never edited.

## The standard MIBs

Served by net-snmp itself, by the CGNAT's agent or by FRR's daemons over
AgentX. An NMS that knows these needs no template of ours.

| What | MIB | Subtree | Served by | Since |
|---|---|---|---|---|
| name, release, uptime | SNMPv2-MIB system | `.1.3.6.1.2.1.1` | net-snmp | 0.141.3 |
| the dataplane's cards: traffic, errors, status, speed | IF-MIB `ifTable`, `ifXTable` (64-bit) | `.1.3.6.1.2.1.2`, `.1.3.6.1.2.1.31` | the agent, from VPP's statistics segment | 0.141.5 |
| processors, memory, storage, processes | HOST-RESOURCES-MIB | `.1.3.6.1.2.1.25` | net-snmp | 0.141.3 |
| load, memory, disk thresholds | UCD-SNMP-MIB | `.1.3.6.1.4.1.2021` | net-snmp | 0.141.3 |
| the CGNAT's default timeouts | NAT-MIB `natDefTimeouts` | `.1.3.6.1.2.1.123.1.1` | the agent | 0.x |
| the CGNAT's pools, in the IETF's own model | NATV2-MIB (RFC 7659), aggregate | `.1.3.6.1.2.1.234` | the agent | 0.144.2 |
| the dataplane's VRRP routers | VRRPV3-MIB (RFC 6527) | `.1.3.6.1.2.1.207` | the agent | 0.144.3 |
| the LACP bundles and their members | IEEE8023-LAG-MIB (IEEE 802.1AX) | `.1.2.840.10006.300.43` | the agent | 0.144.4 |
| the dataplane's addresses, under IF-MIB's ifIndex; the box as a router | IP-MIB `ipForwarding`, `ipAddrTable`, `ipv6IpForwarding`, `ipAddressPrefixTable`, `ipAddressTable` | `.1.3.6.1.2.1.4.1`, `.20`, `.25`, `.32`, `.34` | the agent | 0.145.1 |
| BGP peers: state, AS, updates, last error | BGP4-MIB | `.1.3.6.1.2.1.15` | bgpd | 0.142.0 |
| OSPF neighbours, interfaces, LSDB | OSPF-MIB | `.1.3.6.1.2.1.14` | ospfd | 0.142.0 |
| OSPFv3 | OSPFV3-MIB | `.1.3.6.1.2.1.191` | ospf6d | 0.142.0 |
| IS-IS adjacencies, circuits | ISIS-MIB | `.1.3.6.1.2.1.138` | isisd | 0.142.0 |
| BGP peers of both families, IPv6 and unnumbered included | BGP4V2-MIB (draft-ietf-idr-bgp4-mibv2, experimental arc) | `.1.3.6.1.3.5.1` | bgpd | 0.144.5 |
| the chassis, the ports with a cage, their modules: vendor, part, serial, revision, date | ENTITY-MIB (RFC 6933) | `.1.3.6.1.2.1.47` | the agent, from the modules' EEPROM | #496 |
| each module's temperature, voltage, bias, TX and RX power | ENTITY-SENSOR-MIB (RFC 3433) | `.1.3.6.1.2.1.99` | the agent, the same readings | #496 |
| the FIB's size (not the FIB), both families | IP-FORWARD-MIB `inetCidrRouteNumber` (`ipCidrRouteNumber` is in the view and answers noSuchObject on Debian's net-snmp) | `.1.3.6.1.2.1.4.24.6` | net-snmp | 0.142.1 |

BGP4-MIB keys a peer on an IPv4 address, so an IPv6 session - and every
unnumbered one, which peers on a link-local address - has no row in it.
BGP4V2-MIB, which bgpd serves beside it (#521), keys its peer table on the
instance, the address type (1 IPv4, 2 IPv6) and the address, with no length
byte: `bgp4V2PeerState` for an IPv4 peer is
`.1.3.6.1.3.5.1.1.2.1.13.1.1.<a.b.c.d>`. The module is still an IETF draft,
so it sits under the experimental arc and is not in Debian's MIB set; an NMS
reads it by number or with the draft's module. `lab/routing.sh` reads an IPv4
and an unnumbered IPv6 peer established in it.

The route tables themselves are left out of the view on purpose: a full table
is about a million rows, and an NMS walking it would weigh on the box at every
poll.

## NATV2-MIB, RFC 7659 (#512)

The IETF's MIB for NAT and CGNAT, which an NMS that knows it reads with no
template of ours. **One NATV2 instance per pool**, because the filtering
behaviour is a pool's setting here and an instance is where RFC 7659 puts it.
Served at aggregate level only, by the maintainer's decision: no table with a
row per subscriber or per mapping.

| Table | Served | From |
|---|---|---|
| `natv2InstanceTable` (`.2.1`) | alias (the pool's name), port mapping behaviour endpointIndependent (measured by `lab/nat-behaviour.sh`), filtering (the pool's `filter`), pooling (paired, or arbitrary when `max-blocks` lets a subscriber hold blocks on several addresses), fragment behaviour fragmentInOrder (what `lab/frag.sh` measures), address map entries (subscribers holding a block), port map entries (ports in use), port map failure drops (refusals); thresholds -1 and limits 0 | the statistics segment and `show bpa config` |
| `natv2PoolTable` (`.2.3`) | one pool per instance: realm, IPv4, the port range, address and port map entries, port map failure drops | the same |
| `natv2PoolRangeTable` (`.2.4`) | the pool's outside prefixes, each as a begin and an end address | `show bpa config` |

**Not served**, so the compliance is partial: `natv2ProtocolTable`,
`natv2SubscriberTable`, `natv2AddressMapTable` and `natv2PortMapTable`; the
instance columns the box counts only box-wide - translations, creations,
fragment and resource drops - rather than put under one pool a number that
pool did not count; and the RFC's own notifications, whose thresholds read -1
(the product's are sent instead, #507). `lab/snmp.sh` walks the MIB loaded -
the RFC's module, in `test/mibs` - and compares the rows with the dataplane.

## VRRPV3-MIB, RFC 6527 (#513)

The IETF's VRRP MIB, over the virtual routers the dataplane runs. A row is
indexed by the card's ifIndex - the one IF-MIB gives it - the VRID and the
address family (1 IPv4, 2 IPv6).

| Table | Served | From |
|---|---|---|
| `vrrpv3OperationsTable` (`.1.1.1`) | master address (only while this box is master), primary address (the card's first own address of the router's family; for an IPv6 router its link-local, the address RFC 5798 advertises from, #485), virtual MAC, status (initialize, backup, master), priority (the configured one), address count, advertisement interval in centiseconds, preempt and accept mode, row status active | `show vrrp vr`, `show interface address`, `show ip6 interface <name>` for an IPv6 router's interface |
| `vrrpv3AssociatedIpAddrTable` (`.1.2.1`) | the router's virtual addresses, each indexed by type, length and octets | `show vrrp vr` |

**Not served**: `vrrpv3OperationsUpTime`, the statistics group and the RFC's
notifications - the dataplane keeps no per-router counters or transition time;
a takeover is seen as `vrrpv3OperationsStatus` changing, as it is as
`prVrrpState` changing in PRISMA-ROUTING-MIB. Read-only, as everything here.
`lab/snmp.sh` reads pg0's router with the RFC's module loaded.

## IEEE8023-LAG-MIB, IEEE 802.1AX (#515)

IEEE's MIB for link aggregation, over the dataplane's LACP bundles. A bundle
and each of its members are indexed by the ifIndex IF-MIB gives the card.

| Table | Served | From |
|---|---|---|
| `dot3adAggTable` (`.1.1.1`) | per bundle: the actor's and the partner's system ID and priority, the keys, aggregate (always true), collector max delay 0 | `show lacp details`, from the bundle's first member |
| `dot3adAggPortTable` (`.2.1`) | per member: actor and partner system, priority, key, port number and port priority as the last LACPDU left them; the selected aggregator, and the attached one (0 while the member is not active); the actor's and partner's state as LacpState | `show lacp details`, `show bond details` |
| `dot3adAggPortStatsTable` (`.2.2`) | LACPDUs received and sent, marker PDUs received, illegal (bad LACP and marker PDUs) received | `show lacp details` |
| `dot3adAggPortDebugTable` (`.2.3`) | the receive machine's and the mux machine's states | `show lacp details` |

**Not served**: the partner's admin columns and the actor's admin state,
which VPP does not keep apart from the operational ones; the aggregator X
table and the port list; the conversation tables of 802.1AX-2014; DRNI; and
the churn and change counters. A member leaving the bundle is seen as
`dot3adAggPortAttachedAggID` going to 0 and `dot3adAggPortDebugMuxState`
leaving collectingDistributing. `lab/lacp.sh` reads the bundle with the
module loaded, against a Linux 802.3ad bond as the partner.

## IP-MIB, the dataplane's addresses (#522)

net-snmp's IP-MIB reads Linux, whose interfaces are the linux_cp taps: the
dataplane's addresses were in it, each under the tap's Linux ifIndex, which is
no row of the IF-MIB above. An NMS names an interface by joining the two, and
that join found nothing. These objects are served from the dataplane instead,
under the ifIndex IF-MIB gives the card, and registered above net-snmp's
module the way IF-MIB is - on each of ipAddrTable's five columns, which is
where its module registers them.

| Object | Served |
|---|---|
| `ipForwarding`, `ipv6IpForwarding` | forwarding (1): the box routes, whatever the host's own sysctl says |
| `ipAddrTable` (`.20`) | each IPv4 address of a card: its ifIndex, its mask, broadcast 1, reassembly 65535 |
| `ipAddressTable` (`.34`) | each address of both families, indexed by type, length and octets: ifIndex, unicast, a pointer to its prefix's row, manual, preferred, active, nonVolatile - a DHCP lease's address dhcp(4) and volatile(2) (#631), a PPPoE session's, on its `pppoe-client<n>`, other(1) and volatile(2) (#643) |
| `ipAddressPrefixTable` (`.32`) | each on-link prefix: manual, on-link, not autonomous, infinite lifetimes - dhcp(4) or other(1) as its address is |

**Not served**: link-local IPv6 addresses (ipv6z, whose zone the dataplane
does not give), local0 and the linux_cp taps (the rule IF-MIB applies), and
the rest of IP-MIB - the statistics and neighbour tables, which are Linux's
and stay out of the view. `lab/snmp.sh` reads pg0's address under pg0's
ifIndex with the module loaded, and Linux's loopback absent.

## ENTITY-MIB and ENTITY-SENSOR-MIB - the box's ports and modules (#496)

The box as an inventory any NMS reads without a template: the chassis, each
port with a cage, the module in it, and the module's diagnostics (DDM) as
sensors - ENTITY-MIB (RFC 6933) and ENTITY-SENSOR-MIB (RFC 3433), with the
thresholds each module carries in PRISMA-ROUTING-MIB's
`prSensorThresholdTable`. Served from the same readings as `prTransceiver`
below and `show interface transceiver`, decoded by the same code, so the
three cannot disagree about a module.

**The tree, and its indexes.** `entPhysicalIndex` is derived from the port's
IF-MIB ifIndex, which a reboot, a card added or a card handed over does not
move, so neither does a sensor's row - an NMS keeps its history under it:

| Entity | `entPhysicalIndex` | `entPhysicalClass` | In |
|---|---|---|---|
| the chassis | 1 | chassis(3) | nothing |
| a port with a cage | ifIndex x 1000 | port(10) | the chassis |
| the module in it | ifIndex x 1000 + 1 | module(9) | the port |
| the module's temperature, voltage | + 2, + 3 | sensor(8) | the module |
| lane *n*'s bias, TX power, RX power | + 10*n* + 1, + 2, + 3 | sensor(8) | the module |

On 10.40.200.166, the X520's `enp1s0` is ifIndex 1: port 1000, module 1001,
temperature 1002, voltage 1003, bias 1011, TX power 1012, RX power 1013. A
QSFP's four lanes are 11 to 43.

**What is a row, and what is not.** A port has a row when its cage answered:
with a module (with diagnostics or without, or copper), or empty. A module
has a row when it is in the cage, whether or not its identity could be read.
A sensor has a row for each reading the module gave; a module without DDM,
or copper, has none. **A card whose driver cannot read a module has no row
at all** - virtio (the VM's cards on .166), a TAP, a card on AF_XDP whose
Linux side the host cannot read: its port is IF-MIB's, and a row here would
say a cage nobody can see. A dataplane that does not answer serves none of
its ports, as `prTransceiver` does; the chassis and the cards Linux owns are
still served.

| Object | Served |
|---|---|
| `entPhysicalDescr` | the chassis: "Prisma Routing on" and the maker and model the firmware names (DMI); a port: `port <name>, PCI <address>`; a module: `transceiver:` and its form, connector and wavelength, as `show interface transceiver` heads it; a sensor: its name |
| `entPhysicalVendorType` | `zeroDotZero`: the product registers no vendor types |
| `entPhysicalContainedIn` | the tree above; 0 for the chassis |
| `entPhysicalClass` | chassis(3), port(10), module(9), sensor(8) |
| `entPhysicalParentRelPos` | a port: its ifIndex; the module: 1; a sensor: 1 and 2, then 10 per lane; the chassis: -1 |
| `entPhysicalName` | the port's name, as `ifName`; `<port> transceiver`; `<port> temperature`, `<port> RX power`, `<port> lane 2 bias` |
| `entPhysicalHardwareRev` | the module's revision |
| `entPhysicalFirmwareRev` | the chassis' firmware (DMI `bios_version`) |
| `entPhysicalSoftwareRev` | the chassis: the release the box runs |
| `entPhysicalSerialNum` | the module's serial number. The chassis' is empty: DMI's is readable by root alone (0400) and the agent runs as Debian-snmp |
| `entPhysicalMfgName`, `entPhysicalModelName` | the module's vendor and part number; the chassis' maker and model (DMI) |
| `entPhysicalAlias`, `entPhysicalAssetID` | empty: read-only, as every object here, so nobody can set them |
| `entPhysicalIsFRU` | true(1) for a module, false(2) for the rest |
| `entPhysicalMfgDate` | the module's date code, at midnight; not instantiated when it has none, as the RFC says |
| `entPhysicalUUID` | empty: the chassis' UUID is root's alone, as its serial |
| `entAliasMappingIdentifier` | `.<port>.0`: the port's `ifIndex` in IF-MIB, the join from an entity to its interface |
| `entPhysicalChildIndex` | `entPhysicalContainsTable`, the same tree from the top |
| `entLastChangeTime` | 0 until the entities differ from the ones the agent started with, then the `sysUpTime` of the read that saw a module inserted, removed or swapped (a new serial in the cage) |
| `entPhySensorType`, `entPhySensorScale`, `entPhySensorPrecision` | temperature celsius(8), units, 2; voltage voltsDC(4), units, 4; bias amperes(5), milli, 3; TX and RX power watts(6), micro, 1 - each precision the module's own resolution |
| `entPhySensorValue` | the reading in those units: on .166, 3376 (33.76 C), 32355 (3.2355 V), 6552 (6.552 mA), 6309 (630.9 uW, -2.00 dBm) and 1 (0.1 uW: its fibre was down) |
| `entPhySensorOperStatus` | ok(1): a reading the module did not give is no sensor rather than one marked unavailable |
| `entPhySensorUnitsDisplay` | `C`, `V`, `mA`, `uW` |
| `entPhySensorValueTimeStamp` | `sysUpTime` when the module was read |
| `entPhySensorValueUpdateRate` | 30000: the agent reads the modules at most every 30 seconds |
| `prSensorHighAlarm`, `prSensorHighWarning`, `prSensorLowWarning`, `prSensorLowAlarm` | `.1.21.1.1.1` to `.4` under the product's number, indexed by the sensor's `entPhysicalIndex`, in its `entPhySensorValue`'s units: the thresholds the module carries. No row when it carries none - not a row of zeros |
| `prSensorLevel` | `.1.21.1.1.5`: where the value stands against them - normal(1), highWarning(2), lowWarning(3), highAlarm(4), lowAlarm(5) - strictly beyond, as the module's own flags are set |

**Optical power in watts, not dBm.** RFC 3433's types end at
`truthvalue(12)`: the `dBm(14)` an NMS may know is CISCO-ENTITY-SENSOR-MIB's,
under Cisco's number. So a power is served as what it is in the standard's
own units, watts at micro with one decimal - 0.1 uW, the module's
resolution, exactly - which an NMS turns into dBm as 10 log10 of the value
in mW. `prXcvrLane*` keeps hundredths of a dBm for whoever wants the
switch's unit; a 0 mW reading, no light, is 0 here and -40.00 dBm there.

**Thresholds in PRISMA-ROUTING-MIB, and why.** RFC 3433 defines no
thresholds; its section 2.3 leaves them to a general mechanism, RMON's
`alarmTable` (RFC 2819), in which the NMS writes a row per threshold. This
box is read-only, and a module's thresholds are not the operator's to
write: they are in its EEPROM. No IETF MIB carries a sensor's own
thresholds (CISCO-ENTITY-SENSOR-MIB's `entSensorThresholdTable` does, under
Cisco's number, which is not this product's to serve). So they are under
the product's number, indexed by the sensor's own `entPhysicalIndex` and in
its own units: an NMS joins the two tables on the index, with no map.

**`entConfigChange`** (`.1.3.6.1.2.1.47.2.0.1`, ENTITY-MIB's own
notification) is sent to every destination when `entLastChangeTime` moves -
a module inserted, removed or swapped - polled once a minute, which keeps it
inside the RFC's one per five seconds.

**Compliance.** `entity4Compliance` in part: `entPhysicalTable` (with the
version 4 columns `entPhysicalMfgDate` and `entPhysicalUUID`; `entPhysicalUris`
is not instantiated, having nothing to say), `entPhysicalContainsTable`,
`entLastChangeTime` and `entConfigChange`. No logical entities - the box
models everything in one naming scope - so `entLogicalTable` and
`entLPMappingTable` are not served; `entAliasMappingTable` is, with index 0
("every logical entity"), because it is the one standard way from a port to
its ifIndex. ENTITY-SENSOR-MIB in full.

**Not served, and why.**

* **Fans, power supplies and the board's temperatures.** They need the
  chassis' own sensors - IPMI, or `/sys/class/hwmon` - and the only box with
  hardware to test on, .166, is a VM: QEMU gives it no hwmon device and no
  IPMI, so nothing could be read, and a sensor shipped without having been
  read once on real hardware is a guess. They come with a physical box to
  measure them on; until then their absence is the honest answer, not a
  zero.
* **The cards themselves** (the X520 as a module with its ports in it): a
  card's serial is in its PCI VPD, readable by root alone, and its model
  would be a name looked up from its PCI IDs. The port's description carries
  its PCI address; `show hardware-interfaces` has the rest.
* **The chassis' serial number and UUID**, root's alone in DMI (above).

`lab/transceiver.sh` walks it through snmpd: the stand-in modules' tree, an
empty cage, a card whose driver cannot read a module, and a module swapped.
`lab/snmp-traps.sh` receives `entConfigChange`.

## PRISMA-ROUTING-MIB

Under `.1.3.6.1.4.1.<PEN>`. Every object is read-only, and the agent refuses
every SET.

### The box's totals - `.1.<n>.0`

At the OIDs they have had since the agent was written, so an NMS set up
against them keeps working. Until #504 all six were typed Counter32; the four
that fall as well as rise are gauges now, and an NMS that stored them as
counters should be told so.

| OID | Object | Type | What it is |
|---|---|---|---|
| `.1.1.0` | `prSubscribers` | Gauge32 | subscribers holding a block now |
| `.1.2.0` | `prPortsInUse` | Gauge32 | ports allocated now, hold-down included: of each subscriber, the protocol with most in use, since TCP and UDP each have every port of a block (#752) |
| `.1.3.0` | `prPortsHeld` | Gauge32 | ports in the blocks held now |
| `.1.4.0` | `prSubscribersNearFull` | Gauge32 | subscribers using 90% or more of their ports |
| `.1.5.0` | `prPortRefusals` | Counter32 | ports refused since the dataplane started |
| `.1.6.0` | `prPacketsDropped` | Counter32 | packets the CGNAT did not pass since it started |

### The pool table - `.1.10.1.1.<column>.<pool>`

One row per pool; the index is the dataplane's pool index plus one.

| Column | Object | Type | What it is |
|---|---|---|---|
| 2 | `prPoolName` | string | the pool's name |
| 3 | `prPoolMode` | integer | deterministic(1), dynamic(2): dynamic is a `mode bpa` pool. The MIB keeps the dataplane's word, as the configuration trail does; renaming an enumeration would break every NMS that maps it |
| 4 | `prPoolBlockSize` | Gauge32 | ports in a block |
| 5 | `prPoolInsideAddresses` | Gauge32 | subscriber addresses in its ranges |
| 6 | `prPoolOutsideAddresses` | Gauge32 | public addresses |
| 7 | `prPoolBlocksTotal` | Gauge32 | blocks it can hand out |
| 8 | `prPoolCapacity` | Gauge32 | subscribers it can serve at once: a ceiling |
| 9 | `prPoolGuaranteed` | Gauge32 | subscribers it serves whatever worker each lands on: size against this |
| 10 | `prPoolSubscribers` | Gauge32 | subscribers holding a block now |
| 11 | `prPoolBlocksHeld` | Gauge32 | blocks held now |
| 12 | `prPoolUtilisation` | Gauge32 | blocks held over blocks total, percent |
| 13 | `prPoolSessions` | Gauge32 | sessions open |
| 14 | `prPoolPortsInUse` | Gauge32 | ports allocated |
| 15 | `prPoolSubscribersNearFull` | Gauge32 | subscribers at 90% or more |
| 16 | `prPoolRefusals` | Counter64 | ports refused since the pool was created |
| 17 | `prPoolBlocksFree` | Gauge32 | blocks no subscriber holds: total less held, never below zero (#661) |
| 18 | `prPoolPortsFree` | Gauge32 | the ports in those blocks: `prPoolBlocksFree` times `prPoolBlockSize` (#661) |

**What "free" counts** (#661). It is what is left to hand out: blocks and the
ports in them that no subscriber holds. A block in hold-down is still held, so
it is not free until the hold-down ends, and a block pinned by a static port
forward stays held for as long as the forward exists. The reserve is not in
`prPoolBlocksTotal` and is not counted. Ports idle *inside* a block a
subscriber holds are not free ports: `prPoolPortsInUse` over the ports in
`prPoolBlocksHeld` says how full those are. `prBlocksFree` (`.1.10.6.0`) and
`prPortsFree` (`.1.10.7.0`, Gauge32) are the same two figures summed over every
pool.

### Drops and sessions - `.1.10.2`, `.1.10.3`

`prDropTable` (`.1.10.2.1.<column>.<n>`) has a row for each reason the CGNAT
has dropped a packet for: `prDropNode` (2), `prDropReason` (3) in the words of
`show cgnat drops`, and `prDropPackets` (4, Counter64). The row number follows
the node and the reason, so a reason seen for the first time can move the rows
after it: key on the reason, not on the number. `prSessions` (`.1.10.3.0`,
Gauge32) is the sessions open on the whole box.

### Capacity and the workers - `.1.10.4`, `.1.10.5` (#505)

`prSessionsFit` (`.1.10.4.0`, Gauge32) is the sessions that still fit in the
CGNAT's memory: the dataplane's free heap at the ~300 bytes a session takes,
the figure `show cgnat memory` prints. At zero, new sessions are refused while
the ones open go on. `prWorkerTable` (`.1.10.5.1.<column>.<thread + 1>`) gives
each dataplane thread's subscribers (2), sessions (3) and ports (4), and
`prWorkerBlocksFree` (5, #661): the blocks still free in that thread's slice of
the dynamic pools. A dynamic pool's blocks are shared out per worker, worker
*w* owning every block whose index is congruent to *w*, and a subscriber draws
only from the slice of the worker its address maps to. So a worker at zero
refuses its subscribers while `prPoolBlocksFree` is above it, and the lowest
`prWorkerBlocksFree` is the number to alarm on. A deterministic pool has no
slice and a thread with no slice has no row; the main thread has one only on a
box with no workers. The first production box on 2026-12-15 had 4,032 blocks in seven
slices of 576.

### The connection records - `.1.11`

`prLogIpfixEnabled` (`.1.11.1.0`, TruthValue), `prLogIpfixRecords` (`.1.11.2.0`)
and `prLogIpfixDropped` (`.1.11.3.0`, both Counter64) for IPFIX over UDP; and
`prLogTransportTable` (`.1.11.10.1.<column>.<n>`) for the two reliable
streams, 1 IPFIX over TCP and 2 syslog: name (2), enabled (3), connected (4),
records (5), sent (6), spilled (7), dropped (8) and connects (9).

### The box - `.1.12`

`prSystemRelease` (`.1.12.1.0`) is the release installed;
`prSystemDataplaneBuild` (`.1.12.2.0`) the build of the plugin the running
dataplane loaded; `prSystemDataplaneCurrent` (`.1.12.3.0`, TruthValue) whether
they are the same. It is false after an upgrade until the next reboot or
`system dataplane restart`, either of which loads the new build: until then
the box forwards with the old build and refuses any commit that needs the
new one. `prSystemDataplaneUptime` (`.1.12.4.0`, TimeTicks, 0.148.7, #534) is
how long the dataplane has run by VPP's own clock (`show clock`): younger than
`hrSystemUptime` when the dataplane restarted without the box, which the
Zabbix template raises as "the dataplane restarted without the box".

### High availability - `.1.13` (#505)

`prVrrpTable` (`.1.13.1.1.<column>.<n>`) has one row per VRRP virtual router,
by interface and then VR ID: the interface (2), the VR ID (3), the priority
advertised now (4) - lower than configured while a tracked interface is down -
the state (5: init(1), backup(2), master(3), interfaceDown(4)) and the
virtual addresses (6).

### LACP bundles - `.1.14` (#505)

`prBundleTable` (`.1.14.1.1.<column>.<n>`): the bundle's interface (2), its
mode (3), the members configured (4) and the members carrying traffic (5).
A bundle on one of its two legs is up in IF-MIB and at half its capacity.

### Identity sources - `.1.15` (#505)

`prIdentityEntries` (`.1.15.1.0`) is the subscribers the identity table names
and `prIdentityReadAt` (`.1.15.2.0`) when it was last read, as the dataplane
prints it; `prRadiusReceived`, `prRadiusApplied` and `prRadiusRefused`
(`.1.15.3.0` to `.1.15.5.0`, Counter64) the RADIUS accounting the box takes
from a BNG. A refusal is a bad authenticator or a malformed packet, and the
first is usually a shared secret that differs between the two.

### The box's own state - `.1.16` to `.1.19` (#524)

Phase 4 of `docs/snmp-plan.md`: what the box says about itself. Each group is
left out whole - not served as zeros - when its source cannot be read, and
the first three are served while the dataplane is down too, since the box
whose dataplane did not come up is the one somebody reads them for.

| OID | Object | Type | What it is | From |
|---|---|---|---|---|
| `.1.16.1.0` | `prTuningState` | INTEGER | tuned(1), betweenPlans(2), firstBoot(3) | the header prisma-routing-tune writes into `/etc/vpp/startup.conf` |
| `.1.16.2.0` | `prTuningWorkers` | Gauge32 | worker threads this boot runs | `corelist-workers` in the same file |
| `.1.16.3.0` | `prTuningWorkersNextBoot` | Gauge32 | worker threads the next boot runs | the between-plans header, else the same |
| `.1.16.4.0` | `prTuningIsolated` | DisplayString | CPUs the kernel isolates now | `/sys/devices/system/cpu/isolated` |
| `.1.16.5.0` | `prTuningIsolatedWanted` | DisplayString | CPUs the tuner asked to isolate | `isolcpus=` in `/etc/default/grub.d/prisma-routing.cfg` |
| `.1.16.6.0` | `prTuningHugepages` | Gauge32 | hugepages of the tuner's size held now; absent when it asked none | `/sys/kernel/mm/hugepages/.../nr_hugepages` |
| `.1.16.7.0` | `prTuningHugepagesWanted` | Gauge32 | hugepages the tuner asked for | `hugepages=` in the grub file |
| `.1.17.1.0` | `prSelfTestVerdict` | INTEGER | ready(1), readyWithWarnings(2), notForwarding(3), failed(4) | `/run/prisma-routing/state/selftest`, written by the boot self-test |
| `.1.17.2.0` | `prSelfTestFailures` | Gauge32 | checks failed | the same |
| `.1.17.3.0` | `prSelfTestWarnings` | Gauge32 | warnings | the same |
| `.1.17.4.0` | `prSelfTestRanAt` | DisplayString | when it finished, UTC | the same |
| `.1.18.1.0` | `prConfigCommits` | Counter32 | configurations applied since boot: commits, the boot's load, rollbacks, reverts | `/run/prisma-routing/state/config`, written by the VTY |
| `.1.18.2.0` | `prConfigLastCommitAt` | DisplayString | when the last one took effect, UTC | the same |
| `.1.18.3.0` | `prConfigLastCommitBy` | DisplayString | the account; `boot` for the boot's load, `confirm-expired` for a revert | the same |
| `.1.18.4.0` | `prConfigConfirmPending` | TruthValue | a commit confirmed waits for its confirmation | the same |
| `.1.18.5.0` | `prConfigConfirmDeadline` | DisplayString | when it reverts, UTC; empty for none | the same |
| `.1.18.6.0` | `prConfigConfirmReverts` | Counter32 | commits confirmed nobody confirmed, reverted by the box | the same |
| `.1.18.7.0` | `prConfigRollbacks` | Counter32 | rollbacks to an earlier revision, committed | the same |
| `.1.18.8.0` | `prConfigSavedDiffers` | TruthValue | a reboot would come back without the changes since the last `save` | the same |
| `.1.19.1.0` | `prAuditState` | INTEGER | intact(1), empty(2), broken(3), truncated(4), incomplete(5) | `show cgnat history verify`'s check, asked of the dataplane at most every five minutes |
| `.1.19.2.0` | `prAuditEntries` | Gauge32 | chained entries checked | the same |
| `.1.19.3.0` | `prAuditHeadSeq` | Gauge32 | the last entry's sequence | the same |
| `.1.19.4.0` | `prAuditHeadDigest` | DisplayString | the last entry's SHA-256: kept by the NMS, the chain's head off the box | the same |
| `.1.19.5.0` | `prAuditLost` | Gauge32 | entries this dataplane could not write | the same |

### The ports' transceivers - `.1.20` (#590)

Each port's module and, when it implements diagnostics (DDM), its levels
beside the alarm and warning thresholds the module itself carries - what
`show interface transceiver` prints, decoded by the same code. A row per
port the dataplane drives through DPDK, and per card Linux owns (an AF_XDP
hot card or af_packet port under the dataplane's name, the management card
under its own), indexed by the port's **ifIndex in IF-MIB**; the lane table
beside it is indexed ifIndex.lane - one lane for an SFP, four for a QSFP. A
value the module does not give, and the thresholds of a quantity that has
none (all zero in the module, or a flat-memory QSFP), are **absent**, not 0.

| OID | Object | Type | What it is |
|---|---|---|---|
| `.1.20.1.1.2.<if>` | `prXcvrName` | DisplayString | the port |
| `.1.20.1.1.3.<if>` | `prXcvrStatus` | INTEGER | ddm(1), noDdm(2), copper(3), absent(4), unreadable(5) |
| `.1.20.1.1.4` to `.6` | `prXcvrVendor`, `prXcvrPartNumber`, `prXcvrSerialNumber` | DisplayString | the module's identity; a new serial is a module swapped |
| `.1.20.1.1.7.<if>` | `prXcvrWavelength` | Unsigned32 | nm; 0 for copper |
| `.1.20.1.1.8.<if>` | `prXcvrTemperature` | Integer32 | hundredths of a degree C; `.9` to `.12` its high alarm, high warning, low warning and low alarm |
| `.1.20.1.1.13.<if>` | `prXcvrVoltage` | Unsigned32 | millivolts; `.14` to `.17` its thresholds |
| `.1.20.1.1.18.<if>` | `prXcvrState` | INTEGER | the worst level any reading stands at: normal(1), warning(2), alarm(3), unknown(4) |
| `.1.20.1.1.19.<if>` | `prXcvrSource` | DisplayString | `dpdk`, `linux`, or `stand-in` (a lab's bytes) |
| `.1.20.2.1.2.<if>.<lane>` | `prXcvrLaneName` | DisplayString | the port, and the lane on a QSFP |
| `.1.20.2.1.3.<if>.<lane>` | `prXcvrLaneRxPower` | Integer32 | hundredths of a dBm, **-4000 for no light** (0 mW); `.4` to `.7` its thresholds; `.8` `prXcvrLaneRxLevel` |
| `.1.20.2.1.9.<if>.<lane>` | `prXcvrLaneTxPower` | Integer32 | the same for TX; `.10` to `.13`, `.14` `prXcvrLaneTxLevel` |
| `.1.20.2.1.15.<if>.<lane>` | `prXcvrLaneBias` | Unsigned32 | microamperes; `.16` to `.19`, `.20` `prXcvrLaneBiasLevel` |

The lane levels are normal(1), highWarning(2), lowWarning(3), highAlarm(4),
lowAlarm(5), unknown(6): past a threshold is strictly beyond it, as SFF-8472
sets its own flags.

**And in ENTITY-SENSOR-MIB (#496).** #590 served the levels here alone:
RFC 3433's `entPhySensorTable` hangs off an `entPhysicalTable` the box did
not model, has no dBm and no thresholds. The box models it now - the same
modules, as ENTITY-MIB's entities and ENTITY-SENSOR-MIB's sensors, with
their thresholds in `prSensorThresholdTable` (`.1.21`); the section on those
MIBs above says how each of the three was answered. This table stays: it is
in dBm, the unit the switch at the other end prints, and the Zabbix
template's optical alarms are on it.

**What a read costs.** The agent reads the modules only for a request that
reaches this subtree, so a module read over I2C never delays the rest of the
product's objects, and caches it 30 seconds. Until 0.155.3 it was a process
of its own (`--transceivers`) on a registration of its own, nested under the
product's, and net-snmp never asks a nested registration a GET (#608, below
under PPPoE): on 10.40.200.166 a walk of `.1.20` answered and an `snmpget` of
the same OID was noSuchInstance, so every Zabbix item on it had no value. The dataplane keeps each
module's identity and thresholds a minute and answers a second ask within
2 seconds from its last read, so a poll costs the 24 bytes of readings per
SFP. A dataplane that does not answer serves none of its ports; the cards
Linux owns are still served.

**Why the state files.** The agent is Debian-snmp and must not read
`/etc/prisma-routing` (2770 root:prisma-cgnat): every revision there, the
confirm store and the saved file carry password hashes. So the self-test and
the VTY write a few lines with nothing secret in them into
`/run/prisma-routing/state` (2775 root:prisma-cgnat, from tmpfiles), each file
0644, and those are what the agent reads. `/run`, so they start empty at each
boot, the counters with them; the boot's own load is the first change. A box
where the self-test has not run, or no configuration has been applied since
boot, serves no `prSelfTest` or `prConfig` at all, which is what the absence
means. The files are written after the change they describe and never refuse
it: a commit that took effect is not reported as failed because monitoring
could not be written.

`lab/snmp.sh` reads all four groups by name with the MIB loaded: the tuner's
header between two plans, the real self-test's counts against its console, a
`commit confirmed` pending with its deadline and then confirmed, and the
trail's state.

### The sensors' thresholds - `.1.21` (#496)

`prSensorThresholdTable`, indexed by ENTITY-MIB's `entPhysicalIndex`: the
thresholds of the sensors ENTITY-SENSOR-MIB serves, in each sensor's units.
Its columns are in the section on those MIBs above, beside the sensors they
belong to.

### PPPoE's control plane - `.1.22` (#597)

accel-pppd in the prisma-bng container ([bng.md](bng.md)), read with its
own `show stat` - the screen `show pppoe summary` reads - through the host's
doors: the agent runs as Debian-snmp, which cannot run docker, and
`prisma-bng status` and `summary` are questions any account may ask. Upstream
accel-ppp counts sessions up and starting, and per server the requests sent
and the ones that timed out; `build/accel-ppp-ng.patch` adds the sessions
started and stopped, each server's Access-Accepts and Access-Rejects, and the
Disconnect/CoA listener's ACKs, NAKs and silent drops, all printed by the
same `show stat`.

| OID | Object | Type | What it is |
|---|---|---|---|
| `.1.22.1.0` | `prBngState` | INTEGER | running(1), stopped(2) - configured, and no subscriber can dial - notConfigured(3), noContainers(4) - a box running the dataplane as units |
| `.1.22.2.0` | `prBngUptime` | TimeTicks | how long the control plane has run, which the counters count from; absent while it does not run |
| `.1.22.3.0` | `prBngSessionsActive` | Gauge32 | sessions up; always started minus stopped |
| `.1.22.4.0` | `prBngSessionsStarting` | Gauge32 | sessions being set up: high for long is subscribers stuck at authentication |
| `.1.22.5.0` | `prBngSessionsStarted` | Counter32 | sessions that came up |
| `.1.22.6.0` | `prBngSessionsStopped` | Counter32 | sessions that were up and ended, whatever ended them |
| `.1.22.7.0`, `.8.0` | `prBngDisconnectAcks`, `prBngDisconnectNaks` | Counter32 | Disconnect-Requests (RFC 5176) answered ACK, NAK |
| `.1.22.9.0`, `.10.0` | `prBngCoaAcks`, `prBngCoaNaks` | Counter32 | CoA-Requests applied (ACK), refused with nothing changed (NAK) |
| `.1.22.11.0` | `prBngDaeDropped` | Counter32 | requests answered with nothing: not a `dynamic-authorization client`, a wrong secret, one already pending for the session |
| `.1.22.20.1.2.<a.b.c.d>` | `prBngRadiusName` | DisplayString | the server, a row per `aaa radius` server indexed by its IPv4 address |
| `.1.22.20.1.3.<a.b.c.d>` | `prBngRadiusState` | INTEGER | active(1), failed(2) - skipped for its `dead-time` |
| `.1.22.20.1.4.<a.b.c.d>` | `prBngRadiusAuthSent` | Counter32 | Access-Requests sent, each retry counted |
| `.1.22.20.1.5.<a.b.c.d>`, `.6` | `prBngRadiusAuthAccepts`, `prBngRadiusAuthRejects` | Counter32 | the server's answers |
| `.1.22.20.1.7.<a.b.c.d>` | `prBngRadiusAuthTimeouts` | Counter32 | sends it did not answer within `timeout` |
| `.1.22.20.1.8.<a.b.c.d>`, `.9` | `prBngRadiusAcctSent`, `prBngRadiusAcctTimeouts` | Counter32 | Accounting-Requests - Start, interims, Stop - sent and unanswered |

**Every counter counts from the control plane's start.** A commit that
changes `pppoe`, or a crash, restarts the container, and the counters start
again at zero: `prBngUptime` is the discontinuity, and an NMS that rates them
(the template does) sees one negative step it discards. A change under
`aaa radius` is a reload and keeps them - except a server's own, when its
secret changed: accel-ppp makes a new server of it.

**A box with no PPPoE is answered, not silent**: notConfigured (or
noContainers), every count zero, the table empty - there is no control
plane to have counted anything. A status nobody could read leaves the whole
group out, and a control plane that runs and did not answer serves its
state alone, as the rest of the product does: no number it did not just
give.

**Served by the enterprise process, read only when a request reaches
`.1.22`**: a read is a `docker exec`, cached ten seconds, and a poll of the
rest of the product's objects never makes one. Not a process of its own on a
registration of its own, as BFD's is, because net-snmp does not route to one:
measured on Debian 12's net-snmp 5.9.3 with two stand-in helpers, a GET under
`.1.3.6.1.4.1.<pen>.1.22` is handed to the helper registered on
`.1.3.6.1.4.1.<pen>`, whichever comes first in `snmpd.conf`, and the one on
`.1.22` is asked GETNEXTs only - a walk read the group, and every `snmpget`,
which is what Zabbix polls with, answered noSuchInstance.
`prTransceiver` (`.1.20`) and `prSensorThresholdTable` (`.1.21`) were
registered nested the same way, and 10.40.200.166 (0.155.2) answered their
walks and no GET (#608). Since 0.155.3 the three are served this way, and
`snmpd.conf` has one registration for the product's subtree: the upgrade
takes the two nested lines out of the file the VTY wrote and restarts a
running snmpd, whose agent helpers otherwise run the old code until the next
boot. `lab/snmp.sh` gets a module's name, RX power and a sensor's threshold
by `snmpget`, against the walk's value at the same OID.

`lab/pppoe.sh` walks it through snmpd as Debian-snmp and the doors, against
real sessions: the sessions up are the VTY's, the accepts and rejects are the
ones the RADIUS server's log says it sent, every CoA and Disconnect
radclient was answered counted ACK or NAK, the first server's timeouts when
it dies, and `no pppoe` back to notConfigured. `lab/snmp.sh` reads the group
on a box with no PPPoE, by name with the MIB loaded.

### The per-session shapers - `.1.22.30` (#610)

The dataplane's queue per PPPoE session ([bng.md](bng.md) 0.9), the box's
totals: one `vppctl show bpa pppoe-shaper totals`, read with the rest of
`.1.22` - only when a request reaches it, cached as long - and which of
shaper or policer enforces each direction, asked of `prisma-bng limiters`
through the doors (the generated `accel-ppp.conf` holds the RADIUS secret
and is not Debian-snmp's to read). The counters are both directions'
together; `show pppoe session <id>` splits them per session and direction.

| OID | Object | Type | What it is |
|---|---|---|---|
| `.1.22.30.1.0`, `.2.0` | `prBngShaperDownLimiter`, `prBngShaperUpLimiter` | INTEGER | shaper(1) - past the plan waits - policer(2) - past the plan is dropped - or notConfigured(3), as `rate-limit download\|upload` says |
| `.1.22.30.3.0`, `.4.0` | `prBngShaperDownSessions`, `prBngShaperUpSessions` | Gauge32 | sessions whose download, upload, is shaped now |
| `.1.22.30.5.0` | `prBngShaperQueues` | Gauge32 | shapers - a session's direction - holding a queue now: subscribers offering more than their plan this moment |
| `.1.22.30.6.0` | `prBngShaperQueuedPackets` | Gauge32 | packets waiting in every queue now |
| `.1.22.30.7.0` | `prBngShaperQueuedOctets` | Gauge32 | their bytes, the IP packets' |
| `.1.22.30.8.0` | `prBngShaperPassed` | Counter64 | within the plan, sent at once |
| `.1.22.30.9.0` | `prBngShaperDelayed` | Counter64 | past the plan, waited and sent |
| `.1.22.30.10.0` | `prBngShaperDroppedQueueFull` | Counter64 | dropped, the session's own queue full: more than the plan for longer than the queue holds |
| `.1.22.30.11.0` | `prBngShaperDroppedCodel` | Counter64 | dropped by CoDel, the queue standing above its target: a TCP flow told to slow to its plan |
| `.1.22.30.12.0` | `prBngShaperDroppedBoxBuffers` | Counter64 | dropped because the box's shapers held every buffer they may: the box, not a plan |
| `.1.22.30.13.0` | `prBngShaperOctets` | Counter64 | bytes sent, passed and delayed together |
| `.1.22.30.14.0` | `prBngShaperBuffersHeld` | Gauge32 | the dataplane's buffers the queues hold now |
| `.1.22.30.15.0` | `prBngShaperBuffersCap` | Gauge32 | the most they may hold: a quarter of the pool, split evenly over the threads that own sessions |

**The counters never go back when a session ends.** A session's counters
live in its shaper, and its end resets the shaper, so the sum of the live
ones would fall at every hangup - a Counter64 an NMS rates would read each
one as a wrap. The dataplane keeps a running total per direction instead:
an ending shaper's counts are added to it, under VPP's barrier, before the
shaper is reset, and the totals are that plus the live shapers', read on
the same thread. Kept in the dataplane, not in the agent: an agent's sum
would miss every session that came and went between two reads, and start
again with snmpd. They start again at zero with the **dataplane**, as every
VPP counter does - `prSystemDataplaneUptime` is the discontinuity - and not
with the control plane: a PPPoE restart keeps them. What a session still
had queued when it ended is freed with it and counted in none of them.

**No row per session.** Measured with this agent's own lookup - every
request rebuilds and sorts the rows it answers from - ten columns for
16,000 sessions are 160,000 rows, and one GETNEXT took 1.08-1.18 s: a walk of
such a table about 52 hours, and every poll of one session's row a second
of the agent. `show pppoe session <id>` and the API's `GetPppoeSession` are
the per-session reads; `lab/pppoe-shaper.sh` section 5 times what the
totals cost the dataplane: 152-163 us a read at 18,000 shaped, one thread
or three workers, off the worker barrier.

### WireGuard tunnels' peers - `.1.23` (#627)

`prWgPeerTable` (`.1.23.1.1.<column>.<n>`), one row per WireGuard tunnel -
which has one peer - numbered by the tunnel's name: the tunnel (2, `tun<n>`),
the peer's state (3: established(1), handshaking(2), dead(3)), the address
and port it is reached at now (4: the configured endpoint, or the NAT's a
peer behind one came from), seconds since the last completed handshake (5)
and since the last packet from it (6), both Integer32 with -1 for never and
for a dataplane build the plugin cannot read them from, and the bytes
received and sent (7, 8, Counter64: the tunnel interface's, which are its
peer's; a keepalive is a packet of no bytes). The handshake is in no VPP
message, screen or counter: the plugin reads it out of VPP's peer struct
(`show bpa wireguard`), and the agent reads that and never VPP's own `show
wireguard peer`, which prints the preshared key. WireGuard renews its keys
every 120 s while anything flows and drops them at 180 s, so a handshake
older than three minutes is a peer that stopped answering - the Zabbix
template's trigger, beside one for a peer not established.

`prIpsecTunnelTable` (`.1.23.2.1.<column>.<n>`, #628, `prIpsecGroup`), one row per tunnel
IPsec protects (`tunnel mode ipsec`, or GRE with `tunnel protection
ipsec`), numbered by the tunnel's name: the tunnel (2), its IKE SA's state
(3: established(1), connecting(2), none(3) - a tunnel with no destination
waiting for its peer, or one whose negotiation failed - other(4)), the peer
as IKE sees it now (4, `address:port`, a NAT's when one is between), the
IKE SA's age (5, Integer32 seconds, -1 with none), the CHILD SAs (6,
Gauge32: 1 normally, 2 for a moment during a rekey, 2 when both ends
initiated at once), their octets and packets in and out (7-10, Counter64,
the dataplane's own counters of the current SAs - a rekey starts new ones at
zero, so read them as the SA's life and IF-MIB's for the tunnel's total),
the last negotiation that failed in the box's words (11) and its age (12,
-1 for none). Read from the IKE daemon's `/run/prisma-routing/ike/sas.json`,
which carries no key; **no row at all** while that file is older than 30 s:
a daemon that stopped must not read as tunnels that are fine. The Zabbix
template discovers it and raises a problem for a tunnel with no IKE SA two
readings running (a rekey replaces the SA for an instant).

`prPathQualityTable` (`.1.23.3.1.<column>.<n>`, #630, `prPathQualityGroup`),
one row per tunnel measured as a path (`quality probe` under `interface
tun<n>`), numbered by the tunnel's name: the tunnel (2), what produced the
figures (3: stamp(1), icmp(2)), the path's state (4: good(1), demoted(2),
measuring(3)), its loss over the last 5 s in tenths of a percent (5), its mean
round trip and the mean difference between consecutive round trips in
microseconds (6, 7; -1 when nothing answered), STAMP's loss on the way out and
on the way back (8, 9; -1 for ICMP, which cannot tell them apart), why it is
demoted in the box's words (10, "latency 92.6 ms over 60 ms"), the local
preference its routes were given (11, Gauge32: 99 for the best of the demoted
paths, 98 for the next, 0 when not demoted) and the seconds in its state (12).
Read from the prober's `/run/prisma-routing/quality.json`; **no row at all**
while that file is older than 10 s. The Zabbix template discovers it, graphs
loss, latency and jitter, and raises a warning for a demoted path - a warning
and not more, because a demoted path still carries traffic when nothing
better is there.

`prSteeringRuleTable` (`.1.23.4.1.<column>.<n>`, #642, `prSteeringGroup`),
one row per `rule` under `traffic-steering`, numbered by the rule's name:
the rule (2), the destination it matches and the DSCP as configured (3, 4;
empty for any), the tunnel it steers over (5), its state (6: steering(1),
fallenBack(2), notApplied(3)), why it fell back in the box's words (7, "tun1
demoted: latency 92.6 ms over 60 ms", "tun1 is down", "tun1's BFD session
to 10.255.1.2 is down") and the seconds in its state (8). Read from the same
prober's `/run/prisma-routing/steering.json`; **no row at all** while that
file is older than 10 s. The Zabbix template discovers it and raises a
warning for a rule fallen back - a warning, because its traffic still goes
where the routing table sends it.

### A WAN that dials by PPPoE - `.1.24` (#643)

`prPppoeClientTable` (`.1.24.1.1.<column>.<n>`, `prPppoeClientGroup`), one
row per WAN with `ipv4 address pppoe`, numbered by its name: the WAN (2), its
state (3: up(1) - a session the dataplane carries; dialling(2) - pppd asking,
or a session agreed and not yet handed to the dataplane; refused(3) - the last
attempt failed; stopped(4) - no pppd runs for it; unknown(5) - the
pppoe-client container has written nothing for 30 s), the session id (4,
Integer32, 0 when not up), the concentrator's MAC (5), the address IPCP gave
this end and the concentrator's own (6, 7), the seconds the session has been
up (8, -1 when not), the last failure pppd reported in its words (9, "PAP
authentication failed", "Timeout waiting for PADO packets") and its age (10,
-1 for none). Read from the container's `/run/prisma-routing/pppoe/<wan>.state`
and `.ipcp` (0644; no credential is in them) and the plugin's `show bpa
pppoe-client`: up only when pppd's ip-up was the running pppd's **and** the
dataplane carries the session, which is what `show pppoe client` says. A
state(3) other than up(1) for two readings running is the alarm: the WAN's
default route is gone and the next one carries the box's traffic.

### Between the processors - `.1.25` (#771)

`prProcessorLinkTable`, `.1.25.1.1.<column>.<processor>`: a row for each of the
two processors, the index being the socket plus one. It is the data that crossed
the link between them, QPI on a Xeon E5 and UPI on a Xeon Scalable.

| Column | Object | Type | What it is | From |
|---|---|---|---|---|
| 2 | `prProcessorLinkSent` | Counter64 | bytes this processor sent the other | `/run/prisma-routing/state/cpu-link`, written every ten seconds by the box's watcher |
| 3 | `prProcessorLinkReceived` | Counter64 | bytes it received from the other | the same |

**What it counts.** On a Xeon E5 v3 or v4, the 64-byte lines each processor's
memory gave to the other and took from it. A line taken from the other's cache
and the link's own messages are not in it, so the wires carry more than this. A
DL360 Gen9 does not expose the link's own counters. Against a thread that read
or wrote the other processor's memory at a known rate, there, the figure was
within 1.4%, and in the right direction.

**When it is empty.** One processor, more than two, a virtual machine, or a
model whose counters are not known. An empty table is not a link with no
traffic. The Xeon Scalable's counters are read by Intel's description of them
and MUST NOT be trusted before somebody compares them with a known load: this
project has no such box.

**What it is for.** A card on one processor with its worker or its memory on the
other makes every packet cross. The rated speed of the link is not served: the
box does not know it.

### Packets of each interface - `.1.26` (#778)

`prInterfaceTable`, `.1.26.1.1.<column>.<ifIndex>`: a row for each interface
IF-MIB lists, under the same `ifIndex`. Packets, and not bits, are what fill a
card or a worker: a flood of 64-byte packets is a few Gbps.

| Column | Object | Type | What it is | From |
|---|---|---|---|---|
| 2 | `prInterfaceName` | DisplayString | the name, as `ifName` | the dataplane |
| 3 | `prInterfacePacketsIn` | Counter64 | packets received, every kind | the statistics segment, `/if/rx` |
| 4 | `prInterfacePacketsOut` | Counter64 | packets sent, every kind | the same, `/if/tx` |
| 5 | `prInterfacePpsIn` | Gauge32 | packets received a second | column 3, between two readings |
| 6 | `prInterfacePpsOut` | Gauge32 | packets sent a second | column 4, likewise |

**Which to poll.** An NMS that keeps the last value, Zabbix among them, SHOULD
take the counters and make the rate itself: the template does. The gauges are
for one that cannot, and for `snmpget` at a prompt. They are the mean since the
agent's previous reading, ten seconds or more before, so two pollers shorten
each other's.

**When a gauge is absent.** On the first reading after `snmpd` starts, and on
the first after the dataplane does. An absent gauge is not zero packets.

**What it does not count.** What the card dropped before the dataplane took it
is in `ifInDiscards`. Reading it stops no worker.

## Notifications (#507)

The box tells the NMS when something changes, rather than waiting for the
next poll, to every destination configured:

```
configure
 snmp trap-host 10.0.0.9 community <string>
 snmp trap-host 10.0.0.10 community <string> inform
 commit
 exit
```

A destination gets **traps** unless it says `inform`: an inform is
acknowledged by the receiver and resent until it is. The community is blanked
on every screen, as the agent's own is. `no snmp trap-host <address>` stops
sending there.

| When | Notification | From |
|---|---|---|
| a dataplane card goes down or comes up | `linkDown`, `linkUp` (IF-MIB) | net-snmp, polling the agent's `ifOperStatus` |
| a BGP session drops or is established | `bgpBackwardTransition`, `bgpEstablished` (BGP4-MIB) | bgpd, over AgentX |
| an OSPF neighbour changes state | `ospfNbrStateChange` (OSPF-MIB) | ospfd, over AgentX |
| a VRRP router changes state | `mteTriggerFired` named `vrrpStateChange`, with the interface, VR ID and state | a monitor on `prVrrpState` |
| a pool reaches 90% of its blocks | `poolNearlyFull`, with the pool's name and utilisation | a monitor on `prPoolUtilisation` |
| ports are refused | `portsRefused` | a monitor on `prPortRefusals` |
| a records transport connects or drops | `recordsTransportChange`, with the stream | a monitor on `prLogTransportConnected` |
| records are lost | `recordsLost`, with the stream | a monitor on `prLogTransportDropped` |
| a bundle's active members change | `bundleMembersChange`, with the bundle | a monitor on `prBundleActiveMembers` |
| an upgrade leaves the old dataplane forwarding | `dataplaneNotCurrent` | a monitor on `prSystemDataplaneCurrent` |
| the boot self-test failed | `selfTestFailed` | a monitor on `prSelfTestFailures` (#524) |
| a commit confirmed nobody confirmed was reverted | `configReverted` | a monitor on `prConfigConfirmReverts` (#524) |
| the tuning waits for a reboot | `tuningBetweenPlans` | a monitor on `prTuningState`, every five minutes (#524) |
| the configuration trail no longer verifies | `auditTrailDamaged` | a monitor on `prAuditState`, every five minutes (#524) |
| a pool has no block free | `poolExhausted`, with the pool's name and utilisation | a monitor on `prPoolUtilisation` reaching 100 (#588) |
| a module's RX power, temperature, voltage, bias or TX power goes past a threshold, or comes back | `transceiverStateChange`, with the port and its level | a monitor on `prXcvrState`, the change since the last poll (#588) |
| a module is inserted, removed or swapped | `entConfigChange` (ENTITY-MIB) | a monitor on `entLastChangeTime`, sending the RFC's own notification (#496) |
| a BFD session goes down, or comes up | `bfdSessDown`, `bfdSessUp` (BFD-STD-MIB, RFC 7331), with `bfdSessDiag` of the session's index | the host's watcher of events, over AgentX (#559) |
| a disk, memory or load threshold | net-snmp's default monitors (`dskErrorFlag` and the rest) | net-snmp |

The monitors are polled every 30 or 60 seconds, so a notification follows the
event by up to a minute. They go under the enterprise number in effect, like
the objects they watch. `lab/snmp-traps.sh` receives the monitored ones with
snmptrapd - `recordsTransportChange` from a TCP collector connecting and going
away (#509) - and `lab/routing.sh` the BGP pair and `ospfNbrStateChange`. Not
received in a lab: `recordsLost`, which needs the spill file to fail, and
`bundleMembersChange`, which needs a bundle with a partner. `selfTestFailed`
is received too (#524); `configReverted`, `tuningBetweenPlans` and
`auditTrailDamaged` are not, the first needing a window to expire and the
other two polled every five minutes - their objects are read in
`lab/snmp.sh`.

**Which of the box's events are notifications (#588 phase 3).** The record
`show log` keeps says more than these: a notification is sent where an
object holds the state and no standard notification already says it. The
links are IF-MIB's `linkDown`/`linkUp` and BGP is bgpd's
`bgpBackwardTransition`/`bgpEstablished` - standard, and not sent a second
time as the product's; a pool out of blocks (`poolExhausted`) and a module
past a threshold (`transceiverStateChange`) are the product's. A BFD
session is BFD-STD-MIB's own `bfdSessDown` / `bfdSessUp` (#559, below).
**Not a notification**: logins, commits and restarts - the record carries
them, to `show log`, `system` > `logging`'s syslog collectors and the API's
WatchEvents (docs/logging-events.md). `lab/snmp-traps.sh` receives both of
the product's.

**BFD (#559).** bfdd serves no SNMP and pass_persist cannot raise a
notification, so `bfdSessDown` (`1.3.6.1.2.1.222.0.2`) and `bfdSessUp`
(`.0.1`) are sent by the host's watcher of events, which already reads
bfdd's sessions every 10 s for `show log`: it hands each to snmpd as an
AgentX subagent, and snmpd sends it to every destination above, trap or
inform as each asked. They carry RFC 7331's objects, `bfdSessDiag` of the
lowest and highest index of the sessions that changed together (the same
index twice for one), indexed as the agent's `bfdSessTable` is; at most four
per session in five minutes, never repeating what the NMS was last told. A
notification follows bfdd's own detection by up to one reading (measured
6.0 to 9.1 s in the lab), and a session that went down and came back between two
readings is sent as both, from bfdd's down counter. `bfdNotificationsEnable`
reads true(1) only while the watcher runs and snmpd holds a destination.
docs/bfd.md has the measurement and why not `snmptrap`.

Two things measured on the way, both in the monitors' definitions: a monitor
fires when its test **becomes** true - one already true when snmpd starts is
evaluated before the agent answers and never fires, which is not the box's
case, since the stale-dataplane state begins at an upgrade with snmpd up - and
a scalar needs `-I`, or snmpd walks under `.5.0`, finds nothing and the
monitor never fires. snmpd queries itself as an internal user with no
password, and it is not an account: asked from outside, it answers
"Unknown user name".

## What is worth an alarm

| Condition | Why |
|---|---|
| `prSubscribersNearFull` above zero | the early warning: at 100% the subscriber is refused ports |
| `prPortRefusals` rising | a subscriber could not open a connection |
| `prPoolUtilisation` above 80% | the pool is running out of blocks |
| the lowest `prWorkerBlocksFree` near zero | a worker's slice is about to refuse its subscribers, with blocks free in the others (#661) |
| `prPoolSubscribers` approaching `prPoolGuaranteed` | the pool is near what it can promise |
| `prLogTransportEnabled` true and `prLogTransportConnected` false | connection records going to the spill file |
| `prLogTransportDropped` or `prLogIpfixDropped` rising | records lost: a gap in the compliance log |
| `prSystemDataplaneCurrent` false | an upgrade waiting for a reboot or a dataplane restart |
| `bgpPeerState` not 6, `ospfNbrState` not 8, `ospfv3NbrState` not 8, `isisISAdjState` not 3 | a routing session down |
| `dskErrorFlag` 1 on `/var/log/prisma-routing` | the retention log's filesystem filling |
| `inetCidrRouteNumber` falling sharply | a session dropped and took its routes |
| `prSessionsFit` near zero | new sessions are about to be refused for want of memory |
| `prVrrpState` changing | a takeover |
| `prBundleActiveMembers` below `prBundleMembers` | a bundle running on fewer legs than it has |
| `prIdentityEntries` zero on a box that logs identities, or `prRadiusRefused` rising | records naming nobody, or a BNG the box will not listen to |
| `prTuningState` not tuned, or `prTuningHugepages` below `prTuningHugepagesWanted` | the dataplane runs smaller than planned until a reboot |
| `prSelfTestVerdict` failed | a check at boot failed; the console says which |
| `prConfigConfirmReverts` rising | a change made and lost, usually because it cut the session it was made from |
| `prConfigSavedDiffers` true for long | a reboot would come back without the changes |
| `prAuditState` 3 or more, or `prAuditHeadDigest` other than the one the NMS kept | the configuration trail was altered, cut or rewritten |
| `prXcvrLaneRxLevel` lowWarning or lowAlarm, or `prXcvrState` alarm | a fibre, a connector or a module failing: compare the RX power with the far end's TX |
| `prXcvrSerialNumber` changing | a module swapped in the cage |
| `prBngState` stopped | PPPoE configured and no subscriber can dial |
| `prBngSessionsActive` falling sharply | subscribers dropped together: an access link, the control plane, or RADIUS refusing the redials |
| `prBngRadiusAuthTimeouts` rising, or `prBngRadiusState` failed | a RADIUS server not answering; with none left, nobody logs in |
| `prBngDaeDropped` rising | Disconnect or CoA requests the box will not answer: a client or a secret that differs |
| `prBngShaperDroppedBoxBuffers` rising | shaped subscribers losing packets their plans had room for: the box's shaper buffers are all held |
| `prBngShaperBuffersHeld` near `prBngShaperBuffersCap` | about to drop for the box rather than the plan |
| `prPppoeClientState` other than up(1) two readings running | a WAN that dials by PPPoE has no session: its default route is gone; `prPppoeClientLastFailure` says why |

## Where the values come from, and what reading them costs

The CGNAT's numbers are kept by the dataplane **where they change**, per pool
and per thread, in VPP's statistics segment (`/bpa/pool/*`, `/bpa/log/*`,
listed in `src/plugins/bpa/bpa_stats.h`), and the agent reads them with one
`vpp_get_stats` call per refresh. Before #504 the agent parsed
`show bpa top 100000`, which walks every subscriber in every worker's table:
a million entries every ten seconds on a box sized for a million subscribers,
to answer six numbers. The drops come from `show bpa drops`, which reads
VPP's error counters and walks nothing. Every value is cached for ten seconds,
and a dataplane that does not answer serves no value at all rather than the
last one seen.

## What each feature of the box has, and what it has not yet

| Feature | Monitored by | State |
|---|---|---|
| identity, CPU, memory, disks | SNMPv2-MIB, HOST-RESOURCES, UCD | served |
| the dataplane's cards | IF-MIB | served |
| BGP, OSPF, OSPFv3, IS-IS, the FIB's size | the standard MIBs, from FRR | served |
| CGNAT pools, capacity, utilisation, sessions, ports, refusals, drops | PRISMA-ROUTING-MIB | served |
| CGNAT timeouts | NAT-MIB | served |
| the connection records' transports | PRISMA-ROUTING-MIB | served |
| the release and the running dataplane's build | PRISMA-ROUTING-MIB | served |
| session capacity, the workers | PRISMA-ROUTING-MIB | served (#505) |
| HA: each VRRP router's state and priority | PRISMA-ROUTING-MIB | served (#505) |
| LACP bundles: members in the bundle | PRISMA-ROUTING-MIB | served (#505) |
| identity sources: entries, last read, RADIUS | PRISMA-ROUTING-MIB | served (#505) |
| HA: whether the peer agrees on the mapping | `show cgnat ha` | not over SNMP: the check reads the peer's configuration off the box's own files, which the agent does not |
| packets a second of each interface | PRISMA-ROUTING-MIB `prInterface` | served (#778) |
| what crosses between two processors (QPI, UPI) | PRISMA-ROUTING-MIB `prProcessorLink` | served (#771) |
| the tuning in effect, the boot self-test, commits and the confirm window, the configuration trail | PRISMA-ROUTING-MIB | served (#524) |
| static forwards | `show cgnat forward` | not over SNMP |
| notifications | traps or informs, per destination | served (#507) |
| the ports' transceivers: identity, temperature, voltage, bias, TX and RX power, thresholds | PRISMA-ROUTING-MIB `prTransceiver` | served (#590) |
| the chassis, ports and modules as an inventory, the modules' DDM as sensors with their thresholds | ENTITY-MIB, ENTITY-SENSOR-MIB, PRISMA-ROUTING-MIB `prSensor` | served (#496) |
| PPPoE: the control plane, sessions up, started and stopped, each RADIUS server's answers, Disconnect and CoA | PRISMA-ROUTING-MIB `prBng` | served (#597) |
| PPPoE: the per-session shapers' totals - limiters, queues, passed, delayed, drops, buffers | PRISMA-ROUTING-MIB `prBngShaper` | served (#610) |
| PPPoE: one session's shaper | `show pppoe session <id>`, `GetPppoeSession` | not over SNMP: a row per session costs the agent a second a request at 16,000 |
| a WAN that dials by PPPoE: its session, address, uptime and last failure | PRISMA-ROUTING-MIB `prPppoeClientTable` | served (#643) |
| fans, power supplies, the board's temperatures | ENTITY-SENSOR-MIB, from IPMI or hwmon | not served: no physical box to read them on yet (the ENTITY-MIB section says why) |
| the cards as entities: model, firmware, serial | ENTITY-MIB | not served: a card's serial is in its PCI VPD, root's alone |
