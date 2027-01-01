# PPPoE: IPv6 on the sessions

This page explains how to turn on IPv6 on the PPPoE sessions and where the two prefixes each subscriber receives come from.


:::info
**In short:** each session receives a /64 for the WAN (by RA) and a delegated prefix for the customer's LAN (by DHCPv6). Both come from RADIUS, when it sends them, or from the box's pools. IPv6 is routed; it does not go through the CGNAT.

:::

# An annotated example

```
prisma# [edit pppoe] ipv6 prefix-pool 2001:db8:100::/40
prisma# [edit pppoe] ipv6 delegated-pool 2001:db8:200::/36 length 56
prisma# [edit pppoe] ipv6 dns 2001:4860:4860::8888
```


1. `ipv6 prefix-pool`: each session receives a /64 from `2001:db8:100::/40` as WAN.
2. `ipv6 delegated-pool ... length 56`: each session receives a /56 from `2001:db8:200::/36` for the LAN.
3. `ipv6 dns`: the resolver handed to the CPE.

# The two prefixes

Without any `ipv6` statement, the session stays IPv4 only: a CPE that asks for IPv6 is refused. With them, each session negotiates IPv6CP (the part of PPP that turns on IPv6) and receives two prefixes:

| Prefix | What for | How it reaches the CPE | Where it comes from |
|--------|----------|------------------------|---------------------|
| **WAN**, a /64 | The CPE's own address | Router Advertisement: the CPE builds its own address in it (SLAAC) | RADIUS's `Framed-IPv6-Prefix`, when it sends one; otherwise `ipv6 prefix-pool` |
| **Delegated** | The customer's LAN | DHCPv6, when the CPE asks (prefix delegation) | RADIUS's `Delegated-IPv6-Prefix`, when it sends one; otherwise `ipv6 delegated-pool` |

The statements are in [PPPoE: the pppoe block statements](/s/wiki-en/doc/pppoe-the-pppoe-block-statements-LgACn5EJNQ). With `ipv6 enable`, without a pool, the prefixes come only from RADIUS.

# How IPv6 traffic flows

* The box is `fe80::1` on every session: it is the CPE's default router.
* Both prefixes are routed in the dataplane to the session. The subscriber's IPv6 traffic is routed, not translated by the CGNAT.
* The session's bandwidth limit applies to IPv6 too, in the same bucket as IPv4: a 20 Mbit/s plan is 20 Mbit/s adding both.
* The `pppoe` block's `tcp-mss` applies on IPv6 with 20 bytes less.

# What RADIUS receives

* In the Accounting-Start: `Framed-IPv6-Prefix` and `Framed-Interface-Id`.
* In an interim update, sent at the moment the prefix is delegated: `Delegated-IPv6-Prefix`.

# How to know it worked

In `show pppoe sessions`, a session with IPv6 has below it an `ipv6` line with the WAN prefix and a `delegated` line with the delegated prefix.

# See also

* [PPPoE: bandwidth limit, IPv6 and CoA](/s/wiki-en/doc/pppoe-bandwidth-limit-ipv6-and-coa-JFKx1cDeRQ) — the page that brings this subject together
* [PPPoE: who had this address (session history)](/s/wiki-en/doc/pppoe-who-had-this-address-session-history-sQcAZqftyu) — the history also answers by IPv6 address
