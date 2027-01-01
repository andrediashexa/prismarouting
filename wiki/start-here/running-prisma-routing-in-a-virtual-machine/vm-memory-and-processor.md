# VM: memory and processor

This page says how much memory and which processor to give the VM, and what the box adjusts on its own when the virtual processor has no 1 GB pages.

# Memory and processor

| Resource | What to ask for | What happens if it is missing |
|----------|-----------------|-------------------------------|
| RAM      | **6 GB minimum, 8 GB recommended** | With 4 GB the box comes up in the conservative profile, without hugepages, and the dataplane receives no card at all: `show interface` only shows `local0` and nothing is forwarded |
| Processor instructions | **SSE4.2** (AVX2 is used when present) | Without SSE4.2 the dataplane dies at startup, in a loop. The boot self-test checks the processor **before** looking at the dataplane and says what is missing |
| 1 GB pages (`pdpe1gb`) | Desirable, not mandatory | The box falls back to 2 MB pages on its own (see below) |

**Hugepages** are large memory pages: the processor works less to find each packet. The dataplane keeps packets and sessions in them.

Measured on a VM with 8 cores, after the second boot, which is the one that applies the tuning:

| VM RAM | What the box does |
|--------|-------------------|
| 4 GB   | Comes up, does not forward |
| 6 GB   | Forwards, with 1 GB of heap: about 2.7 million sessions fit |
| 8 GB   | Forwards, with 2 GB of heap |


:::warning
**The first boot is not yet the final boot.** Hugepages and core isolation come from the kernel command line, so they only take effect from the next boot. A VM evaluated on the first boot is in the conservative profile and says nothing about what the box does.

:::

## The processor model matters

QEMU's generic `qemu64` model does not have SSE4.2. Give the VM the host's processor, or a model that has SSE4.2.

# Processor without 1 GB pages

Many virtual processor models do not expose 1 GB pages. This is the case with the default model of a VM on Proxmox. The box reads this at boot and adjusts three things:

| What it adjusts | Why |
|-----------------|-----|
| Reserves the hugepages in **2 MB** pages instead of 1 GB | Asking a processor that does not have 1 GB pages for them reserves nothing, silently |
| Keeps the number of pages it calculated, even against the tuning the dataplane package ships from the factory | That tuning, on a 2 MB box, would shrink the reservation after boot and the dataplane would not come up |
| Addresses the card by physical address | On a 2 MB box it is the only mode in which the dataplane can use the card |

There is nothing to configure. Since version 0.120 a VM without 1 GB pages comes up and forwards. Before that it came up without a dataplane.

# Next step

[VM: virtual network cards](/s/wiki-en/doc/vm-virtual-network-cards-ha5XTzeqRR)
