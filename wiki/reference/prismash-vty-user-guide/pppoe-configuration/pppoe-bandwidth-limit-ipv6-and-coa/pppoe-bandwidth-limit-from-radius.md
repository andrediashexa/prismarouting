# PPPoE: bandwidth limit from RADIUS

This page says how your RADIUS tells the box each subscriber's bandwidth plan and how the box enforces it. It is for those who register the plans in RADIUS or in the management system (IXC and others).


:::info
**In short:** send `Prisma-Rate-Limit-Down` and `Prisma-Rate-Limit-Up`, in kbit/s, in the Access-Accept. The box also understands `Cisco-AVPair`. The dictionary to install on RADIUS comes from `show aaa radius dictionary`.

:::

# Prisma's attributes

Each session's limit comes from RADIUS, in the Access-Accept, in two of Prisma's own attributes (vendor 67033, the product's IANA number):

| Attribute | Number | Type | What it is |
|-----------|--------|------|------------|
| `Prisma-Rate-Limit-Down` | 1      | integer | Download (from the box to the subscriber), in kbit/s |
| `Prisma-Rate-Limit-Up` | 2      | integer | Upload (from the subscriber to the box), in kbit/s |

* `20000` is 20 Mbit/s.
* 0, or the attribute absent, is no limit in that direction.
* The maximum is 10 Gbit/s.

# Installing the dictionary on RADIUS

The **dictionary** is the file that teaches the RADIUS server the name and number of the attributes. It comes from the box itself:

```
prisma> show aaa radius dictionary
```

* **On FreeRADIUS:** save what this command prints as `/usr/share/freeradius/dictionary.prisma` and add `$INCLUDE /usr/share/freeradius/dictionary.prisma` to the file `/etc/freeradius/3.0/dictionary`.
* **On IXC or another system:** register vendor 67033 and the two attributes in the table.

# `Cisco-AVPair`

`Cisco-AVPair` is also read, when the packet carries no Prisma attribute. If it carries both, Prisma's wins.

| `Cisco-AVPair` | What it limits |
|--------------|----------------|
| `lcp:interface-config=rate-limit output <bps> <burst> <burst-max> conform-action transmit exceed-action drop` | The download, in bits per second |
| `lcp:interface-config=rate-limit input <bps> ...` (the same format) | The upload: `input` is what the box receives from the subscriber |
| `lcp:interface-config#1=...` | The same, in numbered form |
| `ip:sub-qos-policy-out=<name>` or `subscriber:sub-qos-policy-out=<name>` | The download of the `rate-profile` with that name |
| `ip:sub-qos-policy-in=<name>` or `subscriber:sub-qos-policy-in=<name>` | The upload of the `rate-profile` with that name |

## Named plans: `rate-profile`

A `sub-qos-policy` policy carries only a name. The rate it means is configured on the box, in `aaa` > `radius`:

```
prisma# [edit aaa / radius] rate-profile PLANO_100M down 100M up 50M
```

## What invalidates `Cisco-AVPair`

* A rate `Cisco-AVPair` outside these formats (a `rate-limit` with `access-group`, without the actions, a rate with a suffix) makes **none** of the packet's Cisco rates apply. The box logs the reason: half a plan is not a plan.
* A name without a `rate-profile` leaves that direction unlimited, also logged.
* `Mikrotik-Rate-Limit` is not read.

# How the box enforces the limit

* **Upload:** by a **policer** in the dataplane, on the session's own interface. A policer is a limiter that drops whatever exceeds the limit.
* **Download:** by default, by a **queue** (the shaper, see [PPPoE: queue or drop (shaper and policer)](/s/wiki-en/doc/pppoe-queue-or-drop-shaper-and-policer-KIojrQUB53)). With `rate-limit download policer`, also by a policer.
* **No limit from RADIUS:** the session gets the `rate-limit default` of the `pppoe` block, if any.

## The accepted burst

The **burst** is how much the policer lets through at once above the rate (its "bucket"). It is half a second of the rate, never less than 15,000 bytes, whether the rate comes from the Prisma attributes or from `Cisco-AVPair`. The `Cisco-AVPair` burst numbers are checked and not used.

Why half a second: it is what lets **one** TCP connection, such as a speed test's, reach the plan.

* With a tenth of a second (0.155.1), it reached half (25 Mbit/s on a 50 plan), even though UDP passed exactly.
* Up to 0.155.0, the bucket was eight times larger, and a short test measured 7% to 90% above the plan.

# See also

* [PPPoE: bandwidth limit, IPv6 and CoA](/s/wiki-en/doc/pppoe-bandwidth-limit-ipv6-and-coa-JFKx1cDeRQ) — the page that brings this subject together
* [PPPoE: Disconnect and CoA](/s/wiki-en/doc/pppoe-disconnect-and-coa-aJqyhJ0p1h) — changing the plan with the session up
