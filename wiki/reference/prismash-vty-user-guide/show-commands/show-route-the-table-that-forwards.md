# show route: the table that forwards

This page shows how to see what the box really does with a packet. Use it when the route looks right and traffic does not pass.


:::info
**In short:** `show route` answers for the **dataplane** table (the one that forwards). `show ip route` answers for the **FRR** table (the routing program). When the two may disagree, `show route verbose` compares them and points out the difference.

:::

# Example

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected

  2 entries carrying traffic
```

| Column | What it means |
|--------|---------------|
| `Destination` | The destination (prefix) |
| `Next hop` | Where the packet goes next; `-` on a connected network |
| `Interface` | Where the packet leaves |
| `Kind` | The kind of entry, for example `forward` or `connected` |

The last line counts the entries that carry traffic.

# The commands

| Command | Shows |
|---------|-------|
| `show route` | The VPP forwarding table: what this box really does with a packet |
| `show route verbose` | The VPP FIB and the FRR RIB side by side, **marking where they disagree** |
| `show route <prefix>` | The same, for one destination |

The **FIB** is the table that forwards, in the dataplane. The **RIB** is the table that routing computed.


:::warning
`show ip route` answers for the **FRR** table, not for the one that forwards. On a box that is dropping the traffic, the route shows up there, present and correct.

When traffic does not pass and the route looks right, `show route verbose` is the command: it compares the two tables and tells you which prefix is in one and not in the other.

:::

# See also

* [show bgp, ospf and isis: the adjacency and what made it to forwarding](/s/wiki-en/doc/show-bgp-ospf-and-isis-the-adjacency-and-what-made-it-to-forwarding-Vxl3y3MSKR) — how many prefixes from each protocol reached the dataplane
* [Show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the overview and the map of pages
