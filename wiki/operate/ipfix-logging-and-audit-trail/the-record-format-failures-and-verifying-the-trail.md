# The record format, failures and verifying the trail

The record format, what happens when the box stops or goes down, and how to verify the trail was not tampered with. This page is part of [IPFIX logging and audit trail](/s/wiki/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g).

# The record format (RFC 8158)

Each exported record has these fields:

| IE  | Name | Bits | Mandatory | Content |
|----:|------|-----:|-----------|---------|
| 323 | `observationTimeMilliseconds` | 64   | yes       | instant of the event, in UTC |
| 230 | `natEvent` | 8    | yes       | 16, 17 or 12 |
| 8   | `sourceIPv4Address` | 32   | yes       | subscriber address |
| 225 | `postNATSourceIPv4Address` | 32   | yes       | assigned public address |
| 361 | `portRangeStart` | 16   | yes       | start of the block |
| 362 | `portRangeEnd` | 16   | no        | end of the block |
| 283 | `natPoolId` | 32   | no        | pool index |

And a **second template**, with two fields, which carries the restart marker:

| IE  | Name | Bits | Content |
|----:|------|-----:|---------|
| 323 | `observationTimeMilliseconds` | 64   | instant the marker was written |
| 160 | `systemInitTimeMilliseconds` | 64   | instant this incarnation of the dataplane started |


:::warning
**Records collected over TCP in versions up to 0.34.0 have this field wrong.** They carried seconds since VPP boot instead of the time of day — the collector decoded an allocation as `00:00:05`. The UDP exporter, carrying the same events, decoded the right time.

Three consequences, and the third is the one that matters for legal retention:

* records from different boots **cannot be ordered**, because the clock goes back to zero at every restart and the log runs backwards;
* the two transports could not corroborate each other, which is the only reason to run both;
* **a request that names a time of day — which is every request this log exists to answer — could not be resolved.**

Fixed in **0.35.0**. A log already collected over TCP can be repaired if the box's boot time is known; **nothing recovers the ordering across restarts**. If you run BPA mode and collected over TCP on an earlier version, treat it as a retention problem, not a cosmetic one.

:::

**A** [**NAT64 pool**](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV) **subscriber** has its own template, because IPFIX has no field that is "an IPv4 or IPv6 address". It is the same table with the IPv6 address in place of the IPv4 one, as section 4.6.10 of RFC 8158 prescribes — plus the prefix length, which the RFC does not list and this box needs: the subscriber is the delegated prefix, and the address alone would name a /128 of it.

| IE  | Name | Bits | Content |
|----:|------|-----:|---------|
| 27  | `sourceIPv6Address` | 128  | the subscriber's delegated prefix, network address |
| 29  | `sourceIPv6PrefixLength` | 8    | its length, the pool's `subscriber-length` |

The other fields are the same and in the same order. In syslog the subscriber goes out as a prefix, `subscriber="2001:db8:1200:ab00::/56"`. A deterministic NAT64 pool records no blocks, like IPv4: the configuration trail keeps the inside IPv6 prefix, the `subscriber-length` and the `nat64-prefix`, and with them the formula answers for any instant.

The three `natEvent` values used:

| Value | Event |
|------:|-------|
| **16** | block allocated (includes extension) |
| **17** | block released |
| **12** | ports exhausted (one per subscriber every 10 seconds) |

# Why the release is mandatory

This is the easiest point to miss, and it changes the legal answer.

```mermaid
sequenceDiagram
    participant B as Block B
    Note over B: t0 — allocated to subscriber X → record
    Note over B: t1 — released due to idleness → MANDATORY RECORD
    Note over B: t2 — allocated to subscriber Y → record
```

A judge asks who held (IP, port in B) at **t1.5**. The natural query — *"the last allocation before that instant"* — answers **X**.


:::warning
That is wrong: at t1.5 no one held that block. The ISP would hand over an innocent subscriber.

At t0.5 and t2.5 the same query gets it right. The error shows up **only in the gap**, which is exactly where no one tests.

:::

That is why `natEvent 17` on release is correctness, not fussiness.

# When the box stops, and when it crashes

The same gap appears at restart, and for a more common reason than idleness: **every planned reboot** would leave behind a block held at the instant of the shutdown, with no release at all.

The upgrade package does **not** go through this: it replaces the files and restarts nothing, so the old dataplane's blocks are closed when you restart it, at the time you choose. Reinstallation from the medium does, because it starts by stopping the box.

## Planned shutdown

An orderly shutdown of the dataplane - `system dataplane restart`, `system reboot`, `system shutdown` - **releases all blocks before exiting**. One `natEvent 17` goes out per block still held, on every transport that is on, stamped with the **instant of the shutdown**.

The same applies to a deleted pool, or one changed by a prefix or block size change: every block it held is closed with a `natEvent 17` at the instant of the change, before the pool stops knowing whose it was.

The instant is that of the shutdown and not an earlier one on purpose: the box did not observe the moment the block stopped being used, and a record that guessed that moment would be a fabricated record.

## When the collector is lagging at shutdown time

The releases are written at the instant of the shutdown, but the collector may not be ready to receive them all at once. Two cases, and the second is the common one:

* a slow collector, or one that stopped reading without closing the connection;
* a box with **many blocks held**. The shutdown writes one release per block, all at once, and that is more than fits in the socket in one pass.

In both cases the leftover bytes **are not lost** while there is somewhere to write: they go to a file on the box's own disk, `/var/log/prisma-routing/ipfix-spill.bin` for IPFIX over TCP and `/var/log/prisma-routing/syslog-spill.bin` for syslog, and come back on the next connection to the collector, in the order they were written. They are the same files that cover a collector that is down, and each one stops at its ceiling.

What this changes for the operator:

* after a reboot, some of the releases may reach the collector **a few seconds after the box comes back**, and not at the instant of the shutdown. The stamp of each record is still the instant of the shutdown, which is what answers a court order;
* until TCP export reconnects, the file stays on disk. A box shut down for good leaves these records there - copy the file before decommissioning;
* the export state shows, per transport, how many bytes went to the file, how many have already gone back and how many were discarded. Discarding only happens when there is nowhere to write or when the file has reached its ceiling, and it is counted - never silent. A discard during the shutdown itself, when the counter dies with the process, is stated in the system log with how many bytes could not be written.

```
show cgnat logging
```


:::info
Measured with the collector reading normally and 4001 blocks held: 70 kB of releases were still in the output buffer at the instant the process ended, about 1500 records. All of them reached the collector at the next restart.

:::

## Power loss

A box that loses power, that is killed by the kernel for lack of memory or that panics **emits nothing** - and there is nothing to be done about it: there is no instant at which it could have written the record. Its allocations stay open.

That is why the orderly shutdown alone does **not** solve the problem. It closes the cases the box saw coming, and would leave whoever reads the log convinced that every open allocation is an allocation in effect - getting it wrong precisely on the boxes that crashed.

## The restart marker

To separate the two cases, the box announces **when this incarnation of the dataplane started**, in a second template, in the `systemInitTimeMilliseconds` field (IE 160) - which IANA registers exactly as *"the absolute timestamp of the last (re-)initialization of the IPFIX Device"*. The announcement goes out every 30 seconds over UDP, and once per boot, at the start of the stream, over TCP and syslog — and once more right after a spill whose ceiling discarded records has been delivered, since the announcement may have been among them.

With that, an allocation without a release has three readings, not two:

| What the collector has | Reading |
|------------------------|---------|
| allocation and release | the subscriber held those ports between the two instants - exact answer |
| allocation without release, and the marker value did **not** change afterwards | **still in effect**: the subscriber holds those ports now |
| allocation without release, and the marker announced a **new** value afterwards | **ended at that restart**: the box crashed holding the block and did not observe the end. The honest answer is the window between the last record of the previous incarnation and the new start instant - not an instant |


:::info
The marker value is **latched** at process start and is not recomputed. What matters is that it **changes** when the process is replaced; a value recomputed on every send would jump with every clock adjustment and be read as a restart that did not happen.

On the other hand, a box whose clock was still wrong when the dataplane came up carries a wrong absolute value until it is restarted. It is still different from the previous incarnation's, which is what the collector reads it for.

:::


:::warning
**A collector that does not know IE 160 keeps seeing open allocations and cannot tell them apart.** This is not a defect of the box: the records go out, the second template is announced along with the first, and whoever decodes is the collector. When choosing or configuring a collector for legal retention, confirm that it keeps `systemInitTimeMilliseconds` per exporter and reprocesses open allocations when that value changes.

:::

## Checking

The marker line appears in the export state, with the template that carries it, how many have gone out and the start instant of this incarnation:

```
show cgnat logging
```

If the number of markers sent does not move from zero with export on, the collector has no way to separate the two cases above - treat it as export being broken, not as cosmetic.

# Verifying that the trail was not tampered with

Each trail entry carries a sequence number and a SHA-256 digest over **the previous digest and its own text**. Changing one byte changes the digest of that entry and of all following ones — an alteration cannot be made to "close" just by fixing the line it is on.

```
show cgnat history verify
  7 entries checked, chain intact
  head  seq 7 sha256 4e98de83…81f4
```

Three ways for a trail to be wrong, and they are reported **separately**:

| What was done | What is reported |
|---------------|------------------|
| the text of an entry was altered | `BROKEN at entry 2` — the whole entry, and that it does not match its own digest |
| an entry was removed from the middle | `BROKEN before entry 4` — the sequence jumps from 2 to 4 |
| entries were removed from the end | `TRUNCATED: the file ends at entry 5 and this dataplane wrote up to 7` |

The **sequence is checked before the digest**, and that order is the diagnosis: removing an entry also breaks the digest of the following one, so a verifier that looked at the hash first would report every removal as an alteration — of the innocent line after the gap, sending whoever investigates to a line no one touched.

Entries written before the chain existed remain readable and are reported as **not covered**, never counted as clean. A file with no chained entries at all is reported as `no chained entries: nothing here is covered` — never as intact, because losing the whole chain is the first thing someone would try.


:::info
**What this proves, and what it does not.** It detects a trail that was **edited**, and says where. What it does not do is prevent someone with write access to the file **and** to this algorithm from rewriting the whole trail recomputing all the digests. A chain that verifies proves the file was not edited — not that it is the same file. Compare the head digest with the copy in your remote syslog.

:::

# What is refused

**Per-flow logging does not exist and will not exist.** It is precisely what the port block was made to avoid. A CGNAT logging every flow generates a volume no ISP can keep for a year in a useful way.

# See also

* [IPFIX logging and audit trail](/s/wiki/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — the page that brings this subject together
