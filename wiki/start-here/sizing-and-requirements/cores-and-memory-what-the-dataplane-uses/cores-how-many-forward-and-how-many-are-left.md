# Cores: how many forward and how many are left

This page explains how the box splits the cores between forwarding and everything else, and how to give cores back to the control plane on a large machine.

# The default split

The box hands the dataplane **every physical core of the processor serving the network card, except the first**.

* Those cores are isolated: the Linux scheduler puts nothing else on them, and each one runs a forwarding thread that never sleeps.
* The first core stays with the operating system, routing, the VTY, SSH, and the dataplane's main thread.

| Processor cores | Forwarding | For everything else |
|----------------:|-----------:|--------------------:|
| 4               | 3          | 1                   |
| 8               | 7          | 1                   |
| 32              | 31         | 1                   |

On a 4- or 8-core box this is balanced. On a 32-core processor, it is not: 31 cores forwarding and **one** carrying everything that does not forward.

And the dataplane's main thread, which is on that same core, needs to stop forwarding for an instant once per second to do session maintenance. The more control work competes for that core, the longer it waits to be scheduled, and forwarding waits with it.

# Giving cores back

`workers <n>`, under `system` > `cpu` in the VTY, limits how many physical cores become forwarding threads. (From 0.146.1. Before that, only by editing `PRISMA_MAX_WORKERS` in `/etc/prisma-routing/tune.env`.)

* It **comes empty**, and empty means no limit: exactly the behavior above.
* When you set it, the freed cores stop being isolated and go back to the scheduler, where routing and the VTY can actually use them.

Each core given back is that slice of forwarding capacity. There is no default value, because the trade-off depends on how much control work the box carries. A box that only receives a default route has almost no control plane. One that receives two full tables, recomputes BGP policy and also serves queries has plenty.

## How many boots the change costs

**Lowering the number of workers costs one boot; raising it costs two, and the second is different.** Measured:

| What you do | Next boot | The boot after |
|-------------|-----------|----------------|
| Lower the limit (fewer workers) | Already comes up with fewer workers | The freed cores leave isolation and go back to the scheduler |
| Raise the limit, or clear the value | Comes up **in conservative mode**: no workers, no hugepages, no data card | Comes up with the full plan |

The conservative mode in the second case is not a defect. The box cannot pin a worker to a core the kernel has not isolated yet, and isolating is a kernel command line matter, which only takes effect on the next boot.


:::warning
Even so, it is a box without forwarding for one boot. **Schedule this change for a window**, and check the first boot's self-test before calling it done.

:::


:::info
**The boot self-test says which side your box is on.** It prints how many cores were left for the control plane and warns when **one** was left while more than one is isolated: there was a core to give back and it was not given back. A two-core box does not get this warning, because it has nothing to give back.

:::

# The control plane is held to its cores

At every boot, the box holds the system, routing, SSH, the VTY and the control containers to all the cores the kernel did not isolate. The dataplane runs in a separate group, with the workers on its cores. `show system cpu` shows which cores the control plane is held to.

Before, this was only inheritance. Measured on a 4-core box with 1 to 3 isolated: routing and SSH could run on any of the four, and a shell that asked for core 3 got it. Now the same request is refused.

What decides how much CPU the control plane has is the division of cores by role. That is a sizing decision, not a process limit.

# Next step

[Cores by role](/s/wiki-en/doc/cores-by-role-jiCsfrLEdx)
