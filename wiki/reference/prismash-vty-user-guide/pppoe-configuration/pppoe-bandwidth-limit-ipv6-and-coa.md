# PPPoE: bandwidth limit, IPv6 and CoA

The per-subscriber bandwidth limit, IPv6, and Disconnect and CoA. This page is part of [PPPoE configuration](/s/wiki/doc/pppoe-configuration-XpY0C0K81I).

## Per-subscriber bandwidth limit

Each session's limit comes from RADIUS, in the Access-Accept, in two of Prisma's own attributes (vendor 67033, the product's IANA number):

| Attribute | Number | Type | What it is |
|-----------|--------|------|------------|
| `Prisma-Rate-Limit-Down` | 1      | integer | download (from the box to the subscriber), in kbit/s |
| `Prisma-Rate-Limit-Up` | 2      | integer | upload (from the subscriber to the box), in kbit/s |

0, or the attribute absent, is no limit in that direction. `20000` is 20 Mbit/s. The maximum is 10 Gbit/s.

`Cisco-AVPair` is also read, when the packet carries no Prisma attribute (if it carries both, Prisma's wins):

| `Cisco-AVPair` | What it limits |
|--------------|----------------|
| `lcp:interface-config=rate-limit output <bps> <burst> <burst-max> conform-action transmit exceed-action drop` | the download, in bits per second |
| `lcp:interface-config=rate-limit input <bps> ...` (the same format) | the upload: `input` is what the box receives from the subscriber |
| `lcp:interface-config#1=...` | the same, in numbered form |
| `ip:sub-qos-policy-out=<name>` or `subscriber:sub-qos-policy-out=<name>` | the download of the `rate-profile` with that name |
| `ip:sub-qos-policy-in=<name>` or `subscriber:sub-qos-policy-in=<name>` | the upload of the `rate-profile` with that name |

A policy carries only a name; the rate it means is configured on the box, in `aaa` > `radius`:

```
prisma# [edit aaa / radius] rate-profile PLANO_100M down 100M up 50M
```

A rate `Cisco-AVPair` outside these formats (a `rate-limit` with `access-group`, without the actions, a rate with a suffix) makes **none** of the packet's Cisco rates apply, and the box logs the reason: half a plan is not a plan. A name without a `rate-profile` leaves that direction unlimited, also logged. `Mikrotik-Rate-Limit` is not read.

The dictionary to install on your RADIUS server comes from the box itself:

```
prisma> show aaa radius dictionary
```

On FreeRADIUS, save what this command prints as `/usr/share/freeradius/dictionary.prisma` and add `$INCLUDE /usr/share/freeradius/dictionary.prisma` to the file `/etc/freeradius/3.0/dictionary`. On IXC or another system, register vendor 67033 and the two attributes in the table.

The upload is enforced by a policer in the dataplane, on the session's own interface: what exceeds the limit is dropped. The download, by default, by a queue (the next section); with `rate-limit download policer`, also by a policer. The accepted burst (the policer bucket) is half a second of the rate, never less than 15,000 bytes, whether the rate comes from the Prisma attributes or from `Cisco-AVPair`: the `Cisco-AVPair` burst numbers are checked and not used. Half a second is what lets **one** TCP connection, such as a speed test's, reach the plan: with a tenth of a second (0.155.1) it reached half (25 Mbit/s on a 50 plan), even though UDP passed exactly. Up to 0.155.0 the bucket was eight times larger, and a short test measured 7% to 90% above the plan. A session without a RADIUS limit gets the `rate-limit default` of the `pppoe` block, if any.

### Queue or drop: shaper and policer

By default, each session's **download** goes through a queue of its own in the dataplane (the shaper): what arrives above the plan waits in the queue and leaves at the plan's pace, instead of being dropped. The queue holds up to 100 ms of the plan (25,000 bytes on a 2 Mbit/s plan, 250,000 on a 20 Mbit/s one). So that a TCP download does not keep it full, the box drops a packet now and then while the wait exceeds 15 ms (CoDel). The **upload** stays on a policer: what exceeds the plan is dropped.

Measured on a 20 Mbit/s plan, the shaper against the policer:

|     | shaper | policer |
|-----|--------|---------|
| one TCP connection | 19\.3 Mbit/s, 17 retransmissions | 19\.7 Mbit/s, 823 retransmissions |
| ping during that connection | 25 ms  | 12 ms   |
| four connections sharing the plan | evenly (Jain 0.994) | unevenly (Jain 0.832) |
| UDP at 40 Mbit/s | the plan gets through, 19.6 | the plan gets through, 20.3 |
| ping during that UDP | up to 104 ms: the queue full | 12 ms   |

The shaper measures the plan in IP bytes, without the PPPoE and Ethernet headers, so a TCP speed test reads a little below 20 (the maximum is 19.47). A subscriber sending UDP above the plan non-stop waits, in their own traffic, up to the size of the queue; the other subscribers' traffic is not affected.

To go back to the policer on the download:

```
prisma# [edit pppoe] rate-limit download policer
```

`no rate-limit download` goes back to the default. The switch, in either direction, restarts the PPPoE control plane: all sessions drop and dial again, already with the new choice. `show pppoe summary` says what enforces each direction.

An NMS follows the queues over SNMP, in `prBngShaper`: what enforces each direction, the queues now and the packets that passed, waited and were dropped, summed over the whole box (see [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT)).

When upgrading a box that already has PPPoE, the control plane's files are rewritten at the next load of the configuration. At that moment the sessions dial again, once, and the download moves to the shaper.

## IPv6

Without any `ipv6` statement, the session stays IPv4 only, as before: a CPE that asks for IPv6 is refused. With them, each session negotiates IPv6CP and receives two prefixes:

* **the WAN one**, a /64, announced by Router Advertisement: the CPE builds its own address in it (SLAAC). It comes from RADIUS's `Framed-IPv6-Prefix` when it sends one, and from `ipv6 prefix-pool` when it does not;
* **the delegated one**, for the customer's LAN, handed out by DHCPv6 when the CPE asks (prefix delegation). It comes from RADIUS's `Delegated-IPv6-Prefix` when it sends one, and from `ipv6 delegated-pool` when it does not.

```
prisma# [edit pppoe] ipv6 prefix-pool 2001:db8:100::/40
prisma# [edit pppoe] ipv6 delegated-pool 2001:db8:200::/36 length 56
prisma# [edit pppoe] ipv6 dns 2001:4860:4860::8888
```

The box is `fe80::1` on every session; it is the CPE's default router. Both prefixes are routed in the dataplane to the session: the subscriber's IPv6 traffic is routed, not translated by the CGNAT. The session's bandwidth limit applies to IPv6 too, in the same bucket as IPv4: a 20 Mbit/s plan is 20 Mbit/s adding both.

RADIUS receives in accounting the `Framed-IPv6-Prefix` and the `Framed-Interface-Id` already in the Accounting-Start, and the `Delegated-IPv6-Prefix` in an interim update sent at the moment the prefix is delegated.

## Disconnect and CoA

With `dynamic-authorization`, your RADIUS (or IXC) can, without the subscriber dialing again:

* **drop a session** with a Disconnect-Request, identifying it by `User-Name` or by `Acct-Session-Id`. The box answers Disconnect-ACK, the session drops and the Stop goes out with `Acct-Terminate-Cause = Admin-Reset`;
* **change the bandwidth limit** with a CoA-Request with `Prisma-Rate-Limit-Down` and/or `-Up`, or with a rate `Cisco-AVPair`: it takes effect immediately, on the live session. An absent direction stays as it was; 0 removes the limit in that direction;
* **give the session a deadline** with `Session-Timeout` in a CoA-Request: it drops when it expires.

A CoA-Request with an attribute the box does not apply (a `Mikrotik-Rate-Limit`, a `Filter-Id`), a rate above 10 Gbit/s, a malformed rate `Cisco-AVPair` or a `sub-qos-policy` without `rate-profile` is refused in full with CoA-NAK, and nothing changes. A request from an address that is not a `client`, or with the wrong secret, gets no answer at all.

Each session's address comes from RADIUS (`Framed-IP-Address`) when it sends one, and from `address-pool` when it does not. For the CGNAT to translate the sessions, the addresses they receive must be in a pool's `prefix-inside` (a pool with no `vrf`, or `vrf 0`), like those of any subscriber; a session whose address no pool covers gets connected and has everything it sends dropped. `commit` checks each `address-pool` against the pools; `Framed-IP-Address` values it cannot see. Public addresses meant to leave untranslated go in a `deny` of the pool's `prefix-list-inside`.

`commit check` refuses everything in the table below too, before anything is applied.

# See also

* [PPPoE configuration](/s/wiki/doc/pppoe-configuration-XpY0C0K81I) — the page that brings this subject together
