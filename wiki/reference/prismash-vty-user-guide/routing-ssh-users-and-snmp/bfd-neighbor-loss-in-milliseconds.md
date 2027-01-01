# BFD: neighbor loss in milliseconds

This page shows how to configure **BFD**, which detects in milliseconds a neighbor that stopped answering. Use it on BGP neighbors and static routes where a link can stay up while the other side has gone silent.


:::info
**In short:** you create a `profile` with the timers in the `bfd` block, and the protocol asks for the session: `neighbor ... bfd profile <name>` in BGP, `bfd profile <name>` after the next hop on a static route. With 100 ms and multiplier 3, the loss is seen in 300 ms.

:::

# The problem

BGP only notices the neighbor died when the hold time runs out — 90 seconds by default. A static route never notices: it keeps pointing at a next hop that stopped forwarding.

The case that matters is the neighbor that **stops answering with the link still up** — a switch in the middle that lost the VLAN, a hung card. Then no interface goes down to warn anyone. BFD exchanges small packets with the neighbor at millisecond intervals and brings the session down when they stop arriving.

# Full example

```
configure
 bfd
  profile rapido
   receive-interval 100
   transmit-interval 100
   detect-multiplier 3
  exit
  peer 10.0.0.2 interface enp1s0
   profile rapido
  exit
 exit
 router bgp 65000
  neighbor 10.0.0.2 bfd profile rapido
 exit
 router static
  203.0.113.0/24 next-hop 10.0.0.2 bfd profile rapido
 exit
 commit
```


1. `profile rapido` creates a set of timers: 100 ms to receive and send, down after 3 lost packets.
2. `peer 10.0.0.2 interface enp1s0` creates the session with the neighbor and uses the profile.
3. In BGP, `neighbor 10.0.0.2 bfd profile rapido` makes the BGP neighbor go down together with BFD.
4. On the static route, `bfd profile rapido` makes the route leave the table when BFD goes down.

**What was measured.** With 100 ms and multiplier 3, the session goes down after 300 ms without a packet. In the lab, with the neighbor silent and the link up: BFD saw the loss in 252 ms, the static route left the forwarding table in 252 ms and the BGP-learned route in 325 ms — with the BGP hold time at 30 seconds. Without BFD, neither of them left in 12 seconds.

# The commands

Inside `bfd`:

| Command | What it does |
|---------|--------------|
| `peer <address> [multihop] [local-address <address>] [interface <interface>] [vrf <name>]` | a session with a neighbor; enters its block |
| `profile <name>` | a named set of timers, which sessions and protocols use; enters its block |
| `exit`  | leaves the block |

Inside a `peer` or a `profile`:

| Command | What it does |
|---------|--------------|
| `detect-multiplier <2-255>` | how many lost packets until the session goes down (default 3) |
| `receive-interval <10-4294967>` | the slowest interval at which this box wants to receive, in ms (default 300) |
| `transmit-interval <10-4294967>` | the fastest interval at which this box sends, in ms (default 300) |
| `echo-mode` | sends echo packets the neighbor returns; IPv4 only, unless the neighbor is also FRR |
| `echo receive-interval` and `echo transmit-interval` | the echo intervals, in ms (default 50) |
| `passive-mode` | waits for the neighbor to speak first |
| `minimum-ttl <1-254>` | multihop only: the lowest TTL accepted (default 254) |
| `shutdown` | holds the session down, keeping the configuration |
| `profile <name>` | only inside a `peer`: the session uses that profile's timers; whatever is configured on the session itself takes precedence |

The same `profile <name>` means two things: at the `bfd` level it **creates** the profile; inside a `peer` it **uses** the profile. The prompt shows where you are.

# Who asks for the session

The protocol is what asks for the session:

* in BGP, `neighbor <address> bfd [profile <name>]` ([BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44));
* on a static route, `bfd` after the next hop;
* in OSPF, OSPFv3 and IS-IS, on the interface, with or without a profile: `ip ospf bfd`, `ip ospf bfd profile <name>` (and `ipv6 ospf6 bfd ...`, `isis bfd ...`). The box writes the `bfd` line on its own before the profile line, because FRR refuses the profile without it.

A `peer` in the `bfd` block serves to give the session its own timers, and to make it exist even with no protocol asking for it.

# API and SNMP

* Sessions are exposed through the API, field by field and with a notification on every state change.
* They are also exposed through SNMP, in the BFD-STD-MIB (RFC 7331), which the box's own agent answers. A session that goes down or comes back raises the MIB's own `bfdSessDown` and `bfdSessUp` notifications (since 0.152.3), for each configured `snmp trap-host`; see [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT).
* BFD configuration is also read and written field by field through the API: the sessions and profiles of the `bfd` block, a BGP neighbor's BFD profile and a static route's BFD. A session is identified by address, multihop, local address, interface and VRF, the way FRR identifies it. Removing a session, a profile or the whole block removes everything inside them.


:::warning
**On a box upgraded by a patch release, BFD only works after the reboot.** The sessions are run by `bfdd`, and it is started by the routing container when that container comes up on the new version — which, in a patch upgrade, happens at the next reboot. Until then `commit` refuses any configuration with `bfd`, saying that `bfdd` is not running and that the reboot starts it. This is on purpose: without `bfdd`, BGP and the static route accept the word `bfd` and no session is created — the neighbor would be watched by nobody.

:::

# How to know it worked

* `show bfd peers` — two lines per session: where it runs (single hop or multihop, the interface, the source, the profile, and whether a protocol asked for it), and then the state, for how long, the interval, how soon it goes down, the diagnostic when there is one and how many times it went down.
* `show bfd peer <address>` — each session with that neighbor in detail: this box's timers and the neighbor's, the detection time, echo, the packets in and out, and how many times it came up and went down.

# Next step

* [See the route table and the daemons](/s/wiki-en/doc/see-the-route-table-and-the-daemons-UgHRP7sBZd)
