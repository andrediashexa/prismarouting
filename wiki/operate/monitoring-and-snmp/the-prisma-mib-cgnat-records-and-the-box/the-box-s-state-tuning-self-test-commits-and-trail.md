# The box's state: tuning, self-test, commits and trail

This page describes the Prisma MIB objects that tell you whether the box came up as planned, whether the self-test passed, whether the configuration in use is saved and whether the configuration trail is intact.


:::info
**In short:** since 0.147.1. These objects answer even with the dataplane stopped. Keep `prAuditHeadDigest` in the NMS: it is what shows whether the trail was rewritten.

:::

# Tuning and self-test

**Tuning** is the adjustment the box makes to the kernel (isolated cores, hugepages) for the dataplane. **Hugepages** are large memory pages: the processor works less to find each packet.

| Object | What it returns |
|--------|-----------------|
| `prTuningState` | `tuned` (the kernel has what the tuner asked for), `betweenPlans` (the box runs with fewer workers than planned until the next reboot) or `firstBoot` (conservative configuration until the reboot) |
| `prTuningWorkers`, `prTuningWorkersNextBoot` | workers now and at the next boot |
| `prTuningIsolated`, `prTuningIsolatedWanted` | CPUs isolated now and those the tuner asked for |
| `prTuningHugepages`, `prTuningHugepagesWanted` | hugepages reserved now and those requested. Fewer than requested means dataplane memory smaller than planned |
| `prSelfTestVerdict` | the boot self-test verdict: `ready`, `readyWithWarnings`, `notForwarding` (healthy, but with no interface to forward on) or `failed` |
| `prSelfTestFailures`, `prSelfTestWarnings`, `prSelfTestRanAt` | failures, warnings and when it ran |

# Commits

| Object | What it returns |
|--------|-----------------|
| `prConfigCommits` | configurations applied since boot (commits, the boot load, rollbacks, reverts) |
| `prConfigLastCommitAt`, `prConfigLastCommitBy` | when and who applied the last one: `boot` for the boot load, `confirm-expired` for a revert |
| `prConfigConfirmPending`, `prConfigConfirmDeadline` | a `commit confirmed` waiting for confirmation, and when the box reverts if nobody confirms |
| `prConfigConfirmReverts` | `commit confirmed` that nobody confirmed and the box reverted. Almost always a change that dropped the session of whoever made it |
| `prConfigRollbacks` | rollbacks to a previous revision |
| `prConfigSavedDiffers` | the configuration in use is not saved: a reboot would come back without the changes. A `save` is missing |

# The configuration trail

| Object | What it returns |
|--------|-----------------|
| `prAuditState` | `intact`, `empty`, `broken` (entry altered or removed from the middle), `truncated` (removed from the end) or `incomplete` (writes that failed) |
| `prAuditEntries`, `prAuditHeadSeq`, `prAuditHeadDigest`, `prAuditLost` | the entries, the last one and its SHA-256, and the lost ones |


:::warning
**Keep the digest in the NMS.** A trail rewritten from scratch still checks out, and only the head (`prAuditHeadDigest`) kept outside the box shows the difference.

:::

# Packets a second of each port: prInterface

What fills a card or a worker is **packets**, not bits. `prInterfaceTable` has a row for each interface, under the same index (`ifIndex`) as IF-MIB. Since 0.165.0.

| Object | What it carries |
|--------|-----------------|
| `prInterfaceName` | the interface's name |
| `prInterfacePacketsIn`, `prInterfacePacketsOut` | packets received and sent, of every kind, as a counter |
| `prInterfacePpsIn`, `prInterfacePpsOut` | packets a second, already calculated |

* **In an NMS, use the counters** and let it calculate the rate. The Zabbix template does.
* The `Pps` values are the mean since the agent's previous reading (ten seconds or more). They are for an `snmpget` by hand. On the first reading they are absent, and that does not mean zero.
* What the card dropped before the dataplane is not here: it is in `ifInDiscards`.

# The link between the processors (QPI/UPI): prProcessorLink

On a box with two processors, a card attached to one and a worker or memory on the other make every packet cross the link between them. Since 0.165.0.

| Object | What it carries |
|--------|-----------------|
| `prProcessorLinkSent`, `prProcessorLinkReceived` | bytes each processor sent the other and received from it. The index is the processor's number plus one |

* The table is **empty** with a single processor, in a virtual machine, or on a model whose counters the box does not know. Empty does not mean no traffic.
* The link's top speed is not given: the box does not know it.
* On a Xeon Scalable (UPI) the reading follows Intel's documentation and has not been compared with a known load yet.

# How these objects behave

* Tuning, self-test and commits keep answering **with the dataplane stopped**: it is precisely the box whose dataplane did not come up that needs them.
* The counters restart at every boot.
* A group the box does not have yet (the self-test has not run, no configuration applied since boot) simply does not appear, instead of appearing as zero.

# Next step

[The optical modules: prTransceiver](/s/wiki-en/doc/the-optical-modules-prtransceiver-HJYPmQcIdz)
