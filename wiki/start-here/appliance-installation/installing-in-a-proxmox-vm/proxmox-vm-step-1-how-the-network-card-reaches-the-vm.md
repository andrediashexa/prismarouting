# Proxmox VM, step 1: how the network card reaches the VM

The decision that weighs most on the VM's performance: how the traffic network card gets to Prisma. There are three ways.

# The three ways

**Whole card (PCI passthrough).** Proxmox hands the whole physical card to the VM, which uses it as if it were on a physical server. It is the fastest. In return, that card belongs to this VM alone.

**SR-IOV.** Some cards can split themselves into several "smaller cards", called **VFs** (virtual functions). Each VF is handed to a VM and works almost as fast as the whole card. That way the same physical card serves Prisma and other VMs.

**Virtual card (virtio).** The VM gets a make-believe card, attached to a Proxmox bridge. It is the simplest, but every packet goes through the host's virtual switch, and that strongly limits how many packets per second the VM can handle.

# Side by side

|     | Whole card | SR-IOV | virtio |
|-----|------------|--------|--------|
| Performance | same as a physical server | almost the same | much lower |
| Does the card belong to the VM alone? | yes        | no, only the VF | no     |
| Needs a special card? | no         | yes, with SR-IOV | no     |
| Can the VM live-migrate to another host? | no         | no     | yes    |
| Good for | production | production | tests and management |


:::info
The **management card** (the one you use to reach the box) can always be virtio: it does not carry subscriber traffic.

:::

# Next step

[Step 2: preparing the host](/s/wiki-en/doc/proxmox-vm-step-2-preparing-the-host-CiifdHTEIR)
