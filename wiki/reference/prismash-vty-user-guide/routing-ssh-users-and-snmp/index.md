# Routing, SSH, users and SNMP

Everything that is not CGNAT: static routes, OSPF and IS-IS, routing policy, the dataplane card, DNS, SSH, accounts and SNMP — each statement with its argument and effect. All of these changes require the **administrator** capability (`prisma-admin` or root).

# Routing (FRR)

```
router static
router bgp <AS>
router ospf [vrf <name>]
router ospf6
router isis <name>
```

Everything that routes lives under `router`: the protocols, and also the routes nobody learns — the static ones. The protocols are FRR's. Inside each block, `?` and TAB offer the statements this VTY models (the tables below); the rest of the FRR syntax is also accepted, and each line is checked by FRR itself the moment it is typed — a line it does not accept is refused at the prompt, with its answer, and nothing is stored. BGP has its own page: [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44).

`router ospf` and `router ospf6` are **separate instances**, not two halves of the same thing: the first carries IPv4, the second carries IPv6, and a box can run both at the same time. They also do not bring the interface in the same way. OSPFv2 accepts `network <prefix> area <area>` inside the block; OSPFv3 has no `network` at all - what puts the interface in the area is `ipv6 ospf6 area <area>` inside the `interface` block:

```
configure
 router ospf6
  ospf6 router-id 10.0.0.1
  exit
 interface enp1s0
  ipv6 ospf6 area 0
  exit
 commit
```

If you type only `router ospf6` and expect it to find the interfaces on its own, the configuration is accepted and no adjacency comes up: the line on the interface is missing.

## What the `router ospf` block offers

| Command | Argument | What it does |
|---------|----------|--------------|
| `ospf router-id` | `<A.B.C.D>` | this box's identifier in OSPF |
| `network` | `<A.B.C.D/M> area <area>` | runs OSPF on the interfaces this prefix covers |
| `area`  | `<area> ...` | settings for an area, in FRR syntax |
| `passive-interface` | `<interface>` | runs OSPF on the interface without sending hellos — which every subscriber-facing port should be. FRR stores this as `ip ospf passive` in the interface block |
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <name>\|policy <policy>]` | announces `0.0.0.0/0`; with `policy`, while a route the policy accepts is present ([Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp)) |
| `export` | `<policy>` | exports into OSPF what a `policy-options` policy accepts; what no term accepts is **not** exported |
| `redistribute connected\|static\|bgp\|isis` | `[metric <n>] [metric-type 1\|2] [route-map <name>]` | injects routes from another source. `bgp` on an edge box is a whole table inside the IGP: give it a route-map |
| `auto-cost reference-bandwidth` | `<1-4294967>` | in Mbit/s. Without it, every link from 100 Mbit/s up costs 1, and on a 10G box there is no path choice |
| `maximum-paths` | `<1-256>` | how many equal-cost paths to install |
| `log-adjacency-changes` | `[detail]` | logs each adjacency change |
| `timers throttle spf` | `<delay> <initial-hold> <max-hold>` | in milliseconds |
| `distance` | `<1-255>` | administrative distance |
| `neighbor` | `<A.B.C.D> [poll-interval <n>] [priority <n>]` | a neighbor on a non-broadcast network |

## What the `router ospf6` block offers

| Command | Argument | What it does |
|---------|----------|--------------|
| `ospf6 router-id` | `<A.B.C.D>` | this box's identifier in OSPFv3; it has the form of an IPv4 address and is not an address |
| `area`  | `<area> ...` | settings for an area |
| `redistribute connected\|static\|bgp\|isis` | `[route-map <name>]` | injects routes from another source |
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <name>]` | announces `::/0` |
| `auto-cost reference-bandwidth` | `<1-4294967>` | as in OSPF   |
| `maximum-paths` | `<1-256>` | how many equal-cost paths to install |
| `log-adjacency-changes` | `[detail]` | logs each adjacency change |
| `timers throttle spf` | `<delay> <initial-hold> <max-hold>` | in milliseconds |
| `distance` | `<1-255>` | administrative distance |

There is no `network` or `export` in OSPFv3: the interface comes in through the `ipv6 ospf6 area` line in its block.

## What the `router isis <name>` block offers

| Command | Argument | What it does |
|---------|----------|--------------|
| `net`   | `<49.xxxx.xxxx.xxxx.xxxx.00>` | this box's NSAP address; without it the instance does not come up |
| `is-type` | `level-1\|level-2-only\|level-1-2` | which levels the box participates in; a provider core usually runs `level-2-only` |
| `metric-style` | `wide\|narrow\|transition` | `narrow` stops at 63 and cannot express a topology from 10G up; `transition` sends both during a migration |
| `topology ipv6-unicast` |          | a separate SPF for IPv6 (RFC 5120) |
| `set-overload-bit` | `[on-startup <0-86400>]` | tells everyone not to transit through this box; see draining below |
| `export` | `<policy>` | exports into IS-IS what a policy accepts; what no term accepts is not exported |
| `redistribute ipv4\|ipv6` | `<source> level-1\|level-2 [metric <n>] [route-map <name>]` | injects routes from another source |
| `default-information originate` | `ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] [route-map <name>\|policy <policy>]` | announces a default route |
| `domain-password` | `[clear\|md5] <password>` | level 2 authentication; never shown back |
| `area-password` | `[clear\|md5] <password>` | level 1 authentication; never shown back |
| `log-adjacency-changes` |          | logs each adjacency change |
| `lsp-mtu` | `<128-4352>` | the largest LSP the box generates; larger than the smallest interface MTU, they do not go out |
| `lsp-gen-interval` | `<1-120>` | seconds between LSP regenerations |
| `spf-interval` | `<1-120>` | seconds between SPF runs |
| `max-lsp-lifetime` | `<350-65535>` | seconds an LSP is valid |

The OSPF and IS-IS statements that go **on the interface** (`ip ospf ...`, `ipv6 ospf6 ...`, `ip router isis`, `isis ...`) are in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn).

`export <policy>` refuses a policy that depends on what only a BGP route carries — community, AS-path, local-preference, prepend, next hop —, instead of silently ignoring it. Policies are written in `policy-options`, described in [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp); `test policy <policy> <prefix>` says what it does with a route before it is applied.

## Static routes: the `router static` block

A static route needs no protocol at all and is the first thing you configure on a new box:

```
configure
 router static
  0.0.0.0/0 next-hop 200.150.0.1
  192.168.0.0/24 next-hop 172.16.0.1 distance 200 tag 100 description link para o POP-2
  2001:db8::/32 next-hop 2001:db8:0:1::1
  exit
 commit
```

Inside the block:

| Command | What it does |
|---------|--------------|
| `<prefix> next-hop <next-hop\|interface\|blackhole\|Null0\|reject>` | a static route |
| `... distance <1-255>` | the administrative distance; without it the routing one applies |
| `... tag <1-4294967295>` | a numeric tag, which a redistribution policy can match |
| `... bfd [multi-hop] [source <address>] [profile <name>]` | the route leaves the table while the BFD session to the next hop is down (see the BFD section, below) |
| `... description <text>` | your own text about the route, up to 63 characters; always goes last |
| `no <prefix> next-hop <next-hop>` | removes the route, with whatever distance, tag and description it has |
| `exit`  | leaves the block |

`distance` and `tag` can come in any order. **A route is the prefix and the next hop:** typing the same pair again changes that route, it does not create a second one next to it. To change only the description, type the whole route again with the new description.

**The family comes from the prefix.** A prefix with colons is IPv6 and cannot be anything else, so there is no command per family. Asking for the family again would be giving the operator a chance to contradict themselves.

**The description is kept on the box itself**, because routing has nowhere to keep it. It appears in `show configuration` and `show running-config` next to the route, goes into `commit` and `rollback` like any other change, and disappears on its own if the route ceases to exist.


:::warning
**The form** `**route <prefix> <next-hop>**` **inside the block no longer exists.** It is refused at the prompt and also in a saved file. A box whose saved file still has this form refuses the whole file at boot and comes up with no configuration at all. On a box that has a static route, run `save` after upgrading and before restarting: it writes the routes in effect already in the new form. [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) explains.

:::

`commit check` refuses a next hop that is on no connected network:

```
error: this next hop is on no connected network: 172.31.99.1
    router static / 10.55.0.0/16 next-hop 172.31.99.1
    the route would be accepted and never reach the forwarding table
```

If accepted, that route would stay in FRR and never reach the forwarding table.

Note that the refusal names the route **in the block it is in** - `router static / 10.55.0.0/16 next-hop ...` - and not as a loose line. It is so even when the route was typed at the top, in the routing spelling, `ip route ...`: the box shows where the route lives in the configuration, which is where you will edit it. A static route inside a VRF has no top-level spelling at all to look for, and that is why the block appears.

`**router static**` **is the main table.** A VRF's static routes go in the routing's `vrf <name>` block, in its own spelling - `ip route <prefix> <next-hop>` or `ipv6 route ...` -, and the block is closed with `exit` or `exit-vrf`:

```
configure
 vrf red
  ip route 10.55.0.0/16 172.31.99.1
  exit-vrf
 commit
```

`commit check` checks the next hop in **that VRF's** table, not the main one: a next hop that exists only in the main table is refused there, and one that exists only in the VRF is accepted. A VRF the routing does not have active yet - without the `vrf <name> table <n>` that creates its Linux device - has no table to check against; the box says those routes were not checked, and does not refuse.

## BFD: the neighbor's failure in milliseconds

BGP only notices that the neighbor died when the hold time runs out - 90 seconds by default - and a static route never notices: it keeps pointing at a next hop that stopped forwarding. The case that matters is the neighbor that **stops answering with the link up** - a switch in the middle that lost the VLAN, a hung card -, because then no interface goes down to warn anyone. BFD exchanges small packets with the neighbor at millisecond intervals and brings the session down when they stop arriving.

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

With 100 ms and multiplier 3, the session drops after 300 ms without a packet. Measured in the lab, with the neighbor silent and the link up: BFD saw the failure in 252 ms, the static route left the forwarding table in 252 ms and the BGP-learned route in 325 ms - with the BGP hold time at 30 seconds. Without BFD, neither left within 12 seconds.

Inside `bfd`:

| Command | What it does |
|---------|--------------|
| `peer <address> [multihop] [local-address <address>] [interface <interface>] [vrf <name>]` | a session with a neighbor; enters its block |
| `profile <name>` | a named set of timers, used by sessions and protocols; enters its block |
| `exit`  | leaves the block |

Inside a `peer` or a `profile`:

| Command | What it does |
|---------|--------------|
| `detect-multiplier <2-255>` | how many lost packets until the session drops (default 3) |
| `receive-interval <10-4294967>` | the slowest interval at which this box wants to receive, in ms (default 300) |
| `transmit-interval <10-4294967>` | the fastest interval at which this box sends, in ms (default 300) |
| `echo-mode` | sends echo packets that the neighbor returns; IPv4 only, unless the neighbor is also FRR |
| `echo receive-interval` and `echo transmit-interval` | the echo intervals, in ms (default 50) |
| `passive-mode` | waits for the neighbor to speak first |
| `minimum-ttl <1-254>` | multihop only: the lowest TTL accepted (default 254) |
| `shutdown` | holds the session down, keeping the configuration |
| `profile <name>` | only inside a `peer`: the session uses that profile's timers; what is configured on the session itself overrides it |

The same `profile <name>` means two things: at the `bfd` level it **creates** the profile, inside a `peer` it **uses** the profile. The prompt shows where you are.

The protocol is what asks for the session: `neighbor <address> bfd [profile <name>]` in BGP ([BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44)), and `bfd` after the next hop in a static route. A `peer` in the `bfd` block serves to give the session its own timers, and for it to exist even without any protocol asking.

To see them:

* `show bfd peers` - two lines per session: where it runs (single hop or multihop, the interface, the source, the profile, and whether it was requested by a protocol), and then the state, for how long, the interval, how long until it drops, the diagnostic when there is one and how many times it went down.
* `show bfd peer <address>` - each session with that neighbor in detail: this box's timers and the neighbor's, the detection time, echo, the packets in and out, and how many times it went up and down.

In OSPF, OSPFv3 and IS-IS, BFD goes on the interface, with or without a profile: `ip ospf bfd`, `ip ospf bfd profile <name>` (and `ipv6 ospf6 bfd ...`, `isis bfd ...`). The box writes the `bfd` line on its own before the profile one, because FRR refuses the profile without it.

Sessions are also exposed through the API, field by field and with a notification on each state change, and through SNMP, in the BFD-STD-MIB (RFC 7331), which the box's own agent answers. A session that goes down or comes back generates the MIB's own `bfdSessDown` and `bfdSessUp` notifications (since 0.152.3), for each configured `snmp trap-host`; see [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT).

The BFD configuration is also read and written field by field through the API: the sessions and profiles of the `bfd` block, a BGP neighbor's BFD profile and a static route's BFD. A session is identified by the address, multihop, local address, interface and VRF, as FRR identifies it; removing a session, a profile or the whole block removes everything inside them.


:::warning
**On a box upgraded by a patch version, BFD only works after the reboot.** The sessions are run by `bfdd`, and it is turned on by the routing container when that container comes up on the new version - which, in a patch upgrade, happens at the next reboot. Until then `commit` refuses any configuration with `bfd`, saying that `bfdd` is not running and that the reboot turns it on. It is on purpose: without `bfdd`, BGP and the static route accept the word `bfd` and no session is created - the neighbor would be watched by no one.

:::

## Seeing the table: `show route`, not `show ip route`

Three tables hold routes on this box and only one forwards packets:

```mermaid
flowchart LR
    RIB["FRR RIB<br/>what FRR decided"] --> K["kernel FIB<br/>what FRR installed"]
    K -->|"netlink / linux_nl"| VFIB["VPP FIB<br/>what forwards"]
```

| Command | Answers from | Use when |
|---------|--------------|----------|
| `show route` | **VPP FIB**  | it is the normal question: what this box forwards |
| `show route verbose` | both, compared | traffic does not pass and the route "is there" |
| `show route <prefix>` | both, for one destination | investigating a specific destination |
| `show ip route` | FRR RIB (passed to `vtysh`) | checking what FRR decided, not what the box does |

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected
  203.0.113.0/24 200.150.0.1 enp2s0    forward

  3 entries carrying traffic
```

The columns are as wide as what the box actually has. When a route does not fit the console — a long IPv6 prefix, for example —, each route becomes a small block, with `via:`, `on:` and `kind:` on their own lines, instead of a table the terminal would break in the middle.


:::warning
`show ip route` answers from the FRR table. On a box that is dropping traffic, the route appears **present and correct** there — because what forwards is the VPP FIB, and FRR's answer says nothing about whether the route got there.

When traffic does not pass and the route looks right, use `show route verbose`: it compares the two and marks where they disagree.

:::

The VPP column says what VPP **has** — `forward`, `connected`, `local`, `neighbour`, `drop` or `absent` — and not yes/no. A prefix VPP drops on purpose and one it has never heard of are different situations, with different causes.

Local addresses and routes via interfaces VPP does not own — the management one, for example — are **not** marked as a disagreement. They are in FRR and absent from the FIB correctly and forever.

## Which daemons run

`zebra`, `mgmtd` and `staticd` always come up. `bgpd`, `ospfd`, `ospf6d` and `isisd` are enabled by the installer - the Debian package ships them off, and a box installed without this offered the protocols in the VTY without running any. `bfdd`, which runs the BFD sessions, is turned on by the routing container itself when it comes up, and that is why it also arrives through a patch upgrade - but only from the next reboot.

`commit check` refuses a `router <protocol>` whose daemon is not up:

```
error: router bgp 65001: bgpd is not running
    the statement would commit and reach nothing. Enable bgpd in
    /etc/frr/daemons and restart frr
```

The boot self-test reports which ones are responding.

## Draining the box for maintenance: the overload bit

It is IS-IS draining. With it on, the box tells everyone **not to transit through it**: what terminates on it is still reached, but it stops being a transit path — which is what you want before touching equipment in production.

```
configure
 router isis HEXA
  set-overload-bit
  exit
 commit
```

`no set-overload-bit` removes it. It also accepts `set-overload-bit on-startup <0-86400>`, which carries the bit for that many seconds after the protocol comes up — so the box that just restarted does not attract transit traffic before it has converged.

The failure mode of this feature is not turning it on: it is **forgetting it on**. A drained box works, serves, answers everything you ask, and does not carry the traffic it should — for weeks, if nobody looks.

Hence the check:

```
show isis adjacency
```

When it is on, the screen says `overload bit set`.


:::info
That line is read from the **LSP this box is flooding**, not from the configuration that asked for the bit. The difference is the point: a drain reported by the words that requested it is reported by a line that may not have taken effect. What the screen states is what the neighbors are receiving.

On the neighbor's side, the same fact appears in `show isis database`, in the last `ATT/P/OL` column of this box's LSP line: `OL` is the third of the three, and reads `0/0/1` when the bit is on.

:::

# Three routing traps

## 1. Inherited MTU stalls OSPF

The `linux_cp` TAP comes with the MTU of the dataplane interface: 1500, the box default since 0.152.1, or 9000 on a box installed before it. An interface that inherits this value without the other side agreeing leaves the OSPF adjacency stuck in Exchange. Adjust it with `mtu` inside the `interface` block — it changes the dataplane interface **and** its TAP, together.

The same goes for OSPFv3: it also compares MTU before completing the adjacency, and stalls the same way, with no log saying why. `commit check` warns when the two halves of the interface disagree; `ipv6 ospf6 mtu-ignore` is the way out when the two sides cannot be matched.

## 2. IS-IS does not run over IP

IS-IS runs directly over the link, not over IP. That changes what must be right for the adjacency to come up, and a diagnosis done by IP address does not see the problem.

## 3. The CGNAT eating its own control plane


:::warning
**If a public pool contains a peering address, the BGP session drops intermittently with nothing obvious anywhere.**

BGP sessions and OSPF/IS-IS adjacencies terminate on **the box's own** addresses. `bpa-out2in` runs on the `ip4-unicast` arc, before `ip4-lookup` and therefore before `ip4-local` decides the packet is local — that is, it sees the BGP packet first.

:::

Two defenses, both mandatory in the product:


1. Pool creation **is refused** when the public set contains an address configured on a local interface. The error names the address and the interface.
2. An address configured **after** the pool cannot be refused, so it is reported at error level in `show logging` — the operator reads that, not the VPP process's stderr.

In practice, pool addresses are normally **not** interface addresses: they reach the box via a route from upstream, not via local configuration.

# Interfaces

The interface statements that matter for routing — `mtu`, which changes the dataplane interface **and** its TAP together, `urpf strict|loose|off`, and the OSPF and IS-IS lines on the port — are with the rest of the block in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn). uRPF on an inside interface is what prevents a spoofed source from being translated.


:::info
**Every interface with an** `**interface**` **block exists for routing under its own name.** There is no line to write: the pair routing sees is created on its own. `linux-name` only serves to give it **another** name. A port that "is configured and talks to nobody" is a different matter; the boot self-test says which ports were left without a pair, if any.

:::

The rest of what this page covered has its own page:

| Page | What it covers |
|------|----------------|
| [System, SSH, hostname, DNS and user accounts](/s/wiki/doc/system-ssh-hostname-dns-and-user-accounts-MZqvVmM9IE) | the system, SSH, the box name, DNS and user accounts |
| [SNMP and the management API in prismash](/s/wiki/doc/snmp-and-the-management-api-in-prismash-jphAgYjEAO) | the SNMP agent, the gRPC API and client certificates |
| [AS-path lists, community lists and route-maps](/s/wiki/doc/as-path-lists-community-lists-and-route-maps-MSF7NEYaqN) | AS-path and community lists, and route-maps |

# See also

* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) — what each group can change
* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — OSPF and IS-IS on the port, MTU, uRPF
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — neighbors, `policy-options` and RPKI
* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) — what the SNMP agent answers
* [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn) — what the API offers an integrator: roles, services, limits and health check
* [prismash VTY — user guide](/s/wiki-en/doc/prismash-vty-user-guide-9xi8OdzKV3) — the modes and the command tree
