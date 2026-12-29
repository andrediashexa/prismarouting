# Proxmox VM, step 7: pinning the cores

The adjustment that removes the VM's last hiccups: tying each vCPU to a host core. The box itself produces everything ready for you.

# Why do it

Each Prisma worker spends 100% of its time reading the card, without a pause. If Proxmox puts two workers on the same physical core, or another VM on a worker's core, that worker gets slower and loses packets. The time the host "steals" from the VM shows up as **steal**.

Pinning the cores solves this: each vCPU gets a host core of its own.

# 1. Collect two facts on the host

```
lscpu -e=CPU,NODE,SOCKET,CORE
cat /sys/bus/pci/devices/0000:5e:00.0/numa_node
```

The first lists the host's cores; the second says which CPU the card is on.

# 2. Ask the box for the tuning

In Prisma's VTY:

```
prisma> show system tuning advice host-topology
```

Paste the `lscpu` output. On a line of its own, write `nic-node <n>` with the number from the second command. End with an empty line.

# 3. Apply what it returns

The box returns three things ready:


1. **A hookscript**: save it on the host as `/var/lib/vz/snippets/prisma-pin.sh` and attach it with `qm set <vmid> --hookscript local:snippets/prisma-pin.sh`.
2. `**qm set**` **lines** for memory: run them in the host's shell.
3. **A line for the host's kernel** with `isolcpus`: put it in `/etc/default/grub`, run `update-grub` and reboot the host. It stops anything else from using the VM's cores.

Then **stop and start** the VM from Proxmox. A reboot from inside is not enough for the hookscript to take effect.

The same output has a table from 4 to 32 vCPUs saying how many workers each size yields. Use it to size a new VM.

# Next step

[Step 8: checking and common mistakes](/s/wiki-en/doc/proxmox-vm-step-8-checking-and-common-mistakes-TRQ0zrlfkC)
