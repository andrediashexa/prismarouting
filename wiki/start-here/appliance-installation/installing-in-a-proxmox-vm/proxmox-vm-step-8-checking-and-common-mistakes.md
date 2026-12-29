# Proxmox VM, step 8: checking and common mistakes

The final check: it confirms each earlier step worked and, if something was left behind, says where to fix it.

# Check

**On the box:**

| Command | What you should see |
|---------|---------------------|
| boot messages | no `[FAIL]` line    |
| `show hardware` | the traffic card on the `vfio-pci` driver |
| `show system tuning advice` | steal below 1% and no warning |

**On the host:**

| Command | What you should see |
|---------|---------------------|
| `qm config <vmid>` | `cpu: host`, `balloon: 0`, `hugepages: 1024` |
| `numastat -p $(cat /var/run/qemu-server/<vmid>.pid)` | all of the VM's memory on the card's node |

# Common mistakes

| Symptom | Likely cause |
|---------|--------------|
| forwarding does not start | `qemu64` CPU type, without SSE4.2: use `cpu: host` |
| the box uses 2 MB pages, not 1 GB | Proxmox's default CPU type: use `cpu: host` |
| the VF does not show in `show interface` | the virtual IOMMU is missing (`viommu=intel`) |
| the active/standby pair does not switch over properly | VF without `trust on` and `spoofchk off` |
| one worker always slower | cores not pinned, or another VM on the same cores |
| low performance with virtio | a single-queue card: set `queues` to the number of workers |
| high availability through live migration | does not work with a card handed over: use an [active/standby pair](/s/wiki-en/doc/high-availability-cMUVBBTFgL) on two hosts |

Done. The next step is configuring: [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).
