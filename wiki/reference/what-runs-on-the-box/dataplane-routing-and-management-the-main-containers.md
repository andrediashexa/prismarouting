# Dataplane, routing and management: the main containers

This page describes the box's three main containers: what each one holds, which network it uses and what it shares with the system.


:::info
**In short:** the dataplane and routing use the system's own network, because they need to see the cards. Management (the VTY) has no network at all besides the backplane: that is why `ping` and `traceroute` go out through the system.

:::

# Dataplane

|     |     |
|-----|-----|
| What it holds | VPP, DPDK and the CGNAT: the claimed cards, the pools, the sessions and the port blocks of each subscriber |
| Network | The system's own: the dataplane cards are mirrored in Linux with the same name, and routing needs to see them |
| What it shares with the system | The **hugepages** (large memory pages, which save the processor work), the dataplane configuration (read-only), the socket of its command line and the log directory `/var/log/prisma-routing` |
| Privileges | Does not run privileged: it receives only the capabilities that were measured as necessary, and the device node of the card the boot chose |
| When it stops | It closes in the retention log the blocks it is holding **before** VPP receives the stop signal; the stop deadline is 30 seconds |
| When it gives up | After five attempts the container stays stopped. The box returns the cards to Linux and writes the reason to `/var/log/prisma-routing/why-the-dataplane-stopped`, which survives a reboot |

# Routing (FRR)

|     |     |
|-----|-----|
| What it holds | The FRR daemons: BGP, OSPF, IS-IS, BFD, static routes |
| Network | The system's own, for the same reason: FRR routes over the interfaces the dataplane mirrors in Linux |
| What it shares with the system | `/etc/frr`, the routing configuration, and the directory of the FRR sockets; and, for the SNMP of the routing protocols, the SNMP agent's socket and its configuration, read-only |
| Restart | Comes back by itself if it goes down, unless someone stopped it |

# Management plane (the VTY)

|     |     |
|-----|-----|
| What it holds | The `prismash` VTY and the clients it uses to talk to the dataplane and to FRR. It runs no daemon, except the [management API](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn) server when it is on (`api enabled yes`); the system exposes it on the management address and hands the connections on over the backplane |
| Network | **None**, besides a single link to the [backplane](/s/wiki-en/doc/the-backplane-the-internal-1280008-network-64LPknxWu5), at 128.0.0.2. It reaches neither the internet nor the management network |
| What it shares with the system | The box's configuration and its revisions (`/etc/prisma-routing`), the dataplane and FRR sockets, `/var/log/prisma-routing`, and the system accounts, **read-only** |
| What it reads from the system | Cards, PCI bus, processors, memory, routes and the dataplane tuning file, all **read-only**. That is why `show hardware`, `show interface` and `show system cpu` answer there the same as on the system |
| How you get in | Each login lands there **as its own account**, with the same role it would have on the system: a read-only account stays read-only |

## What runs on the system, not in the container

* `ping`, `traceroute` and `mtr` typed in the VTY go out through the system, because the container's network ends at the backplane.
* `install`, `system upgrade` and `system dataplane restart` also run on the system, with the system's VTY on your terminal.

# Next step

* [Records and PPPoE: the auxiliary containers](/s/wiki-en/doc/records-and-pppoe-the-auxiliary-containers-VL2cYUOa88)
