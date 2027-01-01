# Pair: identical pools and VRRP on both ports

This page covers the pair's first two steps: making the pools identical on both boxes and declaring the virtual routers on the inside and outside ports.

# 1. The same pools on both boxes

Configure the CGNAT pools **exactly the same** on both boxes in these fields:

* inside and outside prefixes (typed or coming from a `prefix-list`);
* `block-size`, `ports`, `policy`, `mode`, `reserve` and the VRFs;
* on a NAT64 pool, also `subscriber-length` and `nat64-prefix`.

These are the fields that decide where each subscriber lands.


:::warning
**Two boxes that disagree on these fields fail silently.** The switchover puts subscribers in blocks the other never used, and neither box logs anything abnormal.

:::

What does not touch the mapping can differ without trouble: timeouts, ALGs, TCP clamping, bypass lists, session and rate limits, port forwards, `block-stride`, the utilization alarm.

How to configure each field is in [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y).

# 2. `vrrp` on the inside and outside ports

On each port the neighbours use as a gateway, declare a virtual router (RFC 5798). Give it a service address that **neither box** has as its own address. Each box keeps its own address on the port; the service address is what moves.

**On box A:** a higher priority, and each port tracking (`track`) the other.

```
configure
 interface enp1s0
  ipv4 address 100.64.3.252/22
  vrrp 1 address 100.64.3.254
  vrrp 1 priority 200
  vrrp 1 track enp2s0 decrement 150
  exit
 interface enp2s0
  ipv4 address 198.51.100.2/29
  vrrp 2 address 198.51.100.1
  vrrp 2 priority 200
  vrrp 2 track enp1s0 decrement 150
  exit
```

**On box B:** the **same virtual router numbers and the same service addresses**, with each port's own address and a **different** priority. The default, 100, will do.

```
configure
 interface enp1s0
  ipv4 address 100.64.3.253/22
  vrrp 1 address 100.64.3.254
  vrrp 1 track enp2s0 decrement 150
  exit
 interface enp2s0
  ipv4 address 198.51.100.3/29
  vrrp 2 address 198.51.100.1
  vrrp 2 track enp1s0 decrement 150
  exit
```

| Line | Range | What it does for you |
|------|-------|----------------------|
| `vrrp <id> address <A.B.C.D>` | id from 1 to 255 | the address the subscribers (or the upstream) use as gateway. It answers ARP with the virtual MAC `00:00:5e:00:01:<id>`, which moves between boxes along with it |
| `vrrp <id> priority <n>` | 1 to 254, default 100 | who holds the service: the highest wins |
| `vrrp <id> track <interface> decrement <n>` | 1 to 254 | if the tracked interface goes down, the box advertises its priority minus `n`. With 200 and `decrement 150`, box A drops to 50 and loses to B's 100 |

# Three VRRP rules

* **Without** `**track**`**, the pair survives a dead box but not a deaf one.** A box that lost the upstream and is still alive would keep the inside address, receiving the subscribers with nowhere to send them.
* **Use different priorities.** Equal priorities work, but the addressing decides, not you: the RFC breaks the tie by the highest address.
* **The advertisement interval is not configurable.** It is the RFC default, one second, and it must be the same on both boxes. The takeover takes about three and a half seconds.

# NAT64 pool in the pair: the IPv6 gateway

A [NAT64 pool](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV) in the pair needs the IPv6 gateway too. An IPv6 address in `vrrp <id> address` builds, beside the IPv4 router, the IPv6 virtual router of the same id, with the same priority, the same `track` and the same `preempt`.

* The first IPv6 address has to be a link-local (for example `vrrp 1 address fe80::1`, before the global one). `commit check` refuses an IPv6 router without it.
* That link-local is what the IPv6 subscribers, or the BNG in front of them, point their gateway at.
* Its virtual MAC is `00:00:5e:00:02:<id>`.
* `track` is per family: an IPv4 router tracking an interface with no IPv4 address never sees it up, and `commit check` warns, naming the interface.


:::info
**The virtual address does not answer ping.** The box does not turn on *accept* mode, and RFC 5798 says not to answer ICMP in that case. Forwarding **through** it works normally. Your monitoring should ping each box's own address, which is what tells you whether it is alive.

:::

# Next step

[Pair: commit, save and the peer.conf copy](/s/wiki-en/doc/pair-commit-save-and-the-peerconf-copy-Y6y4jcBgH9)
