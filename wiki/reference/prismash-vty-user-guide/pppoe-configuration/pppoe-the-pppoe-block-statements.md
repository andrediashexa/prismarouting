# PPPoE: the pppoe block statements

This page lists everything the `pppoe` block accepts: where the box answers, which addresses it hands out, how it authenticates and the default plan. Use it as a reference when you build or adjust the BNG.


:::info
**In short:** `interface` and `gateway` are mandatory. The rest has defaults. The RADIUS servers are **not** here: they are in `aaa` > `radius`.

:::

# An annotated example

```
prisma# [edit] pppoe
prisma# [edit pppoe] interface enp2s0
prisma# [edit pppoe] gateway 100.64.0.1
prisma# [edit pppoe] address-pool 100.64.0.10-100.64.3.250
prisma# [edit pppoe] dns 8.8.8.8
prisma# [edit pppoe] exit
```

Here the box answers on `enp2s0`, is `100.64.0.1` in each session, hands out addresses from `100.64.0.10` to `100.64.3.250` to those RADIUS sends none, and passes `8.8.8.8` as DNS. With nothing else, it offers PAP, CHAP and MS-CHAPv2, accepts up to 16,000 sessions and uses MTU 1492.


:::warning
Every change in this block restarts the PPPoE control plane: **all sessions drop** and the CPEs dial again.

:::

# Where to answer and which address to hand out

| Statement | What it does |
|-----------|--------------|
| `interface <name>` | An access interface: the card, or a sub-interface of it with **one** VLAN tag (`vlan <id>` in the sub-interface block). There can be several, all on the same card. |
| `gateway <address>` | The box's address in each session (the IPCP local address; IPCP is the part of PPP that negotiates IPv4). Mandatory. |
| `address-pool <prefix>` or `<first>-<last>` | Addresses for those to whom RADIUS does not send `Framed-IP-Address`. Up to 16. |
| `dns <address>` | A resolver handed to the CPE. Up to 2. |

Each session's address comes from RADIUS (`Framed-IP-Address`) when it sends one, and from `address-pool` when it does not.


:::warning
**The session's address must be covered by a CGNAT pool.** For the CGNAT to translate the sessions, the addresses they receive must be in a pool's `prefix-inside` (a pool with no `vrf`, or with `vrf 0`), like those of any subscriber. A session whose address no pool covers connects and has everything it sends dropped.

`commit` checks each `address-pool` against the pools; it cannot see the `Framed-IP-Address` values. Public addresses meant to leave untranslated go in a `deny` of the pool's `prefix-list-inside`.

:::

# Authentication and session limits

| Statement | What it does |
|-----------|--------------|
| `authentication pap chap mschap-v2` | The password methods offered to the CPE. All three if omitted. |
| `local-user <name> password <password>` | A local user, for a lab without RADIUS. |
| `ac-name <name>` | The concentrator name in the PADO (the box's answer to a CPE looking for a concentrator). `prisma-routing` if omitted. |
| `session-limit <n>` | At most this many sessions. 16,000 if omitted. See below. |
| `mtu <576-1500>` | PPP MTU and MRU, the largest packet that passes in the session. 1492 if omitted. |
| `tcp-mss <536-1460>` | Clamps the TCP MSS (the largest piece of data per packet) on each session. On the session's IPv6, 20 bytes lower. |

**About** `**session-limit**`**.** Each session is an interface in the dataplane, and the statistics segment is sized for this number at boot, from the saved configuration. That is why:

* `commit` refuses more than 100,000 (the measured maximum) and more than the box's RAM lets the segment hold;
* until the next reboot, the box accepts only what the segment in use holds, and `show pppoe summary` says so.

# Default bandwidth plan

| Statement | What it does |
|-----------|--------------|
| `rate-limit default <download>/<upload>` | The bandwidth limit of a session for which RADIUS sent none, in kbit/s or with K, M or G (`20M/10M`). Without it, that session has no limit. |
| `rate-limit download shaper` or `policer` | How the download limit is enforced: by a queue (shaper, the default) or by dropping (policer). |
| `rate-limit upload shaper` or `policer` | The same for the upload. Policer if omitted. |

The difference between queue and drop is in [PPPoE: queue or drop (shaper and policer)](/s/wiki-en/doc/pppoe-queue-or-drop-shaper-and-policer-KIojrQUB53).

# IPv6

| Statement | What it does |
|-----------|--------------|
| `ipv6 prefix-pool <prefix>` | Turns on IPv6 on the sessions. Each session receives a /64 from this prefix as WAN, announced by RA (SLAAC: the CPE builds its own address). From /16 to /64. Up to 16. |
| `ipv6 delegated-pool <prefix> length <n>` | A `/n` prefix from this one for each session, delegated by DHCPv6 (prefix delegation) to the customer's LAN. Up to 16. |
| `ipv6 dns <address>` | An IPv6 resolver handed to the CPE, in the RA and in DHCPv6. Up to 2. |
| `ipv6 enable` | Turns on IPv6 without a pool: the prefixes come only from RADIUS. |

How the sessions use these prefixes is in [PPPoE: IPv6 on the sessions](/s/wiki-en/doc/pppoe-ipv6-on-the-sessions-G6tvbgYEyB).

# Undoing

* `no <statement>` undoes each one.
* `no pppoe`, at the top of configuration mode, removes the whole block and turns off the PPPoE control plane at `commit`.

# RADIUS moved

RADIUS is no longer inside `pppoe`: it is in `aaa` > `radius`. Typing `radius ...` inside `pppoe` is refused, and the box gives the new location.

A box that came from 0.154.0 with `radius server ...` in the `pppoe` block needs nothing. When it loads the saved configuration, each of those lines becomes its equivalent in `aaa` > `radius`, with the same secret and in the same order (the first server gets `priority 1`). The box warns line by line and rewrites the file.

# See also

* [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I) — the overview
* [PPPoE: RADIUS servers (aaa > radius)](/s/wiki-en/doc/pppoe-radius-servers-aaa-radius-ciijuQZr3S) — who authenticates the sessions
* [PPPoE: what commit refuses](/s/wiki-en/doc/pppoe-what-commit-refuses-8P6XaeGxhP) — what the box does not accept in this block
