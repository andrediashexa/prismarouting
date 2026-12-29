# Proxmox VM, step 5: handing the card to the VM

How to attach the traffic card to the VM, according to the way you chose in step 1.

# Whole card or SR-IOV VF

Use the PCI address of the card (or of the VF, noted in step 3):

```
qm set <vmid> --hostpci0 0000:5e:00.0,pcie=1
qm set <vmid> --machine q35,viommu=intel
```

The second line gives the VM a **virtual IOMMU**. With it, Prisma drives the card the safest way (`vfio-pci`).


:::warning
**With an SR-IOV VF, the virtual IOMMU is mandatory.** Without it, Prisma uses another mode (`uio_pci_generic`), which does not accept VFs, and the card stays out of forwarding. NVIDIA ConnectX cards are the exception: they work with or without it.

:::

Prefer names to addresses? In *Datacenter → Resource Mappings → PCI Devices* give the card a name and use `--hostpci0 mapping=<name>,pcie=1`.

# Virtual card (virtio)

```
qm set <vmid> --net1 virtio,bridge=vmbr1,queues=8,firewall=0,mtu=1
```

| Part | Why |
|------|-----|
| `queues=8` | one queue per worker. With a single queue, one worker receives all the traffic, however many vCPUs the VM has |
| `firewall=0` | one stage fewer in each packet's path |
| `mtu=1` | the card uses the bridge's MTU. For a larger MTU, raise it first on the bridge and on the physical port |

# Next step

[Step 6: installing Prisma in the VM](/s/wiki-en/doc/proxmox-vm-step-6-installing-prisma-in-the-vm-IHwo6ufqh5)
