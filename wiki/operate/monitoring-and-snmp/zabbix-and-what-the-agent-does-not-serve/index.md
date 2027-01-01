# Zabbix and what the agent does not serve

This page shows how to put the box into Zabbix with the ready-made template, and lists what the SNMP agent does not serve. It is part of [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT).


:::info
**In short:** `show snmp zabbix-template` generates the template for Zabbix 7.0, with the Prisma MIB number already filled in. Import it, link it to the host and the alarms come ready. Nothing per subscriber or per session is served.

:::

# The ready-made template

From version 0.146.0 on, the box hands out a **template for Zabbix 7.0**. It monitors:

* the dataplane ports, the totals, the CGNAT pools and workers, the connection records;
* VRRP, LACP, BGP, OSPF, OSPFv3, IS-IS and the FIB size;
* CPU, memory and disks;
* the box's own state: tuning, self-test, commits and trail (from 0.147.1 on);
* the ports' optical modules (from 0.151.15 on);
* PPPoE and its RADIUS servers (from 0.155.3 on);
* the notifications the box sends.

## Importing


1. Generate the template on the box itself:

   ```
   show snmp zabbix-template
   ```
2. Save the output as `prisma-routing-zabbix.json`. The file is JSON, which Zabbix imports the same way as YAML.
3. In Zabbix, import it under *Data collection* > *Templates* > *Import*.
4. On the host, create an SNMP v2c interface with one of the box's `snmp community` values, or v3 with an `snmp user`. SNMPv1 is refused by the box.
5. Link the **Prisma Routing by SNMP** template.

The alarms that come ready and the macros that adjust the thresholds are in [The Zabbix template alarms](/s/wiki-en/doc/the-zabbix-template-alarms-pdu4xqMmGY).

## Three choices made by the template

* **No CPU alarm.** The dataplane worker cores sit at 100% all the time, by design. Each core's load is collected, but does not raise an alarm.
* **One alarm per event.** VRRP and the pools raise alarms through the Prisma MIB, which gives the interface and pool name. The same information in the VRRPV3-MIB and the NATV2-MIB is only collected, and the same goes for the ENTITY-SENSOR-MIB sensors: the optical alarms are those of `prTransceiver`. From the ENTITY-MIB comes only an informational notice, of a replaced module. BGP raises alarms through the BGP4-MIB for IPv4 neighbors and through the BGP4V2-MIB only for IPv6 ones.
* **A port shut down by the operator is not a port that is down.** The port-down alarm only fires with the port administratively up.

## Receiving the notifications in Zabbix

Point the box at a server or proxy with the Zabbix trap receiver:

```
snmp trap-host <address> community <community>
```

Each notification in the [list of notifications](/s/wiki-en/doc/notifications-the-box-tells-you-when-something-changes-jmcsSOLlhc) lands in its own item, and whatever is not recognized lands in a catch-all item.

From 0.152.3 on, a `bfdSessDown` also opens an alarm, which closes `{$PRISMA.BFD.TRAP.HOLD}` (10 minutes) after the last `bfdSessDown`, or by hand. It does **not** close with `bfdSessUp`: Zabbix does not know which session each notification belongs to, and one session coming back would close another's outage. If the session came back, the `bfdSessUp` item and the box's `show bfd peers` say so.

## What was tested

The template was imported into Zabbix 7.0 and tested against a lab box: the discoveries found the ports, the pools, the workers, VRRP and the bundles, the items received values, and the `linkDown`, `linkUp` and `vrrpStateChange` notifications each arrived in their own item.

SNMPv3 and the routing tables were not tested against a real Zabbix. The routing tables are checked against the daemons by the product's tests.

# What is not served

| What | Why | Where to look instead |
|------|-----|-----------------------|
| **Nothing per subscriber or per session** | it would mean walking the session table at every query | `show cgnat subscriber`, `show cgnat top` |
| **Fans, power supplies and motherboard temperatures** | they need the chassis's own sensors (IPMI or `/sys/class/hwmon`), and the only test box with hardware is a VM, which has none of them: nothing could be read. They are left for when there is a physical box to measure | —                     |
| **Network cards as entities** (model, firmware, serial number) | the card's serial number is only readable by root, and the SNMP agent does not run as root | the port description carries the PCI address |
| **Whether the HA pair agrees with this box** on the mapping, the forwards and the self-test result | —   | `show cgnat ha` and `show cgnat forward` in the VTY; the self-test reports on the console at every boot |


:::info
SNMPv3 is configured and the user is created with read-only access, but a v3-authenticated query is **not** verified end to end by the product's tests. Check yours with the `snmpget` from [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) before depending on it.

:::

# How to know it worked

In Zabbix, the host's discoveries find the ports, the pools and the workers, and the items start receiving values. Bringing a test port down and back up makes `linkDown` and `linkUp` each arrive in their own item.

# See also

* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) — the page that brings this subject together
