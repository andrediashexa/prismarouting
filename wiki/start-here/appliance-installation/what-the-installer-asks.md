# What the installer asks

This page lists everything the installer asks and when each answer is refused. Everything is asked before any write.


:::info
Not a single byte is written to disk before all answers have been collected and are valid.

:::

| Question | Refused when |
|----------|--------------|
| Target disk | It is not a block device, or it is the medium the system booted from |
| Hostname | It contains characters a hostname cannot have |
| Timezone | There is no such zone in `/usr/share/zoneinfo` |
| Log volume gigabytes | Not an integer, less than 1 GB, or would leave the system with less than 8 GB |
| Mirror disk | It is the target disk, the boot medium, a partition, or too small for the log volume |
| Management card | This machine has no card with that name |
| Management address | Not `dhcp`, not `none` and not an address with a prefix between 1 and 32 |
| Gateway  | Not an address, not in the address's subnet, or came together with `dhcp` |
| Root password | It is empty, or the two entries do not match |

The log volume and the mirror are explained in [Installation: records, two-disk mirror and unattended install](/s/wiki-en/doc/installation-records-two-disk-mirror-and-unattended-install-3edhsxpFB3). The management network is in [Installation: the management network](/s/wiki-en/doc/installation-the-management-network-tIZsub3Og8).

# Next step

[Checking the first boot](/s/wiki-en/doc/checking-the-first-boot-odQXVF2MKp)
