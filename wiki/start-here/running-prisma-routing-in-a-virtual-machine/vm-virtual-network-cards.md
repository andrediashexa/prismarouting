# VM: virtual network cards

This page explains how the box handles each type of network card in a VM: virtio, a physical card passed through by the hypervisor, and a card added with the VM running.

# Which cards the box accepts

| Situation | What the box does |
|-----------|-------------------|
| **virtio** card | This is the common case and the most tested. Handed to the dataplane like any PCI card |
| **legacy virtio** card (the one QEMU gives a VM without IOMMU) | Also handed over, since version 0.121. Before that the dataplane came up and did not take the port, without saying why |
| Interface **without a PCI address** (bridge, bond, veth, `lo`) | Cannot be handed to the dataplane. The box comes up, routes and does not forward, and the boot self-test says so |

# VM without IOMMU

The **IOMMU** is the part that limits the memory a card can access, like a doorman between the card and the RAM. Most VMs have no virtual IOMMU. The box notices this at boot and binds the card to the dataplane through the `uio_pci_generic` driver instead of `vfio-pci`.

|     | With IOMMU | Without IOMMU |
|-----|------------|---------------|
| Driver used | `vfio-pci` | `uio_pci_generic` |
| What you gain or lose | The card only reaches the memory it was given, so a defect in the dataplane does not write outside it | Forwards the same, without that protection |
| Where to check | `show hardware` says, for each card not yet handed over, which driver the box will move it to | The same      |

# Physical card passed through to the VM

A physical card handed to the VM by the hypervisor (*PCI passthrough*) is treated like any PCI card of the box. The dataplane claims it by the same rule and under the name Linux gave it.

* On a VM with no virtual IOMMU, it goes to `uio_pci_generic`, like a virtio card. Up to 0.141.0 a physical card on that driver never reached the dataplane, which came up without it. Since 0.141.1 it forwards.
* `uio_pci_generic` needs a legacy INTx interrupt. A card that only has MSI-X is refused by it, and the box says so at boot. What makes `vfio-pci` available is enabling an IOMMU for the VM.

Everything [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom) says about physical cards applies to this card. It is on it that a throughput measurement means something.

# Card added with the VM running

A card added to the VM by the hypervisor while the box is running forwards **right away**, without restarting anything:

| Step | What happens |
|------|--------------|
| The card appears | The box only takes it if the boot rule would also take it. A card with an IPv4 address or with the default route stays with Linux |
| The box takes it | It enters the dataplane through **AF_XDP**, with the name Linux gave it and the card's own MAC |
| You configure it | Like any other: `interface <name>`, address, `no shutdown`, `commit` |
| `show interface` | Warns, below the count, that it was added with the box running and forwards through AF_XDP until the dataplane restarts |
| `system dataplane restart` | Moves the card to the final mode (DPDK), in the window you choose. A reboot does the same |

**AF_XDP** is a path in which the card is still read by the kernel driver. It costs speed, not correctness. On a single-queue virtio card, the kernel itself warns that transmit runs in a slower mode.


:::warning
`system dataplane restart` stops forwarding until the dataplane comes back and **discards the port block and sessions of every subscriber**. The dataplane comes back with the **saved** configuration: what was applied with `commit` and not saved does not come back. The screen states the cost before acting. Measured on a VM: 18 seconds without forwarding.

:::

# Next step

[VM: MTU and queues of the virtual card](/s/wiki-en/doc/vm-mtu-and-queues-of-the-virtual-card-gcCGv6xtgb)
