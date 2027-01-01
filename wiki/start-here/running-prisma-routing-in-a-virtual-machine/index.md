# Running Prisma Routing in a virtual machine

This page says what a virtual machine needs to have for the box to forward, and what changes in it compared to a physical server. It is for anyone who is going to evaluate the product on a hypervisor, or put it into production on one.


:::info
**Want the step by step?** The guide [Installing in a Proxmox VM](/s/wiki-en/doc/installing-in-a-proxmox-vm-4eY32LD4YN) goes from creating the VM to full performance, in eight short steps. This page and its child pages explain what the box adjusts on its own in a VM.

:::


:::info
**In short:** give the VM at least 6 GB of RAM (8 GB recommended) and a processor with SSE4.2. Evaluate only after the second boot. Use virtio cards with multiple queues, and measure production throughput on a physical card, not on the VM.

:::

# The essentials

| Resource | What to ask for | Why |
|----------|-----------------|-----|
| RAM      | **6 GB minimum, 8 GB recommended** | With 4 GB the box comes up, but does not forward |
| Processor | **SSE4.2** (AVX2 is used when present) | Without SSE4.2 the dataplane dies at startup. The generic `qemu64` model does not have it |
| Network card | **virtio**      | This is the common case and the most tested |
| Boots    | **evaluate from the second one on** | The memory and core tuning only takes effect from the boot after the installation |

# Roadmap

| Page | What it answers |
|------|-----------------|
| [VM: memory and processor](/s/wiki-en/doc/vm-memory-and-processor-AdPJbEWPtt) | How much RAM, which processor model, and what the box does without 1 GB pages |
| [VM: virtual network cards](/s/wiki-en/doc/vm-virtual-network-cards-ha5XTzeqRR) | Virtio, a VM without IOMMU, a physical card passed through to the VM and a card added with the VM running |
| [VM: MTU and queues of the virtual card](/s/wiki-en/doc/vm-mtu-and-queues-of-the-virtual-card-gcCGv6xtgb) | Which MTU the interfaces start with and why the queues limit the workers |
| [VM: shutting down and the QEMU agent](/s/wiki-en/doc/vm-shutting-down-and-the-qemu-agent-GwQxY4NLmY) | How to shut down without losing retention records |
| [VM: the tuning the box suggests](/s/wiki-en/doc/vm-the-tuning-the-box-suggests-DqnFifMsNC) | What `show system tuning advice` measures and recommends |
| [VM: pinning vCPUs and memory on the host](/s/wiki-en/doc/vm-pinning-vcpus-and-memory-on-the-host-4etMwaYmdN) | How to generate the hypervisor tuning from the host topology |
| [VM: what a throughput measurement measures](/s/wiki-en/doc/vm-what-a-throughput-measurement-measures-0yuOx1zpTG) | Why a throughput number on a VM is not the box's number |

# See also

* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom): how much machine and how many addresses your case requires
* [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB): the installation to disk, step by step
* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn): `mtu`, addresses and the `interface` block
* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX): the boot self-test and what it says
* [Management in a VRF of its own](/s/wiki-en/doc/management-in-a-vrf-of-its-own-tTlK811qdt): the management card (on a VM, usually virtio) in a VRF of its own, with its own gateway
