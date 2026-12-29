# Installing in a Proxmox VM

The route to run Prisma Routing in a Proxmox VE virtual machine with the best possible performance. Eight short steps; do them in order.


:::info
**Why so many steps?** On Proxmox's default settings, a router VM performs well below what it could. Each step removes an obstacle from the packets' path. If the VM is only for testing, steps 1, 4, 6 and 8 are enough.

:::

| Step | Page | What you do |
|------|------|-------------|
| 1    | [How the network card reaches the VM](/s/wiki-en/doc/proxmox-vm-step-1-how-the-network-card-reaches-the-vm-AKRBCxUr0K) | choose between a whole card, SR-IOV or a virtual card |
| 2    | [Preparing the host](/s/wiki-en/doc/proxmox-vm-step-2-preparing-the-host-CiifdHTEIR) | turn on the IOMMU and reserve memory on Proxmox |
| 3    | [Creating SR-IOV VFs](/s/wiki-en/doc/proxmox-vm-step-3-creating-sr-iov-vfs-ohECD8vaxg) | only if you chose SR-IOV in step 1 |
| 4    | [Creating the VM](/s/wiki-en/doc/proxmox-vm-step-4-creating-the-vm-HXaFtSzxiD) | CPU, memory and disk the right way |
| 5    | [Handing the card to the VM](/s/wiki-en/doc/proxmox-vm-step-5-handing-the-card-to-the-vm-XzCMUs2ZU8) | attach the traffic card to the VM |
| 6    | [Installing Prisma in the VM](/s/wiki-en/doc/proxmox-vm-step-6-installing-prisma-in-the-vm-IHwo6ufqh5) | install and reboot twice |
| 7    | [Pinning the cores](/s/wiki-en/doc/proxmox-vm-step-7-pinning-the-cores-7M62Vmg18H) | tie each vCPU to a host core |
| 8    | [Checking and common mistakes](/s/wiki-en/doc/proxmox-vm-step-8-checking-and-common-mistakes-TRQ0zrlfkC) | check everything and fix what was missed |

The commands are for Proxmox VE 8, run in the host's shell. In the examples, `<vmid>` is the VM's number, `enp94s0f0` is a port's name and `0000:5e:00.0` is a card's PCI address: swap them for your server's.

What the box already adjusts on its own inside a VM is in [Running Prisma Routing in a virtual machine](/s/wiki-en/doc/running-prisma-routing-in-a-virtual-machine-B5aywLiukm).
