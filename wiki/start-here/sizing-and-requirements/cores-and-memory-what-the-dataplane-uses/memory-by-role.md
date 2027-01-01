# Memory by role

This page shows how the box's RAM is split between the dataplane and the control plane, and how to change that split under `system` > `memory`.

# The two sides of the RAM

* The **hugepages** (large memory pages, reserved at boot) belong to the dataplane: the CGNAT memory (sessions and subscribers), the packet buffers and some headroom.
* The **rest** belongs to the control plane: the system, routing, SSH, the VTY and the containers.

A hugepage is never given back to anyone. So what the control plane is guaranteed is exactly the RAM that did not become a hugepage.

# The commands

```
prisma# [edit] system
prisma# [edit system] memory
prisma# [edit system / memory] control-plane 12
prisma# [edit system / memory] buffers 65536
prisma# [edit system / memory] commit
```

| Command | What it does | Without it |
|---------|--------------|------------|
| `system memory control-plane <GB>` | The RAM the control plane keeps, outside the hugepages | A quarter of the RAM, at least 2 GB |
| `system memory buffers <n>` | How many packet buffers per NUMA node (each part of the machine with its own cores and memory) | 16384 per worker |
| `nat cgnat memory <GB>` | The memory for CGNAT sessions and subscribers | Calculated from the subscriber target |

A full BGP table takes about 840 MB in bgpd and about 550 MB in zebra, measured. A box that receives two full tables and also serves queries wants more than the default on a small machine. If the requested sum exceeds what the RAM allows, the boot limits the hugepages and says so in the report.


:::info
The change takes effect on the next boot, because hugepages are reserved on the kernel command line.

:::

# How to know it worked

`show system memory` shows side by side what is configured and what this boot has:

```
prisma> show system memory
configured, in effect from the next reboot:
  control plane keeps   12 GB
  CGNAT memory          8 GB
  packet buffers        65536 per NUMA node
this boot:
  RAM                   16.0 GB
  hugepages             4.0 GB
  VPP main heap         2G
  packet buffers        49152 per NUMA node
  statistics segment    VPP default, 32M
  control plane uses    3.0 GB
```

# Next step

[The tune.env tuning file](/s/wiki-en/doc/the-tuneenv-tuning-file-DnGB2tlhiE)
