# CGNAT memory: how the box calculates it

This page explains how much memory CGNAT gets, how to choose that number, and the math the box does at every boot to reserve the hugepages.


:::info
**In short:** what decides memory is the number of sessions open at the same time, not the number of subscribers. About 300 bytes per session: 20 million sessions need about 6 GB.

:::

# Where the CGNAT memory lives

At every boot, `prisma-routing-tune` decides how many 1 GB pages (hugepages) the kernel reserves for VPP (the dataplane engine). This is memory taken from Linux and dedicated to the dataplane.

Inside it lives the **main heap**, which is the CGNAT memory: all the sessions, the two session tables and the subscriber records live there.

# Giving CGNAT memory of its own

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] memory 8
prisma# [edit nat / cgnat] exit
prisma# [edit nat] exit
prisma# [edit] commit
```

The `commit` says how many sessions that number holds and that it **takes effect from the next reboot**: the memory is reserved through the kernel command line, and until then the dataplane has what it had at boot. Run `save` and reboot in your window. `no memory` goes back to the estimate.

## How to choose the number

What decides is the number of **sessions** open at the same time, not the number of subscribers. Measured: about 300 bytes per session with millions of them, and less than 1 KB per subscriber.

* 200 thousand subscribers with 100 sessions each is 20 million sessions: about **6 GB**.
* With 300 sessions each: about 17 GB.

`show cgnat memory` shows the heap size, how much is in use, how many more sessions fit, how many were refused for lack of memory and whether the number given is already in effect.

# The hugepages math


1. **The CGNAT memory.** The number you gave. Without it, an estimate: `PRISMA_SUBSCRIBERS` × 13.5 KB, rounded to GB, at least 1. With the default of 200000 that is **3 GB**, about 45 sessions per subscriber.
2. **Packet buffers.** 1 GB for every 4 workers, rounded up, at least 1. On an 8-core machine, 1 stays with the system and 7 become workers: **2 GB**.
3. **Headroom.** **1 GB**, fixed, for the rest of VPP's physical memory.
4. **The desired amount** is the sum. With 8 GB given: 8 + 2 + 1 = **11 GB**.
5. **The cap from the machine's RAM.** Linux, Docker and FRR stay outside the hugepages, with `máx(2, RAM ÷ 4)` GB. RAM counts in whole GB, rounded down: a "16 GB" VM shows about 15.6, which becomes 15. So 3 GB are left for the system, the cap is 12, and the box reserves **min(11, 12) = 11 GB**.
6. **The heap** is what was reserved, minus the buffers, minus the headroom: 11 − 2 − 1 = **8 GB**, exactly what was given.

**There is no longer a 2 GB cap on the heap.** That cap held any box at about 10 million sessions, whatever the RAM.

| VM RAM | CGNAT memory requested | Reserved | CGNAT heap | Sessions, about |
|--------|------------------------|----------|------------|-----------------|
| 8 GB   | estimate (3 GB)        | 5 GB     | 2 GB       | 6 million       |
| 16 GB  | 8 GB                   | 11 GB    | 8 GB       | 27 million      |
| 32 GB  | 16 GB                  | 19 GB    | 16 GB      | 56 million      |

When the cap cuts the desired amount, the tuning log warns how many GB were missing. Below 2 GB the box reserves nothing and boots in the conservative profile, which works but has no performance.

# Memory per structure

| Structure | Sizing | Order of magnitude |
|-----------|--------|--------------------|
| Port bitmap | `block-size` bits per active subscriber | 64 bytes with 512-port blocks → \~13 MB for 200 thousand subscribers |
| Sessions  | One pool and two tables per worker | \~300 bytes per session, measured with 2 million sessions |
| Block ownership (dynamic mode) | 4 bytes per block, per worker slice |                    |

The session table is tuned with:

```
nat
 cgnat
  session-table buckets <n> memory <MB>
  exit
 exit
```

The default is 16 thousand buckets. **The** `**memory**` **number sizes nothing:** the tables, like all sessions, live in the dataplane's main heap, and that heap is what fills up.

# When the heap fills up

The box **refuses the new session and counts it**, and the dataplane stays up: the sessions that already exist keep translating. The counter shows up as `no memory for a new session`. Before this, the whole dataplane went down, taking every subscriber with it.

# How to know it worked

After the reboot, `show cgnat memory` says that the number given is already in effect and shows how many more sessions fit.

# See also

* Back to [Cores and memory: what the dataplane uses](/s/wiki-en/doc/cores-and-memory-what-the-dataplane-uses-Zg3LTaZhXh)
