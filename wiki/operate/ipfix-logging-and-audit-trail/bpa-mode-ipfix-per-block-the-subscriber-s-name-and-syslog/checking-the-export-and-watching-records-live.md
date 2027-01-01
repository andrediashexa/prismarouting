# Checking the export and watching records live

This page shows how to confirm that the box is really exporting connection records, and how to see each record the moment it goes out.


:::info
**In short:** `show cgnat logging` shows the state of each transport, the destination and the spill. `exporter none` means nothing goes out over UDP, even with `enabled`. `monitor cgnat logging` shows block events live, without disturbing the export.

:::

# Checking the state

```
show cgnat logging       export state and where it goes
```

## The UDP part

* An `exporter` line with an address is proof that a destination exists.
* `exporter none` means nothing goes out over UDP, **even with the state** `**enabled**`. Clearing the destination does not turn off export, it just leaves it with nowhere to go.
* The `sender` line says who sends IPFIX over UDP and, when it is the dataplane, why.

## The TCP and syslog parts

Each one says:

* the collector and whether it is `connected`, `connecting` or `disconnected`;
* how much has been sent and how much is pending;
* the `spill` line: bytes on disk, how many have already gone back to the collector and how many were discarded.

A transport that is off shows as `disabled`.

Above the two, a line says who carries the TCP streams: `TCP streams carried by the log container` (the box's log container), or `TCP streams carried by the dataplane` when it is not running.

## The spill file

* Each transport's `file` line says how many bytes the spill file holds now, its ceiling and how much the ceiling has already refused.
* The `ceiling` line under it says where the ceiling came from (the log volume, what is kept back and how many transports share it, or the fixed 256 MB) and how many days of collector outage it holds at 200 thousand subscribers.

## What the box checks on its own

The boot self-test also checks this, and compares two different things: what the box was told to do and what the dataplane actually has. If the configuration asks for export and the dataplane does not have it, the boot fails and says which of the two halves did not take. A refused configuration is indistinguishable from one that is working when you only look at the file.

## The blocks in use now

```
show cgnat logging       export state
show cgnat blocks        currently allocated blocks (and how many are pinned)
```

`show cgnat blocks` shows the blocks in use now; the records already exported are on the collector.

# Watching the records live

`show cgnat logging` shows counters. To see the actual records the box is exporting, one per line, as they happen:

```
monitor cgnat logging
```

```
monitor cgnat logging   Ctrl-C to stop
  each block event as the dataplane exports it, at the time its record carries.
  Whether an event reached a collector is not known one by one: the '--' lines
  say what each stream sent.
21:26:05 BOOT      this dataplane has been up since 2026-10-02 21:26:01
21:26:10 ALLOC     100.64.0.5      > 200.150.0.16    1024-17407  pool din
21:26:10 EXHAUSTED 100.64.0.12     no free block in pool din
21:26:12 RELEASE   100.64.0.5      > 200.150.0.16    1024-17407  pool din
21:26:15 -- ipfix-udp 10.0.0.2:4739  by the dataplane:  +7 sent
21:26:15 -- +30 exhaustion repeats held back
```

## How to read it

| Line | What it means |
|------|---------------|
| `ALLOC` | the subscriber received the block |
| `RELEASE` | the subscriber returned the block |
| `EXHAUSTED` | asked and there was no free block; one per subscriber every 10 seconds, not one per refused packet |
| `BOOT` | since when this dataplane has been up |
| `--` | per transport, how much was sent, how much is waiting and how much was lost; comes out every 10 seconds, only when something changed |

Each event carries the subscriber IP, the public IP, the port range and the pool by name. The time is the same one that goes in the record. When the box knows the subscriber's identity (PPPoE or DHCP login), it appears right below.

The screen does not know whether **one** specific record reached the collector: export counts per transport, not per record, and the header says so.

## Filters

They can be combined:

```
monitor cgnat logging subscriber 100.64.0.5      only this subscriber
monitor cgnat logging public 200.150.0.16:2000   only whoever uses this public port
monitor cgnat logging event release              only one event type
monitor cgnat logging pool din                   only this pool
monitor cgnat logging seconds 60                 stops on its own after 60 s
monitor cgnat logging raw                        the wire form
```

With `raw`, each event comes out as the IPFIX record field by field (323 time, 230 event type, 8 subscriber, 225 public IP, 361/362 ports, 283 pool, 371 identity) and, if syslog is configured, the RFC 5424 line exactly as the collector receives it.

The monitor only reads: it does not stop, delay or take anything from the export. If it falls behind (a slow terminal, for example), it says how many lines it did not show.

# Symptom, cause and what to do

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| `exporter none` with `enabled` | UDP destination cleared | configure `logging udp <collector> src <source>` |
| TCP or syslog `disconnected`, `spill` growing | collector down or unreachable | bring the collector back; the bytes come back on reconnection, in order |
| `spill` with discards | spill file at its ceiling | the collector was down longer than the ceiling holds: there is a gap in the records |
| Boot fails on export | the configuration asks for export and the dataplane does not have it | read which half did not take in the self-test message |

# Next step

[Where the subscriber's name comes from](/s/wiki-en/doc/where-the-subscribers-name-comes-from-UmRAydyNLt)
