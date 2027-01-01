# Physical server, step 1: the right hardware

What the server needs for Prisma Routing to perform well. If you already have the server, use this page as a checklist.

# What to check

| Part | Recommended | Minimum accepted |
|------|-------------|------------------|
| CPU  | Intel Xeon or AMD EPYC, 8 cores or more | any 64-bit x86 with **SSE4.2** |
| Memory | **16 GB** or more | 6 GB             |
| Network card for traffic | Intel **X520**, **X710** or **E810**, or Mellanox **ConnectX-3**, from version 0.164.0. NVIDIA ConnectX-4 or newer should work but has not been tested yet | any card Debian 12 recognises |
| Management port | a separate port (the motherboard's will do) | optional         |
| Disk | 64 GB SSD; two, if you want a mirror | 40 GB            |
| Remote access | IPMI, iDRAC or iLO | monitor and keyboard |

# Why each item matters

* **Cores:** Prisma reserves a whole core for each *worker*, the part that forwards packets. More cores, more workers, more traffic.
* **Memory:** CGNAT sessions live in memory. Below 6 GB the box powers up but forwards nothing.
* **SSE4.2:** a set of CPU instructions. Without it forwarding does not even start. Any server from the last ten years has it.
* **Network card:** the cards on the list have mature drivers for Prisma's forwarding engine. A desktop card works, but performs worse.
* **Management port:** Prisma takes every traffic port for itself. The management port is the only one left free for you to reach the box over SSH.

The exact size for your number of subscribers is in [How much machine and how many IPs do I need?](/s/wiki-en/doc/how-much-machine-and-how-many-ips-do-i-need-mrhkywJ3gv)

# Next step

[Step 2: setting the BIOS](/s/wiki-en/doc/physical-server-step-2-setting-the-bios-4QewoNMQYr)
