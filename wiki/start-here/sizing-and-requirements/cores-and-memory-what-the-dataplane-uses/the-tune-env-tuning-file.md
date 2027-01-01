# The tune.env tuning file

This page describes the file `/etc/prisma-routing/tune.env`, which the box reads at every boot to tune cores and memory, and how the self-test checks what the kernel actually did.


:::info
**In short:** each value has a form. A wrong value is refused out loud and the box uses the factory default. Any change only takes effect on the next boot.

:::

# What each variable accepts

A value outside its form is **refused out loud**, with the variable name and the value in quotes, and the box uses the factory default instead.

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

## `PRISMA_LOW_LATENCY`

`PRISMA_LOW_LATENCY=1`:

* disables the processor's deep power-saving states;
* disables transparent huge pages;
* keeps the frequency governor at `performance`.

It costs power and buys predictable bursts. That is why it comes as `1`: this is a router. `0` leaves all three alone, for a box that needs to save power more than it needs to forward.


:::warning
**Write exactly** `**1**` **or** `**0**`**.** A value like `true` or `sim` is refused. The box says which variable it refused, with what value, and which two values it accepts and what each one does. It continues with `1` and the boot goes on.

This is deliberate: a typo must **not** cost the box its tuning. An ignored setting you fix by editing one line. A boot that fails in the middle of tuning leaves the kernel command line saying one thing and the dataplane file saying another, and then the box forwards halfway with no counter to show for it.

:::

# It only takes effect on the next boot

Core isolation, hugepages and power states are kernel command line. When the file already says one thing and the box is still running the old line, the boot self-test says so in so many words, instead of reporting the box as tuned.

# The self-test reads what the kernel did, not what was requested

A parameter can get lost in three places:

* `update-grub` did not run;
* the box did not reboot;
* the kernel saw it and refused it.

A box that asked for 1 GB pages on a processor that has no 1 GB pages spent its whole life saying it was tuned. That is why there are sixteen rules read back from the running machine, each in one of four states:

* **in effect**
* **requested and not in effect**
* **cannot be read on this box**
* **not requested here**

All four are described, with the lines the box prints, in [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX).

## The cores the dataplane received

The box computes the core plan at every boot and writes it to a file the dataplane reads on start. Two things can drift out of place with no symptom at all:

* the dataplane may have been running since **before** the last plan change. In that case it stays on the cores it came up with, while the screen reports the new plan;
* the kernel command line may not have kept up. In that case a forwarding thread shares its core with everything else.

In both cases the box boots, forwards, responds to everything and delivers a fraction of its capacity. **There is no counter that gives this away**: a thread that never sleeps shows 100% usage whether or not it has the core to itself.

That is why the self-test does not check the file. It checks where the kernel actually placed the dataplane threads and which cores the kernel is actually isolating, and complains when the three do not agree.

| Case | What fixes it |
|------|---------------|
| Dataplane running since before the change | Restart the dataplane |
| Kernel command line did not keep up | An `update-grub` and a reboot |

# Next step

[CGNAT memory: how the box calculates it](/s/wiki-en/doc/cgnat-memory-how-the-box-calculates-it-jtazNw5erT)
