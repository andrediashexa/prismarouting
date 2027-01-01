# BPA mode: IPFIX per block, the subscriber's name and syslog

This page explains how a **BPA** pool records who held each public port: per-block IPFIX, how to name the subscriber in the record, and what to do if the collector only speaks syslog. It is part of [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g).


:::info
**In short:** on a BPA pool (the block is handed out when the subscriber shows up), **one record per block allocation** goes out, not per flow. For legal retention, use **IPFIX over TCP** or **syslog**, which have disk spill and carry the subscriber's name. UDP is for telemetry.

:::

# One record per block

There is one record per **block allocation** (RFC 8158), not per flow. It is the difference between a few records per subscriber per day and one per connection.

There are three transports, which can be on at the same time:

| Transport | Where it goes out | When to use |
|-----------|-------------------|-------------|
| IPFIX over UDP | through the box's log container, from a socket on the `src` address; through the dataplane itself when the exporter is in a VRF, when the container cannot use that address or when it is not running | telemetry. Loses records under congestion, without warning |
| IPFIX over TCP | through the box's Linux (the log container; the dataplane itself if the container is not running), with spill to disk if the collector goes down | **legal retention**. Carries the subscriber identity, like syslog; UDP does not |
| syslog (RFC 5424 over TCP) | through Linux, with the same spill | the collector that only reads syslog, which is most of them |


:::warning
**A BPA pool with no export at all is a pool that cannot answer a court order.** In BPA mode, the exported record is the only evidence of who held a public port. `commit check` and `commit` warn, naming the pool, when a BPA pool (or a deterministic one with `reserve`) is going to sit on a box where nothing exports: neither UDP on with a collector, nor a TCP collector, nor syslog. It is a warning and not a refusal, because a pool set up before the collector exists is a correct configuration; but do not leave it carrying subscribers like that.

:::

## Why TCP exists

With UDP, the question *"did the collector receive it?"* has no answer. And the question that really matters is **"what happens when the collector goes down?"**. With UDP, the answer is silence: legal retention records disappear with nothing to indicate it.

That is exactly the case the product verifies: take the collector down and check what happens to the records.

## A block pinned by a port forward is also an event

A [port forward](/s/wiki-en/doc/port-forwarding-uB5xjjtTNS) on a BPA pool pins the subscriber's block for as long as the forward exists. Pinning generates an **allocation** and unpinning generates a **release**, like any other block. In BPA mode the log is the only record of who held a block, and a block held without a record is a mapping no one can attribute afterwards.

A second forward inside a block that is already pinned does **not** generate another record: the event belongs to the block, not to the forward. Two allocations of the same block without a release between them would be exactly the gap that makes a future query answer wrong.

# The pages on this topic

| Page | What it covers |
|------|----------------|
| [Configuring the export](/s/wiki-en/doc/configuring-the-export-z2VcgUIZLW) | the `logging` commands, the right order and the refusal without a collector |
| [Checking the export and watching records live](/s/wiki-en/doc/checking-the-export-and-watching-records-live-Uck5RwnIt8) | `show cgnat logging`, the boot self-test and `monitor cgnat logging` |
| [Where the subscriber's name comes from](/s/wiki-en/doc/where-the-subscribers-name-comes-from-UmRAydyNLt) | identity from a file, from DHCP leases or from RADIUS accounting |
| [How the name gets into the record](/s/wiki-en/doc/how-the-name-gets-into-the-record-JzwuqQptGF) | at what instant the name is taken, `unknown`, privacy and NAT64 |
| [When your collector only speaks syslog](/s/wiki-en/doc/when-your-collector-only-speaks-syslog-hRGK92VAqy) | the RFC 5424 format and the enterprise number |

# See also

* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — the page that brings this subject together
