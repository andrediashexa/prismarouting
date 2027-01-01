# PPPoE 1: ports and the CGNAT pool

First step of the PPPoE guide: get the access port ready for subscribers, and create the egress and the CGNAT pool that will translate the sessions.

# 1. Prepare the access port and the VLAN

The access port needs no IP address. Subscribers speak PPPoE to it, not IP. It only has to be up and, if subscribers arrive tagged with a VLAN, to have the sub-interface with the tag:

```
prisma> configure
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] description acesso-olt
prisma# [edit interface enp1s0] no shutdown
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp1s0.100
prisma# [edit interface enp1s0.100] vlan 100
prisma# [edit interface enp1s0.100] exit
```

| Line | What for |
|------|----------|
| `no shutdown` on `enp1s0` | Brings the card up. The sub-interface comes up with it |
| `interface enp1s0.100` | Typing a new name of the form `<parent>.<tag>` creates the sub-interface |
| `vlan 100` | The tag the CPEs send. Only one per sub-interface |

If subscribers arrive untagged, use `enp1s0` itself as the access interface in the `pppoe` block and skip the sub-interface. Both can coexist on the same card. The sub-interface, field by field, is in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn).

# 2. Configure the egress and the CGNAT pool

Every PPPoE session becomes an interface in the dataplane (the part that forwards packets). The box attaches that interface to the CGNAT by itself, as soon as the session gets an address. The session's address is translated by the pool whose `prefix-inside` contains it, exactly as for a subscriber behind a `cgnat inside` port.

That is why the access port does **not** take `cgnat inside`. You need the egress port and a pool that covers the addresses the sessions will get:

```
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] description upstream
prisma# [edit interface enp2s0] ipv4 address 198.51.100.2/30
prisma# [edit interface enp2s0] cgnat outside
prisma# [edit interface enp2s0] no shutdown
prisma# [edit interface enp2s0] exit
prisma# [edit] router static
prisma# [edit router static] 0.0.0.0/0 next-hop 198.51.100.1 description upstream
prisma# [edit router static] exit
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool assinantes-pppoe
prisma# [edit nat / cgnat / pool assinantes-pppoe] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool assinantes-pppoe] prefix-outside 203.0.113.0/28
prisma# [edit nat / cgnat / pool assinantes-pppoe] block-size 512
prisma# [edit nat / cgnat / pool assinantes-pppoe] ports 1024 65535
prisma# [edit nat / cgnat / pool assinantes-pppoe] mode deterministic
prisma# [edit nat / cgnat / pool assinantes-pppoe] top
```

The pool is a CGNAT pool like any other. The choice between deterministic and dynamic, the block size, announcing the public prefix in BGP and the IPFIX collector are those of [Configure the CGNAT step by step](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch), and apply here the same way.


:::info
**Every** `**address-pool**` **must fit inside a** `**prefix-inside**`**.**

* A session whose address no CGNAT pool covers gets connected and gets an address, but everything it sends is dropped (the box counts it as `no pool for source address`).
* That is why `commit` (and `commit check`) refuses an `address-pool` with any part outside every `prefix-inside`, and says which range was left out. Removing or shrinking the pool that covered it is refused the same way.
* Only pools with no `vrf`, or with `vrf 0`, count: the sessions are in the main table.
* Subscribers with **public** addresses that should leave untranslated are allowed through a `prefix-list-inside` whose `deny` covers those addresses.
* `commit` does not see your RADIUS's `Framed-IP-Address` values. Keep them inside a `prefix-inside` (or a `deny`) yourself.

:::

# Next step

[PPPoE 2: the RADIUS servers](/s/wiki-en/doc/pppoe-2-the-radius-servers-Wfhq1h8rXF)
