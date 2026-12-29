# Proxmox VM, step 2: preparing the host

Three adjustments on the Proxmox server itself, done once. Without them, the next steps do not work.


:::info
**In short:** turn on the IOMMU, reserve memory in large pages and keep the CPU at full speed.

:::

# 1. Set the host's BIOS

The same settings as a physical server: VT-d on, Performance profile, C-states off. The list, explained, is in [Setting the BIOS](/s/wiki-en/doc/physical-server-step-2-setting-the-bios-4QewoNMQYr).

# 2. Turn on the IOMMU and reserve hugepages

Open `/etc/default/grub` on the host and make the line look like this:

```
GRUB_CMDLINE_LINUX_DEFAULT="quiet intel_iommu=on iommu=pt default_hugepagesz=1G hugepagesz=1G hugepages=16"
```

What each part does:

* `intel_iommu=on` turns on the IOMMU, which lets a card be handed to the VM. On an AMD CPU it is already on.
* `iommu=pt` spares the host itself the IOMMU's translation, which it does not need.
* `hugepages=16` reserves 16 GB in **large pages** of 1 GB for the VM. Replace 16 with the memory the VM will have.


:::info
**What are hugepages?** The CPU divides memory into pages. Large pages (1 GB instead of 4 KB) mean less addressing work on every packet. Prisma uses hugepages inside the VM, and the VM does better if the host also gives it its memory in hugepages.

:::

Apply it and load the modules that hand cards to VMs:

```
update-grub
printf 'vfio\nvfio_iommu_type1\nvfio_pci\n' >> /etc/modules
update-initramfs -u -k all
reboot
```

A host with ZFS root? The line lives in `/etc/kernel/cmdline` and is applied with `proxmox-boot-tool refresh`.

# 3. Keep the CPU at full speed

```
apt install linux-cpupower
cpupower frequency-set -g performance
```

This setting is lost on every host reboot: put the command in `cron` with `@reboot`.

# How to know it worked

| Command on the host | What you should see |
|---------------------|---------------------|
| `dmesg \| grep -e DMAR -e IOMMU` | `IOMMU enabled` (Intel) or `AMD-Vi` (AMD) |
| `grep HugePages_Total /proc/meminfo` | the number you asked for |

# Next step

Chose SR-IOV? [Step 3: creating the VFs](/s/wiki-en/doc/proxmox-vm-step-3-creating-sr-iov-vfs-ohECD8vaxg). Otherwise, skip to [Step 4: creating the VM](/s/wiki-en/doc/proxmox-vm-step-4-creating-the-vm-HXaFtSzxiD).
