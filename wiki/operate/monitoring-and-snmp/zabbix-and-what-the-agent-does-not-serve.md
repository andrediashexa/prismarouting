# Zabbix and what the agent does not serve

The ready-made Zabbix template, and what the agent does not serve. This page is part of [Monitoring and SNMP](/s/wiki/doc/monitoring-and-snmp-GxrrkTSEJT).

## Zabbix: the ready-made template

From version 0.146.0 on the box hands out a **template for Zabbix 7.0** that monitors everything on this page: the dataplane ports, the totals, the CGNAT pools and workers, the connection records, VRRP, LACP, BGP, OSPF, OSPFv3, IS-IS, the FIB size, CPU, memory and disks, the box's own state (tuning, self-test, commits and trail, from 0.147.1 on), the ports' optical modules (from 0.151.15 on), PPPoE and its RADIUS servers (from 0.155.3 on), and the notifications the box sends. It comes out of the box itself, with the Prisma MIB number already filled in:

```
show snmp zabbix-template
```

Save the output as `prisma-routing-zabbix.json` and import it into Zabbix, under *Data collection* > *Templates* > *Import*. The file is JSON, which Zabbix imports the same way as YAML. On the host, create an SNMP v2c interface with one of the box's `snmp community` values, or v3 with an `snmp user`, and link the **Prisma Routing by SNMP** template. SNMPv1 is refused by the box.

The alarms come ready: port administratively up and operationally down, port above 90% of its speed or with errors, pool above 80% and 95% of its blocks, subscribers close to running out of ports, refused ports, CGNAT memory running out, BGP neighbor out of *established*, OSPF neighbor that does not reach *full*, IS-IS adjacency out of *up*, VRRP state change, LACP bundle with fewer active members than configured, the FIB losing half its routes in one hour, connection records lost or transport disconnected, dataplane running the old version after an upgrade, the dataplane restarted without the box, and the box not answering SNMP. And the box's own state: a failed boot self-test, a healthy box with nothing to forward on, a `commit confirmed` waiting for confirmation or reverted, changes unsaved for an hour, a configuration trail that does not verify, fewer hugepages than asked for, tuning waiting for a reboot, a restarted box and refused RADIUS accounting. The thresholds are template macros, which you adjust on the host: `{$IF.UTIL.MAX}`, `{$PRISMA.POOL.UTIL.WARN}`, `{$PRISMA.POOL.UTIL.CRIT}`, `{$PRISMA.SESSIONS.FIT.WARN}` and the rest. For a port that may be down without an alarm, use `{$IFCONTROL:"<port name>"}` = 0.

The optical modules (0.151.15) have their own: RX power below the low warning or above the high warning **of the module itself**, high temperature, and any reading beyond an alarm threshold. `{$PRISMA.XCVR.RX.MIN}` and `{$PRISMA.XCVR.RX.MAX}` (dBm) and `{$PRISMA.XCVR.TEMP.MAX}` (°C) fire alongside the module's thresholds — to watch a level the module does not watch —, and `{$PRISMA.XCVR.CONTROL:"<port>"}` = 0 silences a port (a QSFP lane is `"<port> lane <n>"`).

PPPoE (0.155.3) has its own: control plane configured and stopped, control plane restarted on its own, sessions up dropping below `{$PRISMA.PPPOE.DROP.PCT}` (50%) of the last hour's maximum — only above `{$PRISMA.PPPOE.MIN}` (10) sessions —, RADIUS server marked as down, RADIUS server not answering Access-Requests for five minutes, and CoA or Disconnect requests answered with nothing.

The PPPoE shaper has its own: packets dropped for want of the box's buffers (`prBngShaperDroppedBoxBuffers`) above `{$PRISMA.SHAPER.BOX.DROPS.MAX}` (0) a second for five minutes, a high; and the queues holding more than `{$PRISMA.SHAPER.BUFFERS.WARN}` (80%) of the buffers they may hold for five minutes, a warning. The template also collects what enforces each direction, the shaped sessions, the queues, and the packets passed, delayed and dropped a second.

Three choices made by the template:

* **No CPU alarm.** The dataplane worker cores sit at 100% all the time, by design. Each core's load is collected, but does not raise an alarm.
* **One alarm per event.** VRRP and the pools raise alarms through the Prisma MIB, which gives the interface and pool name. The same information in the VRRPV3-MIB and the NATV2-MIB is only collected, and the same goes for the ENTITY-SENSOR-MIB sensors: the optical alarms are those of `prTransceiver`. From the ENTITY-MIB comes only an informational notice, of a replaced module. BGP raises alarms through the BGP4-MIB for IPv4 neighbors and through the BGP4V2-MIB only for IPv6 ones.
* **A port shut down by the operator is not a port that is down.** The port-down alarm only fires with the port administratively up.

To receive the **notifications** in Zabbix, point the box at a server or proxy with the Zabbix trap receiver: `snmp trap-host <address> community <community>`. Each notification in the table in the next section lands in its own item, and whatever is not recognized lands in a catch-all item. From 0.152.3 on, a `bfdSessDown` also opens an alarm, which closes `{$PRISMA.BFD.TRAP.HOLD}` (10 minutes) after the last `bfdSessDown` or by hand. It does not close with `bfdSessUp`: Zabbix does not know which session each notification belongs to, and one session coming back would close another's outage. If the session came back, the `bfdSessUp` item and the box's `show bfd peers` say so.

The template was imported into Zabbix 7.0 and tested against a lab box: the discoveries found the ports, the pools, the workers, VRRP and the bundles, the items received values, and the `linkDown`, `linkUp` and `vrrpStateChange` notifications each arrived in their own item. SNMPv3 and the routing tables were not tested against a real Zabbix. The routing tables are checked against the daemons by the product's tests.

## What is not served

* **Nothing per subscriber or per session.** That would mean walking the session table at every query.
* **Fans, power supplies and motherboard temperatures.** They need the chassis's own sensors (IPMI or `/sys/class/hwmon`), and the only test box with hardware is a VM, which has none of them: nothing could be read. They are left for when there is a physical box to measure.
* **Network cards as entities** (model, firmware, serial number): the card's serial number is only readable by root, and the SNMP agent does not run as root. The port description carries the PCI address.
* **Whether the HA pair agrees with this box** on the mapping, the forwards and the self-test result: the VTY shows it, in `show cgnat ha` and `show cgnat forward`, and the self-test reports it on the console at every boot.


:::info
SNMPv3 is configured and the user is created with read-only access, but a v3-authenticated query is **not** verified end to end by the product's tests. Check yours with the `snmpget` at the end of this page before depending on it.

:::

# See also

* [Monitoring and SNMP](/s/wiki/doc/monitoring-and-snmp-GxrrkTSEJT) — the page that brings this subject together
