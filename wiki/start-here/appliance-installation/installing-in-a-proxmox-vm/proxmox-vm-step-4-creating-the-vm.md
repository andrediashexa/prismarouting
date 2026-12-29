# Proxmox VM, step 4: creating the VM

How to create the VM with the CPU, memory and disk the way Prisma needs. Most VM performance problems come from some item on this page.

# The command

An example of a VM with 8 vCPUs and 16 GB, for a card attached to the host's CPU 1 (NUMA node 1):

```
qm create <vmid> --name prisma01 --ostype l26 \
  --machine q35 --cpu host --sockets 1 --cores 8 \
  --memory 16384 --balloon 0 --hugepages 1024 \
  --numa 1 --numa0 cpus=0-7,hostnodes=1,memory=16384,policy=bind \
  --scsihw virtio-scsi-single --scsi0 local-lvm:64,iothread=1,discard=on,ssd=1 \
  --net0 virtio,bridge=vmbr0,firewall=0 \
  --agent enabled=1 --tablet 0 \
  --ide2 local:iso/prisma-routing-<version>.iso,media=cdrom --boot order='scsi0;ide2'
```

To find out which node the card is on: `cat /sys/bus/pci/devices/0000:5e:00.0/numa_node`.

# What each part does

| Part | Why |
|------|-----|
| `--cpu host` | **the most important.** Proxmox's default type hides CPU features Prisma uses (1 GB pages, AVX2). The `qemu64` type is even worse: it has no SSE4.2, and without SSE4.2 forwarding does not even start |
| `--sockets 1` | the whole VM on a single CPU, close to the card |
| `--balloon 0` | stops Proxmox from taking memory away from the running VM |
| `--hugepages 1024` | the VM's memory comes from the 1 GB pages reserved in step 2 |
| `--numa0 ... hostnodes=1,policy=bind` | ties the VM's memory to the card's CPU |
| `--machine q35` | needed to hand the card to the VM in step 5 |
| `iothread=1` | the disk gets its own thread and does not get in the vCPUs' way |
| 64 GB disk | the system uses 8 GB and the log volume 30 GB |
| `--net0 ... firewall=0` | the **management** card, without Proxmox's firewall in the path |
| `--agent enabled=1` | Proxmox can shut the box down properly and back it up |

# How many vCPUs to give?

Rule of thumb: the whole VM should fit in the free physical cores of **one** host CPU, without sharing a core with another VM. Step 7 shows a table the box itself produces.

# Next step

[Step 5: handing the card to the VM](/s/wiki-en/doc/proxmox-vm-step-5-handing-the-card-to-the-vm-XzCMUs2ZU8)
