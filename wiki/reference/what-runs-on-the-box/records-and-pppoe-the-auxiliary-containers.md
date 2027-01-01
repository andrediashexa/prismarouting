# Records and PPPoE: the auxiliary containers

This page describes the two containers that isolate tasks that could get in the way of forwarding: sending the records to the collector, and PPPoE.


:::info
**In short:** both have their own limited memory. If a collector hangs or PPPoE fails, the one that suffers is their container, never the dataplane.

:::

# Records (log)

|     |     |
|-----|-----|
| What it holds | Sending the block records to the collector: syslog and IPFIX over TCP, with the spill file, its replay and reconnection, and usually the UDP IPFIX too |
| Network | The system's own: it goes out with the same route, the same source and the same VRF the dataplane would use |
| What it shares with the system | The memory segment where the dataplane leaves each event, and `/var/log/prisma-routing`, where the spill files are |
| Limits | Its own limited memory: if a collector hangs, it is this container that runs out of memory, never the dataplane |
| When it stops | The dataplane sends the records itself again within about a second |

A UDP exporter in a VRF, or with a source the container cannot use, always stays in the dataplane. `show cgnat logging` says who is sending and why.

# PPPoE

|     |     |
|-----|-----|
| What it holds | PPPoE subscriber termination and the RADIUS client, driving the dataplane's PPPoE |
| When it comes up | Only on a box with PPPoE configured. The `commit` that generates its configuration starts or restarts it, and a box without PPPoE never runs it |
| Network | The system's own, through which RADIUS is reached |
| What it shares with the system | The dataplane API socket, the configuration the VTY generated (read-only) and `/var/log/prisma-routing` |
| Limits | Its own memory and processes, and it is the first one the system kills if memory runs short: a PPPoE failure takes neither forwarding, routing nor the VTY with it |
| When it stops | It ends each session with the subscriber and with RADIUS before exiting |

# Next step

* [The backplane: the internal 128.0.0.0/8 network](/s/wiki-en/doc/the-backplane-the-internal-1280008-network-64LPknxWu5)
