# Cores and memory: what the dataplane uses

How many cores the box uses and what is left for the control plane, and how it computes memory. This page is part of [Sizing and requirements](/s/wiki/doc/sizing-and-requirements-IHPnUSMSom).

# How many cores, and what is left for the control plane

The box hands the dataplane **every physical core of the processor serving the network card, except the first**. Those cores are isolated: the Linux scheduler puts nothing else on them, and each one runs a forwarding thread that never sleeps. The first core stays with the operating system, routing, the VTY, SSH - and the dataplane's main thread.

On a 4- or 8-core box this is balanced. On a 32-core processor, it is not: 31 cores forwarding and **one** carrying everything that does not forward. And the dataplane's main thread, which is on that same core, needs to stop forwarding for an instant once per second to do session maintenance. The more control work competes for that core, the longer it waits to be scheduled - and forwarding waits with it.

| Processor cores | Forwarding | For everything else |
|----------------:|-----------:|--------------------:|
| 4               | 3          | 1                   |
| 8               | 7          | 1                   |
| 32              | 31         | 1                   |

## Giving cores back

`workers <n>`, under `system` > `cpu` in the VTY (from 0.146.1; before that, only by editing `PRISMA_MAX_WORKERS` in `/etc/prisma-routing/tune.env`), limits how many physical cores become forwarding threads. It **comes empty**, and empty means no limit - exactly the behavior above. When it is set, the freed cores stop being isolated and go back to the scheduler, where routing and the VTY can actually use them.

Each core given back is that slice of forwarding capacity. There is no default value because the trade-off depends on how much control work the box carries: a box that only receives a default route has almost no control plane; one that receives two full tables, recomputes BGP policy and also serves queries has plenty.

**Lowering the number of workers costs one boot; raising it costs two, and the second is different.** Measured:

| What you do | Next boot | The boot after |
|-------------|-----------|----------------|
| Lower the limit (fewer workers) | already comes up with fewer workers | the freed cores leave isolation and go back to the scheduler |
| Raise the limit, or clear the value | comes up **in conservative mode**: no workers, no hugepages, no data card | comes up with the full plan |

The conservative mode in the second case is not a defect: the box cannot pin a worker to a core the kernel has not yet isolated, and isolating is a kernel command line matter, which only takes effect on the next boot. But it is a box without forwarding for one boot. **Schedule this change for a window**, and check the first boot's self-test before calling it done.


:::info
**The boot self-test says which side your box is on.** It prints how many cores were left for the control plane and warns when **one** was left while more than one is isolated - that is, when there was a core to give back and it was not given back. A two-core box does not get this warning: it has nothing to give back.

:::


:::warning
**The control plane is held to the cores that are not the dataplane's.** At every boot, the box holds the system, routing, SSH, the VTY and the control containers to all the cores the kernel did not isolate, and the dataplane runs in a separate group, with the workers on its cores. Before, this was only inheritance: measured on a 4-core box with 1 to 3 isolated, routing and SSH could run on any of the four, and a shell that asked for core 3 got it. Now the same request is refused, and `show system cpu` shows which cores the control plane is held to.

What decides how much CPU the control plane has is the division of cores by role, right below, and that is a sizing decision, not a process limit.

:::

## Cores by role: control plane, main thread and workers

The physical cores of the processor serving the card are distributed in this order: first those of the **control plane**, then - if requested - one just for the **dataplane main thread**, and the rest become **workers**. This is configured in the VTY, under `system` > `cpu`:

```
prisma# [edit] system
prisma# [edit system] cpu
prisma# [edit system / cpu] control-plane 2
prisma# [edit system / cpu] main-thread dedicated
prisma# [edit system / cpu] commit
```

| Command | What it does | Default |
|---------|--------------|---------|
| `control-plane <n>` | how many physical cores stay with the system, routing, SSH, the VTY and the containers | `1`     |
| `main-thread shared` | the dataplane main thread shares the first control plane core | yes     |
| `main-thread dedicated` | the main thread gets a core of its own, isolated like a worker's; costs one worker | no      |
| `workers <n>` | at most `n` workers; the leftover cores stay with Linux, not isolated | one worker per remaining core |
| `cgnat-workers <n>` | how many workers translate; the others only receive from the card and hand off to the worker that owns the subscriber | all do both |
| `no control-plane`, `no main-thread`, `no workers`, `no cgnat-workers` | back to the default |         |

**Why give the main thread a core:** once per second it stops the workers to expire sessions, and forwarding waits while it is not running. Sharing a core with routing, it waits for routing - with a full BGP table converging, that shows. On a core of its own, it waits for no one.

**RX workers and CGNAT workers.** By default, every worker receives packets from the card and also translates. With `cgnat-workers <n>`, the last `n` workers do only translation, and the others only receive and hand each packet to the worker that owns that subscriber. This costs one handoff between workers per packet; whether it pays off depends on the traffic and the machine, and it is exactly what a benchmark measures by comparing the two ways. Measured in a lab with three workers and worker 0 only receiving: every packet came in through worker 0, translation happened only on workers 1 and 2, and the dynamic pool was split between those two.

Asking for as many CGNAT workers as the box has separates nothing: at least one must receive, and the box says so in the boot report.

**The worker comes first.** On a box too small for what was requested, the box keeps at least one worker, gives up the dedicated core first and then control plane cores, and says so in the boot report with a `WARNING` line.

The change goes to `tune.env` (`PRISMA_CONTROL_PLANE_CORES`, `PRISMA_MAIN_THREAD` and `PRISMA_CGNAT_WORKERS`) and **takes effect on the next boot**, like everything that is core isolation - and with the same rule as the previous section: taking cores away from the control plane isolates cores that were not isolated, and that goes through one boot in conservative mode before the full plan. `show system cpu` shows side by side what is configured and what this boot is running:

```
prisma> show system cpu
configured, in effect from the next reboot:
  control-plane cores   2
  VPP main thread       dedicated
  VPP workers at most   every core left
  CGNAT workers         all, each also receiving
this boot:
  VPP main thread       core 0
  VPP workers           1-3
  translating workers   all of them
  isolated from Linux   1-3
  control plane held to 0
```

`show system tuning advice` says whether the running layout is the one the box should have — uneven workers, queues that do not match, main thread to spare or missing — with the VTY line that changes it, and brings a table from 4 to 32 vCPUs with the recommended split and the workers the box's tuning takes from each. On a VM, it also brings the CPU pinning for the hypervisor: see [Running Prisma Routing in a virtual machine](/s/wiki-en/doc/running-prisma-routing-in-a-virtual-machine-B5aywLiukm).

## Memory by role: control plane, CGNAT and buffers

The box's RAM is split into two sides. The **hugepages** belong to the dataplane: the CGNAT memory (sessions and subscribers), the packet buffers and some headroom. The **rest** belongs to the control plane: the system, routing, SSH, the VTY and the containers. A hugepage is never given back to anyone, so what the control plane is guaranteed is exactly the RAM that did not become a hugepage.

The three numbers are configured in the VTY:

```
prisma# [edit] system
prisma# [edit system] memory
prisma# [edit system / memory] control-plane 12
prisma# [edit system / memory] buffers 65536
prisma# [edit system / memory] commit
```

| Command | What it does | Without it |
|---------|--------------|------------|
| `system memory control-plane <GB>` | the RAM the control plane keeps, outside the hugepages | a quarter of the RAM, at least 2 GB |
| `system memory buffers <n>` | how many packet buffers per NUMA node | 16384 per worker |
| `nat cgnat memory <GB>` | the memory for CGNAT sessions and subscribers | calculated from the subscriber target |

A full BGP table takes about 840 MB in bgpd and about 550 MB in zebra, measured. A box that receives two full tables and also serves queries wants more than the default on a small machine. If the requested sum exceeds what the RAM allows, the boot limits the hugepages and says so in the report.

It takes effect on the next boot, because hugepages are reserved on the kernel command line. `show system memory` shows side by side what is configured and what this boot has:

```
prisma> show system memory
configured, in effect from the next reboot:
  control plane keeps   12 GB
  CGNAT memory          8 GB
  packet buffers        65536 per NUMA node
this boot:
  RAM                   16.0 GB
  hugepages             4.0 GB
  VPP main heap         2G
  packet buffers        49152 per NUMA node
  statistics segment    VPP default, 32M
  control plane uses    3.0 GB
```

## What the tuning file accepts

`/etc/prisma-routing/tune.env` is read at every boot, and each of its values has a form. A value outside that form is **refused out loud**, with the variable name and the value in quotes, and the box uses the factory default instead.

| Variable | Accepts | Factory default | If refused |
|----------|---------|-----------------|------------|
| `PRISMA_DATAPLANE_IF` | interface name, or empty | empty           | —          |
| `PRISMA_SUBSCRIBERS` | digits only | `200000`        | `200000`   |
| `PRISMA_LOW_LATENCY` | `1` or `0`, nothing else | `1`             | `1`        |
| `PRISMA_MAX_WORKERS` | digits only, or empty for no limit | empty           | no limit   |
| `PRISMA_CGNAT_MEMORY_GB` | whole GB, or empty for the estimate from `PRISMA_SUBSCRIBERS` | empty           | the estimate |
| `PRISMA_CONTROL_PLANE_CORES` | digits only, 1 or more, or empty | empty (one core) | one core   |
| `PRISMA_MAIN_THREAD` | `shared` or `dedicated`, or empty | empty (`shared`) | `shared`   |
| `PRISMA_CGNAT_WORKERS` | digits only, 1 or more, or empty | empty (all)     | all do both |
| `PRISMA_CONTROL_PLANE_MEMORY_GB` | whole GB, 1 or more, or empty | empty (a quarter of the RAM) | a quarter of the RAM |
| `PRISMA_BUFFERS_PER_NUMA` | digits only, or empty | empty (16384 per worker) | 16384 per worker |

`PRISMA_LOW_LATENCY=1` disables the processor's deep power-saving states, disables transparent huge pages and keeps the frequency governor at `performance`. It costs power and buys predictable bursts, and that is why it comes as `1`: this is a router. `0` leaves all three alone, for a box that needs to save power more than it needs to forward.


:::warning
**Write exactly** `**1**` **or** `**0**`**.** A value like `true` or `sim` is refused: the box says which variable it refused, with what value, and which two values it accepts and what each one does. It continues with `1` and the boot goes on.

This is deliberate: a typo must **not** cost the box its tuning. An ignored setting you fix by editing one line; a boot that fails in the middle of tuning leaves the kernel command line saying one thing and the dataplane file saying another, and then the box forwards halfway with no counter to show for it.

:::

**Changed** `**tune.env**`**? It only takes effect on the next boot.** Core isolation, hugepages and power states are kernel command line. When the file already says one thing and the box is still running the old line, the boot self-test says so in so many words, instead of reporting the box as tuned.

**And it reads what the kernel did, not what was requested.** A parameter can get lost in three places — `update-grub` did not run, the box did not reboot, or the kernel saw it and refused it —, and the box that asked for 1 GB pages on a processor that has no 1 GB pages spent its whole life saying it was tuned. There are sixteen rules read back from the running machine, each in one of four states: **in effect**, **requested and not in effect**, **cannot be read on this box** and **not requested here**. All four are described, with the lines the box prints, in *Operation and diagnostics*.

## The self-test checks the cores the dataplane received

The box computes the core plan at every boot and writes it to a file the dataplane reads on start. Two things can drift out of place with no symptom at all:

* the dataplane may have been running since **before** the last plan change, in which case it stays on the cores it came up with while the screen reports the new plan;
* the kernel command line may not have kept up, in which case a forwarding thread shares its core with everything else.

In both cases the box boots, forwards, responds to everything and delivers a fraction of its capacity. **There is no counter that gives this away**: a thread that never sleeps shows 100% usage whether or not it has the core to itself.

That is why the self-test does not check the file: it checks where the kernel actually placed the dataplane threads and which cores the kernel is actually isolating, and complains when the three do not agree. Restarting the dataplane fixes the first case; the second calls for an `update-grub` and a reboot.

# How the box calculates the dataplane memory

At every boot, `prisma-routing-tune` decides how many 1 GB pages (hugepages) the kernel reserves for VPP. This is memory taken from Linux and dedicated to the dataplane. Inside it lives the **main heap**, which is the CGNAT memory: all the sessions, the two session tables and the subscriber records live there.

## Giving CGNAT memory of its own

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

**How to choose the number.** What decides is the number of **sessions** open at the same time, not the number of subscribers. Measured: about 300 bytes per session with millions of them, and less than 1 KB per subscriber. 200 thousand subscribers with 100 sessions each is 20 million sessions, about **6 GB**. With 300 sessions each, about 17 GB.

`show cgnat memory` shows the heap size, how much is in use, how many more sessions fit, how many were refused for lack of memory and whether the number given is already in effect.

## The math

**1. The CGNAT memory.** The number you gave. Without it, an estimate: `PRISMA_SUBSCRIBERS` × 13.5 KB, rounded to GB, at least 1. With the default of 200000 that is **3 GB**, about 45 sessions per subscriber.

**2. Packet buffers.** 1 GB for every 4 workers, rounded up, at least 1. On an 8-core machine, 1 stays with the system and 7 become workers: **2 GB**.

**3. Headroom.** **1 GB**, fixed, for the rest of VPP's physical memory.

**4. The desired amount** is the sum. With 8 GB given: 8 + 2 + 1 = **11 GB**.

**5. The cap from the machine's RAM.** Linux, Docker and FRR stay outside the hugepages, with `máx(2, RAM ÷ 4)` GB. RAM counts in whole GB, rounded down: a "16 GB" VM shows about 15.6, which becomes 15. So 3 GB are left for the system, the cap is 12, and the box reserves **min(11, 12) = 11 GB**.

**6. The heap** is what was reserved, minus the buffers, minus the headroom: 11 − 2 − 1 = **8 GB**, exactly what was given. **There is no longer a 2 GB cap**: that cap held any box at about 10 million sessions, whatever the RAM.

| VM RAM | CGNAT memory requested | Reserved | CGNAT heap | Sessions, about |
|--------|------------------------|----------|------------|-----------------|
| 8 GB   | estimate (3 GB)        | 5 GB     | 2 GB       | 6 million       |
| 16 GB  | 8 GB                   | 11 GB    | 8 GB       | 27 million      |
| 32 GB  | 16 GB                  | 19 GB    | 16 GB      | 56 million      |

When the cap cuts the desired amount, the tuning log warns how many GB were missing. Below 2 GB the box reserves nothing and boots in the conservative profile, which works but has no performance.

**When the heap fills up, the box refuses the new session and counts it**, and the dataplane stays up: the sessions that already exist keep translating.

# Memory per structure

| Structure | Sizing | Order of magnitude |
|-----------|--------|--------------------|
| Port bitmap | `block-size` bits per active subscriber | 64 bytes with 512-port blocks → \~13 MB for 200 thousand subscribers |
| Sessions  | one pool and two tables per worker | \~300 bytes per session, measured with 2 million sessions |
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

**What decides memory is the number of sessions, not subscribers.** Measured: a subscriber costs less than 1 KB, and a session about 300 bytes when there are millions. 200 thousand subscribers with 100 sessions each is 20 million sessions, about 6 GB.

When the heap fills up, the box **refuses the new session and counts it**, and the dataplane stays up: the sessions that already exist keep translating. The counter shows up as `no memory for a new session`. Before this the whole dataplane went down, taking every subscriber with it.

# See also

* [Sizing and requirements](/s/wiki/doc/sizing-and-requirements-IHPnUSMSom) — the page that brings this subject together
