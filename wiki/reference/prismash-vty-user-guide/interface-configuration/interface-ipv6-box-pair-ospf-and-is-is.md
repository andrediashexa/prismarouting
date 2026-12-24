# Interface: IPv6, box pair, OSPF and IS-IS

IPv6 router advertisement, PREF64, the address that moves from one box to the other, and OSPF and IS-IS on the interface. This page is part of [Interface configuration](/s/wiki/doc/interface-configuration-1Pq7NRieCn).

## IPv6 router advertisement

An interface with an IPv6 address does **not advertise** this box as a router. That is the default, and it is deliberate: on a subscriber-facing port, advertising would be a second gateway for everyone who receives a prefix via DHCPv6-PD, next to the router the subscriber already uses.

On the ports where advertising makes sense — an uplink, a transit, a port facing other routers — turn it on by exception:

```
interface enp3s0
 no ipv6 nd suppress-ra
 exit
```

When on, the advertisement goes out every 200 seconds with a 600-second lifetime, plus three initial advertisements right after it is turned on. `show running-config` shows the line only on the interfaces where it was written, because on the others it is the default.


:::info
`ipv6 nd suppress-ra` is also accepted. It changes nothing — it states out loud what already applies — and serves to leave the intent written in the configuration, or to undo the exception on an interface where it was turned on.

:::

## The NAT64 prefix in the advertisements (PREF64, 464XLAT)

On an IPv6-only access served by a NAT64 pool, the subscriber still has programs that only speak IPv4: a game, a VPN client, an app that opens a connection to an IPv4 address written out in full. 464XLAT (RFC 6877) solves this with a **CLAT** on the subscriber's side — on their router or on their phone —, which translates that IPv4 into IPv6 addressed to the NAT64 prefix, and this box's NAT64 pool translates it back. For that the CLAT needs to know **which** prefix it is, and on a network with more than one pool, or with a prefix other than `64:ff9b::/96`, it has no way to guess.

The box tells it, in the router advertisements themselves — the RFC 8781 PREF64 option —, on the subscriber-facing interface:

```
interface enp4s0
 no ipv6 nd suppress-ra
 ipv6 nd nat64 64:ff9b:1::/48
 exit
```

The prefix is the `nat64-prefix` of a NAT64 pool on this box (see [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y)). Without a prefix, `ipv6 nd nat64` advertises `64:ff9b::/96`; the line can repeat, one prefix on each. The accepted lengths are those of RFC 6052: `/32`, `/40`, `/48`, `/56`, `/64` or `/96`.

`commit check` refuses two things, each saying what to do:

* `ipv6 nd nat64` on an interface that **does not advertise** — without `no ipv6 nd suppress-ra` there is no advertisement to carry the prefix;
* a prefix that **no NAT64 pool translates** — a CLAT that learned that prefix would send the subscriber's IPv4 to a destination the box drops. The refusal lists the prefixes this box's pools use.

**Whoever sends this advertisement is FRR, not the dataplane.** VPP's advertisement does not have the PREF64 option; FRR's does, and it goes out the same port. On an interface with `ipv6 nd nat64` the box hands the advertisement to FRR and turns off the dataplane's, so the subscriber hears **one** router only, with the prefix in every advertisement. Removing `ipv6 nd nat64`, the advertisement goes back to the dataplane. You do not need to write anything in FRR: the lines belong to the box, `show running-config` shows them inside the interface block and never in the routing part.


:::info
The CLAT can also learn the prefix by asking a DNS64 resolver for `ipv4only.arpa` (RFC 7050). This box is not the subscriber's resolver: the DNS64 you operate needs to synthesize with **the same** prefix the box advertises, or the two methods disagree.

:::

## A pair of boxes and the address that moves from one to the other

Two boxes, one service address, and the subscriber pointed at it instead of at either of the two. It is RFC 5798 VRRP, and here it runs **on the dataplane interface**, which is where packets arrive:

```
interface enp3s0
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

On the other box, the same with its own address and a lower priority:

```
interface enp3s0
 ipv4 address 100.64.3.251/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 100
 vrrp 1 track enp4s0 decrement 150
 exit
```

**The** `**vrid**` **must be the same on both boxes**, and different from that of any other pair in the same broadcast domain: it is what says which election each advertisement is about, and the virtual MAC comes from it (`00:00:5e:00:01:<vrid>`).

**The virtual MAC is what keeps the subscriber from needing to know anything.** Whoever takes over the address also takes over that MAC and sends a gratuitous ARP. The CPE that had that address in its ARP table keeps sending to the same MAC, and the frame starts arriving at the other box — without anyone clearing a cache anywhere.

`**priority**` **is your statement of who should hold the service.** Higher wins, and the box coming back from maintenance **takes the address back**, because that is what the configuration says. 255 is refused: the RFC reserves that value for the address owner, and a box that shares the address with another is not one.

`**track**` **is the failure nothing else covers.** A box with its uplink pulled stays alive and keeps advertising: it holds the gateway address and reaches nothing. With `track`, its priority drops by the decrement and the peer takes over. Choose the decrement so that the drop takes the priority **below** the other's — 200 with a decrement of 150 becomes 50, against the peer's 100.

**The same** `**vrid**` **serves IPv6** (from version 0.153.1 on). An IPv6 address in the same `vrrp <vrid>` creates the IPv6 virtual router (VRRPv3, RFC 5798) alongside the IPv4 one, with the same priority, the same `track` and the same preempt — so the subscribers' IPv6 gateway changes boxes together with the IPv4 side:

```
interface enp3s0
 ipv6 address 2001:db8:1200:ab00::2/56
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 address fe80::1
 vrrp 1 address 2001:db8:1200:ab00::1
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

The IPv6 router needs **one** link-local address (`fe80::...`), which is the first one it advertises and the gateway the subscribers point to (RFC 5798, section 5.2.9); `commit check` refuses an IPv6 router without it, and a second link-local is refused on the spot. The IPv6 virtual MAC is `00:00:5e:00:02:<vrid>`, and whoever takes over sends an unsolicited Neighbor Advertisement. `show cgnat ha` shows both routers of the same `vrid`, the IPv6 one marked `ipv6`.

**The** `**track**` **applies to the router's family.** The dataplane only considers a tracked interface "up" if it has an address of the router's family. The box enables IPv6 (link-local only, without router advertisement) on the interface an IPv6 router tracks; for the IPv4 router, the tracked interface needs an IPv4 address, and `commit check` warns when it has none — an IPv6-only subscriber side tracked by the uplink's IPv4 router would never be seen as up.

**What is refused as you type:** an address with a mask (`100.64.3.254/22` — the virtual address is one of the addresses of the interface's subnet, not a subnet), priority 255, and an interface tracking itself: a port that went down has already stopped advertising, and what is worth tracking is the **other** side.

**Each side wants its own.** An address that moves on the subscriber side and nothing on the uplink side is a failover the return traffic does not follow: configure a virtual router on each side, with a different `vrid`.

### What the virtual address does not do

**It does not answer ping.** Whoever is not the address owner does not answer ICMP for it, which is the default behavior of RFC 5798 (section 6.4.3) — and is what this box does. Monitoring should ping each box's **own** address, which is what says whether that box is alive; the virtual address only says which of the two holds it. Forwarding **through** it works normally, and that is what it exists for.

**It does not synchronize any session.** Ongoing connections drop on failover, as they do with any NAT. What does not change is the subscriber's public address, because in deterministic mode the mapping is a function of the configuration — the high availability page explains what this preserves and what it does not.

### Seeing each box's role

```
prisma> show cgnat ha
  this box
    mapping fingerprint  e3b0c44298fc1c14
    pools                residencial

  role
    enp3s0 vrrp 1   master, holding the address
      address(es)        100.64.3.254
      virtual mac        00:00:5e:00:01:01
      priority           200
```

When some tracked port is down, the priority line says both things — what is being advertised and what was configured — because a box advertising less than what was configured is a box with a cable out, and not a VRRP problem.

## OSPF and IS-IS on the interface

Routing protocols come onto the port through statements inside the `interface` block itself, which is where FRR keeps them. These go to routing word for word; those in the table at the top of the page are applied by the box in the dataplane.

```
interface enp4s0
 ip ospf area 0
 ip ospf network point-to-point
 ip ospf cost 10
 ip router isis CORE
 isis network point-to-point
 isis metric 100
 exit
```

### OSPF (`ip ospf ...`)

| Command | Argument | What it does |
|---------|----------|--------------|
| `ip ospf area` | `<area>` | runs OSPF on this interface, in this area |
| `ip ospf cost` | `<1-65535>` | the cost of this interface |
| `ip ospf network` | `point-to-point\|broadcast` | `point-to-point` skips the DR election, which is what a transit link wants; `broadcast` is the default on Ethernet |
| `ip ospf hello-interval` | `<1-65535>` | seconds between hellos |
| `ip ospf dead-interval` | `<1-65535>` | seconds until the neighbor is declared down |
| `ip ospf priority` | `<0-255>` | this box's priority in the DR election |
| `ip ospf authentication` | `message-digest\|null` | MD5, or none, overriding the area's |
| `ip ospf authentication-key` | `<key>`  | the plain-text key; never shown back |
| `ip ospf message-digest-key` | `<1-255> md5 <key>` | an MD5 key; never shown back |
| `ip ospf passive` |          | runs OSPF here and sends no hello |
| `ip ospf bfd` |          | follows the adjacency with BFD |
| `ip ospf mtu-ignore` |          | does not compare MTU in the database exchange — the way out when both sides disagree and cannot be made equal |

### OSPFv3 (`ipv6 ospf6 ...`)

| Command | Argument | What it does |
|---------|----------|--------------|
| `ipv6 ospf6 area` | `<area>` | runs OSPFv3 on this interface, in this area — it is the **only** way to put an interface in OSPFv3 |
| `ipv6 ospf6 cost` | `<1-65535>` | the cost of this interface |
| `ipv6 ospf6 network` | `point-to-point\|broadcast` | as in OSPF   |
| `ipv6 ospf6 passive` |          | runs OSPFv3 here and sends no hello |
| `ipv6 ospf6 bfd` |          | follows the adjacency with BFD |
| `ipv6 ospf6 mtu-ignore` |          | does not compare MTU |

`ipv6 ospf6 hello-interval`, `dead-interval` and `priority` are also accepted, in FRR's spelling, but `?` does not offer them: typed at the default value, FRR does not keep them.

### IS-IS

| Command | Argument | What it does |
|---------|----------|--------------|
| `ip router isis` | `<instance>` | runs IS-IS for IPv4 on this interface |
| `ipv6 router isis` | `<instance>` | runs IS-IS for IPv6 on this interface, in whatever topology the instance has |
| `isis circuit-type` | `level-1\|level-2-only\|level-1-2` | which levels this interface takes part in |
| `isis network point-to-point` |          | no DIS election or pseudo-node; configured on one side only, the adjacency does not come up |
| `isis metric` | `<0-16777215> [level-1\|level-2]` | this interface's metric; above 63 requires `metric-style wide` on the instance |
| `isis passive` |          | advertises the interface and sends no hello |
| `isis hello-interval` | `<1-600>` | seconds between hellos |
| `isis hello-multiplier` | `<2-100>` | how many lost hellos until the neighbor drops |
| `isis password` | `clear\|md5 <password>` | this interface's authentication; never shown back |
| `isis bfd` |          | follows the adjacency with BFD |

Keys and passwords appear as `<set, not shown>` in `show this`, `show configuration` and `show running-config`. The saved configuration and the rollback revisions keep the real value, or a rollback could not restore it.

The protocol block (`router ospf`, `router ospf6`, `router isis`) is in [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72).

## The card handed to the dataplane is not one of these

`interface <name>` configures an interface the dataplane **already has**. Which physical card it receives is another decision, one level below, and it lives at the top of configuration mode:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

The difference is practical. On a box that has not yet received any card the dataplane has no interface at all, so there is no `interface <name>` to enter — and `show interface` is empty precisely when you need to choose. That is why the name here is the one **Linux** gives the card, and the one listing the candidates is `?` itself.

| Command | Argument | What it does |
|---------|----------|--------------|
| `interface`, under `system` > `dataplane` | `<card>` | hands this card to the dataplane at its next start |
| `no interface`, at the same level |          | the box stops taking cards: a safe state, reachable over the network |

`commit` stores the choice, recomputes the boot tuning and **does not restart the dataplane** — the handover drops every session on the box, including yours, so the window is yours to choose. A name Linux does not have is refused as you type, with the list of the cards it has; the case, with what the box prints, is in [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).

The card that carries the default route is **not** refused: a new box is configured at the console, and it is the boot tuning that, at the boot that hands over the card, reads the return path through it and refuses the card if it cannot read it.

`system dataplane restart`, in operational mode, is something else: it restarts the dataplane that already exists, without changing cards.

## Card added while the box is running

The dataplane only takes cards through DPDK when it **starts**. For a card added in the hypervisor with the box up, the box does not wait for the next boot, and also does not restart the dataplane on its own: a restart brings down the whole CGNAT, with the port blocks and sessions of every subscriber.

Instead it **attaches the card to the running dataplane through AF_XDP**, which reads the card through the kernel driver. The card forwards right away, and nobody loses a session.

**What the box does on its own**, seconds after the card appears:

* checks whether the boot rule would take that card. The card reserved for management, `PRISMA_DATAPLANE_IF` and the card that has an address or the default route remain Linux's, exactly as at boot;
* attaches the card with the **same name** Linux gave it (`enp5s0`, for example) and with its own MAC.

**What you do** is configure the card like any other: `interface enp5s0`, the address and `no shutdown`. It enters Linux and routing with its own name, like the others. `show interface` warns, below the count, that it is on AF_XDP and what takes it to DPDK.

**Moving the card to DPDK** is your decision, in the window you choose:

```
prisma> system dataplane restart
```

**Run** `**save**` **first.** What comes back after the restart is the **saved** configuration, and the command warns if there is something committed and not saved. It says what it costs and restarts the dataplane. The card comes back through DPDK, with the same name and the same configuration, together with the other data cards. Measured on a VM: forwarding stopped for 18 seconds and came back without loss. A reboot does the same.


:::info
**The cost of AF_XDP is speed, not correctness.** On a virtio card with a single queue, the kernel itself warns that transmit falls back to a slower mode. For a card that is going to carry subscribers in volume, leave it on AF_XDP only until the next window.

:::

# See also

* [Interface configuration](/s/wiki/doc/interface-configuration-1Pq7NRieCn) — the page that brings this subject together
