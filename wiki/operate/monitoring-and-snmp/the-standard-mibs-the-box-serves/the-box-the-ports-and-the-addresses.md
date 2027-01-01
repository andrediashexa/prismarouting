# The box, the ports and the addresses

This page shows what the standard MIBs carry about the box itself (name, processor, memory, disks), the dataplane ports and the interface addresses.


:::info
**In short:** the IF-MIB shows the **dataplane** ports, the ones that carry subscribers, and each port keeps the same `ifIndex` after a restart. Alert on the retention log disk with `dskErrorFlag`.

:::

# The box, the processor, the memory and the disks

From version 0.141.3 on, the NMS also reads what the box's own net-snmp already knows how to answer. Before, this was out of view, and a query to the box did not even return its name.

| Group | OID | What it returns |
|-------|-----|-----------------|
| system (SNMPv2-MIB) | `.1.3.6.1.2.1.1` | `sysDescr` with the product and the installed version, `sysUpTime`, `sysName` |
| HOST-RESOURCES-MIB | `.1.3.6.1.2.1.25` | processors, memory and storage, running processes |
| UCD-SNMP-MIB | `.1.3.6.1.4.1.2021` | load, memory, and the disk table (`dskTable`) |

The disk table already comes with two thresholds:

* root, which warns with less than 10% free;
* **the retention log filesystem** (`/var/log/prisma-routing`), which warns with less than 15% free.

The second is the one that matters: a full disk there is the log that keeps a year of connection records ceasing to write. In the NMS, alert on `dskErrorFlag` (`.1.3.6.1.4.1.2021.9.1.100`) equal to 1.

A worker core always shows 100% load: it does not sleep, it keeps polling the card. The real dataplane load is not that; it comes in a later SNMP stage.

# The dataplane ports, through the IF-MIB

From version 0.141.5 on, the box's `ifTable` and `ifXTable` are the **dataplane** ports (the ones that carry subscribers), and not the ones Linux sees. Before, an NMS walking the IF-MIB saw only `lo` and the management card.

| Object | What it returns |
|--------|-----------------|
| `ifName`, `ifDescr` | the port name, the same as in the VTY |
| `ifAlias` | the `description` configured in the VTY |
| `ifHighSpeed`, `ifSpeed` | the link speed, as `show hardware-interfaces` reports it |
| `ifAdminStatus`, `ifOperStatus` | enabled in the configuration, and with link |
| `ifHCInOctets`, `ifHCOutOctets` and the packet ones | the 64-bit counters, summing all dataplane threads |

* **Included:** all dataplane ports, sub-interfaces too, and the physical cards that stay with Linux, such as the management one.
* **Left out:** the internal ones, `local0` and the `tap` interfaces that link the dataplane to routing.

Each port's `ifIndex` is stored by name, so a port **keeps the same row** when the dataplane restarts. The NMS does not mix one port's history with another's.

# Interface addresses: IP-MIB

From version 0.145.1 on, the **IP-MIB** address tables (`ipAddrTable`, `ipAddressTable` and `ipAddressPrefixTable`) list the addresses of the dataplane interfaces, IPv4 and IPv6, **with the same ifIndex as the IF-MIB**. It is through that link that the NMS (Zabbix, for example) discovers which address is on which interface. Before, it saw the addresses of the Linux mirror interfaces, with a numbering that matched no IF-MIB port.

* `ipForwarding` and `ipv6IpForwarding` answer 1 (*forwarding*): the box is a router.
* IPv6 link-local addresses are left out.

# Next step

[Routing: BGP, OSPF and IS-IS](/s/wiki-en/doc/routing-bgp-ospf-and-is-is-XBXszYnnvV)
