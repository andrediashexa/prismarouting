# VM: the tuning the box suggests

This page shows how to ask the box for a diagnosis of the CPU and memory tuning on a VM, and what it recommends. Nothing is changed on its own: applying it is up to you.


:::info
**In short:** `show system tuning advice` measures for a few seconds, points out what is wrong with the measured number, and gives back the exact lines for the box and for the hypervisor.

:::

# Why a VM needs tuning

On a VM, each vCPU (virtual processor) is a hypervisor thread. A dataplane worker (the core that processes packets) never lets go of its CPU. Two problems can make one worker slower than the others:

* two worker vCPUs land on the same physical core (two HT "siblings", the two sides of a core with hyper-threading);
* another VM shares the thread with one of them.

The time the hypervisor takes from the VM shows up as **steal**.

That is what happened on a lab box. With almost zero traffic, the five workers spun between 2.41 and 3.29 million loops per second, with 7.7% steal. Pinning each vCPU to a host thread, on the card's NUMA node, one physical core per worker, they went to 3.21–3.30 million, and the steal stayed only on the control plane. (**NUMA** is the division of the machine into nodes, each with its own cores and memory; accessing another node's memory is slower.)

# The command

```
prisma> show system tuning advice
prisma> show system tuning advice seconds 10
```

## What the box shows

* What it has: CPUs, whether it is a VM and whose, memory and hugepages, each dataplane card with its queues and the worker for each one, the layout, MTU and `tcp-mss`.
* A measurement of a few seconds (5 by default), without resetting any counter.
* What is wrong, always with the measured number, the limit and the why.

## What it points out

| Problem | Limit |
|---------|-------|
| Uneven workers | A worker more than 15% below the median, with no traffic |
| Steal on the dataplane CPUs | Above 1% |
| Queues that do not match the workers | Only on the cards the dataplane forwards through (see below) |
| Worker outside the card's NUMA node |       |
| Fewer hugepages than the box asked for |       |
| Main thread | Dedicated on an idle box, or shared with a busy control plane |

About the queues: the management card in the management VRF, a card that is shut down, or one without an address and without a CGNAT side show up as checked, with the reason. They do not ask for queues on the host or a dataplane restart.

## What to do

The recommendation comes in two parts:

* **On the box:** the exact VTY lines, and whether each one requires a dataplane restart or a reboot.
* **On the hypervisor**, when it is a VM: the principle, a Proxmox *hookscript* (`/var/lib/vz/snippets/prisma-pin.sh`), the `qm set` lines and a libvirt `<cputune>` block, generated from the role of each vCPU of this box.

The host CPU numbers come as `HOST_*`, and the script refuses to run while any remain. For the box to fill in those numbers, paste the host topology, as the next page explains.

# Next step

[VM: pinning vCPUs and memory on the host](/s/wiki-en/doc/vm-pinning-vcpus-and-memory-on-the-host-4etMwaYmdN)
