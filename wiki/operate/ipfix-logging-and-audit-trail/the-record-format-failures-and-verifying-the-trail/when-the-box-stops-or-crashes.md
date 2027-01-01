# When the box stops or crashes

This page explains what happens to connection records when the box shuts down in a planned way, when the collector is lagging, and when the box crashes without warning, and how the collector tells these cases apart.


:::info
**In short:** on a planned shutdown, the box closes each block with a `natEvent 17`. Whatever the collector cannot receive right away goes to a spill file and is delivered later. On a crash, nothing goes out; the **restart marker** (IE 160) lets the collector know that the open allocations ended there.

:::

# Why the restart matters

The same gap as the release appears at restart, and for a more common reason than idleness: **every planned reboot** would leave behind a block held at the instant of the shutdown, with no release at all.

* The **upgrade package** does not go through this: it replaces the files and restarts nothing. The old dataplane's blocks are closed when you restart it, at the time you choose.
* **Reinstallation from the medium** does, because it starts by stopping the box.

# Planned shutdown

An orderly shutdown of the dataplane (`system dataplane restart`, `system reboot`, `system shutdown`) **releases all blocks before exiting**. One `natEvent 17` goes out per block still held, on every transport that is on, stamped with the **instant of the shutdown**.

The same applies to a deleted pool, or one replaced by a prefix or block size change: every block it held is closed with a `natEvent 17` at the instant of the change, before the pool stops knowing whose it was.

The instant is that of the shutdown, and not an earlier one, on purpose: the box did not observe the moment the block stopped being used, and a record that guessed that moment would be a fabricated record.

## When the collector is lagging at shutdown time

The releases are written at the instant of the shutdown, but the collector may not be ready to receive them all at once. Two cases, and the second is the common one:

* a slow collector, or one that stopped reading without closing the connection;
* a box with **many blocks held**. The shutdown writes one release per block, all at once, and that is more than fits in the socket in one pass.

In both cases, the leftover bytes **are not lost** while there is somewhere to write. They go to a file on the box's own disk and come back on the next connection to the collector, in the order they were written:

* `/var/log/prisma-routing/ipfix-spill.bin` for IPFIX over TCP;
* `/var/log/prisma-routing/syslog-spill.bin` for syslog.

They are the same files that cover a collector that is down, and each one stops at its ceiling.

What this changes for the operator:

* After a reboot, some of the releases may reach the collector **a few seconds after the box comes back**, and not at the instant of the shutdown. The stamp of each record is still the instant of the shutdown, which is what answers a court order.
* Until TCP export reconnects, the file stays on disk.
* The export state shows, per transport, how many bytes went to the file, how many have already gone back and how many were discarded. Discarding only happens when there is nowhere to write or when the file has reached its ceiling, and it is counted, never silent. A discard during the shutdown itself, when the counter dies with the process, is stated in the system log with how many bytes could not be written.


:::warning
A box shut down for good leaves these records in the file. **Copy the file before decommissioning.**

:::

```
show cgnat logging
```


:::info
Measured with the collector reading normally and 4001 blocks held: 70 kB of releases were still in the output buffer at the instant the process ended, about 1500 records. All of them reached the collector at the next restart.

:::

# Power loss

A box that loses power, that is killed by the kernel for lack of memory or that panics **emits nothing**. There is nothing to be done about it: there is no instant at which it could have written the record. Its allocations stay open.

That is why the orderly shutdown alone does **not** solve the problem. It closes the cases the box saw coming, and would leave whoever reads the log convinced that every open allocation is an allocation in effect, getting it wrong precisely on the boxes that crashed.

# The restart marker

To separate the two cases, the box announces **when this incarnation of the dataplane started**, in a second template, in the `systemInitTimeMilliseconds` field (IE 160). IANA registers that field exactly as *"the absolute timestamp of the last (re-)initialization of the IPFIX Device"*.

When the announcement goes out:

* every 30 seconds, over UDP;
* once per boot, at the start of the stream, over TCP and syslog;
* and once more right after a spill whose ceiling discarded records has been delivered, since the announcement may have been among them.

With that, an allocation without a release has three readings, not two:

| What the collector has | Reading |
|------------------------|---------|
| allocation and release | the subscriber held those ports between the two instants: exact answer |
| allocation without release, and the marker value did **not** change afterwards | **still in effect**: the subscriber holds those ports now |
| allocation without release, and the marker announced a **new** value afterwards | **ended at that restart**: the box crashed holding the block and did not observe the end. The honest answer is the window between the last record of the previous incarnation and the new start instant, not an instant |


:::info
The marker value is **latched** at process start and is not recomputed. What matters is that it **changes** when the process is replaced; a value recomputed on every send would jump with every clock adjustment and be read as a restart that did not happen.

On the other hand, a box whose clock was still wrong when the dataplane came up carries a wrong absolute value until it is restarted. It is still different from the previous incarnation's, which is what the collector reads it for.

:::


:::warning
**A collector that does not know IE 160 keeps seeing open allocations and cannot tell them apart.** This is not a defect of the box: the records go out, the second template is announced along with the first, and whoever decodes is the collector. When choosing or configuring a collector for legal retention, confirm that it keeps `systemInitTimeMilliseconds` per exporter and reprocesses open allocations when that value changes.

:::

# How to know it worked

```
show cgnat logging
```

The marker line appears in the export state, with the template that carries it, how many have gone out and the start instant of this incarnation.

If the number of markers sent does not move from zero with export on, the collector has no way to separate the cases above. Treat it as broken export, not as cosmetic.

# Next step

[Verifying that the trail was not tampered with](/s/wiki-en/doc/verifying-that-the-trail-was-not-tampered-with-O2ujPURWTw)
