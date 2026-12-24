# The Prisma MIB: CGNAT, records and the box

The product's own MIB, object by object. This page is part of [Monitoring and SNMP](/s/wiki/doc/monitoring-and-snmp-GxrrkTSEJT).

## The Prisma MIB: CGNAT, connection records and the box

What **has no standard OID** — the CGNAT pools, the drops, the transport of connection records, the version the dataplane is running — is in the **PRISMA-ROUTING-MIB**, the product's own MIB. From version 0.143.4 on it is served without any configuration beyond turning SNMP on, and the box itself hands out the ready file, with the number already filled in:

```
show snmp mib
```

Save the output as `PRISMA-ROUTING-MIB.txt` and load it into the NMS: from then on, instead of numbers, the NMS shows the names — `prPoolUtilisation`, `prLogTransportConnected` and so on.


:::info
**The number is Prisma's at IANA: 67033.** Up to 0.149.12 the MIB sat under 32473, which IANA reserves for documentation and examples (RFC 5612), because the product did not have its own number yet. Since 0.149.13 it sits under 67033, with nothing to configure, and nothing below it moved: whoever queries `.1.3.6.1.4.1.32473` now queries `.1.3.6.1.4.1.67033`, with the same numbers below, and it is enough to load again into the NMS the file `show snmp mib` prints. Whoever prefers can use their own organization's number with `snmp enterprise-number <number>`; `no snmp enterprise-number` goes back to the product's.

:::

### The box totals

At the same OIDs as always, so an already configured NMS keeps working:

| OID under `.1.3.6.1.4.1.<PEN>.1` | Object | Meaning |
|--------------------------------|--------|---------|
| `.1.0`                         | `prSubscribers` | subscribers holding a block right now |
| `.2.0`                         | `prPortsInUse` | ports allocated, summing all of them |
| `.3.0`                         | `prPortsHeld` | ports contained in the blocks currently held |
| `.4.0`                         | `prSubscribersNearFull` | subscribers at 90% or more of their block |
| `.5.0`                         | `prPortRefusals` | ports refused since the dataplane came up |
| `.6.0`                         | `prPacketsDropped` | packets CGNAT did not let through since it came up |


:::info
**From version 0.143.0 on,** `**.1.0**` **to** `**.4.0**` **arrive as Gauge, and** `**.5.0**` **and** `**.6.0**` **as Counter** — before, all six arrived as Counter, and an NMS that computes rates drew each decrease as a false "counter wrap" spike. If your NMS stored these items as counters, change them to gauges. And `.5.0` is now a real counter: it sums every refusal since the dataplane came up, and not only those of subscribers still holding a block.

:::

### The pools

One row per pool, in `prPoolTable` (`.10.1.1.<column>.<pool>`):

| Object | What it returns |
|--------|-----------------|
| `prPoolName`, `prPoolMode` | the name and the mode: `deterministic(1)` or `dynamic(2)`, which is the BPA pool — the MIB keeps the old word, and the number has not changed |
| `prPoolBlockSize`, `prPoolInsideAddresses`, `prPoolOutsideAddresses` | the block size and how many subscriber and public addresses the pool has |
| `prPoolBlocksTotal`, `prPoolCapacity`, `prPoolGuaranteed` | how many blocks the pool hands out, how many subscribers it holds at the ceiling and how many it **guarantees** on any worker — this is the one you size by |
| `prPoolSubscribers`, `prPoolBlocksHeld`, `prPoolUtilisation` | how many subscribers and blocks are in use right now, and the percentage of blocks handed out |
| `prPoolSessions`, `prPoolPortsInUse`, `prPoolSubscribersNearFull` | open sessions, allocated ports and subscribers at 90% or more |
| `prPoolRefusals` | ports refused since the pool was created |
| `prPoolBlocksFree`, `prPoolPortsFree` | what is still **left to hand out**: blocks no subscriber holds, and their ports. A block in hold-down still counts as held, and the reserve is not counted. Ports idle inside a block a subscriber already holds are not free ports |

The drops are in `prDropTable` (`.10.2`), one row per reason, with the node and the reason in the same words as `show cgnat drops`; the box's session total, in `prSessions` (`.10.3.0`).

### Connection records and the box

| Object | What it returns |
|--------|-----------------|
| `prLogIpfixEnabled`, `prLogIpfixRecords`, `prLogIpfixDropped` | IPFIX over UDP: enabled, records emitted, and events with no collector to go to |
| `prLogTransportTable` (`.11.10`) | the reliable streams — IPFIX over TCP (1) and syslog (2): enabled, **connected**, records, sent, spilled to the spill file, **lost**, and how many times it reconnected |
| `prSystemRelease`, `prSystemDataplaneBuild` | the installed version and that of the dataplane that is running |
| `prSystemDataplaneCurrent` | whether the two are the same. **False after an upgrade, until the next reboot or** `**system dataplane restart**`: the box keeps forwarding with the old version, and a `commit` that needs the new one is refused |
| `prSystemDataplaneUptime` | how long the dataplane has been running. Younger than the box's uptime is a dataplane that restarted without it |

### Capacity, workers, HA, LACP and identity

From version 0.143.1 on:

| Object | What it returns |
|--------|-----------------|
| `prSessionsFit` | how many sessions still fit in CGNAT memory — the same number as `show cgnat memory`. At zero, new sessions are refused |
| `prWorkerTable` | subscribers, sessions and ports of each dataplane thread, and in `prWorkerBlocksFree` the blocks still left in that worker's slice. A subscriber draws only from its own worker's slice, so a worker at zero refuses its subscribers even with `prPoolBlocksFree` above zero: alarm on the **lowest** `prWorkerBlocksFree` |
| `prBlocksFree`, `prPortsFree` | the same two numbers, summed over every pool |
| `prVrrpTable` | each VRRP router: interface, VR ID, the priority advertised right now and the state — `master`, `backup`, `init`. A state change is a role switch |
| `prBundleTable` | each LACP bundle: how many members are configured and how many are **carrying traffic** |
| `prIdentityEntries`, `prIdentityReadAt` | how many subscribers the identity table names, and when it was read |
| `prRadiusReceived`, `prRadiusApplied`, `prRadiusRefused` | the RADIUS accounting coming from the BNG. A refusal is usually a different secret between the BNG and the box |

The CGNAT numbers are maintained by the dataplane itself at the moment they change, and the agent reads everything at once: querying the box does not cost a sweep of the subscribers, however large it is.

### The box's own state: tuning, self-test, commits and trail

From version 0.147.1 on:

| Object | What it returns |
|--------|-----------------|
| `prTuningState` | `tuned` (the kernel has what the tuner asked for), `betweenPlans` (the box runs with fewer workers than planned until the next reboot) or `firstBoot` (conservative configuration until the reboot) |
| `prTuningWorkers`, `prTuningWorkersNextBoot` | workers now and at the next boot |
| `prTuningIsolated`, `prTuningIsolatedWanted` | CPUs isolated now and those the tuner asked for |
| `prTuningHugepages`, `prTuningHugepagesWanted` | hugepages reserved now and those requested. Fewer than requested means dataplane memory smaller than planned |
| `prSelfTestVerdict` | the boot self-test verdict: `ready`, `readyWithWarnings`, `notForwarding` (healthy, but with no interface to forward on) or `failed` |
| `prSelfTestFailures`, `prSelfTestWarnings`, `prSelfTestRanAt` | failures, warnings and when it ran |
| `prConfigCommits` | configurations applied since boot (commits, the boot load, rollbacks, reverts) |
| `prConfigLastCommitAt`, `prConfigLastCommitBy` | when and who applied the last one — `boot` for the boot load, `confirm-expired` for a revert |
| `prConfigConfirmPending`, `prConfigConfirmDeadline` | a `commit confirmed` waiting for confirmation, and when the box reverts if nobody confirms |
| `prConfigConfirmReverts` | `commit confirmed` that nobody confirmed and the box reverted — almost always a change that dropped the session of whoever made it |
| `prConfigRollbacks` | rollbacks to a previous revision |
| `prConfigSavedDiffers` | the configuration in use is not saved: a reboot would come back without the changes. A `save` is missing |
| `prAuditState` | the configuration trail: `intact`, `empty`, `broken` (entry altered or removed from the middle), `truncated` (removed from the end) or `incomplete` (writes that failed) |
| `prAuditEntries`, `prAuditHeadSeq`, `prAuditHeadDigest`, `prAuditLost` | the entries, the last one and its SHA-256, and the lost ones. **Keep the digest in the NMS**: a trail rewritten from scratch still checks out, and only the head kept outside the box shows the difference |

Tuning, self-test and commits keep answering with the dataplane stopped — it is precisely the box whose dataplane did not come up that needs them. The counters restart at every boot. A group the box does not have yet (the self-test has not run, no configuration applied since boot) simply does not appear, instead of appearing as zero.

### The ports' optical modules

From version 0.151.15 on, `prTransceiver` carries each port's module — what `show interface transceiver` shows, decoded by the same code. Two tables, under the **port's ifIndex in the IF-MIB**: one per module and one per optical lane (one on an SFP, four on a QSFP).

| Object | What it returns |
|--------|-----------------|
| `prXcvrStatus` | `ddm` (module with diagnostics), `noDdm`, `copper`, `absent` (empty cage) or `unreadable` (the driver does not read modules) |
| `prXcvrVendor`, `prXcvrPartNumber`, `prXcvrSerialNumber`, `prXcvrWavelength` | the identity; a new serial number is a replaced module |
| `prXcvrTemperature`, `prXcvrVoltage` | in hundredths of a degree and in millivolts, with the module's four thresholds alongside |
| `prXcvrState` | the worst level of any of the module's readings: `normal`, `warning`, `alarm`, or `unknown` when it does not store thresholds |
| `prXcvrLaneRxPower`, `prXcvrLaneTxPower` | in hundredths of a dBm, with the thresholds alongside and the level of each (`prXcvrLaneRxLevel`). **No light (0 mW) is -4000**, -40.00 dBm |
| `prXcvrLaneBias` | the laser current, in microamperes |

A value the module does not provide, and the thresholds of a module that has none, **do not appear** — they do not appear as zero. The same modules are also in the ENTITY-MIB and the ENTITY-SENSOR-MIB, described above; this table stays, in dBm, the unit the switch on the other side shows, and it is where the Zabbix template's optical alarms are.

Up to version 0.155.2, an `snmpget` of this table and of `prSensorThresholdTable` answered *No Such Instance*, although `snmpwalk` worked — and Zabbix queries with GET, so the template's optical items had no value. From 0.155.3 on both answer GET; the upgrade adjusts `snmpd.conf` and restarts snmpd on its own.

### PPPoE: sessions, RADIUS servers and CoA

From version 0.155.3 on, `prBng` (`.1.22`) carries the PPPoE control plane — the same accel-ppp `show stat` that `show pppoe summary` reads, with the counters the box adds to it.

| Object | What it returns |
|--------|-----------------|
| `prBngState` | `running`, `stopped` (PPPoE configured and the control plane stopped: nobody can dial in), `notConfigured`, or `noContainers` (a box that runs the dataplane as systemd units) |
| `prBngUptime` | how long the control plane has been up: the counters below count from then |
| `prBngSessionsActive`, `prBngSessionsStarting` | sessions up, and sessions negotiating. `prBngSessionsActive` is always `prBngSessionsStarted` minus `prBngSessionsStopped` |
| `prBngSessionsStarted`, `prBngSessionsStopped` | sessions that came up, and that went down after coming up |
| `prBngCoaAcks`, `prBngCoaNaks`, `prBngDisconnectAcks`, `prBngDisconnectNaks` | the CoA and Disconnect requests (RFC 5176) answered with ACK and with NAK |
| `prBngDaeDropped` | the CoA or Disconnect requests that got no answer at all: a source that is not a `dynamic-authorization client`, or a wrong secret |
| `prBngRadiusTable` (`.1.22.20`) | one row per `aaa radius` server, indexed by address: the state (`active` or `failed`, during the `dead-time`), the Access-Requests sent, the **Access-Accepts**, the **Access-Rejects**, those with no answer within the `timeout`, and the same for accounting |

The counters **restart from zero when the control plane restarts** — a commit that changes the `pppoe` block, or a crash —, and `prBngUptime` shows when that was. On a box **without PPPoE**, `prBngState` says `notConfigured`, the counters stay at zero and the server table stays empty: the box answers, it does not error. An Access-Reject is the server's answer — wrong password, unknown or suspended subscriber —, that is why the template collects it and does not alarm on it; what alarms is a server not answering.

### The PPPoE shaper: each session's queue

`prBngShaper` (`.1.22.30`) carries the box's totals of the per-session PPPoE queues — the shaper that, by default, enforces the download plan (`rate-limit download shaper|policer` under `pppoe`).

| Object | What it carries |
|--------|-----------------|
| `prBngShaperDownLimiter`, `prBngShaperUpLimiter` | what enforces the plan each way: `shaper` (past the plan waits in the queue), `policer` (past the plan is dropped), or `notConfigured` without PPPoE |
| `prBngShaperDownSessions`, `prBngShaperUpSessions` | sessions whose download, and upload, go through the shaper now |
| `prBngShaperQueues` | queues with packets waiting now: subscribers sending more than their plan at this moment |
| `prBngShaperQueuedPackets`, `prBngShaperQueuedOctets` | packets, and bytes, waiting in every queue now |
| `prBngShaperPassed`, `prBngShaperDelayed` | packets within the plan, passed at once, and past it, that waited and left |
| `prBngShaperDroppedQueueFull` | dropped with the session's queue full: the subscriber went past the plan for longer than the queue holds — what the plan is for |
| `prBngShaperDroppedCodel` | dropped by CoDel: how a TCP connection is told to slow to the plan |
| `prBngShaperDroppedBoxBuffers` | dropped because the queues together already held every buffer the box sets aside for them: the box, not the plan |
| `prBngShaperOctets` | bytes sent through the shaper |
| `prBngShaperBuffersHeld`, `prBngShaperBuffersCap` | dataplane buffers the queues hold now, and the most they may hold: a quarter of the total, split over the workers |

The counters are the whole box's, both directions together, and **do not go back when a session ends**: the dataplane adds what the session counted to a total before it removes it. They restart from zero only when the dataplane restarts (`prSystemDataplaneUptime` shows when) — a restart of the PPPoE control plane does not reset them. A single session has no row in SNMP: with 16,000 sessions, a table per session would cost the agent about a second per request. For one session, use `show pppoe session <id>`.

# See also

* [Monitoring and SNMP](/s/wiki/doc/monitoring-and-snmp-GxrrkTSEJT) — the page that brings this subject together
