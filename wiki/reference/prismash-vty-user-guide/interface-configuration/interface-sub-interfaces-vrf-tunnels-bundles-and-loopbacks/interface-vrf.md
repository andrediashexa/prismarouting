# Interface: VRF

This page shows how to put an interface in a VRF and how to create the Linux VRF that routing uses. Use it when a customer or management needs a routing table of its own.


:::info
**In short:** a **VRF** is a separate routing table, like a router inside the router. `vrf <n>` on the interface picks the table. `vrf <name> table <n>` creates the Linux VRF with that name, so that the BGP and the static routes of that VRF work.

:::

# Put an interface in a VRF

```
interface enp3s0
 vrf 7
 ipv4 address 10.7.0.1/24
 exit
```

* The table is numeric, like a pool's: one number, one meaning.
* Table 0 is the default and does not need to be written.
* Moving an interface to another VRF **takes the addresses with it**: they are removed, the interface changes table, and the addresses come back. You write only the `vrf` line; the rest follows.

# The Linux VRF: `vrf <name> table <n>`

```
vrf red table 10
interface enp3s0
 vrf 10
 ipv4 address 10.10.0.1/24
 exit
```

**Why it exists.** Routing calls a VRF by **name** (`router bgp 65000 vrf red`, the `vrf red` block with its static routes) and finds its table through a Linux VRF device with that name.

**What it does.** `vrf red table 10` creates that device on table 10, the same as the interfaces' `vrf 10`. Then it puts into it the Linux side of each of those interfaces (the linux_cp pair, or the `linux-name`). After the commit, the VRF's BGP comes up without any step in Linux.

| You do | In Linux |
|--------|----------|
| `vrf red table 10` | Creates `red` on table 10 and brings it up |
| `vrf 10` on an interface | Its Linux side joins `red` |
| `no vrf` on an interface | Its Linux side leaves `red` |
| `no vrf red table` | Removes `red`; the interfaces leave with it |

Without `table`, `vrf red` is still the routing block, as before.

## What is refused

* names starting with `prisma-` (`prisma-bp` belongs to the box itself);
* the name `default`;
* tables 253 to 255, which belong to Linux itself;
* a table that already belongs to another VRF;
* the `prisma-bp` table (128).

`prisma-bp` does not appear in `show running-config` and is never touched.

## Where the VRF is saved

VRFs appear in `show running-config` read from Linux. The saved file creates them again at boot, before routing needs them.

# How to know it worked

* `show interface <name>` shows the table on the `vrf` line.
* `show running-config` shows the `vrf <name> table <n>` line, read from Linux.

# Next step

* [Interface: management in its own VRF](/s/wiki-en/doc/interface-management-in-its-own-vrf-VJYx08XT82) — the most common use of a VRF on the box
* [Multi-tenant with VRF](/s/wiki-en/doc/multi-tenant-with-vrf-SUKv4RMvfr) — when each customer has its own table
