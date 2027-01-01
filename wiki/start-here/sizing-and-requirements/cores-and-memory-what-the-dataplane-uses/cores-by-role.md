# Cores by role

This page shows how to split the cores between the control plane, the dataplane's main thread and the workers, under `system` > `cpu`.

# The order of the split

The physical cores of the processor serving the card are distributed in this order:


1. first those of the **control plane**;
2. then, if requested, one just for the **dataplane main thread**;
3. the rest become **workers**.

See what a 4-core box looks like with the configuration from the example below (`control-plane 2` and `main-thread dedicated`):

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph linux["With Linux"]
        C["Cores 0 and 1<br/><small>control plane:<br/>system, routing, SSH, VTY</small>"]
    end
    subgraph iso["Isolated for the dataplane"]
        M["Core 2<br/><small>main thread</small>"]
        W(["<b>Core 3</b><br/><small>worker</small>"])
    end
    M -- "once per second<br/>stops the workers and expires sessions" --> W
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class W prisma
```

# The commands

```
prisma# [edit] system
prisma# [edit system] cpu
prisma# [edit system / cpu] control-plane 2
prisma# [edit system / cpu] main-thread dedicated
prisma# [edit system / cpu] commit
```

| Command | What it does | Default |
|---------|--------------|---------|
| `control-plane <n>` | How many physical cores stay with the system, routing, SSH, the VTY and the containers | `1`     |
| `main-thread shared` | The dataplane main thread shares the first control plane core | yes     |
| `main-thread dedicated` | The main thread gets a core of its own, isolated like a worker's. Costs one worker | no      |
| `workers <n>` | At most `n` workers. The leftover cores stay with Linux, not isolated | one worker per remaining core |
| `cgnat-workers <n>` | How many workers translate. The others only receive from the card and hand off to the worker that owns the subscriber | all do both |
| `no control-plane`, `no main-thread`, `no workers`, `no cgnat-workers` | Back to the default |         |

# Why give the main thread a core

Once per second it stops the workers to expire sessions, and forwarding waits while it is not running. Sharing a core with routing, it waits for routing: with a full BGP table converging, that shows. On a core of its own, it waits for no one.

# RX workers and CGNAT workers

By default, every worker receives packets from the card (RX) and also translates. With `cgnat-workers <n>`:

* the last `n` workers do only translation;
* the others only receive and hand each packet to the worker that owns that subscriber.

This costs one handoff between workers per packet. Whether it pays off depends on the traffic and the machine, and it is exactly what a benchmark measures by comparing the two ways.

Measured in a lab with three workers and worker 0 only receiving: every packet came in through worker 0, translation happened only on workers 1 and 2, and the dynamic pool was split between those two.

Asking for as many CGNAT workers as the box has separates nothing: at least one must receive, and the box says so in the boot report.

# The worker comes first

On a box too small for what was requested, the box keeps at least one worker. It gives up the dedicated core first and then control plane cores, and says so in the boot report with a `WARNING` line.

# When the change takes effect

The change goes to `tune.env` (`PRISMA_CONTROL_PLANE_CORES`, `PRISMA_MAIN_THREAD` and `PRISMA_CGNAT_WORKERS`) and **takes effect on the next boot**, like everything that is core isolation.


:::warning
The same rule from [Cores: how many forward and how many are left](/s/wiki-en/doc/cores-how-many-forward-and-how-many-are-left-obadmlIgMJ) applies: taking cores away from the control plane isolates cores that were not isolated, and that goes through one boot in conservative mode before the full plan.

:::

# How to know it worked

`show system cpu` shows side by side what is configured and what this boot is running:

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

`show system tuning advice` says whether the running layout is the one the box should have (uneven workers, queues that do not match, main thread to spare or missing), with the VTY line that changes it. It also brings a table from 4 to 32 vCPUs with the recommended split and the workers the box's tuning takes from each. On a VM, it also brings the CPU pinning for the hypervisor: see [Running Prisma Routing in a virtual machine](/s/wiki-en/doc/running-prisma-routing-in-a-virtual-machine-B5aywLiukm).

# Next step

[Memory by role](/s/wiki-en/doc/memory-by-role-mK4ZSwfgBb)
