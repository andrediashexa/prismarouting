# Interface: IPv6 router advertisement and PREF64

This page shows when the box advertises itself as an IPv6 router on a port, and how it tells the subscriber the NAT64 prefix. Use it on uplinks, on ports facing other routers, and on IPv6-only accesses with 464XLAT.


:::info
**In short:** by default the box does **not** advertise. `no ipv6 nd suppress-ra` turns on the advertisement on a port. `ipv6 nd nat64` puts the NAT64 prefix in that advertisement, for the subscriber's CLAT.

:::

# IPv6 router advertisement

A **router advertisement** (RA) is the IPv6 message in which a router tells its neighbors "I am a gateway here".

An interface with an IPv6 address does **not advertise** this box as a router. That is the default, and it is deliberate: on a subscriber-facing port, advertising would be a second gateway for everyone who receives a prefix via DHCPv6-PD, next to the router the subscriber already uses.

On the ports where the advertisement makes sense (an uplink, a transit, a port facing other routers), turn it on as an exception:

```
interface enp3s0
 no ipv6 nd suppress-ra
 exit
```

* When on, the advertisement goes out every 200 seconds, valid for 600 seconds.
* Right after you turn it on, three more initial advertisements go out.
* `show running-config` shows the line only on the interfaces where it was written, because on the others it is the default.


:::info
`ipv6 nd suppress-ra` is also accepted. It changes nothing: it states out loud what already applies. It serves to leave the intent written in the configuration, or to undo the exception on an interface where it was turned on.

:::

# The NAT64 prefix in the advertisements (PREF64, 464XLAT)

**The problem.** On an IPv6-only access served by a NAT64 pool, the subscriber still has programs that only speak IPv4: a game, a VPN client, an app that opens a connection to an IPv4 address written out in full.

**The solution.** 464XLAT (RFC 6877) solves this with a **CLAT** on the subscriber's side, on their router or on their phone. The CLAT translates that IPv4 into IPv6 addressed to the NAT64 prefix, and this box's NAT64 pool translates it back.

**What is missing.** The CLAT needs to know **which** prefix it is. On a network with more than one pool, or with a prefix other than `64:ff9b::/96`, it has no way to guess.

The box tells it, in the router advertisements themselves (the RFC 8781 **PREF64** option), on the subscriber-facing interface:

```
interface enp4s0
 no ipv6 nd suppress-ra
 ipv6 nd nat64 64:ff9b:1::/48
 exit
```

* The prefix is the `nat64-prefix` of a NAT64 pool on this box (see [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y)).
* Without a prefix, `ipv6 nd nat64` advertises `64:ff9b::/96`.
* The line can repeat, one prefix on each.
* The accepted lengths are those of RFC 6052: `/32`, `/40`, `/48`, `/56`, `/64` or `/96`.

## What commit refuses

`commit check` refuses two things, and each refusal says what to do:

* `ipv6 nd nat64` on an interface that **does not advertise**: without `no ipv6 nd suppress-ra` there is no advertisement to carry the prefix;
* a prefix that **no NAT64 pool translates**: a CLAT that learned that prefix would send the subscriber's IPv4 to a destination the box drops. The refusal lists the prefixes this box's pools use.

## Who sends the advertisement

**Whoever sends this advertisement is FRR, not the dataplane.** The advertisement from VPP (the dataplane engine) does not have the PREF64 option. The one from FRR (the routing program) does, and it goes out the same port.

* On an interface with `ipv6 nd nat64`, the box hands the advertisement to FRR and turns off the dataplane's. This way the subscriber hears **one** router only, with the prefix in every advertisement.
* If you remove `ipv6 nd nat64`, the advertisement goes back to the dataplane.
* You do not need to write anything in FRR. The lines belong to the box: `show running-config` shows them inside the interface block, and never in the routing part.


:::info
The CLAT can also learn the prefix by asking a DNS64 resolver for `ipv4only.arpa` (RFC 7050). This box is not the subscriber's resolver: the DNS64 you operate needs to synthesize with **the same** prefix the box advertises, or the two methods disagree.

:::

# See also

* [Interface: IPv6, box pair, OSPF and IS-IS](/s/wiki-en/doc/interface-ipv6-box-pair-ospf-and-is-is-Tu532lp6ew) — the overview of these topics
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — a pool's `nat64-prefix`
