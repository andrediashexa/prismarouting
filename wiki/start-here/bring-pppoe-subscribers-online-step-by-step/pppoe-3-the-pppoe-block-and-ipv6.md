# PPPoE 3: the pppoe block and IPv6

Third step of the PPPoE guide: tell the box where to answer the subscribers, which address to give each one and, if you want, turn on IPv6 on the sessions.

# 4. Write the `pppoe` block

```
prisma# [edit] pppoe
prisma# [edit pppoe] interface enp1s0.100
prisma# [edit pppoe] gateway 100.64.0.1
prisma# [edit pppoe] address-pool 100.64.0.10-100.64.3.250
prisma# [edit pppoe] dns 192.0.2.53
prisma# [edit pppoe] dns 192.0.2.54
prisma# [edit pppoe] tcp-mss 1452
```

| Line | What it decides |
|------|-----------------|
| `interface enp1s0.100` | Where the box answers PPPoE. There can be several, all on the same card. On any other interface (the uplink, an `inside` port) a PADI (the CPE's first request) is dropped and nobody answers |
| `gateway 100.64.0.1` | The box's address on every session. Mandatory |
| `address-pool ...` | Addresses for those RADIUS sends no `Framed-IP-Address`. A prefix or a range, up to 16. It may be left out if RADIUS always sends the address |
| `dns ...` | The resolvers given to the CPE, up to 2 |
| `tcp-mss 1452` | Clamps the MSS (the largest chunk of data per TCP packet) on every session: PPPoE's 1492 MTU minus 40 bytes of headers. Avoids connections that open and then hang |

Whatever is left out takes its default:

* `mtu` 1492
* all three authentication methods (PAP, CHAP, MS-CHAPv2)
* `session-limit` 16,000 sessions
* `ac-name` `prisma-routing`


:::warning
If the box will have more than 16,000 subscribers, set `session-limit` now and read its row in the reference. The ceiling the box accepts depends on its RAM, and only really grows after saving and rebooting.

:::

# 5. IPv6 on the sessions (optional)

With no `ipv6` line, a session is IPv4 only. With them, each session gets:

* a WAN /64 by RA (the CPE builds its address on its own, by SLAAC);
* if the CPE asks, a prefix delegated by DHCPv6 for the customer's LAN.

```
prisma# [edit pppoe] ipv6 prefix-pool 2001:db8:100::/40
prisma# [edit pppoe] ipv6 delegated-pool 2001:db8:200::/36 length 56
prisma# [edit pppoe] ipv6 dns 2001:db8::53
```

| Line | What it hands out |
|------|-------------------|
| `ipv6 prefix-pool` | Each session's WAN /64, when RADIUS sends no `Framed-IPv6-Prefix` |
| `ipv6 delegated-pool ... length 56` | A /56 for each customer's LAN, when RADIUS sends no `Delegated-IPv6-Prefix` |
| `ipv6 dns` | IPv6 resolvers, in the RA and in DHCPv6 |

If your RADIUS hands out everyone's prefixes, `ipv6 enable` turns IPv6 on with no pool at all.


:::info
The subscriber's IPv6 is **routed**, it does not go through the CGNAT. The prefixes of both pools must be reachable from the internet, announced by this box or another one, like any network of yours.

:::

# Next step

[PPPoE 4: bandwidth plan, Disconnect and CoA](/s/wiki-en/doc/pppoe-4-bandwidth-plan-disconnect-and-coa-iCgRRhnwNr)
