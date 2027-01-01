# The Prisma MIB: CGNAT, records and the box

This page introduces the product's own MIB, the **PRISMA-ROUTING-MIB**, and how to load it into the NMS. The objects are detailed in the child pages. It is part of [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT).


:::info
**In short:** what **has no standard OID** (CGNAT pools, drops, the connection-record transport, the dataplane version, the box's state, PPPoE) is in the PRISMA-ROUTING-MIB, under `.1.3.6.1.4.1.67033.1`. `show snmp mib` hands out the file ready for the NMS.

:::

# Loading the MIB into the NMS

From version 0.143.4 on, the MIB is served without any configuration beyond turning SNMP on.


1. Generate the file on the box itself, with the number already filled in:

   ```
   show snmp mib
   ```
2. Save the output as `PRISMA-ROUTING-MIB.txt`.
3. Load it into the NMS. From then on, instead of numbers, the NMS shows the names: `prPoolUtilisation`, `prLogTransportConnected` and so on.


:::info
**The number is Prisma's at IANA: 67033.** Up to 0.149.12, the MIB sat under 32473, which IANA reserves for documentation and examples (RFC 5612), because the product did not have its own number yet. Since 0.149.13 it sits under 67033, with nothing to configure, and nothing below it moved: whoever queries `.1.3.6.1.4.1.32473` now queries `.1.3.6.1.4.1.67033`, with the same numbers below. Just load again into the NMS the file `show snmp mib` prints. If you prefer, you can use your own organization's number with `snmp enterprise-number <number>`; `no snmp enterprise-number` goes back to the product's.

:::

# The box totals

They sit at the same OIDs as always, so an already configured NMS keeps working:

| OID under `.1.3.6.1.4.1.<PEN>.1` | Object | Meaning |
|--------------------------------|--------|---------|
| `.1.0`                         | `prSubscribers` | subscribers holding a block right now |
| `.2.0`                         | `prPortsInUse` | ports allocated, summing all of them |
| `.3.0`                         | `prPortsHeld` | ports contained in the blocks currently held |
| `.4.0`                         | `prSubscribersNearFull` | subscribers at 90% or more of their block |
| `.5.0`                         | `prPortRefusals` | ports refused since the dataplane came up |
| `.6.0`                         | `prPacketsDropped` | packets the CGNAT did not let through since it came up |

`<PEN>` is the organization's number: 67033, or the one you set in `snmp enterprise-number`.


:::warning
**From version 0.143.0 on,** `**.1.0**` **to** `**.4.0**` **arrive as Gauge, and** `**.5.0**` **and** `**.6.0**` **as Counter.** Before, all six arrived as Counter, and an NMS that computes rates drew each decrease as a false "counter wrap" spike. If your NMS stored these items as counters, change them to gauges. And `.5.0` is now a real counter: it sums every refusal since the dataplane came up, and not only those of subscribers still holding a block.

:::

The CGNAT numbers are maintained by the dataplane itself at the moment they change, and the agent reads everything at once: querying the box does not cost a sweep of the subscribers, however large it is.

# The pages on this topic

| Page | What it covers |
|------|----------------|
| [Pools and drops](/s/wiki-en/doc/pools-and-drops-9mPxUgN6i7) | `prPoolTable`, `prDropTable` and `prSessions` |
| [Connection records, capacity and HA](/s/wiki-en/doc/connection-records-capacity-and-ha-9GuzYi4nSh) | the record transport, the dataplane version, memory, workers, VRRP, LACP, identity and RADIUS |
| [The box's state: tuning, self-test, commits and trail](/s/wiki-en/doc/the-boxs-state-tuning-self-test-commits-and-trail-yvxYbXwIOZ) | whether the box came up as planned and whether the configuration is saved and intact |
| [The optical modules: prTransceiver](/s/wiki-en/doc/the-optical-modules-prtransceiver-HJYPmQcIdz) | power, temperature and identity of each module, in dBm |
| [PPPoE and the shaper: prBng](/s/wiki-en/doc/pppoe-and-the-shaper-prbng-Qhn2jstkfm) | sessions, RADIUS servers, CoA and the per-session queues |

# See also

* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) — the page that brings this subject together
* [What is worth graphing](/s/wiki-en/doc/what-is-worth-graphing-P1qV2asunR) — which of these objects deserve an alarm
