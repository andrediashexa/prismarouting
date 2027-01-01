# Connection records, capacity and HA

This page describes the Prisma MIB objects for connection records, the dataplane version, CGNAT memory, workers, HA, LACP, the identity table and RADIUS accounting.


:::info
**In short:** alert on a record transport that is **not connected** or has **lost** records, on `prSystemDataplaneCurrent` false, on `prSessionsFit` close to zero and on the **lowest** `prWorkerBlocksFree`.

:::

# Connection records and the box

| Object | What it returns |
|--------|-----------------|
| `prLogIpfixEnabled`, `prLogIpfixRecords`, `prLogIpfixDropped` | IPFIX over UDP: enabled, records emitted, and events with no collector to go to |
| `prLogTransportTable` (`.11.10`) | the reliable streams, IPFIX over TCP (1) and syslog (2): enabled, **connected**, records, sent, spilled to the spill file, **lost**, and how many times it reconnected |
| `prSystemRelease`, `prSystemDataplaneBuild` | the installed version and that of the dataplane that is running |
| `prSystemDataplaneCurrent` | whether the two are the same (see below) |
| `prSystemDataplaneUptime` | how long the dataplane has been running. Younger than the box's uptime is a dataplane that restarted without it |


:::warning
`prSystemDataplaneCurrent` stays **false after an upgrade, until the next reboot or** `**system dataplane restart**`. In that interval, the box keeps forwarding with the old version, and a `commit` that needs the new one is refused.

:::

# Capacity, workers, HA, LACP and identity

From version 0.143.1 on:

| Object | What it returns |
|--------|-----------------|
| `prSessionsFit` | how many sessions still fit in CGNAT memory, the same number as `show cgnat memory`. At zero, new sessions are refused |
| `prWorkerTable` | subscribers, sessions and ports of each dataplane thread, and in `prWorkerBlocksFree` the blocks still left in that worker's slice |
| `prBlocksFree`, `prPortsFree` | the same two free numbers, summed over every pool |
| `prVrrpTable` | each VRRP router: interface, VR ID, the priority advertised right now and the state (`master`, `backup`, `init`). A state change is a role switch |
| `prBundleTable` | each LACP bundle: how many members are configured and how many are **carrying traffic** |
| `prIdentityEntries`, `prIdentityReadAt` | how many subscribers the identity table names, and when it was read |
| `prRadiusReceived`, `prRadiusApplied`, `prRadiusRefused` | the RADIUS accounting coming from the BNG. A refusal is usually a different secret between the BNG and the box |


:::info
A subscriber only takes blocks from their own worker's slice. So a worker at zero refuses its subscribers even with `prPoolBlocksFree` above zero. Set the alarm on the **lowest** `prWorkerBlocksFree`, not on the sum.

:::

# Next step

[The box's state: tuning, self-test, commits and trail](/s/wiki-en/doc/the-boxs-state-tuning-self-test-commits-and-trail-yvxYbXwIOZ)
