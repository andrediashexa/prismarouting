# The Zabbix template alarms

This page lists the alarms that come ready in the box's Zabbix template and the macros you use to adjust the thresholds on the host.


:::info
**In short:** the thresholds are **template macros**, adjustable per host: `{$IF.UTIL.MAX}`, `{$PRISMA.POOL.UTIL.WARN}`, `{$PRISMA.POOL.UTIL.CRIT}`, `{$PRISMA.SESSIONS.FIT.WARN}` and the rest. To silence a port that may be down, use `{$IFCONTROL:"<port name>"}` = 0.

:::

# Network, CGNAT and records

* port administratively up and operationally down;
* port above 90% of its speed or with errors;
* pool above 80% and 95% of its blocks;
* subscribers close to running out of ports, and refused ports;
* CGNAT memory running out;
* BGP neighbor out of *established*, OSPF neighbor that does not reach *full*, IS-IS adjacency out of *up*;
* VRRP state change;
* LACP bundle with fewer active members than configured;
* the FIB losing half its routes in one hour;
* connection records lost or transport disconnected.

# The box itself

* dataplane running the old version after an upgrade;
* the dataplane restarted without the box, and the box not answering SNMP;
* a failed boot self-test;
* a healthy box with nothing to forward;
* a `commit confirmed` waiting for confirmation or reverted;
* changes unsaved for an hour;
* a configuration trail that does not verify;
* fewer hugepages than asked for;
* tuning waiting for a reboot;
* a restarted box;
* refused RADIUS accounting.

# Optical modules (since 0.151.15)

* RX power below the low warning or above the high warning **of the module itself**;
* high temperature;
* any reading beyond an alarm threshold.

Macros:

| Macro | What for |
|-------|----------|
| `{$PRISMA.XCVR.RX.MIN}` and `{$PRISMA.XCVR.RX.MAX}` (dBm) | fire alongside the module's thresholds, to watch a level the module does not watch |
| `{$PRISMA.XCVR.TEMP.MAX}` (°C) | same, for temperature |
| `{$PRISMA.XCVR.CONTROL:"<port>"}` = 0 | silences a port (a QSFP lane is `"<port> lane <n>"`) |

# PPPoE (since 0.155.3)

* control plane configured and stopped;
* control plane restarted on its own;
* sessions up dropping below `{$PRISMA.PPPOE.DROP.PCT}` (50%) of the last hour's maximum, only above `{$PRISMA.PPPOE.MIN}` (10) sessions;
* RADIUS server marked as down;
* RADIUS server not answering Access-Requests for five minutes;
* CoA or Disconnect requests answered with nothing.

# The PPPoE shaper

The **shaper** is the part that limits each subscriber's speed to the contracted plan.

| Alarm | Level |
|-------|-------|
| packets dropped for want of the box's buffers (`prBngShaperDroppedBoxBuffers`) above `{$PRISMA.SHAPER.BOX.DROPS.MAX}` (0) per second for five minutes | high  |
| the queues holding more than `{$PRISMA.SHAPER.BUFFERS.WARN}` (80%) of the buffers they may hold for five minutes | warning |

The template also collects what enforces each direction, the shaped sessions, the queues, and the packets passed, delayed and dropped per second.

# See also

* [Zabbix and what the agent does not serve](/s/wiki-en/doc/zabbix-and-what-the-agent-does-not-serve-WXFRmKvZj6) — importing the template
* [What is worth graphing](/s/wiki-en/doc/what-is-worth-graphing-P1qV2asunR)
