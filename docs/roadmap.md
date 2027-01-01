# Prisma Routing - CGNAT Roadmap

## TL;DR

Prisma Routing translates, logs and routes, and as of **v0.5.0** the four items the
maintainer originally named are all delivered: session lifetime control
(v0.4.0), block sizing under pressure (v0.4.0), the ALGs that matter for a
residential CGNAT (v0.5.0), and the NAT behaviour that decides whether
peer-to-peer applications work — which turned out to be satisfied by the design
and needed a test rather than a feature.

The customer who needs a port **in** is answered as of v0.9.0: a
[static port forward](architecture.md#static-port-forwarding) pins one inbound
port to one subscriber's socket, inside that subscriber's own block and
reserved so the allocator can never hand it to anyone else
([#17](https://github.com/andrediashexa/hexarouting/issues/17)) — on a dynamic
pool too, where the forward pins the whole block so it cannot move to another
customer ([#67](https://github.com/andrediashexa/hexarouting/issues/67)). What is still
missing out of the second tier is **performance**, and that sentence used to
name two more. It read "bounds on the customer who takes too much, seeing a
pool fill before it fills, and **performance**" - the first two shipped as
[#18](https://github.com/andrediashexa/hexarouting/issues/18) in v0.12.0 and
[#27](https://github.com/andrediashexa/hexarouting/issues/27) in v0.17.0, and
the release table below has carried them as released, in those same two
phrases, ever since. The first paragraph of this file was sending a reader to
build what two releases had already delivered. Throughput in
bits per second still needs a real NIC
([#28](https://github.com/andrediashexa/hexarouting/issues/28)), but the
per-packet CPU cost is measured: `bpa-in2out` spends **114 clocks per packet**
at 64 bytes since the plugin is built optimised
([#490](https://github.com/andrediashexa/hexarouting/issues/490)) - every
release before it shipped the plugin at `-O0`, where the same code costs 408.
The 346 this paragraph used to give was an `-O0` figure, down from 470 once
[#63](https://github.com/andrediashexa/hexarouting/issues/63) moved the
checksum arithmetic off the packet path and onto the session and was closed on
that. The one part of the per-packet cost nothing here can take further is the
L4 checksum, which a NIC does instead of the CPU, so it waits on the same card
[#28](https://github.com/andrediashexa/hexarouting/issues/28) waits on. The
rest is ordered by the cost of not having it.

Most "delivered" markers below name the release they shipped in, and where a
feature can be switched off there is a lab that goes red when it is - twenty
of them, listed in `OFF_MODES` in `tools/run-all-labs.sh`. This line said
**nineteen** until it was counted: `detreserve:off` joined that list on
2026-09-13 and nothing came back here, and `test/test_doc_copies.py` already
reads twenty labs declaring a floor for their off run. Neither is
universal, and the gap is the point: a roadmap that says something is missing
when it shipped is worse than no roadmap, because it is the document people
check instead of the code.

> The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHOULD**,
> **SHOULD NOT**, **RECOMMENDED**, **MAY** and **OPTIONAL** in this document
> are to be interpreted as described in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | The list of what an ISP-grade CGNAT needs, what Prisma Routing has, and what is missing. |
| **Why** | The gaps that matter are not the ones that break a graph. They surface months later as calls the operator cannot connect back to the CGNAT. |
| **Who** | Written for the maintainer deciding what to build next, and for an operator judging whether the product fits their network. |
| **Where** | This file. `docs/architecture.md` states how the parts that exist work; this one states what does not exist yet. |
| **When** | Reviewed whenever an item is finished or a new symptom is understood. |
| **How** | One table per theme: the item, the symptom it prevents, and its state. Every "already done" points at code or a test. |
| **How much** | Effort is marked S/M/L relative to the work already in the repository, not in hours. |

## How the themes relate

**This diagram was five nodes behind the tree and is the correction with the
widest reach in this file**, because it is a picture and a picture is read
before any paragraph under it. Everything outside the "Delivered" box reads as
work that remains. Measured against the tracker on 2026-09-15: SIP and ESP are
both in `BPA_ALG_DEFAULT` in `src/plugins/bpa/bpa_pool.h`, per-subscriber
limits are [#18](https://github.com/andrediashexa/hexarouting/issues/18)
closed in v0.12.0, block stride and block-size ranges are
[#55](https://github.com/andrediashexa/hexarouting/issues/55) closed in
v0.67.0, bypass lists are
[#25](https://github.com/andrediashexa/hexarouting/issues/25) closed in
v0.13.0, VRF pool selection is
[#79](https://github.com/andrediashexa/hexarouting/issues/79) closed in
v0.18.0, and utilisation is
[#27](https://github.com/andrediashexa/hexarouting/issues/27) closed in
v0.17.0. Of the six nodes this drawing held outside "Delivered", five had
shipped. What is genuinely outside it is PCP
([#32](https://github.com/andrediashexa/hexarouting/issues/32), open), the ACL
half of pool selection
([#80](https://github.com/andrediashexa/hexarouting/issues/80), open) and
throughput on a real NIC
([#28](https://github.com/andrediashexa/hexarouting/issues/28), open). TFTP is
in neither box: #14 closed with it **decided against**, so a node for it in a
"remains" box is an invitation to build something this project refused.

`tools/roadmap-state.sh` cannot see any of this, because a mermaid label names
no issue number.

```mermaid
flowchart TD
    subgraph now["Delivered"]
        A["deterministic and dynamic BPA"]
        B["TCP state, ICMP errors, fragments"]
        C["IPFIX block logging + audit trail"]
        D["full cone: EIM + EIF + hairpinning"]
        I["per-pool timeouts, half-open, hold-down"]
        J["extended blocks with a cap"]
        E["FTP, RTSP, PPTP/GRE, SIP and ESP ALGs"]
        K["filtering mode: full or restricted cone"]
        F["static port forwards"]
        H["per-subscriber limits"]
        J2["block stride and block-size ranges"]
        L["NAT bypass lists, pool selection by VRF"]
        U["utilisation, ahead of exhaustion"]
    end
    subgraph calls["Prevents support calls"]
        G["PCP: the CPE asks for its own"]
    end
    subgraph control["Operator control"]
        L2["pool selection by ACL"]
    end
    subgraph unknown["Not measured"]
        P["throughput on real NICs"]
    end
    now --> calls
    now --> control
    now --> unknown
```

## 1. Already satisfied, with evidence

These are stated here because two of them were asked for as if missing. A
claim about current behaviour is worth nothing without the code that shows it.

**Three of the four are asserted end to end, and the fourth in part**: measured
against a running dataplane, with the evidence column saying by which lab and in
what words, because an evidence column that points only at the code it came from
is a map to the intention rather than to the proof. Paired address pooling is
the one stated as a rate rather than as a yes. Its deterministic half is
asserted on a running box by `lab/detreserve.sh`, which is in the suite and has
an off mode; its dynamic half is a preference the allocator applies and cannot
guarantee, so what is asserted is the rate, in `make test` and without a
container (`test/test_bpa_dyn.c`) and, against a running dataplane, in
`lab/crossaddr.sh` - which pinned what the box did before #226, went red on the
fix, and has been rewritten against a running box as floors on the rate over
two arrival patterns and two pool sizes. It is in the suite.

| Behaviour | Why it already holds | Evidence |
|---|---|---|
| **Endpoint-Independent Mapping** (RFC 4787 REQ-1) | The `in2out` session key is `(private ip, private port, protocol)`. The remote address is not part of it, so one internal socket always maps to the same external port regardless of destination. | Measured: one socket reaching 8.8.8.8 then 1.1.1.1 keeps one public port (`lab/nat-behaviour.sh`) |
| **Endpoint-Independent Filtering** (RFC 4787 REQ-8, full-cone) | The `out2in` key is `(public ip, public port, protocol)`. Any external host may reach an open mapping. | Measured: *"endpoint-independent filtering lets an uninvited remote through"* and *"it arrives at the subscriber's own address and port"* (`lab/nat-behaviour.sh`); the key function is `bpa_out2in.c` |
| **Paired address pooling** (RFC 4787 REQ-2, the required default under RFC 6888 REQ-2) | A subscriber's FIRST public address comes from `bpa_forward()`, a function of the subscriber index alone, and cannot vary between sessions. In **dynamic** mode a subscriber that fills its block is given an extension, and the allocator **prefers** a free block on that subscriber's own public address before it takes one from the free stack. A preference and not a rule, so the honest statement is a rate: measured **100%, 99.6% and 99.2%** at the worst cell of three arrival patterns over 1 to 256 public addresses and 1 to 8 workers. Since [#603](https://github.com/andrediashexa/hexarouting/issues/603) an interleaved dynamic pool keeps its free blocks by address, and the same grid reads **100%** in every cell. Before [#226](https://github.com/andrediashexa/hexarouting/issues/226) the same three read **0.0%, 0.0% and 0.2%**. Each pool reports its own number under `show bpa blocks`. | Measured, without a container: *"4 of 4 extensions on the holder's own public address, with a block elsewhere free every time"* and the three floors (`test/test_bpa_dyn.c`); for the deterministic extension, *"on the subscriber's own public address, so it is still one host"* (`lab/detreserve.sh`) |
| **Port preservation where possible** | The allocator honours the original port when it is inside the block and free. | Measured: *"port 1600 was available before the forward existed"* asserts `100.64.0.5:1600 -> 200.150.0.17:1600` off a running box (`lab/forward.sh`), where it is the precondition of the reservation test; the arithmetic is `bpa_ports.h` and `test/test_bpa_ports.c` |

EIF is **not** universally desirable: it means unsolicited inbound traffic
reaches the subscriber. That is why item 3.3 below is about making it a
choice, not about implementing it.

## 2. The four items requested

### 2.1 TCP timeout control — delivered in v0.4.0 — [#12](https://github.com/andrediashexa/hexarouting/issues/12)

* **Per-pool timeouts.** `bpa timeouts` sets the global values and every pool
  may override any of them; zero inherits. The pool is the unit an operator
  sells, so it is the unit of policy.
* **A separate lifetime for half-open sessions.** SYN sent, never established,
  20 seconds by default. One infected host scanning the internet used to hold a
  port per probe for the transitory timeout, exhaust its own block, and reach
  support as "the internet stopped" from a dataplane that looked healthy.
* **Port hold-down after close.** A released port waits before being handed out
  again, so a delayed segment from the connection that just ended cannot land on
  the new one — a reset nobody can reproduce.
* **A GRE lifetime** for PPTP calls, and a short **ALG-expectation** lifetime
  for media mappings that are announced and never used, both added in v0.5.0.

What did not ship with it: RFC 5382 sets minimums an implementation **SHOULD**
honour, and nothing warned an operator who went below them. That was
[#54](https://github.com/andrediashexa/hexarouting/issues/54), *delivered in
v0.16.0* - `show bpa timeouts` now marks a value "BELOW the floor <rfc> asks
for", and the value is accepted rather than refused.

### 2.2 BPA step control - delivered: extended blocks in v0.4.0, the stride in [#55](https://github.com/andrediashexa/hexarouting/issues/55)

**Extended blocks** shipped: a subscriber that fills its block is given another,
bounded by a per-pool `max-blocks`, and each one produces its own RFC 8158
`natEvent 16` so the log stays complete. That is what turns "the internet
stopped for one customer" into a logged, bounded event, and the cap is what
stops one infected host consuming the pool everybody else needs.

In **deterministic** mode it needs a reserve, which
[#39](https://github.com/andrediashexa/hexarouting/issues/39) delivers. That
pool has no spare block by construction — the formula assigns every block to
some subscriber, so a block handed out as an extension is one taken from
somebody else and their mapping breaks with no error anywhere. `reserve <n>`
holds n blocks of every public address back for exactly this, and it is paid for
in capacity: enabling or resizing one re-maps subscribers and goes through the
capacity-change procedure
([#23](https://github.com/andrediashexa/hexarouting/issues/23)), with zero — no
reserve at all — as the default.

**Stride** shipped with [#55](https://github.com/andrediashexa/hexarouting/issues/55):
`block-stride` puts the nth block a subscriber holds `n × stride × block-size`
ports above its first, on the same public address - side by side at one, spread
at more - with zero, the historical behaviour, as the default. It is not part of
the mapping and moves no existing subscriber, which is asserted rather than
promised, and each block is still its own `natEvent 16` wherever it lands. Where
the worker sharding cannot honour a stride the box warns and names one that
works, rather than refusing and leaving a pool unable to come up after a
restart.

**Per-pool block-size ranges** were measured and found to be **already
delivered** by `block-size` with `max-blocks`: a subscriber starts at
`block-size` ports and grows one block at a time, only when it fills one, as far
as `block-size × max-blocks`. What was missing was that nothing said so, and
`show bpa pool` now prints the range in ports. A **growth step** - handing out
several blocks at once - was measured and not built: it hands out the same
blocks in fewer events and changes nothing a session pays, because a session
walks the blocks a subscriber holds rather than the events that produced them.
The reading is in `ref/validate.py` and is re-taken on every `make model`.

### 2.3 ALG — FTP, RTSP, PPTP, ESP and SIP-over-UDP built; TFTP decided against — [#14](https://github.com/andrediashexa/hexarouting/issues/14)

Protocols that carry an address or port inside the payload break behind any
NAT unless the NAT rewrites the payload too.

**FTP, RTSP and PPTP/GRE are built** (v0.5.0), **ESP passthrough** after them,
and **SIP over UDP** once [#48](https://github.com/andrediashexa/hexarouting/issues/48)
had left exactly one sequence-correction mechanism to inherit. All are
switchable per pool with `bpa alg <pool> <name> <on|off>` and on by default.
The design of each, and what each deliberately refuses to do, is in
[architecture.md](architecture.md#application-level-gateways).

| ALG | Symptom without it | Priority |
|---|---|---|
| **FTP** (active mode, `PORT`/`227`) | FTP works passively, fails actively. Still common with industrial and legacy equipment. | **Built**, [#42](https://github.com/andrediashexa/hexarouting/issues/42) |
| **RTSP** | IP cameras and some streaming boxes: works on the LAN, black frame from outside. | **Built**, [#43](https://github.com/andrediashexa/hexarouting/issues/43) |
| **PPTP / GRE** | VPNs to older corporate concentrators do not connect at all. GRE has no ports, so the Call ID has to play the part one plays. | **Built**, [#44](https://github.com/andrediashexa/hexarouting/issues/44) |
| **SIP over UDP** | VoIP registers and nobody can call the subscriber, or the call connects with no audio. The single most expensive support call an ISP receives. | **Built**, [#14](https://github.com/andrediashexa/hexarouting/issues/14) |
| **IPsec passthrough (ESP)** | Multiple subscribers behind one public address cannot run IPsec without NAT-T; ESP has no ports to demultiplex. | **Built** |
| **SIP over TCP/TLS** | A SIP message over TCP is a stream, so an honest ALG needs reassembly, and TLS is untouchable by any NAT. | **Not being built**, stated as a decision |
| **TFTP** | Provisioning of some CPE. | **Not being built**, decided on #14 - this row said *Low* |

Each ALG **MUST** be individually switchable per pool, and a malformed or
unexpected payload **MUST** leave the packet untouched and increment a counter:
an ALG that rewrites a payload it misparsed is worse than no ALG, because it
corrupts traffic that would otherwise merely fail to connect.

The defaults were decided on
[#14](https://github.com/andrediashexa/hexarouting/issues/14) and are the
reverse of what this section originally said. Every ALG built here is **on**,
SIP included — and SIP being on is a change from what this section used to
require, so the argument is written down rather than assumed. VoIP providers
routinely tell customers to disable SIP ALG on their CPE because one that
misparses SDP produces one-way audio and registrations that drop. That is an
argument against a *guessing* ALG. This one rewrites only a literal IPv4
address equal to the subscriber's own private address, so a message it misreads
is a message it leaves alone, and a CPE that already knows its public address
is untouched by construction rather than by luck — which is exactly the case
those providers are protecting against. H.323, MGCP, SCCP, MSRPC, NetBIOS,
IRC/DCC, TFTP and DNS are **not** being built; the reasoning is on #14.

Each of the five has its own argument for being on, written beside
`BPA_ALG_DEFAULT` in `src/plugins/bpa/bpa_pool.h` and checked against this
section by `test/test_doc_copies.py`. **PPTP** is the one that looks like an
exception and is not: its rewrite changes no length, so no sequence number
moves, and every message is guarded by a 32-bit magic cookie and its own length
field before a single byte is touched. Without it PPTP does not work for anyone
rather than failing only on a collision, so off by default would ship a CGNAT
that breaks every PPTP subscriber until an operator discovers the switch.
**ESP** parses nothing at all and rewrites only the addresses, so there is no
payload it can corrupt, and without it an ESP packet is an unsupported protocol
and the tunnel does not come up. **RTSP** is the black frame nobody blames on
the CGNAT.

### 2.4 EIM/EIF — delivered in v0.4.0 and v0.5.0 — [#15](https://github.com/andrediashexa/hexarouting/issues/15), [#50](https://github.com/andrediashexa/hexarouting/issues/50)

This box is a **full-cone NAT** by default: endpoint-independent mapping
(REQ-1), endpoint-independent filtering (REQ-8) and hairpinning (REQ-9). See
[architecture.md](architecture.md#full-cone-and-the-other-option).

* **Per-pool filtering mode**, `bpa filter <pool> <mode>`, changed in place so
  switching does not disconnect anyone. `address-dependent` accepts replies only
  from the remote the subscriber contacted; that removes unsolicited inbound at
  the cost of breaking some peer-to-peer applications, which is the operator's
  trade-off, not ours.
* **Conformance evidence.** `lab/nat-behaviour.sh` asserts the mapping on
  packets, and asserts full cone by delivering a packet from a host the
  subscriber has never spoken to and reading the subscriber's own address and
  port off the wire. Running it as
  `sh tools/lab.sh nat-behaviour address-dependent` selects the restricted cone,
  where those assertions **MUST** fail — an assertion that passes under both
  modes is not testing filtering.

The claim used to rest on a reading of a hash key. It now rests on a test that
can fail.

## 3. Proposed additions

Ordered by what they cost the provider when absent. These are proposals: none
is committed until the maintainer says so.

### 3.1 Prevents support calls

| Item | Symptom without it | Effort |
|---|---|---|
| **Hairpinning** (RFC 4787 REQ-9) — *delivered, v0.4.0, [#16](https://github.com/andrediashexa/hexarouting/issues/16)* | Two subscribers behind the same CGNAT could not reach each other through the public address. Broke self-hosted services, some games, and cameras accessed by their public address from inside the network. | M |
| **Static port forwarding** — *delivered, v0.9.0, [#17](https://github.com/andrediashexa/hexarouting/issues/17)* | The operator had no answer for the customer who needs an inbound port, other than "buy a public IP" — a lost sale exactly when the provider has none. `forward <tcp\|udp> <public-port> to <private-ip> <private-port>`, on the subscriber's own public address, inside its own block, and refused with the reason when it is not. On a dynamic pool the forward pins the block that carries it — the block the pool's arithmetic gives that subscriber — so it cannot move to another customer while the forward exists ([#67](https://github.com/andrediashexa/hexarouting/issues/67)); the pin is derived from the configuration, so it survives a restart with nothing else stored, and pinning and unpinning are logged as `natEvent` 16 and 17. A block another subscriber is holding is refused at `commit check`, naming them. A public port is one socket per public ADDRESS of the pool, not one per pool: the same port is forwardable once on each address, to the subscriber whose block carries it there ([#214](https://github.com/andrediashexa/hexarouting/issues/214)). | S |
| **PCP (RFC 6887)** | The CPE cannot ask for its own mapping, so every port request becomes a ticket. PCP turns a support call into a protocol exchange. | L |
| **Per-subscriber session and rate limits** — *delivered, v0.12.0, [#18](https://github.com/andrediashexa/hexarouting/issues/18)* | One infected host opens thousands of sessions, exhausts its block, and the *neighbour* sharing the public address is unaffected — but the infected subscriber calls support, and there is no counter to point at. `max-sessions` and `max-session-rate` per pool, zero meaning unlimited, checked where the subscriber record is already resolved. The rate is a token bucket, so the allowed burst is stated rather than an artefact of the window. Three refusal counters, because they need three different answers. | M |
| **MSS clamping** — *delivered, v0.11.0, [#19](https://github.com/andrediashexa/hexarouting/issues/19)* | With PPPoE upstream, large packets are dropped and "some sites do not load" — the same symptom as broken PMTUD, from a different cause. `tcp-mss <bytes\|auto>` per pool, off by default, on `SYN` and `SYN/ACK` in both directions, with the checksum updated incrementally and asserted from a captured packet. `auto` is the smallest CGNAT interface MTU less 40, because the clamp runs before the forwarding lookup and the egress interface is not known there. | S |

### 3.2 Compliance and answering the authorities

| Item | Why | Effort |
|---|---|---|
| **Syslog export as an alternative to IPFIX** | Many ISP log collectors speak only syslog. Today the log is IPFIX-only, which can rule the product out of a deployment for a reason that has nothing to do with the CGNAT. | M |
| **Subscriber identity in the log** (RADIUS / DHCP correlation) - *delivered, v0.82.0 and v0.83.0, [#21](https://github.com/andrediashexa/hexarouting/issues/21)* | A court order names a person, not an IP. Without correlation, answering it takes a second system and a manual join. With it, the answer is one query. All three sources ship: a static map, an ISC dhcpd lease file, and the accounting a BNG already sends - the last one a listener that authenticates nobody, checks the shared secret on every packet and answers a packet that fails it with silence. The identity is taken at the instant of the allocation and reaches both wires, `subscriberId` on syslog and element 371 `userName` on IPFIX over TCP. What a **release** record should name when the table changed in between was [#397](https://github.com/andrediashexa/hexarouting/issues/397), and is now decided: it repeats what the allocation said. This row's requirement was about the allocation and the lab asserts it there; the release records were a consequence until the maintainer chose, of the three answers, to carry the identity with the block - so either record answers a court order on its own, at 40 bytes per held block and nothing at all on a box with no identity table. | L |
| **Documented pool-resize migration** — *delivered, v0.19.0, [#23](https://github.com/andrediashexa/hexarouting/issues/23)* | Adding a public prefix changes the deterministic mapping for **every** subscriber. [pool-resize.md](pool-resize.md) carries the procedure, including the migration that costs no outage, and `commit` refuses the change until it is asked for by name. | M |
| **Log integrity** — *delivered, v0.23.0, [#22](https://github.com/andrediashexa/hexarouting/issues/22)* | The trail is append-only with `fsync`, and each entry now carries a SHA-256 over the one before it. `show bpa pool history verify` names the first entry that does not match and tells alteration, removal and truncation apart. | M |

### 3.3 Operator control

| Item | Why | Effort |
|---|---|---|
| **NAT bypass lists** — *delivered, v0.13.0, [#25](https://github.com/andrediashexa/hexarouting/issues/25)* | Some destinations must see the real source: internal servers, CDN caches, government portals, the operator's own management network. `bypass source` and `bypass destination` per pool, replaced entire and applied in place. A bypassed packet takes no port, creates no session and writes no record — asserted from the captured packet **and** from the session count, because the first half alone passes on a bypass that allocates first. | S |
| **Pool selection by ACL or VRF** — *VRF delivered, v0.18.0; the ACL half remains* | A pool is chosen by inside prefix, and since v0.18.0 also by `vrf` and `outside-vrf`, so two tenants can use the same private range. Per-service selection by ACL still needs more. The session table's second key word **used to be** reserved for a VRF id; the PPTP ALG spends it on the remote address, so this now needs a wider key or a packed encoding ([#26](https://github.com/andrediashexa/hexarouting/issues/26)). | M |
| **Per-pool timeouts and ALG switches** — *delivered, v0.4.0 and v0.5.0* | The unit of policy is the pool, because that is the unit an operator sells. Reachable through `vppctl` and through the VTY: the pool sub-lines it used to drop are modelled, and a line it cannot model is announced rather than silently removed ([#47](https://github.com/andrediashexa/hexarouting/issues/47)). | S |
| **Port block utilisation observability** — *delivered, v0.17.0, [#27](https://github.com/andrediashexa/hexarouting/issues/27)* | An operator needs to see block utilisation *before* exhaustion. `natEvent 12` reports the failure; the histogram in `show cgnat pool` predicts it, and `utilisation-alarm` names the subscriber once as it crosses. `show cgnat top` ranks them ([#40](https://github.com/andrediashexa/hexarouting/issues/40), v0.6.0) — the histogram says how many, `top` says which. | S |
| **uRPF on the inside** — *delivered, v0.10.0, [#24](https://github.com/andrediashexa/hexarouting/issues/24)* | Without it a spoofed source is translated and logged as a subscriber who did not send it — a wrong answer to a court order, produced with full confidence. `urpf strict` in an interface block, off by default, VPP's own check driven from the VTY rather than reimplemented. It does **not** catch one subscriber spoofing another on the same interface: no route check can, and the lab asserts that limit rather than describing it. | S |
| **Per-interface drops, reconciled** — *delivered, v0.158.4, [#656](https://github.com/andrediashexa/hexarouting/issues/656)* | `show interface` gives an interface's drop count and `show cgnat drops` explains the CGNAT's, but nothing says why the interface's own number is what it is. Measured on the first production box after three days: 1,231,331 drops on the parent, of which the screens explained 864,511; the rest (MPLS from a neighbour's management channel, LLDP, LLC, transmit failures, and about 174,000 matched by no counter read) took `vppctl show errors`, which prints one line per worker thread and has to be summed by hand. One screen that attributes each interface's drops to their reasons, sums across threads and prints what it cannot attribute as a number. | S |
| **`show running-config interface <name>`** — *delivered, v0.158.4, [#657](https://github.com/andrediashexa/hexarouting/issues/657)* | The sentence an operator types is refused with `% Unknown command`, while the same block is one pipe away (`show running-config \| section ens16.3002`) and nobody finds a pipe after a refusal. A section argument on `show running-config` (and `show configuration`), offered by `?` and TAB, the interface's name completing, an interface with no block refused for that reason. Reported with a screenshot from a box in production. | S |
| **`commit`, `rollback` and `save` at every level** — *delivered, v0.158.4, [#658](https://github.com/andrediashexa/hexarouting/issues/658)* | At `interface <name>` the `?` list has 26 words and none of the three finishing words, `commit` works there unlisted, and `save` is not taken at all, so an operator walks out of a level to save and back in to carry on - the cost #464 measured for three levels and stopped at those. The three listed, completed and each answering its own `?` at every configuration level; `save` there writes what is in effect and says so when the candidate holds changes that are not committed. | S |
| **`show system load`: each worker's pps, vectors per call and busy, and which one is the limit** — *delivered, v0.158.4, [#659](https://github.com/andrediashexa/hexarouting/issues/659)* | CPU says nothing about a polling dataplane, and the pieces that do are on three screens. Two `show runtime` readings a window apart (nothing cleared) give each worker's packets a second, vectors per call, loops a second and busy ratio, the cards' receive misses in the window, the buffer pool and a **floor** for the busiest worker's headroom, which is not printed below 5% busy where it would mean nothing. Measured on the first production box on 2026-12-14: 7 workers at 29 to 290 pps, 1.0 to 1.6 vectors a call, 2.2 million loops a second. | M |
| **Measure the forwarding ceiling on the bench, and state it beside the live load** - [#660](https://github.com/andrediashexa/hexarouting/issues/660), delivered in 0.160.2 | `lab/ceiling.sh` measured a worker flat out through the CGNAT's graph, both directions, 64/512/1500 B, over 1, 4 and 7 workers with the handoff in it; the lower direction of the seven-worker rows is printed by `show system load` as the bench reference, recorded in `docs/architecture.md`, and 70% of it is the worker load warning in `docs/snmp-plan.md`. The same figure on the production VM's own shape (four physical cores with hyperthreads) is still to measure, with #674. |
| **Free blocks and free ports as MIB objects, per pool and per worker** — *delivered, v0.158.5, [#661](https://github.com/andrediashexa/hexarouting/issues/661)* | The MIB served ports in use and blocks held and total, but nothing said what is left to hand out, and in a BPA pool the figure that runs out first is a worker's own slice, not the pool's. `prPoolBlocksFree`, `prPoolPortsFree`, `prBlocksFree`, `prPortsFree` and `prWorkerBlocksFree`, a `free` line in `show cgnat pool` and a Zabbix trigger on the worker with the fewest blocks free. |
| **`save` warns "not committed" right after a commit** — *delivered, v0.158.6, [#662](https://github.com/andrediashexa/hexarouting/issues/662)* | Found by running #658's open test, `save` inside `interface` in a real terminal: the warning compared texts, which never agree after FRR merges a statement, instead of asking `unapplied()` (#648). Fixed in one line, with a pty section in `lab/commit.sh` that drives `?`, TAB, `save ?` and the commit-then-save sequence. |
| **`show running-config` printed in labelled sectors** — *delivered, v0.160.0, [#663](https://github.com/andrediashexa/hexarouting/issues/663)* | Only `! cgnat` and `! routing` are marked; between them the interfaces, system, users, SNMP and API run together with nothing to say where one ends. Asks for one comment header per sector, in a fixed order, none for an empty sector, and no difference to `commit`, `save` or `unapplied()` - the headers are comments. Open: which sectors, and whether the file on disk carries them. |
| **A non-first TCP fragment no longer takes the dataplane down** — *delivered, v0.160.0, [#672](https://github.com/andrediashexa/hexarouting/issues/672)* | The first production box lost its dataplane for eight seconds on 2026-12-17: `SIGSEGV` in `bpa_out2in_node_fn`, faulting address `0xd`, the TCP flags read through the null header of a non-first fragment. `bpa_in2out_node_fn` had the same read. `lab/frag-tcp.sh` kills the unfixed dataplane and passes with the guard. |
| **The history reads the live dataplane after it restarts** — *delivered, v0.160.0, [#673](https://github.com/andrediashexa/hexarouting/issues/673)* | prisma-web's traffic chart read 0 bps for 26 minutes after that restart: the sampler held a reader on the dead dataplane's statistics segment, which does not raise and does not change. One reader a sample, closed after it. |
| **`show system load` reads 100% busy on a worker that is not busy** — *delivered, v0.158.7, [#664](https://github.com/andrediashexa/hexarouting/issues/664)* | The ratio rebuilt each reading's clocks as a three-digit column times a count grown since boot; six hours in the rounding is larger than a five-second window, so a loaded worker read 0% and an idle one 100%. Priced now from the window's exact calls and vectors at each node's cost; cannot go negative or above 1. The same reading feeds `show system cpu cores` and the API's busy meter. |
| **A second BGP instance is refused, naming the one that runs** — *delivered, v0.158.8, [#665](https://github.com/andrediashexa/hexarouting/issues/665)* | `router bgp 234` on a box running BGP as AS 4200000001 was entered and left in silence. FRR runs one instance in the default VRF, so the prompt and commit now refuse it with the configured AS; a `vrf` instance and the same AS are untouched. |
| **`show route verbose` stops crying wolf on a blackhole** — *delivered, v0.158.9, [#668](https://github.com/andrediashexa/hexarouting/issues/668)* | Three pool blackholes that VPP drops were listed as "NOT forwarding" beside the one that really was absent, and the management VRF was judged against the default VRF's routes. A blackhole dropped by VPP is agreement; each VRF is read against its own RIB. |
| **A blackhole in FRR and the kernel is absent from VPP's FIB after boot** - [#667](https://github.com/andrediashexa/hexarouting/issues/667), delivered in 0.160.1 | linux-nl copies only what the kernel announces after the first pair, so a blackhole already in the kernel at boot or at a dataplane restart was absent from VPP and an untranslated packet to a pool address followed the default route. `prisma-routing-leaks` now adds each kernel blackhole VPP lacks as `via drop`; `lab/blackhole-boot.sh` is its acceptance test. |
| **`show system load`'s bench reference overstates a production VM's worker 4 to 6 times** - [#697](https://github.com/andrediashexa/hexarouting/issues/697), delivered in 0.160.3 | The reference line now carries the figure measured inside the first production VM beside the bench's, and says which to plan with. |
| **Packet capture of one subscriber, for prisma-web** - *delivered, v0.161.0, [#706](https://github.com/andrediashexa/hexarouting/issues/706)* | An operator captures one subscriber's packets, for seconds to minutes, from prisma-web: a node on the inside interface enabled only while a capture runs, a bounded per-worker ring, headers only (96 bytes), one capture at a time, refused under load, audited, and a per-port summary (who sends, who only receives, whether inbound came first). Measured first: the dataplane's own `pcap trace` captured 0 packets on the production box's VLAN sub-interface and 150,000 packets in 0.2 s on the parent, so a per-subscriber filter has to be in the dataplane. |
| **A CPU affinity plan for the first production box's VM** - *proposed, [#674](https://github.com/andrediashexa/hexarouting/issues/674)* | VM 127 holds seven workers on four physical cores with their hyperthread siblings, on a host where twelve other VMs are not pinned. The plan puts each worker on a physical core of its own on the card's NUMA node and keeps the neighbours off them; written, not applied, and to be measured against #660's ceiling. |
| **Evaluate porting parts of Prisma Routing to Rust** - *proposed, [#675](https://github.com/andrediashexa/hexarouting/issues/675)* | An evaluation, not a port: the packet path (C), the log container, the daemons and `prismash` each get port / wrap / leave with a measurement behind it, one spike beside the original, and a decision rule (a defect class that has reached a release is removed, the cost per packet no worse than #660's figures, the suite and gate unrelaxed, a second reviewer). |
| **Experiment 0: fuzz the plugin's parsers and its translation nodes, with sanitizers** - *proposed, [#676](https://github.com/andrediashexa/hexarouting/issues/676)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **A pinned Rust toolchain and vendored crates in the build, the gate and `make test`** - *proposed, [#677](https://github.com/andrediashexa/hexarouting/issues/677)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The Python bridge, and the screen parsers in Rust** - *proposed, [#678](https://github.com/andrediashexa/hexarouting/issues/678)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The configuration grammar in Rust: system, policy, aaa, ipsec, pppoe, steering, eventfwd, routes, cfgedit, config, typedcfg** - *proposed, [#679](https://github.com/andrediashexa/hexarouting/issues/679)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The operational modules in Rust: tuneadvice, quality, transceiver, wan, pppoeclient, pppoetrail, mtupin, bfdtraps, logmon, events, eventwatch** - *proposed, [#680](https://github.com/andrediashexa/hexarouting/issues/680)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The process boundary in Rust: vppapi, vtyattach, doors, the IKE sync, and the appliance's Python daemons** - *proposed, [#681](https://github.com/andrediashexa/hexarouting/issues/681)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The gRPC API server in Rust (tonic), on the same `prisma.v1` contract** - *proposed, [#682](https://github.com/andrediashexa/hexarouting/issues/682)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The VTY shell in Rust: prismash** - *proposed, [#683](https://github.com/andrediashexa/hexarouting/issues/683)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **test_every_function reads Rust** - *proposed, [#684](https://github.com/andrediashexa/hexarouting/issues/684)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The spike: the plugin's L4 extraction as a Rust core behind the C nodes, measured per packet** - *proposed, [#685](https://github.com/andrediashexa/hexarouting/issues/685)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The plugin's protocol parsers in Rust: SIP, RTSP, FTP, PPTP, RADIUS, PPPoE guard** - *proposed, [#686](https://github.com/andrediashexa/hexarouting/issues/686)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The plugin's pure core in Rust: the pool mapping, dynamic blocks, keys, sessions, the log writers** - *proposed, [#687](https://github.com/andrediashexa/hexarouting/issues/687)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The log container's process in Rust: prisma_logd** - *proposed, [#688](https://github.com/andrediashexa/hexarouting/issues/688)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **Cutover: shipping the Rust components in the medium** - *proposed, [#689](https://github.com/andrediashexa/hexarouting/issues/689)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **A TCP segment shorter than 20 bytes is read past its end by both translation nodes and the MSS clamp** - *delivered, v0.161.1, [#690](https://github.com/andrediashexa/hexarouting/issues/690)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **Wiki phase 1: one short path from the ISO to the first CGNAT, and the dense pages behind it** - *delivered, v0.161.8, [#717](https://github.com/andrediashexa/hexarouting/issues/717)* | *Primeiros passos* from ten steps to four, the card section on its own page, a one-screen sizing page, *Começar aqui* as a three-step path. Phase 1 of #716. |
| **Wiki phase 2: a section of complete configuration scenarios, each one loaded by the VTY before it is published** - *delivered, v0.161.9, [#718](https://github.com/andrediashexa/hexarouting/issues/718)* | the new wiki category of complete scenarios, with the deterministic and the BPA scenarios, and `test/test_wiki_scenarios.py`. Phase 2 of #716; the other scenarios follow. |
| **Wiki phase 2b: the remaining configuration scenarios, and a test that reads them** - *delivered, v0.161.10, [#719](https://github.com/andrediashexa/hexarouting/issues/719)* | Six more scenario pages (two upstreams, PPPoE, VRRP pair, NAT64, management VRF, SD-WAN) and a fixture that reads tunnels, virtual routers and every file the product writes. Phase 2 of #716 is complete. |
| **Wiki phase 3: no page over 4,000 words, each long page split by task** - *delivered, v0.161.11, [#720](https://github.com/andrediashexa/hexarouting/issues/720)* | Fifteen pages split into a parent and children, word for word, three tests taught to read a page and its children. Phase 3 of #716; English and Spanish remain. |
| **A growing `tx-error` on the dataplane card: the TX ring is 1024 and a burst fills it** - *setting delivered, v0.161.11; applying it to the first box awaits a window, [#722](https://github.com/andrediashexa/hexarouting/issues/722)* | 0.058% of the packets sent over a day were refused by the card at the driver's 1024; `PRISMA_TX_DESC` sets the ring, and the issue stays open until `tx-error` is read as a rate at the same load. |
| **The rings of the dataplane card set from the VTY, and the VTY says what the card takes** - *delivered, v0.161.12, [#723](https://github.com/andrediashexa/hexarouting/issues/723)* | `system hardware rx-ring`/`tx-ring` refused at the command by the installed card's own limits (ixgbe, i40e, mlx5), shown by `show system hardware`, and the tuner drops a figure a known card does not take. |
| **A commit under `system hardware` says only what it changed** - *open, [#724](https://github.com/andrediashexa/hexarouting/issues/724)* | Committing one ring also printed the SFP+ option and the other ring, so the operator could not tell which setting the commit had touched; it prints the rows that changed, and says so when none did. |
| **A commit of a ring, cpu or memory says it is in effect from the next reboot, which is only true once saved** - *open, [#725](https://github.com/andrediashexa/hexarouting/issues/725)* | The boot replays the saved file, and a file that does not hold the setting undoes it (the first box lost a ring that way); the commit now says so, once, where the sentence is. |
| **The repository is licensed under the GPL, and the documents stop saying it is private** - *open, [#726](https://github.com/andrediashexa/hexarouting/issues/726)* | `LICENSE` (GPL-3.0-or-later), the README's licence section and a line in `CONTRIBUTING.md`; what is not done is an SPDX header on every file, a CLA or sign-off, and a `NOTICE` for the third-party components. |
| **Two released CHANGELOG entries carry an internal address and a customer's name** - *delivered, v0.161.15, [#727](https://github.com/andrediashexa/hexarouting/issues/727)* | Rewritten as "the first production box". The history was rewritten later, in #750. |
| **A customer's AS number is in CHANGELOG.md and in the published history** - *delivered, v0.162.11, [#750](https://github.com/andrediashexa/hexarouting/issues/750)* | The check of #710 skipped CHANGELOG.md. The history of `master`, 85 tags and six branches was rewritten on 2026-12-28; the check reads every tracked file, its values live outside the repository, and a pre-push hook refuses a branch that would publish them again. |
| **The SNMP agent calls `show hardware-interfaces` on every poll, and VPP does not run it without stopping the workers** - *closed, [#728](https://github.com/andrediashexa/hexarouting/issues/728)* | Measured in the lab (`lab/bench3vm.sh barrier`, virtio, 5 calls a second): the plain command held the workers about 8 ms a call and the dataplane failed to transmit 5,654 to 13,776 packets in 20 s, against 0 to 591 without it; `show interface` and the binary API's interface dump did not. The agent now reads link, speed, MAC, admin state and MTU from the dump, as its own user, and never falls back to the command. Not measured on an ixgbe card.
| **The rings are one figure for every card: a box with mixed or unknown cards is held to the strictest** - *open, [#729](https://github.com/andrediashexa/hexarouting/issues/729)* | A ring per card, with the global figure as the default for every card that sets none. The design may assume no particular mix, number or family of cards: one the table does not know is held to the figure every family takes, and a figure a card does not accept must not leave the box without a dataplane. A box that sets nothing per card must boot as it does today. |
| **BGP FlowSpec: receive, validate and enforce RFC 8955 and 8956 rules in the dataplane** - *delivered, v0.163.4, stages 1 (`show flowspec`, 0.162.4), 2 (drop enforced by the ACL plugin, 0.162.5), 3a (length, DSCP, fragment and ranges through the classifier, 0.162.6) and 3b (rate limit and DSCP marking through a policer, 0.162.7) the validation of RFC 8955 section 6 (0.162.9), redirect to a VRF and counters per rule (0.162.10), limits per peer, the event record and the HA pair (0.162.12), IPv6 through the classifier and the flow label (0.163.2), and a rate and a takeover measured, [#730](https://github.com/andrediashexa/hexarouting/issues/730)* | Nothing speaks FlowSpec today. FRR's own installation goes through Linux's PBR, which VPP-forwarded traffic never meets, so a rule accepted that way would show as installed and filter nothing. Every component and action of the RFCs, validated, enforced in the dataplane and counted without stopping the workers, or the rule refused by name and never widened to fit. Off by default, per peer, bounded.
| **A FlowSpec rate is one rate for every worker** - *delivered, v0.163.4, [#759](https://github.com/andrediashexa/hexarouting/issues/759)* | VPP's policer classifier meters without a lock: 1 Gb/s let 9.07 through with two workers and 10 offered. A node of the plugin in its place, within 5 per cent on 1, 2 and 4 workers (`lab/flowspec-rate.sh`). |
| **A box that comes back takes the virtual address before its BGP routes and FlowSpec rules are there** - *open, not scheduled, [#760](https://github.com/andrediashexa/hexarouting/issues/760)* | Found by `lab/flowspec-ha.sh`: with the session 10 s late, an attack passed for 17.7 s. A delay, or a wait for BGP, before a returning box takes the address back. |
| **A card DPDK has no driver for is taken from Linux and never forwards** - *delivered, v0.163.0, [#754](https://github.com/andrediashexa/hexarouting/issues/754)* | It stays on its kernel driver and the dataplane reads it through a packet socket, slower than DPDK. The list of cards comes out of the shipped plugin. |
| **A card DPDK is given and cannot start is left on neither side** - *delivered, v0.163.1, [#757](https://github.com/andrediashexa/hexarouting/issues/757)* | It goes back to Linux's driver and the screens say why. Proven on a DL360 Gen9 with its ports handed to DPDK on purpose, at a restart and at a boot. A card nothing drives is named too. |
| **A VLAN loads without its Linux end about half the time** - *delivered, v0.163.0, [#756](https://github.com/andrediashexa/hexarouting/issues/756)* | Its pair was asked for before its card's, in the order of a set. Parents first now: 20 loads of 20. |
| **Two cards in one IOMMU group: no container starts** - *delivered, v0.163.0, [#755](https://github.com/andrediashexa/hexarouting/issues/755)* | The group's device node was written once per card and compose refused the file. |
| **`show interface` prints the internal TAP beside the Linux name** - *delivered, v0.163.0, [#753](https://github.com/andrediashexa/hexarouting/issues/753)* | The Linux column, the detail of one interface and a tunnel's `linux_name` carry the Linux end's name alone. A TAP named outright still answers. |
| **A block of N ports is N for TCP and UDP together: make it N of each** - *delivered, v0.162.13, [#752](https://github.com/andrediashexa/hexarouting/issues/752)* | A map of ports for each protocol inside the block. The block, its formula, its log and the configuration do not change. |
| **FlowSpec: after some restarts of the dataplane the policed rules do not come back** - *delivered, v0.162.12, [#751](https://github.com/andrediashexa/hexarouting/issues/751)* | The fallback client cannot carry these messages and raised half way through a pass; its policers were then nobody's, and refused for good. What a cut pass leaves is now found and taken out. |
| **FlowSpec: with two peers announcing one rule, the action of one is enforced as the other's** - *delivered, v0.162.9, [#748](https://github.com/andrediashexa/hexarouting/issues/748)* | The join of bgpd's two answers took the first path's action and the last path's peer. |
| **DNS64 on the box: an IPv6-only subscriber resolves IPv4-only names with the NAT64 pool's prefix** - *open, not scheduled, [#747](https://github.com/andrediashexa/hexarouting/issues/747)* | Asked for on 2026-12-28. Reverses, as an option, the decision in docs/nat64.md that the box does not answer DNS. DNS64 only: no cache and no recursion. Four stages, the first the choice of the resolver and the measured cost of the path. |
| **The wiki moved to wiki.prismarouting.com.br and the wiki tools still ask the old host** - *delivered, v0.162.8, [#743](https://github.com/andrediashexa/hexarouting/issues/743)* | The apex answers the API with a 308 that the tools' `curl` does not follow. |
| **FlowSpec: a changed classifier rule is not applied and is called enforced, and the old tables are never deleted** - *delivered, v0.162.7, [#744](https://github.com/andrediashexa/hexarouting/issues/744)* | VPP answers `ok` to an attach over an existing table and does nothing, and refused every delete as it was sent. Only `flowspec` with a length, DSCP, fragment or range rule, since 0.162.6. |
| **traffic-steering: the delete of its classifier tables is a form VPP refuses** - *delivered, v0.162.8, [#745](https://github.com/andrediashexa/hexarouting/issues/745)* | The same delete as #744's. Measured in `lab/sdwan-steer.sh`: 4 tables left by `no traffic-steering`, none after the fix. |
| **MPLS: label switching in the dataplane, LDP and RSVP-TE, and the BGP VPN address families (vpnv4, vpnv6, labelled unicast, EVPN)** - *open, [#731](https://github.com/andrediashexa/hexarouting/issues/731)* | Reverses this document's earlier decision that MPLS, VPNv4/L3VPN and EVPN were a different product: an ISP's core and its customers' VPNs are MPLS. Today a labelled frame is dropped as "MPLS not enabled" and `ldpd` is not enabled. Static labels first, then LDP, labelled unicast, L3VPN and EVPN; 6PE and recursive resolution of a next hop over an LSP are required, with the label stack read back from VPP; RSVP-TE only if it needs no daemon this project would have to write, otherwise segment routing. What the box says it forwards is what VPP forwards, or the label is refused by name.
| **VXLAN with an EVPN control plane: layer-2 segments over an IP network** - *open, stage 1 (static far ends, #758) delivered, [#746](https://github.com/andrediashexa/hexarouting/issues/746)* | Asked for by an operator on 2026-12-28. VPP's VXLAN plugin and FRR's EVPN ship already; what carries EVPN's MAC addresses and endpoints from FRR into VPP does not exist, and is the first question. Five stages, the first without a protocol. EVPN over MPLS stays in #731. |
| **VXLAN stage 1: layer-2 segments with static far ends** - *delivered, v0.163.3, [#758](https://github.com/andrediashexa/hexarouting/issues/758)* | `segment <name>` with its VNI, source, far ends and ports; `show segment`, and the MAC addresses heard, read without stopping a worker; `ListSegments` and `ListSegmentMacs` in the API. `lab/vxlan.sh` measures it against VXLAN endpoints of Linux. Not measured: another vendor's endpoint. |
| **MPLS stage 1: `mpls` on an interface, in the dataplane and on its pair** - *closed, [#733](https://github.com/andrediashexa/hexarouting/issues/733)* | Delivered in 0.161.19: the statement, its read-back from both halves, the kernel's modules and label table, and `lab/mpls-interface.sh` (a label 100 swapped to 200 with the statement, dropped without). Next: stage 2, LDP inside `prismash` (`ldpd` enabled, the `mpls ldp` block, `label local allocate`, `show mpls ldp`), whose forward path `lab/mpls-ldp.sh` already proves. |
| **MPLS stage 3: BGP labeled-unicast carries labels the dataplane pushes** - *closed, delivered in 0.161.20, [#736](https://github.com/andrediashexa/hexarouting/issues/736)* | `lab/mpls-bgp-lu.sh` passes with the box configured through the VTY (label learned from a transit neighbour, `encap mpls` in the kernel, the label on the wire, nothing left when it is withdrawn; 6 red with the family off). Next: 6PE, then L3VPN (vpnv4/vpnv6), EVPN and RSVP-TE. |
| **MPLS stage 4: IPv6 labels, and what the kernel cannot hold for 6PE and VPNv6** - *closed, delivered in 0.161.21, [#737](https://github.com/andrediashexa/hexarouting/issues/737)* | `lab/mpls-ipv6-label.sh`: VPP pushes a label onto an IPv6 packet when the kernel's route has an IPv6 next hop. Linux refuses an IPv4 next hop on an IPv6 route, so 6PE and VPNv6 over an IPv4 core need either an IPv6 transport or the box programming VPP's FIB itself; FRR 10.7.1 cannot originate IPv6 labeled-unicast. Decision on those stays with #731. |
| **MPLS stage 5: L3VPN, BGP VPNv4 in a VRF** - *closed, delivered in 0.161.22, [#738](https://github.com/andrediashexa/hexarouting/issues/738)* | `lab/mpls-vpn.sh`: a real FRR PE, the `ipv4 vpn` session, a customer ping both ways, two labels on the wire. The box's own VPN label (`16 dev red`) is given to VPP by `prisma-routing-leaks`. VPNv6, the `show` tree for the VPN tables and the wiki pages are not done. |
| **MPLS stage 6: RSVP-TE (RFC 3209), a daemon of our own** - *closed, delivered in 0.162.0, [#739](https://github.com/andrediashexa/hexarouting/issues/739)* | FRR 10.7.1 has no RSVP (its `pathd` is SR-TE). The daemon speaks RSVP-TE and writes the kernel's MPLS table, the path stages 1-5 proved reaches VPP. First version: PATH/RESV and the rest of the core messages, explicit paths, refresh, the service; `lab/mpls-rsvp.sh` proves it with three copies. Configured by a JSON file; the VTY statements, `show` and the wiki are next. No CSPF, bandwidth enforcement or fast reroute. |
| **MPLS stage 7: RSVP-TE in the VTY** - *closed, delivered in 0.162.1, [#740](https://github.com/andrediashexa/hexarouting/issues/740)* | `mpls traffic-eng` statements, the commit's refusals and `show mpls traffic-eng tunnel`, so the daemon of #739 is configured the way the rest of the box is. The wiki pages for LDP, BGP labeled-unicast, L3VPN and RSVP-TE follow. |
| **MPLS stage 8: the show screens for LDP and the label table** - *closed, delivered in 0.162.2, [#741](https://github.com/andrediashexa/hexarouting/issues/741)* | `show mpls ldp neighbor|binding|discovery` and `show mpls table`, typed in the API; `show bgp ipv4 labeled-unicast|vpn` and the VPN tables, the VPNv6/6PE decision and EVPN follow. |
| **MPLS stage 9: VPNv6, 6PE and EVPN** - *closed, measured in 0.162.3, [#742](https://github.com/andrediashexa/hexarouting/issues/742)* | VPP carries an IPv6 prefix over an IPv4 next hop with labels, and over an IPv6 core the ingress half of VPNv6 arrives with two labels; FRR refuses IPv6 families on a session with no IPv6 address, the box's own IPv6 export never happened, and the per-VRF label's family is not in the kernel. EVPN not started. The wiki page and the withdrawal by a silent neighbour are done (after 0.163.2). |
| **VPNv6: the return path, and two FRR defects that withdraw a VRF's VPN routes or change their route target** - *delivered, v0.162.9, [#749](https://github.com/andrediashexa/hexarouting/issues/749)* | `lab/mpls-vpn6.sh`: an IPv6 customer at each end over an IPv6 core, a ping both ways. 6PE and VPNv6 over an IPv4 core stay out: FRR refuses the family there. EVPN with VXLAN is #746. |
| **The site has no homepage: the root redirects to the wiki** - *open, [#732](https://github.com/andrediashexa/hexarouting/issues/732)* | `site/index.html` is written and tested on its own branch and is not served: the root is the web server's, outside this repository. |
| **Management access through TACACS+, RADIUS and Diameter** - *open, [#734](https://github.com/andrediashexa/hexarouting/issues/734)* | Not started. Authentication, per-command authorization and accounting for who may log in to the box and what they may type; the local account never goes away. Questions first: PAM against the VTY's own check, what Debian ships, and how the lab runs the three servers with no external connectivity. |
| **`show license` and a donation link** - *closed, [#735](https://github.com/andrediashexa/hexarouting/issues/735)* | Delivered in 0.161.19: the command (free software, no licence key, where to donate), the typed fields in `GetVersion`, the Sponsor button and a README section. |
| **Wiki phase 4: English and Spanish equivalents of the restructured wiki** - *delivered, [#721](https://github.com/andrediashexa/hexarouting/issues/721)* | The split pages, the entry path and the configuration-examples category in both languages, with a test that the configuration blocks match the Portuguese ones. Closes the wiki restructuring of #716. |
| **Restructure the wiki around complete scenarios: it is too complex for the ISP that evaluates and the operator that installs** - *in progress, [#716](https://github.com/andrediashexa/hexarouting/issues/716)* | The maintainer's verdict on 2026-12-23. Phase 0, `tools/wiki-create.sh`, delivered in v0.161.7; then the entry path, the scenario section, the trims, and English and Spanish. |
| **The README opens with a TL;DR and a 5W2H table: it is the landing page, not an internal document** - *delivered, v0.161.6, [#715](https://github.com/andrediashexa/hexarouting/issues/715)* | The README opens with the product and a *Where to go* table, developer material moves to its end, and `CONTRIBUTING.md` makes the README the one document that does not follow the TL;DR and 5W2H template. The first step of a rewrite of the README and the wiki. |
| **The RX ring of the dataplane card cannot be set: 1024 descriptors, 0.09% lost on average and 0.15% at the peak** - *delivered, v0.161.5, [#714](https://github.com/andrediashexa/hexarouting/issues/714)* | `PRISMA_RX_DESC` in `tune.env`, written as `num-rx-desc`; empty changes nothing. Applying it on the first production box is a window: one reboot, then `rx-miss` read as a rate at the same load. |
| **Prefix sets pushed with `SetPrefixSets` survive a dataplane restart** - *delivered, v0.161.4, [#713](https://github.com/andrediashexa/hexarouting/issues/713)* | The sets lived only in the dataplane's memory and a reboot emptied them with nothing saying so. The API server keeps the last accepted push on the disk and a keeper puts it back when the dataplane has no table, with an event. |
| **A `system cpu` commit on a running box claims the management card for DPDK and the box is unreachable** - *open, [#712](https://github.com/andrediashexa/hexarouting/issues/712)* | Found on 2026-12-22: the tuner ran live, saw only the card Linux still held, and named it in `startup.conf`. Recovery took the hypervisor's agent and two VM reboots. Two causes, both closed on the branch: `apply-tuning` asked only `vpp.service` whether the dataplane was up, and the containers unit Conflicts with it; and the tuner wrote `startup.conf` whatever it saw. A live run now writes what the next boot reads and leaves `startup.conf` as the dataplane started with it. |
| **Seven workers on six physical cores: the two that share a core are the box's limit** - *proposed, [#711](https://github.com/andrediashexa/hexarouting/issues/711)* | Measured on the first production VM: the pair runs at 54 to 63% busy against 28 to 39%. Six workers, ten (four on the other NUMA node, measured at 72 to 92% of a local worker), or a weighted owner so that hyperthread siblings take a smaller share. |
| **The repository and the medium carry a customer's addresses, ASN and name** - *delivered, v0.161.3, [#710](https://github.com/andrediashexa/hexarouting/issues/710)* | Tests, labs, documents and one wiki page named the first production customer, and `docs/` is copied into the medium. Replaced by values of the same shape that name nobody, and a test that holds only their hashes. Released CHANGELOG sections are not edited, which the gate forbids. |
| **make -j test on a clean tree fails: the generated vector headers have no rule** - *delivered, v0.161.2, [#691](https://github.com/andrediashexa/hexarouting/issues/691)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **A call through the Rust bridge costs no more than the Python's** - *proposed, [#692](https://github.com/andrediashexa/hexarouting/issues/692)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **pyval's int() answers what Python's does past ASCII digits and 64 bits** - *proposed, [#693](https://github.com/andrediashexa/hexarouting/issues/693)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The bridge passes Python values through without losing what JSON cannot hold** - *proposed, [#694](https://github.com/andrediashexa/hexarouting/issues/694)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **The review of #676-#678: tests that could not fail, and port defects** - *proposed, [#695](https://github.com/andrediashexa/hexarouting/issues/695)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **Games lose packets behind the CGNAT: subscribers at the 8-block cap with refusals, 83% of the pool free** - *proposed, [#703](https://github.com/andrediashexa/hexarouting/issues/703)* | A customer of the first production box reported loss in online games, relieved by leaving the CGNAT. `show cgnat top` has subscribers at 8 of 8 blocks with up to 52,532 refusals; `max-blocks` changes in place. Needs the customer's address; the operator decides the cap. |
| **Count traffic per named prefix set, for the content-share donut** - *delivered, v0.161.0, [#701](https://github.com/andrediashexa/hexarouting/issues/701)* | `SetPrefixSets`, `ListPrefixSetCounters` and `show traffic by-set`: a longest-prefix lookup of the remote address of each packet the CGNAT's interfaces carry, counters per set and direction, "other" for the rest. The lookup core is written and tested on its branch (15.6 ns an IPv4 lookup, 57 ns an IPv6 miss, 50,000 prefixes); the node, the API and the lab follow. |
| **A traffic stream held open across a dataplane restart reads the dead dataplane for ever** - *delivered, v0.160.6, [#709](https://github.com/andrediashexa/hexarouting/issues/709)* | prisma-web stopped collecting after the dataplane aborted on 2026-12-19, and once before (#673). `Subscribe` held one statistics reader for the life of the stream. A reader per tick, and `lab/api-restart.sh` kills the dataplane under the API and reads it all again. |
| **A restart's second start is no longer logged as unexpected** - *delivered, v0.160.5, [#708](https://github.com/andrediashexa/hexarouting/issues/708)* | `system dataplane restart` on 2026-12-19 logged two starts, the second as "nothing on the box asked for it"; systemd had cancelled the stop and brought the dataplane back before the restart's own start. `prisma-hot-card` now records an "asked" before that start. |
| **The dataplane aborted out of memory after 34 hours: the hold-down queue never gave back what it had drained** - *delivered, v0.160.4, [#707](https://github.com/andrediashexa/hexarouting/issues/707)* | The first production box's dataplane aborted at 06:12 on 2026-12-19 in `bpa_session_free()`, main heap full. The queue of ports waiting out their hold-down was reset only when it emptied, and a box that carries traffic all day never lets it: 24 bytes a released port, kept for ever (about 47 MB of heap an hour measured, 400,000 sessions an hour a worker). The consumed front is now given back once it is as long as what waits; `show bpa quarantine` says what waits and how long the vector is. `lab/soak.sh` could not see it: its tail of silence emptied the queue every cycle. |
| **A dedicated public address for a handful of subscribers** - *proposed, low priority, [#705](https://github.com/andrediashexa/hexarouting/issues/705)* | For the few that need every port (a game server at home), not the answer to the game-port loss: that is [#704](https://github.com/andrediashexa/hexarouting/issues/704), which scales. Written so the choice is on record. |
| **Port preservation for UPnP'd game ports** - *proposed, next after #701, [#704](https://github.com/andrediashexa/hexarouting/issues/704)* | When a subscriber's flow leaves from a source port a router's UPnP uses, the CGNAT gives it the same public port by granting the block that holds it on the subscriber's own address, if free: the port the game announced becomes true, for every subscriber and without finding the customer first. One subscriber per public address can hold a given port; when it cannot, the box does today's thing and counts why. A BPA pool setting, off by default, changeable in place. |
| **Prefetch in the CGNAT nodes** - *proposed, [#700](https://github.com/andrediashexa/hexarouting/issues/700)* | Headers, data and the session bucket of the packets ahead are prefetched while the current one is processed: +10 to +33% a worker flat out on the bench; at the live box's vectors of 1.2 to 1.4 it has nothing to prefetch, so the gain appears with load. Written on a branch; the labs that failed under load (`api-grpc`, `dynamic-workers`, `log-container+off`, `pppoe-client`, `vty`) are to be rerun alone before it is released. |
| **NIC/DPDK offload review on the first production VM** - *proposed, [#702](https://github.com/andrediashexa/hexarouting/issues/702)* | 86% of the packets cross workers because RSS and the subscriber's owner disagree, TX runs the scalar burst function, and the RX ring of 1024 descriptors read 0.22% `rx missed`. Each is applied alone at a maintenance window and measured; the first is [#29](https://github.com/andrediashexa/hexarouting/issues/29). Watching the share that crosses workers, and what is lost there, per worker over SNMP: [#762](https://github.com/andrediashexa/hexarouting/issues/762). |
| **CGNAT performance on the first production VM: the busiest worker is above the mean, find why** - *in progress, [#699](https://github.com/andrediashexa/hexarouting/issues/699)* | An overnight study of the live traffic: the hot worker moves hour by hour, the shared-core workers read twice the busy for the same packets, the heavy subscriber of the night faded by midday. The options table (weighted ownership, heavy-hitter placement, six workers, cheaper handoff) is decided with the evening's figures. The handoff's congestion drops that came back under load are monitored per worker in [#762](https://github.com/andrediashexa/hexarouting/issues/762). |
| **Learn suffix to address from the DNS answers crossing the box** - *proposed, [#698](https://github.com/andrediashexa/hexarouting/issues/698)* | Part 2 of the content request; starts with the measurement of how much DNS crosses the box at all. |
| **The port reads Python's ipaddress one way, not three** - *proposed, [#696](https://github.com/andrediashexa/hexarouting/issues/696)* | A step of the Rust evaluation in [#675](https://github.com/andrediashexa/hexarouting/issues/675); the issue holds the scope and the measurement it is judged by. |
| **`commit at <time>` and `system reboot at <time>`** — *delivered, v0.159.0, [#666](https://github.com/andrediashexa/hexarouting/issues/666)* | An action scheduled on the box's own timer, armed there and not in the session, listed and cancellable, refused at fire time if the running configuration no longer fits. Open: what is stored, `confirmed` at 04:00, one schedule or a list, and a box that is off at the time. |
| **`GetSystem` answers in 0.4 to 1.5 s: break it down by reader** — *delivered in part, v0.158.10 took the nine questions from 0.96 s to 0.20 s and the second client's wait away; the 100 ms is not met, [#669](https://github.com/andrediashexa/hexarouting/issues/669)* | prisma-web polls it every 5 s with a 4 s timeout and it is the slowest call by an order of magnitude. Time each reader on a real box, cache what does not change between polls, aim under 100 ms idle, and write the cost in `docs/api.md`. |
| **`show interface drops` through the API** — *delivered, v0.158.10, [#670](https://github.com/andrediashexa/hexarouting/issues/670)* | `ListInterfaces` carries the total only, so prisma-web shows red and cannot say why. Per interface: the counter, each reason summed across workers, and the remainder no counter explains; an addition to `prisma.v1`, readable by every account. |
| **`show system load` through the API** — *delivered, v0.158.11, [#671](https://github.com/andrediashexa/hexarouting/issues/671)* | Per worker packets a second over a window and the busiest worker's headroom floor, on a separate rpc so the 5 s poll stays cheap; the busy ratio from the same reading as `WorkerLoad` (#664); the ceiling beside it once #660 measures one. |
| **The Zabbix template for Zabbix 6.0, and a Grafana dashboard, ready to import from the repository** - *delivered, v0.164.0, [#761](https://github.com/andrediashexa/hexarouting/issues/761)* | `monitoring/`: the template for 7.0 and 6.0 with the product's number, and the dashboard in English and Brazilian Portuguese, each generated and held to its generator. A Zabbix 6.0.12 refused the 7.0 export for `vendor`, steps without `parameters` and a group UUID of its own; the rewrite was compared against the template imported there and holds the same objects. It ships in neither the medium nor the artifact, so it was merged without a release of its own, by the maintainer's decision. |
| **The handoff between workers is not monitored: what crosses workers, and what is lost there, per worker, over SNMP** - *open, [#762](https://github.com/andrediashexa/hexarouting/issues/762)* | The handoff nodes count handed off, already on the owner, no owner and dropped by congestion, and only `show errors` shows them; the congestion drops are in no CGNAT drop figure. Read from the statistics segment with no `vppctl`, as `prWorkerTable` columns, Zabbix prototypes with a trigger on the loss, and two panels on the dashboard. It is how the effect of [#29](https://github.com/andrediashexa/hexarouting/issues/29) is seen. |
| **A card nobody has tested must not stop the box, and what the Rust port has to carry of it** - *open, [#768](https://github.com/andrediashexa/hexarouting/issues/768)* | The parent of #763 to #767, #769 and #770, from a ConnectX-3 in a DL360 Gen9. It holds, for each, the behaviour the port must keep, the trap and the tests. |
| **A card with two ports on one PCI address (ConnectX-3) stops the dataplane from starting** - *delivered, v0.164.0, [#763](https://github.com/andrediashexa/hexarouting/issues/763)* | `startup.conf` named the address once a port and VPP exits on it, seen on a DL360 Gen9. One stanza an address now, and a card with one port kept for Linux stays with Linux whole. |
| **A dataplane that does not start with its cards is tried again without DPDK, not left stopped** - *open, [#764](https://github.com/andrediashexa/hexarouting/issues/764)* | One card VPP does not take stops every card on the box, and #757 covers only a dataplane that is up. Once per boot it is started again with the cards on the kernel's driver, with a warning, so an unknown card is slower and not an outage. |
| **Mellanox ConnectX through DPDK: the card has to stay on the kernel's driver** - *delivered, v0.164.0, [#765](https://github.com/andrediashexa/hexarouting/issues/765)* | The card stays on `mlx4_core` or `mlx5_core` with what DPDK asks of it, and the image carries a DPDK plugin built with one patch for a card's second port. On a DL360 Gen9 a ConnectX-3 sent 38.7 Gbps of 1518-byte packets through the BPA CGNAT and lost 0.11%. Open: a ConnectX-4 or newer, which nobody here has. |
| **A flood on a card read through the kernel's driver aborts the dataplane: worker thread deadlock** - *open, [#766](https://github.com/andrediashexa/hexarouting/issues/766)* | 3.7 Mpps into one port of a ConnectX-3 on `af_packet` killed VPP on a DL360 Gen9, twice, both times in the first minute after a boot. The kernel emptied the card on a worker's core, and the worker had no processor. Interrupts are kept off those cores since 0.165.1. Open for the rate that path takes without loss. |
| **A dataplane Docker restarted does not get its kernel-driver cards back, and forwards nothing** - *delivered, v0.164.0, [#767](https://github.com/andrediashexa/hexarouting/issues/767)* | The configuration was put back before the cards were, so it was refused and the box had no interface. The cards go first now. |
| **A card read through the kernel's driver is `host-xdp-<card>` in the API's counters and in SNMP** - *delivered, v0.164.0, [#769](https://github.com/andrediashexa/hexarouting/issues/769)* | Renaming an interface does not rename it in VPP's statistics, so prisma-web asked for `ens2` and drew an empty graph. The API and the agent give the card its own name. |
| **The management API's listener stays shut after a configuration that failed and then loaded** - *open, [#770](https://github.com/andrediashexa/hexarouting/issues/770)* | The first load's failure takes the API's socket down and nothing brings it back with the second. `restart-dataplane` already does. |
| **The traffic between the processors (QPI/UPI) over SNMP** - *delivered, v0.165.0, [#771](https://github.com/andrediashexa/hexarouting/issues/771)* | A card on one processor and its worker or memory on the other crosses that link with every packet, and no graph shows it. The DL360 Gen9 exposes the home agents' and the ring's counters and not the link's own, so what stands for it is settled first. |
| **The session expiry stops every worker for 6 ms once a second, and the packets that arrive are lost** - *delivered, v0.165.1, [#772](https://github.com/andrediashexa/hexarouting/issues/772)* | Found by the DL360's benchmark: 0.37% of 6 Mpps with 262,136 sessions, none with 1,000. The walk is cut into holds of 0.15 ms, and 8 Mpps lose nothing. Since #779 each worker walks its own table with no barrier, and the longest hold is 0.06 ms. |
| **A port comes back from a dataplane start with a MAC address that is not the card's** - *delivered, v0.164.1, [#773](https://github.com/andrediashexa/hexarouting/issues/773)* | udev and the dataplane both set a new TAP's address, and the last one wins. Seen on the DL360 at the 6th restart in a row; it is not about the card. A `.link` file takes udev out of it. |
| **A ConnectX-3 with 16 receive queues a port loses up to half of two-way traffic** - *delivered, v0.165.0, [#774](https://github.com/andrediashexa/hexarouting/issues/774)* | Found by the DL360's benchmark as soon as it sent both ways. The card drops before the dataplane sees the packet. With 8 queues the loss is gone; the tuner writes 16. |
| **The memory given to the CGNAT is not given on a box with two processors** - *delivered, v0.165.0, [#775](https://github.com/andrediashexa/hexarouting/issues/775)* | The kernel splits the hugepages between the processors and the dataplane counts one side: `memory 8` gave the DL360 a heap of 1 GB, full at 2.49 million sessions. |
| **A worker stops while its session table grows, and the packets that arrive are lost** - *delivered, v0.165.0, [#776](https://github.com/andrediashexa/hexarouting/issues/776)* | A full table moves to a larger block in the middle of a packet: 1.67% of 2.5 Mpps lost climbing to 6 million sessions, 0.08% with the room already there. |
| **Two commands that monitoring runs stop every worker, and each run loses packets** - *delivered, v0.165.0, [#777](https://github.com/andrediashexa/hexarouting/issues/777)* | `show memory main-heap`, which the SNMP agent runs, and `show bpa pool` hold the workers for about 10 ms: some 4,000 packets a run at 30 Gbps. Read from the statistics segment, or walk beside the workers. |
| **Packets a second of each interface, over SNMP** - *delivered, v0.165.0, [#778](https://github.com/andrediashexa/hexarouting/issues/778)* | Packets fill a card or a worker before bits do, and no graph showed them. `prInterfaceTable` has each interface's packets and the rate, each way; the Zabbix template and the Grafana dashboard have it. |
| **Past the fifth minute at 30 Gbps the card loses packets in groups** - *delivered, v0.165.1, [#779](https://github.com/andrediashexa/hexarouting/issues/779)* | A ConnectX-3 loses 0.06% evenly, and three groups after the fifth minute took a run of ten to 0.104%. They come from removing the sessions that reach their idle time: with 120 s in place of 300 the first came at 130 s and not at 340. Each worker now removes its own, in 0.165.1: four minutes that lost 0.126% lose 0.042%. |
| **The box has no NTP client, so a lost clock puts the wrong date in every CGNAT record** - *open, [#780](https://github.com/andrediashexa/hexarouting/issues/780)* | The DL360 was without power for 45 minutes and came back eight months in the past, forwarding and saying nothing. The medium installs no time client and the VTY has no command for one. It needs a package, so it is a minor. |

### 3.4 The way out of CGNAT — **out of scope**, by decision

CGNAT is a bridge, not a destination, and a product that only does CGNAT is
selling the bridge and not the far side. That argument still stands. It is not
this product's argument to act on.

The maintainer scoped this project to **CGNAT only**, and
[#31](https://github.com/andrediashexa/hexarouting/issues/31) was closed on that
basis. NAT64+DNS64 (RFC 6146/6147), DS-Lite (RFC 6333), MAP-E/MAP-T (RFC
7597/7599) and 464XLAT are **not planned here**.

The decision is recorded rather than deleted because the reasoning is worth
keeping: each of these is an L, each would reuse this plugin's session table and
much of its logging, and MAP-E in particular is close in spirit to deterministic
BPA — it removes the session table from the datapath entirely, and with it most
of the logging obligation. If the scope ever changes, that is where to start.

### 3.5 Performance and correctness assurance

| Item | Why | Effort |
|---|---|---|
| **Throughput measurement on real NICs** | The per-packet CPU cost is measured now (`lab/throughput.sh`, v0.8.0) and it is the number that matters most: **114 clocks** in `bpa-in2out` at `-O2` ([#490](https://github.com/andrediashexa/hexarouting/issues/490); 346 was the `-O0` figure, down from 470 when [#63](https://github.com/andrediashexa/hexarouting/issues/63) was taken), about 7 cores of this node alone for 100 Gbps of 64-byte frames at 2.4 GHz. Bits per second still needs an E810 or CX6 - [#28](https://github.com/andrediashexa/hexarouting/issues/28) stays open for it. | M |
| **What an operator can type, checked at both doors** - *delivered, [#411](https://github.com/andrediashexa/hexarouting/issues/411)* | Every value this VTY takes was driven with hostile values at the prompt **and** in a saved file, which is what `prisma-routing.service` replays at every boot. Thirteen classes of gap, measured rather than read. The largest was one wrong predicate repeated 43 times: `str.isdigit()` is true for characters `int()` refuses, so a single character ended the VTY session and ended the boot, and the functions whose whole job is to say whether a value is acceptable answered with a traceback ([#412](https://github.com/andrediashexa/hexarouting/issues/412)). The rest: an address read as an address in six more places ([#413](https://github.com/andrediashexa/hexarouting/issues/413)), a MAC that was only checked for having six colons ([#414](https://github.com/andrediashexa/hexarouting/issues/414)), an AS number nothing checked at all ([#415](https://github.com/andrediashexa/hexarouting/issues/415)), and names and free text bounded by the fields `bpa.api` declares for them ([#416](https://github.com/andrediashexa/hexarouting/issues/416)). What keeps the class from returning is [#417](https://github.com/andrediashexa/hexarouting/issues/417), a reader that walks the grammar, drives both doors with values built from each statement's own hint, and fails when the two answers differ - with the one legitimate difference declared in the product rather than in an allowlist. | **not an effort.** The audit is done and the reader is in `make test`. What is left is the one door it states it cannot see, which is its own issue. |
| **Forwarding survives a control-plane failure** - *delivered, [#421](https://github.com/andrediashexa/hexarouting/issues/421)* | `docs/appliance.md` and [#396](https://github.com/andrediashexa/hexarouting/issues/396) both say a management failure MUST NOT stop forwarding, and both supported it with the MECHANISM - independent systemd units, `OOMScoreAdjust=-1000` on the dataplane, `MemoryMax=512M` on the control plane. None of that measures the effect, and nothing here killed FRR and then sent a packet. `lab/control-plane-dies.sh` does: it translates, kills `mgmtd`, `zebra` and `staticd`, and translates again with a **different source port** so the second cannot be the first one's session answering - both read off the captured packet. Its control kills the **dataplane** instead and drops 4 of the 5 assertions; the first stays green in both runs, because the translation before the kill happens either way. | **not an effort.** It is in the suite and in `OFF_MODES`. What it makes possible is the phase-0 baseline of [#396](https://github.com/andrediashexa/hexarouting/issues/396), which needed this drill |
| **The tuner reads a NUMA question out of the wrong file** - *delivered, [#422](https://github.com/andrediashexa/hexarouting/issues/422)* | [#396](https://github.com/andrediashexa/hexarouting/issues/396) called NUMA-aware worker placement a gap; it is not - the workers come off `topo.nodes[node]` and always have. Both ENDS of that decision were wrong instead. `nic_node` read `device/numa_node` without walking up to the PCI function, the way `nic_pci` five lines above it does and says it does, so on every guest - `device` points at the virtio bus device, which has no such file - the card read as declaring no affinity and the workers went to node 0 whatever the card said. And the hugepages were counted box-wide, while VPP's heap comes from the node its main thread is pinned to: a two-socket box with 12 pages, 6 of them reachable, was told it had 12. Both are reading fixes, neither changes what is asked of the kernel, and both are driven against a synthetic two-socket root. | **not an effort.** What is NOT done is asking the kernel for the pages PER NODE: the command line has a syntax for it, nothing here has measured whether this kernel honours it, and a wrong guess reserves nothing and leaves an installed box on the first-boot profile. That wants a two-socket machine, the same place [#28](https://github.com/andrediashexa/hexarouting/issues/28) waits |
| **A block moves between workers** - *delivered, [#210](https://github.com/andrediashexa/hexarouting/issues/210)* | A dynamic pool's blocks are partitioned per worker and a subscriber lands on one by hash; nothing made the two agree, so a subscriber was refused **for ever** with blocks standing free next door. The block moves now - the subscriber cannot, because `bpa_handoff.c` computes the owner from the packet alone - under the barrier `bpa_expire_process` already takes. `lab/dynamic.sh` fills a slice, drives the refused subscriber and asserts the NEXT packet is translated, from the block another worker lent. **It ships off**, behind `bpa rebalance enable`: every setting that lends eagerly enough to serve that subscriber also lends a block the lender's own next subscriber wants, and the lab's three-block pool goes from 3 allocations and 1 refusal to 2 and 2. The numbers for both sides are in `docs/architecture.md`. | **a decision, not an effort.** The mechanism is complete and measured; which side of the trade an operator wants is about their traffic, and the constants - five ticks of grace, a high-water mark decaying a block a tick - are where that decision would be written |
| **A long RADIUS secret stopped the box answering the NAS** - *delivered, [#425](https://github.com/andrediashexa/hexarouting/issues/425)* | The reply was built in a 128-byte scratch carrying the 20-byte response header in front of the secret, so a secret longer than 108 characters returned 0 - which the caller reads as *do not reply*. Nothing said no: the packet verified, the accounting was applied, and only the Accounting-Response was lost, so a NAS retransmits for ever and logs the box as dead while its records arrive. And with that fixed, a 128-character secret is still held as 127 through both doors, the same terminator `name[64]` spends - so the limit is 127, measured with a packet, which is the only reading a secret allows. | **not an effort.** `path[256]` is the last row of `TEXT_LIMITS` with no measurement under it, and it is the one field whose declared width is demonstrably not a limit: the box used a 257-character path and found the file |
| **A description of 64 is stored as 63** - *delivered, [#424](https://github.com/andrediashexa/hexarouting/issues/424)* | The opposite failure to [#423](https://github.com/andrediashexa/hexarouting/issues/423) and the quieter one: VPP accepts a tag of any length and keeps 63, so a 64-character description was accepted by the prompt, accepted by the dataplane with `retval 0`, and read back one character shorter - and a saved file is written from the readback ([#419](https://github.com/andrediashexa/hexarouting/issues/419)), so the configuration silently stopped being the one that was typed. Measured through `sw_interface_tag_add_del` and `sw_interface_dump`: 63, 64, 65 and 100 all answer `retval 0` and all read back as 63. The three bounded fields turn out to behave in three different ways - `name[64]` refuses, `tag[64]` truncates, `path[256]` accepts 257 and uses it - so a limit read off a declared width is not one rule but three. | **not an effort.** What is left is `secret[128]`, which cannot be read back at all - the box does not print a secret, correctly - so the only way to see what it kept is a RADIUS exchange against `tools/radius_nas.py` |
| **A name of 64 is one too many** - *delivered, [#423](https://github.com/andrediashexa/hexarouting/issues/423)* | `TEXT_LIMITS` bounded a pool name at the width `bpa.api` declares - `string name[64]` - and the check refuses only what is LONGER. The dataplane refuses 64. So exactly one name in the range passed the prompt, was staged and committed, and died at `vat2` with `retval -7`: a refusal arriving where the operator can no longer act on it. Measured on a running dataplane one length at a time, which is what [#416](https://github.com/andrediashexa/hexarouting/issues/416) named and left undone - 63 gives `retval 0` and reads all 63 back, everything from 64 up gives `-7`. It refuses rather than truncating and does not crash, so `vppapi.unsendable()` needs no length guard. | **not an effort.** The limit is 63 and the refusal says why the field's width is not it. What is left is the other three fields - `path[256]`, `secret[128]` and VPP's own `tag[64]` - which have NOT been asked and keep their width, because lowering a limit an operator reads on the grounds that C strings have terminators is lowering it on a guess |
| **The English-only rule is a word list** - *delivered, [#420](https://github.com/andrediashexa/hexarouting/issues/420)* | `test/test_english_only.py` enforces a **MUST** by looking for ninety-odd known words, so it finds Portuguese only when the Portuguese uses one of them. `appliance/test_tune.py` carries two Portuguese comments today and the check is green, because their words - `no`, `fora`, `do`, `da` - are not in the list, and the first cannot be: it is an English word too. The words most likely to slip are the short ones that overlap English, which are what a short comment is made of. The issue holds three answers and requires one to be CHOSEN rather than growing the list by a word each time somebody notices. | S for the two comments; the check itself is a decision before it is a change |
| **A validator on a value the box READS BACK** - *delivered, [#419](https://github.com/andrediashexa/hexarouting/issues/419)* | It has to accept every form the box itself writes, or the box stops being able to agree with its own configuration - and this has now happened twice, in two different statements, with `make test` green both times. [#357](https://github.com/andrediashexa/hexarouting/issues/357) was a range in the pool parser, which also reads `show bpa config`: a pool the dataplane had built with `block-size 4` came back unmodellable and every commit on that box was refused. v0.110.0 was the same shape for an address - `sshd -T` prints an IPv6 `ListenAddress` bracketed, so `[::]` is what a real box holds, and refusing it stopped every commit on an installed box. Both were caught by the release gate and neither was reachable from `make test`, which installs nothing and starts no dataplane, so every readback in it is a fixture written by the same person who wrote the validator. It is a THIRD reader and not [#417](https://github.com/andrediashexa/hexarouting/issues/417)'s two doors: what a readback carries is a fact, not a request. | M, and the first half is an enumeration rather than a change |
| **The `cgnat` globals' third door** - *delivered, [#418](https://github.com/andrediashexa/hexarouting/issues/418)* | A global typed at the prompt is read by an `apply_*` handler; the same line in a saved file goes into `Config.globals` unparsed and is applied at commit. So [#417](https://github.com/andrediashexa/hexarouting/issues/417)'s reader has no second answer to compare for any of them, and says so in its header rather than pretending to cover them. The collectors and the identity statements are already validated in their handlers, which serves both doors; the general shape is not examined. | S, and the first half is a measurement rather than a change |
| **A statement FRR does not accept is refused where it is typed** - *delivered, [#431](https://github.com/andrediashexa/hexarouting/issues/431)* | Every line that reached the routing passthrough was staged unread - `banana split` at `[edit]`, `netwrk 10.0.0.0/8` inside an address-family - and met FRR for the first time at `commit`, lines away from where it was typed. Reported by the maintainer from a box. The prompt now hands each one to `vtysh --dryrun` with the open block path first: FRR's whole grammar, measured on 10.7.1 to answer with **no daemon running**, in about 18 ms. A refused line is not staged and a refused block is not entered; a line FRR could not be asked about is staged and said to be unchecked. On the way, `cgnat interface` with no name was found staged as `nat cgnat interface`, and `cgnat pool`, `cgnat timeout` and `cgnat logging foo` with it: #273 had checked the first word and nothing after it. | **not an effort.** What the grammar cannot see is what only makes sense against the whole configuration, and FRR still decides that at `commit`. |
| **The reverse lookup named the wrong subscriber for a free block, with workers** - *delivered, [#432](https://github.com/andrediashexa/hexarouting/issues/432)* | Filed as a lab defect and it was the box: with two workers `show bpa translation` answered `-> 100.64.0.12` for block 1 while the pool counted it free and .12 held block 0. Every worker was asked, and each read the block as its own slot by division. `bpa_dyn_holder()` asks only the slice that holds the block, owned or borrowed. The datapath was not affected: its handoff already steers to the holder. | **not an effort.** |
| **The login banner spells out the product name** - *delivered, [#433](https://github.com/andrediashexa/hexarouting/issues/433)* | The maintainer asked for the name written out in place of the brand kit's hexagon. 70 columns and 8 lines of plain ASCII, so it still fits the 80-column serial console a racked box is reached on; a 115-column Unicode candidate was measured out for that reason. | **not an effort.** |
| **`lab/vty-ssh.sh` asserts a refusal sshd no longer gets to make** - *delivered, [#434](https://github.com/andrediashexa/hexarouting/issues/434)* | Since 0.110.0 the VTY refuses `not:an:address` itself, so the check that sshd refuses it has been red, and only a full lab run sees that; and `sshd -t` in the lab container has no `/run/sshd`. | **not an effort.** |
| **`lab/ipfix-outbuf.sh`: the exit message about records that could not be written is not found** - *delivered, [#435](https://github.com/andrediashexa/hexarouting/issues/435)* | The counter is green; the sentence the dataplane prints on its way out, the operator's only evidence of the loss, is not in the log the lab reads. Measured, and it was the box: the loss inside the exit hook's own drain was counted from after it. | **not an effort.** |
| **Static routes as `<prefix> next-hop <address>`, with a description, a tag and a distance** - *delivered, [#436](https://github.com/andrediashexa/hexarouting/issues/436)* | Asked for by the maintainer. Tag and distance map onto FRR; a description has no FRR field, so the box keeps it in its own file and reads it back for the routes FRR has. The `route ...` spelling is refused, by the maintainer's decision: a box with static routes runs `save` after upgrading. | **not an effort.** |
| **DNS resolvers from the VTY** - *delivered, [#437](https://github.com/andrediashexa/hexarouting/issues/437)* | Asked for by the maintainer: set, commit, show and roll back the resolvers without opening `/etc/resolv.conf`. What owns that file on an installed box is measured first, and it is dhclient-script on every renewal, so a hook stands it down while the VTY owns the file. | **not an effort.** |
| **The installed system identifies as Prisma Routing, not Debian** - *delivered, [#438](https://github.com/andrediashexa/hexarouting/issues/438)* | Asked for by the maintainer: os-release, issue, motd, lsb_release, GRUB and the ISO menu. `uname` is compiled into the kernel, and changing it reopens #163's refusal of a custom kernel, which is the maintainer's decision. `ID_LIKE=debian` stays so apt keeps working. | M, and a Y: GRUB and the medium are not in the artifact |
| **A public place to download each release** - *delivered, [#439](https://github.com/andrediashexa/hexarouting/issues/439)* | This repository is private, so the wiki's "download it from the release page" sends an operator nowhere. Artifacts, ISOs and `sha256` go to a public `releases/<version>/` on the wiki's host, with a wiki page listing them and an upload step in the release procedure. | **not an effort.** `tools/publish-release.sh` reads every file back from the public URL. |
| **`system upgrade <version>` from the VTY** - *delivered, [#440](https://github.com/andrediashexa/hexarouting/issues/440)* | Download, verify the `sha256`, and run the same `upgrade` an operator runs by hand, refusals intact. Older versions stay the hand-run path. | **not an effort.** |
| **Ctrl-C ended the ssh session** - *delivered, [#441](https://github.com/andrediashexa/hexarouting/issues/441)* | Reported from a box. At the prompt Ctrl-C was handled like Ctrl-D; during a command it killed the VTY and the login wrapper answered with a shell. It now discards the line, or stops the command, and is ignored while a commit applies, the frr-reload included. | **not an effort.** |
| **A step-by-step wiki page for configuring the CGNAT** - [#443](https://github.com/andrediashexa/hexarouting/issues/443), open | Asked for by the maintainer. One task page from the two interfaces to the first translated packet, every screen captured from a box running the release rather than written from memory. | S |
| **A dynamic pool with no IPFIX exporter passes commit check without a word** - *delivered, [#444](https://github.com/andrediashexa/hexarouting/issues/444)* | Found capturing #443's screens. In dynamic mode the record is the only evidence of who held a port, and nothing on the box says it is not being written. A warning, not a refusal. | S |
| **A commit that applies a static route prints "No changes found to be committed!"** - *delivered, [#445](https://github.com/andrediashexa/hexarouting/issues/445)* | Found capturing #443's screens. The route is applied; FRR's note says it was not. Measure which delta produced it before deciding what to stop sending. | S |
| **All CGNAT configuration in a `nat` > `cgnat` hierarchy** - [#446](https://github.com/andrediashexa/hexarouting/issues/446), open | Asked for by the maintainer, who chose the shape (`nat` > `cgnat` > `pool`) and to take the one-line form away rather than keep two spellings. A box with CGNAT must `save` after the upgrade and before its reboot. | M |
| **A backplane for the containers on 128.0.0.0/8, in its own routing table** - *delivered, [#447](https://github.com/andrediashexa/hexarouting/issues/447)* | Asked for by the maintainer, who chose an isolated VRF: 128/8 is real public space, and in the main table every real 128.x would become unreachable. The prerequisite of #448. | M |
| **The management plane in a container of its own, with the VTY in it** - [#448](https://github.com/andrediashexa/hexarouting/issues/448), open | The host's sshd stays and the login lands in the container. Every place the VTY configures the OS becomes an explicit door, each measured. Phase A, the login broker that keeps the terminal and runs `start shell` on the host, is on its branch. | L |
| **A kernel of our own: Debian's, renamed, with unused modules removed** - [#449](https://github.com/andrediashexa/hexarouting/issues/449), open | Reverses the #163/#438 recommendation with the cost accepted: every Debian kernel DSA becomes a release of ours. Every NIC, storage and virtualisation driver stays. | L |
| **The installer's first minute is a frozen line: a 42 MB initrd and a quiet boot** - [#450](https://github.com/andrediashexa/hexarouting/issues/450), open | Reported by the maintainer. GRUB loads a 42 MB initrd and `quiet` shows nothing until Docker's two harmless overlayfs warnings on the live medium. Measure first, then shrink and say something. | S |
| **A box that claims two cards binds only the first, and the dataplane does not start** - [#451](https://github.com/andrediashexa/hexarouting/issues/451), open | Reported by the maintainer: one card added to a working box, and after the reboot no dataplane. `bind_one` exited the script after the first bind, and the compose step refused the whole stack over one unbound card. | S |
| **The documented minimum is 4 GB, and a 6 GB guest does not start the dataplane** - [#452](https://github.com/andrediashexa/hexarouting/issues/452), open | Measured reproducing #451: 3 GB of hugepages and `rte_eal_init failed`; at 8 GB it forwards. Measure the real floor and make the document, the tuner and the self-test agree. 8 GB is the answer given until then. | S |
| **A card added to a running box forwards at once through AF_XDP, and moves to DPDK when the operator says** - [#453](https://github.com/andrediashexa/hexarouting/issues/453), open | Asked for by the maintainer, who chose it over an automatic restart, which would throw away every subscriber's port block. The kernel netdev is renamed and the card attached under the name the operator knows. On its branch, measured in a KVM guest. | M |
| **The hugepage sizing cites a 2.6 GB session table the dataplane does not allocate** - [#454](https://github.com/andrediashexa/hexarouting/issues/454), open | The maintainer wants memory dedicated to the CGNAT as a number he sets, not an estimate. Measured on #460 (about 300 bytes a session); on its branch: `nat cgnat memory <GB>`, the heap uncapped, `show cgnat memory`. | M |
| **LACP: a bundle of dataplane ports as one interface (802.3ad)** - [#455](https://github.com/andrediashexa/hexarouting/issues/455), open | Asked for by the maintainer. VPP's `lacp` plugin is in the image; the VTY, the linux-cp pair, the CGNAT's worker handoff across members and the self-test are the work. | L |
| **system upgrade gets HTTP 403: the releases server refuses Python's default User-Agent** - [#456](https://github.com/andrediashexa/hexarouting/issues/456), open | Reported by the maintainer on 0.127.0. Every box's `system upgrade` was refused while the release procedure read its files back with curl, which the server lets through. | S |
| **The 'dataplane' statement moves under 'system'** - [#457](https://github.com/andrediashexa/hexarouting/issues/457), open | Asked for by the maintainer. Which card the box hands to VPP is a fact about the machine, like the rest of `system`. The old place removed as with #446, and a saved file carried across. | S |
| **Routing policy for BGP, OSPF and IS-IS: one policy language, applied as import and export** - [#458](https://github.com/andrediashexa/hexarouting/issues/458), open | Asked for by the maintainer. Prefix-lists and route-maps exist in FRR's form for BGP; missing is one object every protocol applies, matches by origin, a readable evaluation order and a test before commit. The shape is to be decided with him. | L |
| **The dataplane aborts when its heap fills with sessions, and the tuner caps that heap at 2 GB** - [#460](https://github.com/andrediashexa/hexarouting/issues/460), open | Found measuring #454: every subscriber lost at once, at about ten million sessions on any box. The guard (refuse and count) first; sizing the heap from the memory the operator gives the CGNAT is #454. | S |
| **linux-name is written on every interface for nothing: the Linux end takes the interface's name by itself** - [#461](https://github.com/andrediashexa/hexarouting/issues/461), open | Asked for by the maintainer. The pair is created with the interface's own name whenever it is configured; a saved file carrying the line is still read, and a different Linux name is measured before it is kept or refused. | M |
| **A dynamic pool's first allocation can be larger than its step (initial-allocation)** - [#462](https://github.com/andrediashexa/hexarouting/issues/462), open | Asked for by the maintainer: a first allocation of 512 ports, then steps of 256. `initial-allocation <ports>` on a dynamic pool; the dataplane takes the extra blocks through the extension path at the first packet, and logs each. | M |
| **BPA means the dynamic allocation; the documents call deterministic NAT BPA** - [#463](https://github.com/andrediashexa/hexarouting/issues/463), open | The maintainer's correction. The wiki and `docs/` say BPA for the dynamic mode only; the plugin's name and its `show bpa` commands stay, as identifiers. | S |
| **commit works from inside a pool, a user or snmp-user block** - [#464](https://github.com/andrediashexa/hexarouting/issues/464), open | Reported by the maintainer: the three blocks entered as modes of their own answered "unknown statement" to `commit`. | S |
| **inside/outside is a property of the interface, not a line under cgnat** - [#465](https://github.com/andrediashexa/hexarouting/issues/465), open | Asked for by the maintainer: `cgnat inside` or `cgnat outside` in the interface's block. The old statement still taken with a note, and a saved file carried across. | S |
| **Cores pinned by role, set from the VTY: control plane, the dataplane's main thread, the workers** - [#466](https://github.com/andrediashexa/hexarouting/issues/466), open | Asked for by the maintainer, for benchmarks on physical boxes. VPP's main thread shares a core with FRR today, and it holds the worker barrier once a second. Roles computed by the tuner, set from `system cpu`, the control plane held by cgroup, measured with a full BGP table under CGNAT load. | M |
| **Benchmark the core layouts on a physical box: shared vs dedicated main thread, RX/CGNAT split** - [#467](https://github.com/andrediashexa/hexarouting/issues/467), open | Split out of #466, whose knobs shipped in 0.131.8 to 0.133.3. A container cannot measure it; the maintainer runs it on physical boxes, and the defaults change only on what it measures. | M |
| **A box installed from 0.132.0 or later boots with its cards missing** - [#468](https://github.com/andrediashexa/hexarouting/issues/468), open | Reported by the maintainer, with a console screenshot. #450 took the NIC drivers out of the initramfs, and the network and the tuner ran before the cards existed. The drivers go back in, and an upgrade rebuilds a changed initrd. | S |
| **A show longer than the screen stops at --More--** - [#469](https://github.com/andrediashexa/hexarouting/issues/469), open | Asked for by the maintainer. Every `show` pages on a terminal, with the VTY's own pager and never `more` or `less`, whose shell escape would hand a read-only account a shell. `| no-more` turns it off; `-c` and scripts never page. | S |
| **The CGNAT translated a subscriber's traffic to the box itself** - [#470](https://github.com/andrediashexa/hexarouting/issues/470), open | Reported by the maintainer: a VM behind `cgnat inside` could not reach the box. `bpa-in2out` translated traffic to the box's own addresses, and ip4-local dropped the translated source. Traffic to a receive DPO now passes untranslated. | S |
| **The handoff brought up to 0.138.0** - [#471](https://github.com/andrediashexa/hexarouting/issues/471), open | It had stopped at 0.125.1 with two decisions since reversed. It now carries the state at 0.138.0 and what was learnt reaching it. | S |
| **A /0 prefix became a single address** - [#473](https://github.com/andrediashexa/hexarouting/issues/473), open | `1u << 32` is undefined in C, and on x86 it is 1: a /0 in a pool or a bypass was one address. One helper computes a prefix's range now, and /0 is refused where it is typed. | S |
| **Every CGNAT function has a unit test, headers included** - [#472](https://github.com/andrediashexa/hexarouting/issues/472), open | The checker did not read `.h` files; 69 functions in them had no test. Their pure part moved where the plain-cc harness compiles it, and the untested ceiling is 0. | M |
| **`lab/vty.sh` fails three checks on 0.138.1** - [#474](https://github.com/andrediashexa/hexarouting/issues/474), open | An interface block offers `cgnat`, which the lab reads as a leak; and a loaded `router static` never reaches FRR because the load stops at a subinterface the dataplane lacks. Whether each is the lab or the product is the first thing to settle. | S |
| **BPA under real traffic, on a three-VM bench** - [#475](https://github.com/andrediashexa/hexarouting/issues/475), delivered in 0.138.2 to 0.155.17 | The labs drive BPA with VPP's own packet generator in a container; no packet had crossed a box in dynamic mode from hosts opening real connections. Subscribers, the box installed from the ISO and an internet, on bridges with no uplink. **Since 2026-10-11 it is local** - `lab/bench3vm.sh`, three qemu/KVM guests inside the lab's container, the Proxmox bench off-limits - and has measured on 0.153.0: BPA across virtio with real TCP/UDP, every connection the internet saw traced by the syslog records to exactly its subscriber (off run: five checks red); `policy interleaved` even when fresh (max/min 1.14) and 1.14 to 2.2 after six rounds of churn, because the free list is a stack (a model: 2.25 on average, 1.14 with least-loaded); 3.7-5.2 Gbit/s TCP on a shared host; handoff ~0 for TCP and about half for one-way UDP. Numbers in `docs/architecture.md`. [#210](https://github.com/andrediashexa/hexarouting/issues/210)'s last question answered on the same bench (`bench3vm uneven`, 2026-10-20): with 160 subscribers split 80/56/24 over three workers and real retries, `bpa rebalance` on left the crowded worker 2 windows of ~520 unserved against 66-79 off, once [#611](https://github.com/andrediashexa/hexarouting/issues/611) made its demand count subscribers; the lenders paid 11-14 of ~157 windows refused at first, served after a median of 6-9 s. It stays off by default until the same bench runs on an even load and the maintainer decides. | M |
| **`bpa rebalance` lends on a demand that counts packets, never decays and starts from boot** - [#611](https://github.com/andrediashexa/hexarouting/issues/611), delivered in 0.155.17 | Found on #475's bench (`bench3vm uneven`): the tick read `n_exhausted - n_exhausted_seen`, which counted refused packets rather than subscribers, was forgiven only by a loan (a lender refused once never lent again), did not move while the switch was off (enabling it started from every refusal since boot), and let a borrower return an idle loan and borrow it straight back (192 of 211 loans went home unused). The demand becomes the distinct subscribers refused in the last five ticks that still hold no block, emptied while off, less the loans already sitting free; an idle loan stays while its slice still wants one; the log prints every worker. Re-measured on the same bench; whether rebalance becomes the default is the maintainer's decision on those numbers. | S |
| **`bpa rebalance` under an even load: does lending only move a refusal from one slice to another** - [#632](https://github.com/andrediashexa/hexarouting/issues/632), open | #611 was measured on a deliberately uneven set (80/56/24 subscribers); nothing measured every slice short at once, where a loan could only move a refusal. `bench3vm` off and on with an even set, at a load no slice exhausts and at one where all three do, the table beside #611's in `docs/architecture.md`. Whether the rebalance may be on by default follows from it. | M |
| **`bpa rebalance` is a dataplane command nothing saves** - [#633](https://github.com/andrediashexa/hexarouting/issues/633), open | A restart or a reboot turned it off without a word. `rebalance enable\|disable` under `nat` > `cgnat`: committed, rolled back, in `show running-config`, applied at boot and after `system dataplane restart` over `bpa_rebalance_set`, its state on `show cgnat blocks`; `lab/dynamic.sh` asserts it survives a dataplane restart. Still off by default, pending #632. | S |
| **`commit` says a sub-interface has no Linux end when the dataplane already paired it** - [#612](https://github.com/andrediashexa/hexarouting/issues/612), delivered in 0.155.18 | Seen on a customer box committing two VLANs on a passed-through X520: with `lcp lcp-auto-subint on` VPP pairs a new sub-interface of a paired card when it is created, so the commit's own pair add is refused as a duplicate, and the note said routing could not see interfaces FRR listed up with their addresses. The pair table is read before the note; a card VPP will not pair (`pg0`, #461) still gets it. Reproduced and verified on the bench with `ens20.3999`. | S |
| **Management in a VRF refuses a management card the dataplane does not own** - [#613](https://github.com/andrediashexa/hexarouting/issues/613), delivered in 0.155.19 | Seen on a customer VM whose management card is a virtio NIC Linux keeps: `interface ens18 / vrf 100` passed `commit check` and failed at apply ("the dataplane does not have it"), so ifupdown's default stayed in the main table at distance 0 and the dataplane's FIB 0 default was dpo-drop. A Linux-only interface now goes into the VRF by its Linux device alone, moved bare with the #595 waits, its ifupdown/DHCP defaults carried into the VRF's table and back out on a rollback; its `vrf` is read back off the VRF device; it takes `vrf` and nothing else; `commit check` refuses a name neither side has; at boot it is not a missing card. `lab/mgmt-vrf.sh linux` proves it on a plain Linux card. | S |
| **The medium installs `qemu-guest-agent`** - [#614](https://github.com/andrediashexa/hexarouting/issues/614), delivered in 0.156.0 | Asked for by the maintainer: Proxmox VMs with `agent: 1` had no agent inside, so no clean shutdown through it, no frozen backup and no addresses in the panel. A host package, so a Y release with a new medium; `lab/install-iso.sh` asks `guest-ping` through the channel on the installed disk. Upgraded boxes install it with apt. | S |
| **The wiki against the product at 0.156** - [#615](https://github.com/andrediashexa/hexarouting/issues/615), delivered in 0.156.1 | Asked for by the maintainer: the last full pass was #480 at 0.138.5. Seven reviewers checked every page, claim by claim, against docs/, the CHANGELOG and the code, and the same corrections went into PT, EN and ES (the largest: the 256 MB spill, the UDP export through the log container, mode bpa, nat > nat64, the removed collector warning, MTU 1500, operator accounts, management in a VRF, what an upgrade does not carry, lab addresses on public pages). Found on the way: wiki-pull wrote two languages' same-titled pages to one file, so four ES pages had never been in the mirror; fixed and tested. | M |
| **The export spill stops at 256 MB while the installer sells the log volume as outage time** - [#616](https://github.com/andrediashexa/hexarouting/issues/616), delivered in 0.156.7 | Found by #615. Decided by the maintainer: derive the cap from the volume. Each TCP stream's ceiling is now the log volume less max(1 GB, a tenth), shared by the streams enabled, never below 256 MB - 27,059 MB on the default 30 GB, about 267 days of IPFIX over TCP at 200k subscribers (53 of syslog); 256 MB stays where the spill is not a volume of its own (mountinfo, not st_dev: the containers see a bind mount). `show cgnat logging` says where the ceiling came from and how many days it buys. A boot marker the ceiling refused is written again once the backlog is replayed. Found on the way: "over a year" was never true, counted at UDP's ~40 bytes a record where the TCP wire is 53. | S |
| **VTY refusals name an issue number and a repository file** - [#617](https://github.com/andrediashexa/hexarouting/issues/617), open | Found by #615: `radius` under `pppoe` says "since #607" and the `session-limit` refusal names docs/bng.md. Say the consequence instead. | S |
| **`show hardware` tells an installed box to run `systemctl status vpp`** - [#618](https://github.com/andrediashexa/hexarouting/issues/618), open | Found by #615: the wrong unit on an ISO install; and `system dataplane restart`'s help disagrees with two other messages about cards added at runtime. | S |
| **docs/ disagrees with the product in places the wiki audit found** - [#619](https://github.com/andrediashexa/hexarouting/issues/619), open | Found by #615: README.md and docs/bng.md on BNG, context.md on the PEN, appliance.md (containers, RAM floor, SFP setting, package size, upgrade gate), api.md on operator accounts, ha.md's matching fields, snmp-mib.md, lab addresses in docs/routing.md. | S |
| **Wiki pages for what shipped with none, and the lab's card names out of the examples** - [#620](https://github.com/andrediashexa/hexarouting/issues/620), delivered in 0.156.2 | Asked for by the maintainer after #615. Five new pages in PT, EN and ES (NAT64 in operation; PPPoE on the air step by step; management in a VRF; the management API for integrators; the event log to the NOC's syslog), each linked from its index and the pages that mention it; ens18/ens19/ens20/ens21/ens9 replaced by generic names, screens realigned to what the code prints. | M |
| **The management API runs a certificate whose CN is root as root** - [#621](https://github.com/andrediashexa/hexarouting/issues/621), delivered in 0.156.4 | Found by #620. A certificate whose account has uid 0 (root or an alias) is refused UNAUTHENTICATED unless the new `api permit-root yes` (default no) - not abolished, since root keeps the host's file doors no other account has. A CN naming no account is refused UNAUTHENTICATED up front instead of UNAVAILABLE from a session that could not start. The server reads the setting from api.env per call, keyed on its stat; `lab/api-grpc.sh` asserts both refusals and the setting turning live. Not a field of `ApiConfig` (a proto change, left for a decision). | S |
| **PPPoE: session addresses no CGNAT pool covers are accepted, and commit check may skip the PPPoE checks** - [#622](https://github.com/andrediashexa/hexarouting/issues/622), open | Found by #620. On `fix/pppoe-addresses-no-cgnat-pool-covers`: the `pppoe`/`aaa` refusals were asked only by the apply, after the CGNAT was written, so `commit check` passed what `commit` refused - now one path; an `address-pool` no CGNAT pool covers (VRF 0 or every VRF; a prefix-list-inside deny counts) is refused, because bpa-in2out drops those sessions' traffic, not routes it; `dynamic-authorization listen` on an address the host lacks is refused, since accel-ppp's failed bind is silent. | S |
| **commit check suggests a blackhole spelling router static refuses** - [#623](https://github.com/andrediashexa/hexarouting/issues/623), open | Found by #620: 'ipv6 route <pfx> blackhole' is FRR's; router static takes '<pfx> next-hop blackhole'. | S |
| **The installer does not know the live medium renamed the cards** - *delivered in 0.139.0, [#476](https://github.com/andrediashexa/hexarouting/issues/476)* | On a live boot with no DHCP every card is the dataplane's and is called `xdp-<name>`; the installer refuses `mgmt-interface=ens18` and its menu offers names the installed box will not have. Found installing the #475 bench. A Y release. | S |
| **Every `exit` after a commit warned about discarded changes** - *delivered in 0.138.5, [#477](https://github.com/andrediashexa/hexarouting/issues/477)* | Entering an interface left an empty FRR block in the candidate that FRR never keeps, so candidate and running never matched again and the warning that protects uncommitted work was printed after every commit. Found on the #475 bench. | S |
| **The box ignored an ACPI shutdown** - *delivered in 0.140.0, [#478](https://github.com/andrediashexa/hexarouting/issues/478)* | No logind on a minbase medium, so the power key - a hypervisor's Shutdown - reached the kernel and went nowhere. A product-file service watches the button now; it needs the medium and install.sh, so a Y release. | S |
| **The public name is prismarouting.com.br** - *delivered in 0.138.6, [#479](https://github.com/andrediashexa/hexarouting/issues/479)* | The maintainer pointed it at the wiki host through Cloudflare. The origin answers it unchanged; the product, the tools and the pages still named the old host. The old name keeps answering for the boxes already installed. | S |
| **The wiki against the product at 0.138** - *delivered in 0.138.7, [#480](https://github.com/andrediashexa/hexarouting/issues/480)* | The first pass over every page since v0.76.1, claim by claim against docs/ and the code, and six pages for what shipped with none. | M |
| **`commit` arguments swallow each other** - *delivered in 0.138.10, [#481](https://github.com/andrediashexa/hexarouting/issues/481)* | `commit diverge` also acknowledges `cutoff`; `commit comment x confirmed 5` opens no confirm window. Found by the wiki pass. | S |
| **A refusal names a command the prompt refuses** - *delivered in 0.138.12, [#482](https://github.com/andrediashexa/hexarouting/issues/482)* | The dataplane-card reason still says `no dataplane interface`, gone since 0.130.0; the `no interface` help text describes the old behaviour. | S |
| **A reserve port answered "nothing was ever translated here"** - *delivered in 0.138.8, [#483](https://github.com/andrediashexa/hexarouting/issues/483)* | The translation screen - the court-order answer - denied ports of a deterministic pool's reserve that were translated. | S |
| **A policy term naming a missing list matches every route** - *delivered in 0.138.9, [#484](https://github.com/andrediashexa/hexarouting/issues/484)* | One mistyped list name in a BGP export compiles to a clause with no match: the whole table announced. The check that says so exists and nothing calls it. | S |
| **NAT64: port blocks for an IPv6-only subscriber** - [#485](https://github.com/andrediashexa/hexarouting/issues/485), open, **phases 1-6 delivered in 0.150.0, 0.150.1 (FTP64) and 0.150.2 (PREF64, 464XLAT); reopened 2026-10-05 by the maintainer: proof on a real box with an IPv6 subscriber, X520 throughput, IPv6 VRRP for HA; IPv6 VRRP with a NAT64 failover measured in lab/ha-nat64.sh and ListTop with a NAT64 subscriber proven live (items 3 and 4) on `feat/485-nat64-ha`, the real box and the X520 (items 1 and 2) still open** | Asks to take stateful NAT64 back out of #31's "not planned": it is CGNAT with an IPv6 inside - the same scarce IPv4 pool shared by port, the same court-order obligation - and the PLAT an IPv6-only FTTH or mobile access needs. DS-Lite, MAP and NPTv6 stay out. The maintainer accepted it onto the roadmap on 2026-09-28 and said it is not the current focus: nothing is started until it is taken from here. | L |
| **NAT64 in its own hierarchy: `nat > nat64`, its own show/clear and API area** - *delivered in 0.151.0, [#572](https://github.com/andrediashexa/hexarouting/issues/572)* | The maintainer's decision of 2026-10-05: NAT64 leaves `nat > cgnat` for `nat > nat64 > pool`, with its own screens and a `nat64` API area (breaking for clients); a NAT64 pool written inside `cgnat` is refused, with the new form named; logging stays shared. | M |
| **A pool's `mode dynamic` becomes `mode bpa`** - *delivered in 0.151.0, [#573](https://github.com/andrediashexa/hexarouting/issues/573)* | The maintainer's decision of 2026-10-05, for cgnat and nat64 pools: BPA is the dynamic mode, so the statement says so. A saved `mode dynamic` is migrated on load (10.95.200.198 has one); typed, it is refused naming `mode bpa`. The API's mode reads "bpa" (breaking); log records do not change. Ships with #572. | S |
| **An opt-in setting for SFP+ modules ixgbe does not list** - *delivered in 0.151.2, [#574](https://github.com/andrediashexa/hexarouting/issues/574)* | Measured on .166 (X520, 2026-10-05): ixgbe refused the card's SFP+ module at boot and the box came up with no X520, then with no management (#575). The maintainer's decision: a product setting, off by default - `system` > `hardware` > `unsupported-sfp allow`, on the kernel command line from the next boot. | S |
| **A card missing at boot must not take the whole configuration down** - *delivered in 0.151.5, [#575](https://github.com/andrediashexa/hexarouting/issues/575)* | Measured on 10.40.200.166 on 2026-10-05: the X520 missing at boot (#574) made the box refuse its whole saved file, the management interface with it, and the box went dark. The maintainer's decision: apply what does not depend on the missing card, report what was left out (console, journal, API), apply it when the card appears, and never trim the file. | M |
| **Dataplane restart with an AF_XDP hot card: the card comes back as `xdp-<name>` and the management card is left out** - *delivered in 0.151.4, [#576](https://github.com/andrediashexa/hexarouting/issues/576)* | Measured on .166 (0.151.1): with no hot-card record the restart did not rename `xdp-enp1s0` back, the tuner wrote that name, and `enp6s18` was given back to Linux and not claimed again - the box went dark. | S |
| **The VTY still says `dynamic` for a BPA pool in its warnings** - *delivered in 0.151.3, [#577](https://github.com/andrediashexa/hexarouting/issues/577)* | #573 follow-up: the no-log-export warning reads "dynamic"; the maintainer's decision was "bpa" in every screen. | S |
| **A saved VLAN with a CGNAT side failed to load at boot** - *delivered in 0.151.3, [#578](https://github.com/andrediashexa/hexarouting/issues/578)* | Measured on .166 (0.151.2): the apply turned the CGNAT side on before creating the sub-interface, so a saved `enp1s0.801` with `cgnat inside` failed every boot and the box came up with nothing. The side of an interface the same commit creates is applied after the creation. | S |
| **`ip address` typed in an interface block goes to FRR unread** - *delivered in 0.151.7, [#579](https://github.com/andrediashexa/hexarouting/issues/579)* | Found on .166 and by prisma-web's schema check: FRR's `ip address` inside a Prisma interface block was passed to FRR, reached the dataplane through the Linux pair, and left the running configuration holding the address twice; removing it later took the address away. The VTY should refuse it naming `ipv4 address`. | S |
| **Management in a VRF of its own** - *delivered in 0.152.4, [#580](https://github.com/andrediashexa/hexarouting/issues/580)* | The maintainer's request of 2026-10-05 for .166: management (enp6s18, 10.40.200.166/24 via 10.40.200.1) in its own VRF, so the main table carries the subscribers' default via the SW-CORE on VLAN 802, with SSH, the API, SNMP and the box's own outbound traffic following management. | M |
| **`ssh listen-address` takes one address; a VTY ssh commit drops SSH over IPv6** - *delivered in 0.152.5, [#593](https://github.com/andrediashexa/hexarouting/issues/593)* | Found finishing #580: any `ssh` setting committed from the VTY writes `ListenAddress 0.0.0.0`. To take a list, v4 and v6, as #582 did for SNMP and the API. | S |
| **Management VRF: IPv6 management can stay unreachable for more than 20 s right after the card moves into the VRF** - *delivered in 0.152.6, [#594](https://github.com/andrediashexa/hexarouting/issues/594)* | lab/mgmt-vrf.sh failed 2 of 4 runs on 0.152.4, always on IPv6 after the first move. Measured: VPP 26.06 moves an interface to another IPv6 table without its Accept on the solicited-node group, so every multicast neighbour solicitation for its addresses was dropped; the plugin now moves those paths with the interface on every IPv6 table move (management and tenant VRFs). The lab makes the gateway learn the address afresh in every phase and passes 10 of 10. | S |
| **Management VRF: under load, the VRF's IPv6 default sometimes never reaches the kernel after the move** - *delivered in 0.152.7, [#595](https://github.com/andrediashexa/hexarouting/issues/595)* | Found fixing #594: 2 runs in about 51, with many labs at once, zebra left the connected route inactive and the static default unresolved. Measured: removing a VRF device with its card still in it made zebra keep a stale kernel route and strand a node of the VRF's table as "queued" forever. The box now moves a card between VRFs with no address on it, waits for zebra on each side, and removes a VRF only once zebra has let go of it; `lab/mgmt-vrf.sh loaded` passes 20 of 20, `unsettled` is red. | S |
| **The box suggests its own tuning: `show system tuning advice`, with hypervisor pinning snippets when virtualized** - *delivered in 0.152.8, [#596](https://github.com/andrediashexa/hexarouting/issues/596)* | Asked by the operator on 2026-10-08, from 10.40.200.166: its workers ran uneven (2.41M-3.29M loops/s idle) with 7.7% steal until a hookscript written by hand pinned each vCPU to one host thread on the NIC's node. The box now reads its topology, virtualization, cards, queues and layout, measures loops/s and steal over a window without clearing a counter, says what is wrong with the measurement and threshold beside it, the VTY lines to change, and on a VM a Proxmox hookscript, `qm set` lines and a libvirt `<cputune>` from its own vCPU roles; the sizing table is the tuner's own `plan()`. Typed in the API as GetTuningAdvice. | M |
| **GetSystem: CPU topology and usage of every logical CPU, in history too** - *delivered in 0.152.9, [#598](https://github.com/andrediashexa/hexarouting/issues/598)* | Asked by prisma-web on 2026-10-08: sockets, cores, SMT, NUMA and each logical CPU's plane in SystemInfo (`cpu_topology`), plus per-CPU busy and steal from /proc/stat with a `polling` flag (workers keep busy_ratio), read by the API's sampler, in `cpu_usage` and in GetHistory with `cpus`. From the same topology reader as `show system tuning advice` (#596); `show system cpu cores` at the prompt. | M |
| **Tuning advice: no queue finding for the management card or a down card** - *delivered in 0.152.9, [#599](https://github.com/andrediashexa/hexarouting/issues/599)* | Found on 10.40.200.166: "fewer queues than workers" for enp6s18 (the management card, in VRF mgmt) and enp6s19 (down, unconfigured), each with a host-queue and a dataplane-restart remedy that gain nothing. A card in the management VRF, shut down, or with no address and no CGNAT side (sub-interfaces and bundles counted) is now "checked and fine" with the reason; a forwarding card short of queues still warns. | S |
| **The ISO's boot entries put the console on ttyS0 too, so a serial-only install sees the installer** - *delivered in 0.153.0, [#600](https://github.com/andrediashexa/hexarouting/issues/600)* | Found installing 0.152.0 on a Proxmox VM driven over its serial port: seven minutes of silence until the GRUB line was edited by hand, because the medium's entries carried no `console=` and every lab booted it with `-kernel` and a command line of its own. The entries now carry the installed box's console words (ttyS0 last, so /dev/console is serial), GRUB draws its menu on serial and screen, and `lab/install-iso.sh` boots the medium through its own GRUB, default entry, and reads the VTY on the serial port and on tty1. | S |
| **`system upgrade`'s download: progress, a crawl or stall dropped and resumed, a bad sum retried once** - *delivered in 0.153.3, [#602](https://github.com/andrediashexa/hexarouting/issues/602)* | Seen on 10.234.200.166 on 2026-10-11: the VTY's one connection to the releases' front ran at ~50 KB/s for 16 minutes, printing nothing, while curl on the same box had the 189 MB in 21 s; two days earlier one download did not match its sha256 and the next did. The download now prints its progress every 5 s, drops a connection that brings nothing for 30 s, stays under 125 KB/s for 30 s or ends early, and asks the rest with a Range on a new connection (name resolved again, the dropped address last), six connections at most, the last kept however slow; a 200 to a resume starts again from 0; a sum that does not match is downloaded once more before the refusal. The API's Upgrade stream carries each row as a DOWNLOAD, the progress with its numbers. | S |
| **BPA policy interleaved: after churn the spread across public addresses drifts to 2x** - *delivered in 0.153.5, [#603](https://github.com/andrediashexa/hexarouting/issues/603)* | Measured on the #475 bench: max/min holders per public address 1.00 full, 1.67-2.2 after six churn rounds against 1.14 possible, because each worker's free blocks were a stack. An arrival now takes a free block on the address with the fewest subscribers pool-wide (per-address free lists, a tournament per slice, per-worker load cells); on the bench upgraded to the change, 1.143 - the most even possible - at every one of twelve churn rounds. Cost measured with `make bench-dyn`: 93-400 ns an allocation against 2-9 ns for the stack. | M |
| **The release site's latest/ has no ISO after a patch release** - *delivered in 0.153.4, [#604](https://github.com/andrediashexa/hexarouting/issues/604)* | Found by the #475 bench: after 0.153.1, latest/ holds only the upgrade artifact, so a new install that follows latest/ finds no medium. latest/ is now a directory of links offering the newest ISO and the newest upgrade package, each with its sha256, each moving forward on its own; `test/test_publish_release.sh` holds a Z after a Y keeping the Y's ISO. | S |
| **show hardware says the management card is the only card and the dataplane will claim it, on a box with two data cards** - *delivered in 0.153.4, [#605](https://github.com/andrediashexa/hexarouting/issues/605)* | Found by the #475 bench on 0.153.0: the screen contradicted the box, which kept the management card as reserved. The screen counted Linux's list, which lacks every card the dataplane took; it now adds the cards the tuner claimed (startup.conf's `dev` stanzas), applies the tuner's rule, and names the claimed cards and the one reserved for Linux. | S |
| **lab ipfix: the log rings' segment cannot be read from outside VPP** - [#606](https://github.com/andrediashexa/hexarouting/issues/606), open | Red on three checks since 0.150.0 (green at 0.149.33, red at 0.150.0, every tag after). The segment and prisma-logd were right; the lab's reader, `lab/log_rings.py`, still required layout version 3 and 52-byte events after #485 made them 4 and 68, and nothing held it to `bpa_log_ring.h`. It now takes the layout from logmon; `test/test_log_rings.py` hands the plugin's own segment (0, 1, 4 workers) to every reader; `lab/log-container-streams.sh` proves IPFIX/TCP and syslog through the log container. | S |
| **A login during the management container's recreate showed a Python traceback** - *delivered in 0.151.6, [#581](https://github.com/andrediashexa/hexarouting/issues/581)* | Reported by the maintainer with a screenshot from .166: a login in the ~3 s an upgrade recreates the management container met a refused broker socket. `vtyattach` now waits up to 20 s, says so once, and falls back to a shell with a sentence. | S |
| **SNMP and the management API listen on one address only; IPv6 is written wrong** - *delivered in 0.151.8, [#582](https://github.com/andrediashexa/hexarouting/issues/582)* | The maintainer's request for .166: SNMP and the API on the management interface's IPv4 and IPv6 addresses at once. Today each takes one `listen-address`, and an IPv6 one is written in a form snmpd and the socket unit refuse; listening on every address would open them on the public interfaces. | S |
| **`make test` reaches the network: a slow Debian mirror hangs it** - *delivered in 0.151.11, [#583](https://github.com/andrediashexa/hexarouting/issues/583)* | Twice on 2026-10-05 `make test` hung ~20-30 min in test_release_gate.sh, which runs the real kernel-current.sh and its `apt-get update` in a container with no timeout. A test must not wait on a mirror: stand kernel-current.sh in, or give it an offline mode. | S |
| **IPv6 listening follow-up: snmpd needs `com2sec6`; a running API's address could not be changed** - *delivered in 0.151.9, [#584](https://github.com/andrediashexa/hexarouting/issues/584)* | Found applying #582 on .166: a v6 SNMP query timed out for want of `com2sec6`, and every change of a running API's listen-address rolled back because systemd will not restart a socket whose service runs, leaving the API on `[::]`. | S |
| **Junos-style `replace pattern` and `rename` in configuration mode** - *delivered in 0.151.13, [#585](https://github.com/andrediashexa/hexarouting/issues/585)* | Asked by the operator on 2026-10-05. `replace pattern <old> with <new> [upto n]` is a regex substitution over the candidate, or over one hierarchy level. `rename` renames one identifier and every reference to it. Both stage into the candidate only and pass the same checks as typed lines. A refused result leaves nothing behind. | M |
| **The BPA no-export warning at every commit is noise** - *delivered in 0.151.10, [#586](https://github.com/andrediashexa/hexarouting/issues/586)* | The operator of .166 asked for it gone. Whether the box exports is still answered by `show cgnat logging` and the selftest. | S |
| **A VTY commit wrote snmpd.conf and never restarted snmpd** - *delivered in 0.151.10, [#587](https://github.com/andrediashexa/hexarouting/issues/587)* | The VTY in the management container saw no `/run/systemd/system` and skipped the restart; the VTY now asks the host through its door (`test -d /run/systemd/system`). | S |
| **A Prisma `show log` of what happened on the box** - [#588](https://github.com/andrediashexa/hexarouting/issues/588), open, **phase 1 (the record, bounded and kept across reboots; commits, rollbacks, confirm expiries, upgrades, reboots and restarts asked, and every dataplane and routing start with its cause; `show log` with last/since/severity/source and `\| match`; ListEvents and the cause in GetSystem; lab/show-log.sh) in 0.151.14; phase 2 (what the box sees happen, from a watcher on the host that compares readings: links up and down, administrative or the wire, and sub-interfaces; modules in, out and past their thresholds; BGP and BFD sessions with FRR's reason and bfdd's diagnostic; CGNAT pools out of blocks; the log exporter's collector lost and found; logins and failed logins from wtmp and btmp; SNMP and API settings applied or refused; the dataplane given up on; flapping held and counted; `show log kind`, ListEvents' `kind`, `subject`, `reason`; lab/show-log-watch.sh) in 0.152.0; phase 3 (what stands when the watcher starts, said once a boot; `system` > `logging`, remote syslog destinations sent by the watcher from the record, and `show system logging`; `monitor log` and the API's WatchEvents; the poolExhausted and transceiverStateChange notifications beside IF-MIB's and bgpd's; lab/system-logging.sh) in 0.152.2; the BFD notification (BFD-STD-MIB's `bfdSessDown`/`bfdSessUp`, from this watcher) in 0.152.3 with #559; the last phase (the cards Linux holds - their links, and their modules through the kernel's module EEPROM interface, a virtio card quiet - and a link flap between two readings from counts of the link's changes, the plugin's `show bpa link-changes` and Linux's carrier counts) in 0.152.11; nothing left - [docs/logging-events.md](logging-events.md)** | Asked by the operator on 2026-10-05. `show logging` is FRR's per-daemon logging configuration and says nothing about the box. Wanted: one time-ordered log of commits, link/SFP, BGP/BFD, restarts with their cause, upgrades, CGNAT exhaustion and logins, with filters, without door and timer noise, configured as `system logging`, kept across reboots and readable over the API. | L |
| **CGNAT `prefix-list-inside` / `prefix-list-outside`** - *delivered in 0.151.12, [#589](https://github.com/andrediashexa/hexarouting/issues/589)* | Asked by the operator on 2026-10-05. Prefix-lists with per-entry descriptions and Junos-style `insert ... before/after` and `resequence`. Inside: a deny passes untranslated. Outside: permits minus denies. A side is given directly or by its list, never both. | M |
| **Transceivers: an SFP's optical levels (DDM) on a card the dataplane owns** - *delivered in 0.151.15, [#590](https://github.com/andrediashexa/hexarouting/issues/590)* | Found chasing CRC errors on .166: the box cannot show its own module's temperature, TX/RX power or thresholds, because DPDK owns the card and only the identity page is read. Wanted: `show interface <name> transceiver`, the API, SNMP, and Zabbix items and triggers. | M |
| **Default MTU 1500 instead of VPP's 9000; installed boxes keep 9000, pinned at upgrade** - *delivered in 0.152.1, [#592](https://github.com/andrediashexa/hexarouting/issues/592)* | Decided with the operator on 2026-10-06: on 10.40.200.166 `tcp-mss auto` resolved to 8960 because nothing set a default MTU and VPP's is 9000. New boxes start at 1500; an upgrade pins `mtu 9000` on interfaces that have none, so nothing changes by itself; and that box keeps VPP's 9000 frame (`mtu` is the L3 MTU, the card's receive frame comes from `default-mtu`). | S |
| **A box with `snmp listen-address` on an interface did not come up** - *delivered in 0.151.17, [#591](https://github.com/andrediashexa/hexarouting/issues/591)* | Measured on .166: the boot's load applied SNMP before the interfaces, snmpd could not bind the management address, and the failure stopped the whole load. SNMP is now a warning at boot and is tried again after the interfaces. | S |
| **Boot: "the SNMP settings were refused" at every boot of a box whose `snmp listen-address` is not up yet** - *delivered in 0.153.7, [#601](https://github.com/andrediashexa/hexarouting/issues/601)* | Seen on .166 at every reboot and dataplane restart: snmpd could not bind the management address before the interfaces, the record said "refused", and the #591 retry applied the same configuration nine seconds later. The boot's SNMP failure is now recorded only by the retry, once; an address not up yet is waited for (at most 15 s) and said on the journal only; one that never comes is the refusal, named. A commit typed at the VTY is refused at once, as before. | S |
| **A tuning change forwards nothing for one boot** - *delivered in 0.138.13, [#486](https://github.com/andrediashexa/hexarouting/issues/486)* | Changing the worker count gave a boot with DPDK off although hugepages and some isolation were in place; the box could run the plan that fits what is isolated now. Measured on the #475 bench. | S |
| **Every packet on a virtio guest crossed to another worker** - *delivered in 0.138.11, [#487](https://github.com/andrediashexa/hexarouting/issues/487)* | VPP polls RX queue q on the thread after the one that transmits on TX queue q, and the host's tap steers a flow to the queue the guest last sent it on, so on the #475 bench 1.5 M of 1.5 M packets per worker were handed off. Attaching the CGNAT now places each RX queue on its TX twin's thread: 45 handed off of 11.5 M, and bpa-in2out from 1679 to 1235 clocks/packet. | S |
| **Where this stands, at 0.140.0** - [#488](https://github.com/andrediashexa/hexarouting/issues/488), open | This roadmap still called open the issues released on 2026-09-28, and docs/handoff.md described 0.138.0. Both brought to 0.140.0. | S |
| **Every packet paid a FIB lookup to learn it was not for the box** - *closed on the -O2 measurement, [#489](https://github.com/andrediashexa/hexarouting/issues/489)* | bpa-in2out measured ~25% dearer than at 0.67.0; about half of it is #470's per-packet FIB lookup, now asked of a small set of the box's own addresses first (median 498 -> 437 clocks at 64 bytes). The other half is spread across many releases and below what this machine can resolve. | S |
| **The CGNAT plugin shipped at -O0** - *delivered in 0.141.0, [#490](https://github.com/andrediashexa/hexarouting/issues/490)* | CMakeLists.txt never set a build type, so every release built the plugin with no optimisation. At -O2 bpa-in2out is 3.6x cheaper (408 -> 114 clocks/packet) and the whole VPP path half the cycles. The build defaults to RelWithDebInfo, and build-iso.sh and build-upgrade.sh refuse a plugin whose debug info does not show -O. The first -O2 build also showed an empty DHCP lease file crashing the dataplane. A Y release. | S |
| **A collector VM, and a page to ask it who held an address** - *delivered in 0.140.5, [#491](https://github.com/andrediashexa/hexarouting/issues/491)* | Asked by the maintainer: a VM beside the #475 bench that receives the box's IPFIX (nfcapd) and syslog (rsyslog), with a page that answers which subscriber held a public IP and port at a time. Lab infrastructure in lab/collector/; ships in no medium. | S |
| **The syslog stream was cut mid-message after 12576 bytes** - *delivered in 0.140.3, [#492](https://github.com/andrediashexa/hexarouting/issues/492)* | The TCP exporter dropped sent messages from its buffer by the IPFIX length field on the syslog wire too; "211 <134>1" reads as 12576, so the stream and the spill file began mid-message after any reconnection. Found building the #491 collector. | S |
| **Records written after the collector closes are counted as sent and lost** - *delivered in 0.140.4, [#493](https://github.com/andrediashexa/hexarouting/issues/493)* | The exporter sends into a connection whose peer has closed; the kernel takes the bytes and the RST discards them. 50 allocations lost in lab/syslog-reconnect.sh with every counter saying delivered. | S |
| **A physical card on uio never reached the dataplane container** - [#494](https://github.com/andrediashexa/hexarouting/issues/494), open | On a box with no IOMMU the card is bound to uio_pci_generic, and the EAL has to write its PCI config through a /sys the container sees read-only, behind Docker's AppArmor profile. Only virtio ever worked. Found on an X520 passed through to a VM with no vIOMMU; reproduced with an e1000e. | S |
| **A graphical interface for the box** - [#495](https://github.com/andrediashexa/hexarouting/issues/495), open, **accepted and deferred** | Asked by the maintainer: a web interface from which all of the box is managed, driving the VTY's own candidate, commit and rollback rather than a second configuration. Scope questions are the maintainer's, on the issue. | L |
| **Monitor everything the box does over SNMP** - [#496](https://github.com/andrediashexa/hexarouting/issues/496), open, **planned** | Asked by the maintainer. docs/snmp-plan.md is the plan: today the view answers only NAT-MIB's timeouts and six aggregates, the dataplane's cards are outside IF-MIB and FRR has no SNMP module. AgentX subagents for the dataplane (stats segment), FRR and the product's own MIB, NATV2-MIB for the CGNAT, notifications, SNMPv3 views, six phases. Phases 1-4 and 6 delivered; phase 5's last half - ENTITY-MIB, ENTITY-SENSOR-MIB and the modules' thresholds, `entConfigChange` - on `feat/496-phase5-entity`, measured against .166's X520. Fans and power supplies are not served: no physical box with them to read. | L |
| **SNMP phase 1a: the box answers who it is, its CPU, memory and disks** - *delivered in 0.141.3, [#497](https://github.com/andrediashexa/hexarouting/issues/497)* | The first slice of #496: the view admits the system group, HOST-RESOURCES-MIB and UCD-SNMP-MIB, sysDescr names the release, and the retention log's filesystem has a disk threshold. The agent took UCD's 2021 for the operator's PEN once it was in the view; it reads its own registration now. | S |
| **SNMP phase 1b: the dataplane's interfaces in IF-MIB** - *delivered in 0.141.5, [#498](https://github.com/andrediashexa/hexarouting/issues/498)* | net-snmp's IF-MIB reads Linux, which does not have the dataplane's cards. The agent serves ifTable/ifXTable above net-snmp's module: VPP's interfaces from the statistics segment through vpp_get_stats, the cards Linux holds from /sys, 64-bit counters, a stable ifIndex. | M |
| **On an installed box the SNMP agent could not reach the dataplane** - *delivered in 0.141.4, [#499](https://github.com/andrediashexa/hexarouting/issues/499)* | snmpd runs as Debian-snmp, which could not connect to VPP's root:vpp sockets nor read the 0600 snmpd.conf for the operator's enterprise number: every CGNAT object answered as absent on a real box. lab/snmp.sh ran snmpd as root and passed. | S |
| **A configuration with many interfaces parses in quadratic time** - *delivered in 0.141.6, [#500](https://github.com/andrediashexa/hexarouting/issues/500)* | Config.parse took the union of fourteen interface maps once per interface header: 20,000 interfaces spent 2 min 44 s in the tuner at boot, and every load and commit parse the same file. Taken once, 0.45 s. | S |
| **IF-MIB's unicast packet counters read 0 where the driver does not count by type** - *delivered in 0.141.7, [#501](https://github.com/andrediashexa/hexarouting/issues/501)* | Found verifying 0.141.5 on the X520 box: virtio and ixgbe leave VPP's per-type counters at 0, and ifInUcastPkts was a flat line on a card carrying traffic. The total is the unicast count where no type is filled. | S |
| **SNMP phase 3: routing over SNMP from FRR** - [#502](https://github.com/andrediashexa/hexarouting/issues/502), open | BGP4-MIB, OSPF-MIB, OSPFV3-MIB and ISIS-MIB served by the daemons themselves over AgentX, with frr-snmp in the image and snmpd as master. `agentx` follows `snmp enabled`: FRR refuses `no agentx`, and with no master every daemon warns every 15 s. An image change: a Y release. | M |
| **SNMP: OSPFv3 verified, and the FIB's size without the FIB** - [#503](https://github.com/andrediashexa/hexarouting/issues/503), open | #502 served OSPFV3-MIB and verified it in no lab; lab/igp.sh reads ospfv3NbrState full now. The view admits ipCidrRouteNumber and inetCidrRouteNumber and not the route tables, which a full table makes a million rows. | S |
| **PRISMA-ROUTING-MIB: the CGNAT, its records and the box** - *delivered in 0.143.0, [#504](https://github.com/andrediashexa/hexarouting/issues/504)* | Asked by the maintainer. The product's MIB, printed by `show snmp mib` at the box's enterprise number: pools, drops, sessions, the logging transports, the running build. The dataplane keeps the numbers in the statistics segment where they change; the agent walked every subscriber before. A Y release. | L |
| **PRISMA-ROUTING-MIB, second part: HA, LACP, identity sources, workers** - *delivered in 0.143.1, [#505](https://github.com/andrediashexa/hexarouting/issues/505)* | The features the analysis for #504 found an NMS cannot see: VRRP state and the peer's agreement, LACP members in the bundle, identity sources' freshness, per-worker load, session capacity, forwards, the self-test. | M |
| **The compare screen printed secrets, and `no snmp <setting>` was refused** - [#506](https://github.com/andrediashexa/hexarouting/issues/506), *delivered in 0.143.2* | `show configuration compare` showed the SNMP community in clear where `show running-config` blanks it; each diff line is blanked after the diff. `no snmp enterprise-number` reached FRR as an unknown command, so a number set by mistake could never be removed. Found on the X520 box. | S |
| **SNMP notifications: the box tells the NMS when something changes** - [#507](https://github.com/andrediashexa/hexarouting/issues/507), *delivered in 0.143.3* | Per-destination traps or informs: linkUp/linkDown, BGP from bgpd, and monitors on PRISMA-ROUTING-MIB for VRRP, pools, refusals, the records' transports, bundles and a stale dataplane. | M |
| **PRISMA-ROUTING-MIB served by default, under 32473 for now** - [#508](https://github.com/andrediashexa/hexarouting/issues/508), *delivered in 0.143.4* | The product's IANA number was applied for on 2026-09-29; until it arrives the MIB is served under IANA's documentation number (RFC 5612), not written into configurations, so replacing it moves every box. | S |
| **OSPF's and a records transport's notifications, received in a lab** - [#509](https://github.com/andrediashexa/hexarouting/issues/509), *delivered in 0.143.5* | Sent since 0.143.3 and never seen arriving; lab/routing.sh receives ospfNbrStateChange, lab/snmp-traps.sh recordsTransportChange from a collector that connects and leaves. | S |
| **A box could come back from a reboot with no card paired** - [#510](https://github.com/andrediashexa/hexarouting/issues/510), *delivered in 0.144.0* | The dataplane container lost /dev/net/tun and /dev/vhost-net on the first systemctl daemon-reload: loaded before their modules, their /dev/char links did not exist and systemd left them out. Both modules are loaded before the containers start. Found on the X520 box and reproduced on prisma-bench. | S |
| **SNMP answers v2c and v3 only** - *delivered in 0.144.1, [#511](https://github.com/andrediashexa/hexarouting/issues/511)* | By the maintainer's decision: communities through VACM bound to v2c, so a v1 request with the right community gets no answer. | S |
| **NATV2-MIB (RFC 7659), aggregate only** - *delivered in 0.144.2, [#512](https://github.com/andrediashexa/hexarouting/issues/512)* | The IETF's own CGNAT MIB, one instance per pool: instance, pool and pool-range tables, no per-subscriber or per-mapping table, by the maintainer's decision. | M |
| **The worker cap as a VTY statement (`system cpu workers <n>`)** - *delivered in 0.146.1, [#517](https://github.com/andrediashexa/hexarouting/issues/517)* | Asked for by the maintainer: `PRISMA_MAX_WORKERS` had no statement, so leaving cores to Linux - what a VM sharing its host needs - meant editing tune.env by hand. Now beside `control-plane`, `main-thread` and `cgnat-workers`, and in `show system cpu`. | S |
| **A live, full-screen chart of each interface's traffic (`monitor interface`)** - *delivered in 0.147.0, [#519](https://github.com/andrediashexa/hexarouting/issues/519)* | Asked for by the maintainer: a view that redraws in place until `q`, one multi-row chart per interface in bit/s with packets, errors and drops beside it; `show interface utilization` stays for scripts. | M |
| **A commit that does not spend its time starting vat2** - *delivered in 0.146.1, [#520](https://github.com/andrediashexa/hexarouting/issues/520)* | `commit check` with nothing changed takes 15.5 s on the X520 bench, 12.7 s of it in 96 `vat2` processes asking the same questions again; read the dataplane once per commit. | M |
| **BGP4V2-MIB: IPv6 BGP peers over SNMP** - *delivered in 0.144.5, [#521](https://github.com/andrediashexa/hexarouting/issues/521)* | bgpd's BGP4V2-MIB in the view, so IPv6 and unnumbered peers - which BGP4-MIB cannot hold - are polled like IPv4 ones. | S |
| **IP-MIB: the dataplane's addresses under the IF-MIB ifIndex** - *delivered in 0.145.1, [#522](https://github.com/andrediashexa/hexarouting/issues/522)* | net-snmp's IP-MIB lists the addresses under the linux_cp taps' Linux ifIndex, which no IF-MIB row has; served from the dataplane under the agent's ifIndex, with the forwarding scalars, `ipAddrTable`, `ipAddressTable` and `ipAddressPrefixTable`. | S |
| **An upgrade leaves snmpd.conf as the release before wrote it** - *delivered in 0.145.2, [#523](https://github.com/andrediashexa/hexarouting/issues/523)* | Found on the X520 bench after 0.144.2 -> 0.145.1: the new MIBs were not served until an SNMP setting changed. The file is rewritten whenever it differs from what this release writes, at the boot's load. | S |
| **SNMP phase 4: the box's own state - tuning, self-test, commits, audit** - *delivered in 0.147.1, [#524](https://github.com/andrediashexa/hexarouting/issues/524)* | PRISMA-ROUTING-MIB `prTuning`, `prSelfTest`, `prConfig`, `prAudit`, from state files the self-test and the VTY write where the agent may read and the dataplane's trail check; four notifications and the Zabbix items. Logins left out: their source is root-only. | M |
| **A save from the VTY's container dropped SNMP** - *delivered in 0.147.4, [#525](https://github.com/andrediashexa/hexarouting/issues/525)* | Found on the X520 bench: the container cannot see `/etc/snmp`, read that as SNMP off, and a `save` wrote it into the file the next boot applied. Read through the host's door for root; a session that cannot read it says so, keeps the saved file's SNMP, and refuses to erase it. | S |
| **The VTY prompt says the box's hostname** - *delivered in 0.148.0, [#526](https://github.com/andrediashexa/hexarouting/issues/526)* | Reported by the maintainer: after `hostname` the prompt still said `prisma>`. It says the box's name now, `prisma>` only on the installer's default name; the install lab waits for the installed name's prompt. | S |
| **A commit reaches the dataplane over one API connection, not a vat2 per message** - *delivered in 0.148.0, [#527](https://github.com/andrediashexa/hexarouting/issues/527)* | Asked for by the maintainer: a change should take effect faster. One vpp_papi connection per VTY session instead of a vat2 process per message (~130 ms each on the X520 bench, 50 of them in a one-line commit), vat2 as the fallback, and one reading of the running configuration per commit. | M |
| **system upgrade leaves the VTY on the previous release until a reboot** - *delivered in 0.148.0, [#528](https://github.com/andrediashexa/hexarouting/issues/528)* | Found verifying #525 on the X520 bench: the upgrade replaced the host's files but the VTY's container kept the previous image until the containers unit started again. The upgrade now recreates the management container alone on the new images, detached, and says the dataplane waits for a reboot. | S |
| **A commit in about a second: the CLI screens over the same connection, one reading per commit, the API loaded once** - *delivered in 0.148.1, [#529](https://github.com/andrediashexa/hexarouting/issues/529)* | Asked for by the maintainer after measuring 0.148.0: the screens as `cli_inband`, the running configuration read once per commit, one pruned definition file kept per account, and the upgrade artifact asking for the VTY's refresh itself so the first upgrade into a release moves it. `lab/commit.sh`: a `-c` commit 0.74 s, one in a session 0.37 s. | S |
| **0.148.1 read every card's Linux name with a NUL on the end** - *delivered in 0.148.2, [#530](https://github.com/andrediashexa/hexarouting/issues/530)* | Found on the X520 bench: cli_inband's `show lcp` carries the C terminator inside a row, vppctl's does not; stripped, and lab/lacp.sh compares both transports on linux_cp pairs. | S |
| **A pool's prefixes are prefix-inside and prefix-outside, not inside and outside** - *delivered in 0.148.3, [#531](https://github.com/andrediashexa/hexarouting/issues/531)* | Asked for by the maintainer: under `cgnat` the bare words are also an interface's role, and "inside and outside required" was read as that. Renamed, the old spellings still read everywhere a configuration enters, written nowhere. | S |
| **A gRPC management API for the web interface, driving the VTY's own model** - *delivered in 0.148.5, [#532](https://github.com/andrediashexa/hexarouting/issues/532)*: a first cut shipped in 0.148.4 ahead of its lab; 0.148.5 carries the lab and what it found | Asked for by the maintainer: the web interface (#495) is built elsewhere, a Rust backend over tonic; it reaches the box over gRPC. The configuration travels as the VTY's own text through the VTY's candidate and commit, with its refusals; operational data and counters are typed and streamed; mutual TLS on management, the box's own accounts and roles. | L |
| **prisma.v1 additions asked for by the web interface** - *delivered in 0.149.2, [#533](https://github.com/andrediashexa/hexarouting/issues/533)* | Memory numbers and per-worker load, ListRoutes, Interface.speed_bps, counter history, the revision in commit events, grpc.health - additions only, inside prisma.v1's compatibility rules. | M |
| **API: an interface whose speed VPP does not know reads 4.3 Tbps** - *delivered in 0.149.3, [#545](https://github.com/andrediashexa/hexarouting/issues/545)* | Found on the X520 after 0.149.2: VPP's unknown speed (0xFFFFFFFF kbps) went out as `speed_bps` 4294967295000. It is 0 now, as the contract says. | XS |
| **After the mgmt container is recreated, a stale backplane veth answers for 128.0.0.2 and the API cannot start** - *delivered in 0.149.4, [#546](https://github.com/andrediashexa/hexarouting/issues/546)* | Found at 0.149.3's upgrade on the X520: the old container's netns outlived it, its veth stayed on bp0 and the host's neighbour entry kept its MAC. `attach` now removes any other bpm member of the bridge and flushes that entry. | XS |
| **CGNAT log over TCP: a spill that starts mid-message is re-sent whole on every reconnect** - *delivered in 0.149.7, [#547](https://github.com/andrediashexa/hexarouting/issues/547)* | Found on the legacy #475 bench: a 0.140.2-era fragment at the front of the syslog spill made every release since resend the whole backlog on each connection (55 M duplicate records at the collector); a backlog over 1 MB could not drain to a slow collector; the lab collector committed per chunk on a 10 GB journal. The same unbounded buffer aborted VPP (out of memory) when a 573 MB spill was read whole. Front resynchronised and counted; the spill replayed a chunk at a time with new records behind it in the file and its progress saved; a ceiling on the buffer; spill only on a stall, with a backoff; collector on WAL with an idle timeout. | S |
| **natEvent 12 is logged once per refused packet** - *delivered in 0.149.7, [#549](https://github.com/andrediashexa/hexarouting/issues/549)* | Found on the legacy #475 bench: 1,621,448 IPFIX records for 772 subscribers without a block, 71,107 of their packets lost at ens20's transmit while the exporter said 0 dropped. Once per subscriber per 10 s per worker, the repeats counted in `show cgnat logging`. The loss at transmit after the exporter is not visible to it; recorded on the issue. | S |
| **Log export out of the dataplane: bounded per-worker rings in VPP, transport and spill in a container of its own** - *delivered in 0.149.14, [#550](https://github.com/andrediashexa/hexarouting/issues/550)* | The maintainer's rule of 2026-10-01: log export must never affect forwarding or translation. Measured on the legacy bench: with a stalled syslog collector the box lost 78% at receive, and a spill replay exhausted VPP's heap. Workers write into fixed rings outside the main heap; syslog, IPFIX, the spill and reconnection move to a separate log container. Shipped as patch releases. | L |
| **The CGNAT log export's state and counters in the API: GetLogging, an event, Health** - *delivered in 0.149.15, [#555](https://github.com/andrediashexa/hexarouting/issues/555)* | Asked for by the maintainer after #550: the log an ISP keeps for legal reasons was visible only as text at the prompt. GetLogging reads `show cgnat logging` itself, so the API and the VTY cannot disagree; a stream with something to send and nothing out for a minute is not delivering, which the health service's `prisma.v1.LogExport` and the `log-...` events say. | M |
| **monitor cgnat logging: the exported block events, live and human-readable** - *delivered in 0.149.16, [#556](https://github.com/andrediashexa/hexarouting/issues/556)* | Asked for by the maintainer after reading a lab box's export with a throwaway sniffer. One line an event (ALLOC, RELEASE, EXHAUSTED, BOOT) from a watch ring every exported event and marker is written to, read without writing the segment; filters, `raw` wire forms, per-stream delivery every 10 s; `show bpa pool index` names pools. | S |
| **Tab completion: `no` completes what is configured, optional words complete, a complete statement says `<Enter>`, addresses complete** - *delivered in 0.149.19, [#557](https://github.com/andrediashexa/hexarouting/issues/557)* | Reported by the maintainer: removing configuration had no completion and addresses none. `no` completes from the candidate, a hint's optional words are grammar followed word by word, `?` prints `<Enter>` on a complete statement, next hops and listen addresses complete from the box. lab/complete.sh in a pty: 19 of 19, 13 red on 0.149.16. | M |
| **The whole VTY through the API: an inventory, nothing unreachable, typed where a UI needs it** - [#558](https://github.com/andrediashexa/hexarouting/issues/558), open; phase 1 delivered in 0.149.18, phase 2 in 0.149.20, phase 3 (routing config) delivered in 0.149.22, phase 4 (system, users, policies) delivered in 0.149.24, phase 5 (actions, monitors) delivered in 0.149.25, phase 6 (the CGNAT's screens typed) in 0.150.3, phase 7 (the rest of the screens typed, the probes streamed) in 0.150.6; the last text row (`show cgnat ha peer <file>`, GetHaStatusRequest.peer_path) in 0.152.11: 778 typed, 0 text, 0 none | Asked for by the maintainer for prisma-web. Phase 0 (this inventory) is docs/api-coverage.md, generated from the VTY's grammar and held by test/test_api_coverage.py: 39 commands typed, 590 text, 17 not reachable. The phases after it, in prisma-web's order, are listed there: commit/candidate facts (in progress), typed configuration, actions with an upgrade stream, monitors as streams, then the CGNAT, routing, system, account and policy reads. | L |
| **BFD: sub-second neighbour failure detection for BGP, the IGPs and static routes** - [#559](https://github.com/andrediashexa/hexarouting/issues/559), open, **phase 1 (bfdd decided by measurement, VTY, BGP and static routes, `show bfd`, lab/bfd.sh) in 0.150.8; phase 2 (ListBfdSessions and WatchBfd, BFD-STD-MIB from the agent, OSPF over BFD in a lab) in 0.150.10; phase 3 (typed BFD configuration, IS-IS and OSPFv3 over BFD in a lab) in 0.150.12; the traps (`bfdSessDown`/`bfdSessUp` from the host's watcher of events over AgentX, `bfdNotificationsEnable`, lab/snmp-traps.sh) in 0.152.3; left: the X520 measurement** | Asked for by the maintainer 2026-10-02. Where it runs (FRR bfdd via linux_cp, or VPP's own BFD) is decided by measuring the shortest stable interval on the X520 under CGNAT load; VTY with profiles and attachment to BGP/OSPF/IS-IS/static routes, show bfd peers, API reads and events, BFD-STD-MIB, a two-box lab. | L |
| **Removing BFD configuration failed `commit check`** - *delivered in 0.150.9, [#570](https://github.com/andrediashexa/hexarouting/issues/570)* | Found on .166 the day 0.150.8 shipped: `no bfd` and `no peer ...` deleted only the block's header, leaving its body at the wrong level for FRR to refuse. A `no` now takes a block's body and its `exit`; `lab/bfd.sh` removes every piece of BFD in turn. | S |
| **BFD-STD-MIB answered nothing on a real box: snmpd's user could not reach bfdd** - *delivered in 0.150.11, [#571](https://github.com/andrediashexa/hexarouting/issues/571)* | Found on .166 the day 0.150.10 shipped: bfdd.vty is `frr:frr` 0770 on a box running the containers, and Debian-snmp was only in `frrvty`. The agent reads bfdd through two read-only host doors instead, and snmpd's user leaves `frrvty`; `lab/snmp.sh` reproduces the box's ownership. | S |
| **`no mtu` leaves the dataplane MTU in place, and the running config still lists it** - *delivered in 0.149.21, [#560](https://github.com/andrediashexa/hexarouting/issues/560)* | Found by #558 phase 2's round-trip lab: after `no mtu`, `show running-config` still says `mtu 1400`. Restore the default in the dataplane and Linux, and sweep the other interface statements that set a dataplane value. | S |
| **A read-only account takes about 90 s to read the running configuration** - *delivered in 0.149.21, [#561](https://github.com/andrediashexa/hexarouting/issues/561)* | Same lab: GetRunning and every running-config read as an account with no role; an administrator's is under a second. | S |
| **`no neighbor X` at the prompt does not remove a BGP neighbour cleanly** - *delivered in 0.149.23, [#562](https://github.com/andrediashexa/hexarouting/issues/562)* | Found by #558 phase 3: the neighbour is deleted but the commit reports a statement FRR "did not keep", and with a family statement frr-reload refuses and the commit rolls back. The API's DeleteConfig removes it statement by statement; the prompt must too. | S |
| **An operator role: upgrade, reboot and shutdown without root, for the web interface** - *delivered in 0.149.26, [#563](https://github.com/andrediashexa/hexarouting/issues/563)* | `operator` in a user block: membership of `prisma-operator`, beside the role, granting exactly `system upgrade`/`reboot`/`shutdown`/`dataplane restart` at the VTY and through SystemService; the host's doors let its members in for those four. The upgrade check is every account's and is read through the host, which fixed the API's check failing on name resolution from the management plane. 0.150.0: the installer makes the group, which a patch could not, so a fresh box no longer depends on the first commit granting `operator`; lab/install-iso.sh checks it, with #548's and #564's recovery and the log container, on a box installed from the medium. | S |
| **RestartDataplane stopped the containers and never started them** - *delivered in 0.149.33, [#564](https://github.com/andrediashexa/hexarouting/issues/564)* | Found on 10.95.200.198 measuring #563: the restart's caller died with what it stopped and `prisma-hot-card` took a failed stop for "nothing changed"; the box, managed through the dataplane, was dark until a reboot. The restart is a unit of its own now (0.149.27, whose shape the host's door refused on the box; 0.149.28 builds it beside the door and tests the exact argv through it; 0.149.29: the unit makes its own log's directory - on a rebooted 10.40.200.166 it was missing, the unit failed at STDOUT and the API waited 180 s - and a run that writes nothing fails in 20 s; 0.149.30: every system-action argv built by the door's own functions, and lab/api-grpc.sh sends them through the real doors daemon; 0.149.32: the restart ends with the names a boot gives the cards - the dead dataplane's TAPs, which held them, are removed first - and fails, saying so, when the saved configuration does not load; 0.149.33: that check waits up to 180 s, retrying, so a load that only failed while FRR started is no longer reported as a failure), a stop that failed on a dataplane going down still ends started, and the API's socket is put back. | S |
| **A role or `operator` change did not reach the API until it was restarted** - *delivered in 0.149.27, [#565](https://github.com/andrediashexa/hexarouting/issues/565)* | Same bench: an account's API workers kept the groups they started with. Each worker records its account's uid, gid and groups and is replaced when they change; a candidate opened before reads as expired. | XS |
| **test_prismash_units leaves a temporary directory behind on every run** - *delivered in 0.149.31, [#566](https://github.com/andrediashexa/hexarouting/issues/566)* | 1,187 of them filled 9.8 GB of the build VM's /tmp and a release gate ran out of disk. Removed at exit now. | XS |
| **`prismash -c` exits 1 on good screens whose first line looks like `label: text`** - *delivered in 0.150.4, [#567](https://github.com/andrediashexa/hexarouting/issues/567)* | Measured on .166 (0.150.2): `show cgnat identity` and `show cgnat history verify` print correct screens and exit 1, because the VTY's `VPP_ERROR` takes any first line shaped `words: text` for a dataplane refusal. A script or monitoring check trusting the exit status reads a failure. The fix judges failure on the dataplane's own refusal shapes, as the API's typed reads already do (#558 phase 6). | S |
| **`prismash -c` exited 0 when FRR answered `% Unknown command`** - *delivered in 0.150.5, [#568](https://github.com/andrediashexa/hexarouting/issues/568)* | Found checking #567 on .166: a line the VTY relays to vtysh, refused by FRR (exit 1), left the batch at 0. The relay and `clear ospf`/`clear isis` now count FRR's refusal. | S |
| **Old releases' container images are never removed** - *delivered in 0.150.7, [#569](https://github.com/andrediashexa/hexarouting/issues/569)* | Measured on 10.40.200.166 on 2026-10-04: `/` at 96 % with 118 images after the 0.149.x/0.150.x patches, cleaned by hand. `load-the-images` now removes the `prisma-*` images no container uses that are neither this release nor the one before it, at boot and after an upgrade; nothing when the release cannot be read for sure. | S |
| **Disabling a syslog that was never enabled closes VPP's stdin, and the next vppctl stops the dataplane** - *delivered in 0.149.8, [#551](https://github.com/andrediashexa/hexarouting/issues/551)* | Found running #547's acceptance table on the legacy bench: the log streams' fd began as 0, `logging syslog disable` closed stdin, and VPP exited 0 at the next vppctl. Both streams start at -1 now, as RADIUS has since #21. | XS |
| **A dataplane that exits with status 0 when nothing stopped it is not restarted** - *delivered in 0.149.9, [#552](https://github.com/andrediashexa/hexarouting/issues/552)* | Same day: Docker's on-failure policy ignores a clean exit and the watcher gave the cards back. An unasked clean exit - status 0, not OOM-killed, no shutdown, the containers unit active, no `kill` from Docker in the 30 s before - is started again and re-applied, five a boot. | S |
| **lab/syslog.sh: a 256-character identity path cannot be sent** - *delivered in 0.149.10, [#553](https://github.com/andrediashexa/hexarouting/issues/553)* | The field is `string path[256]`: vpp_papi (the VTY's transport since #527) refuses more than 255 and the dataplane copies into char[256]. The VTY's limit was 256 from a vat2-era measurement; it is 255 now, refused at the prompt. | XS |
| **PRISMA-ROUTING-MIB under the product's own IANA PEN, 67033** - *delivered in 0.149.13, [#554](https://github.com/andrediashexa/hexarouting/issues/554)* | IANA assigned 67033 on 2026-10-02; the default root moves from 32473 (RFC 5612's documentation number, #508) in one constant, objects unmoved. | XS |
| **A dataplane Docker restarts after a crash comes back with no configuration** - *delivered in 0.149.5, [#548](https://github.com/andrediashexa/hexarouting/issues/548)* | Found on the virtio bench: VPP aborted, Docker started it again with every interface down and no pool, and prisma-routing.service, a oneshot, ran nothing. The boot's apply records which containers it configured; watch-the-dataplane, every 5 s, puts revision 0 back on a dataplane or routing container that started again since, and keeps what the dead run printed. | S |
| **`show system uptime`: the box, the dataplane and the routing, and since when** - *delivered in 0.148.7, [#534](https://github.com/andrediashexa/hexarouting/issues/534)* | Asked for by the maintainer: the VTY had no uptime. Each clock read where it lives (the kernel, VPP's own, FRR's), a dataplane younger than the box said in words, the last boot's reason only as recorded; in `show version`, the API's GetSystem, SNMP and the Zabbix template. | S |
| **Routing policy, phase A: the BGP an ISP uses - more conditions, actions, RPKI, RTBH and policy chains** - *delivered in 0.148.9, [#535](https://github.com/andrediashexa/hexarouting/issues/535)* | Asked for by the maintainer: the whole of routing policy, in four phases on #458's policy-options. A: from neighbor/family/origin/local-preference/next-hop/large and extended communities/RPKI validation state; set origin/weight/med/local-preference +-/communities/prepend last-as/remove-private/next-hop self, peer-address and discard (RTBH)/metric-type; policy chains, next policy, from policy, default-action. Measured in lab/policy-a.sh on real sessions, 37 checks, 27 red with the policies off; RTBH on a single-hop eBGP session needs disable-connected-check, and the commit says so. | L |
| **Routing policy, phase B: more attach points** - *delivered in 0.148.10 (a Z release), [#536](https://github.com/andrediashexa/hexarouting/issues/536)* | default-originate on a policy, network/aggregate with policies (and suppress-policy), conditional advertisement (exist/non-exist), table-policy, fib-policy per protocol with set src, OSPF/IS-IS default-information on a policy, tagged statics matched by from tag. FRR 10.7.1 has no distribute-list route-map in OSPF or IS-IS, so what an IGP installs is its fib-policy. Measured in lab/policy-b.sh on real daemons, 53 checks, each daemon asked whether it holds its statement; 34 red with the attach statements off. | M |
| **Routing policy, phase C: route leaking between VRFs through a policy** - *delivered in 0.148.11 (a Z release), [#537](https://github.com/andrediashexa/hexarouting/issues/537)* | vrf-import <vrf>\|default [policy] in a BGP address family, IPv4 and IPv6 (FRR's import vrf and import vrf route-map), one policy per family, from source-vrf to tell sources apart, no RD/RT to configure; nothing leaks into or out of prisma-bp or a prisma- VRF. Measured in lab/policy-c.sh on real daemons and VPP, 41 checks: a shared service and the default route leaked into a tenant by policy, in BGP, zebra and the tenant's VPP table, a ping across, removal withdrawing it; 25 red with the imports off. Found: the box makes no Linux VRF for a tenant, and a leaked connected route does not reach VPP. | M |
| **Routing policy, phase D: counters per term, test policy for everything, policies in the API** - *delivered in 0.148.12 (a Z release), [#538](https://github.com/andrediashexa/hexarouting/issues/538)* | show policy <name> counts each term's matches at every attach point from FRR's route-map counters, in the daemon that runs it (bgpd, ospfd, isisd, zebra), mapped back to the term and its policy in a chain; test policy route\|rib simulates every phase A-C condition and action as FRR runs the map, saying what cannot be known; show policy route names the deciding term at each place a route passed, simulated, beside FRR's own outcome; ListPolicies, GetPolicyCounters and TestPolicy in prisma.v1. Measured in lab/policy-d.sh against the daemons, 46 checks: counters moving at seven uses, the simulation deciding as bgpd, zebra and ospfd did, no disagreement; 35 red with the policies unattached. | M |
| **A routing line a daemon refuses after the syntax check passed goes unnoticed by commit** - *delivered in 0.148.16 (a Z release), [#539](https://github.com/andrediashexa/hexarouting/issues/539)* | Found by #535's lab: bgpd refused a line vtysh -C accepted, the clause ran without its set, and commit said complete. Measured: the configuration read-back (merged, and bgpd's own) still carries the refused line; bgpd's show route-map does not. Commit reads show route-map json once when the compiled route-maps changed, counts each new clause's match and set rules in the daemon that runs its map, names the term and the line, and rolls back. lab/commit-readback.sh: 13 checks, 8 red without it; the policy labs pass with it. | M |
| **A line a daemon refuses inside an operator-written route-map still goes unnoticed by commit** - *delivered in 0.149.1, [#544](https://github.com/andrediashexa/hexarouting/issues/544)* | Found fixing #539: the #197 check of the operator's own route-maps reads the configuration text, which keeps a refused line word for word. Judged by what the daemons that apply each map run, a line refused only when none of them holds it, and rolled back like #539; list entries counted from FRR's configuration, which drops a refused one (every one measured is caught earlier, by the VTY or a failed reload), and that count replaces #197's word check for lists. | S |
| **A tenant VRF has no Linux VRF device** - *delivered in 0.148.14, [#540](https://github.com/andrediashexa/hexarouting/issues/540)* | Found by #537's lab: FRR's BGP in a VRF needs the Linux VRF, and the box creates none but prisma-bp; the lab made red and svc by hand. `vrf <name> table <id>` makes the device on the interfaces' table and puts their Linux ends in it, through four host doors the host checks before opening (only a VRF is removed; nothing enters or leaves prisma-bp or a bridge). Measured in lab/policy-c.sh, now 65 checks with no VRF made by hand: the devices and members, the read-back, prisma-bp's table refused, and a boot - the devices removed from the host, the saved file loaded - bringing back red's BGP and a packet across the leak with no manual step. | M |
| **A connected route leaked between VRFs never reaches VPP** - *delivered in 0.149.0, [#541](https://github.com/andrediashexa/hexarouting/issues/541)* | FRR installs it as `dev <vrf>`, which linux-nl cannot map; routes with a real next hop do reach VPP. A host daemon, `prisma-routing-leaks`, puts each such route in VPP as a lookup in the other VRF's table, and removes it when the kernel's goes. A Y release: a new unit. | S |
| **A 'then reject' term ignores its 'from policy'** - *delivered in 0.148.13 (a Z release), [#542](https://github.com/andrediashexa/hexarouting/issues/542)* | Found by #538: the compiler emitted `call` only on permit clauses, so a reject term's subroutine condition was dropped and it rejected every route its other conditions matched. It now calls the subroutine inverted from a permit clause with `on-match next`, rejecting exactly what the subroutine accepts; what FRR cannot run inverted is refused at commit. Proved by vtysh -C and on lab/policy-d.sh's sessions. | S |
| **A policy named X-SUB or X-NOT compiles to the same FRR map as X's derived maps** - *delivered in 0.148.15, [#543](https://github.com/andrediashexa/hexarouting/issues/543)* | Found fixing #542: two maps under one name, FRR keeps the last. Refuse exactly the colliding configuration at commit; nothing else's output changes. | S |
| **VRRPV3-MIB (RFC 6527)** - *delivered in 0.144.3, [#513](https://github.com/andrediashexa/hexarouting/issues/513)* | The IETF's VRRP MIB over the dataplane's virtual routers: the operations table indexed by ifIndex, VRID and address family, and the associated-address table. Read-only; the statistics table is not served, the dataplane keeps no per-router counters. | S |
| **A Zabbix template that monitors everything the box serves** - *delivered in 0.146.0, [#514](https://github.com/andrediashexa/hexarouting/issues/514)* | Asked for by the maintainer: one template, shipped and printed from the VTY, covering IF-MIB, PRISMA-ROUTING-MIB, NATV2-MIB, VRRPV3-MIB and the routing MIBs FRR serves (BGP, OSPF, IS-IS), with the triggers an operator acts on and the box's traps; v2c and v3 only, rooted at the product's PEN macro. | M |
| **IEEE8023-LAG-MIB: the LACP bundles in IEEE 802.1AX's MIB** - *delivered in 0.144.4, [#515](https://github.com/andrediashexa/hexarouting/issues/515)* | The next of the standard MIBs: the aggregator table per bundle and the port, statistics and debug tables per member, indexed by the IF-MIB ifIndex, from `show bond details` and `show lacp details`. | S |
| **The box's hostname, set from the VTY** - *delivered in 0.145.0, [#516](https://github.com/andrediashexa/hexarouting/issues/516)* | Asked for by the maintainer: one `hostname` statement applied to Linux, FRR, the VTY prompt and SNMP's sysName, surviving reboots and upgrades. | S |
| **systemctl restart prisma-routing-containers is refused on every container box, and three screens tell the operator to type it** - [#459](https://github.com/andrediashexa/hexarouting/issues/459), open | Found measuring #453: Conflicts=vpp.service plus PartOf both makes one transaction stop and restart prisma-routing.service. The screens and `system dataplane restart` are fixed with #453; the unit graph is the decision left. | S |
| **The login wrapper gives any account a shell when the VTY exits with an error** - *delivered, [#442](https://github.com/andrediashexa/hexarouting/issues/442)* | `prismash-login` falls back to a login shell so a box with a broken VTY stays reachable. That is right for an administrator, and it gives a shell to an account `start shell` refuses. What such a shell reaches is measured first, and an administrator MUST NOT be locked out of a box whose VTY is broken. Measured, and wider: a non-interactive ssh command reached a shell for every account. One rule on every path: root and prisma-admin only. | **not an effort.** |
| **Symmetric RSS** | The handoff works, but symmetric hashing would put both directions on the right worker before the handoff, saving the extra enqueue. | M |
| **RFC 4787, 5382, 5508 and 6888: the requirements this box states** - *delivered, under a narrower title than it had* | This row used to read "RFC 4787 / 5382 conformance suite", which promises the whole of both documents. Measured over the tree rather than judged: the requirement numbers named anywhere in this repository are **RFC 4787 REQ-1, REQ-2, REQ-5, REQ-8 and REQ-9**, **RFC 5382 REQ-5**, **RFC 5508 REQ-2** and **RFC 6888 REQ-2**. That is five of RFC 4787's fourteen, one of RFC 5382's ten, and one each from two RFCs the old title did not admit to. **The RFC 6888 entry is new since this row was written and the row is what found it stale**: on 2026-09-14 `git grep 'RFC 6888'` outside the CHANGELOG answered nothing, and [#226](https://github.com/andrediashexa/hexarouting/issues/226)'s fix put it in eight files on 2026-09-15 - `Makefile`, `docs/architecture.md`, `ref/bpa_model.py`, three plugin sources, `test/test_bpa_dyn.c` and the paired-address-pooling row in section 1 of **this file**, two hundred lines above this sentence. A row whose whole subject is "we claim exactly these and no more" is a row that has to be re-taken, not quoted. Nothing else is claimed, so nothing else is asserted falsely, but a reader judging the product against that title was being told otherwise, which is the direction this file cares about. What stands behind each claim, so the next reader does not measure it again: **REQ-1** mapping and **REQ-8** filtering in `lab/nat-behaviour.sh`, whose `address-dependent` run is the control because the full-cone assertions **MUST** fail in it, and whose own header says the evidence before it was a reading of a hash key; **REQ-9** hairpinning in `lab/hairpin.sh`; **port preservation** off a running box in `lab/forward.sh`; **REQ-2** paired address pooling in `test/test_bpa_dyn.c`, which asserts it for a dynamic pool as the rate it is and states the floor for three arrival patterns, and in `lab/detreserve.sh` for the deterministic reserve; `lab/crossaddr.sh` pinned the behaviour [#226](https://github.com/andrediashexa/hexarouting/issues/226) replaced, went red on the fix rather than in it, and has since been rewritten against a running box to measure the same rate end to end - 16 of 16 extensions paired over four pools, against 0 of 16 with the preference removed - which is the half `test/test_bpa_dyn.c` cannot reach: the SIP media pair the ALG can only take from the subscriber's own address; and the four **timeout floors** in `bpa_pool.h`, which `show bpa timeouts` marks a value below rather than refusing it ([#54](https://github.com/andrediashexa/hexarouting/issues/54), v0.16.0). | **not an effort.** Every requirement this box states is asserted, so there is no suite left to write. What is not asserted is what is not claimed, and a requirement arrives as an implementation and its assertion together, on an issue of its own. |
| **Sustained-load soak test** — *delivered* | `lab/soak.sh` ([#30](https://github.com/andrediashexa/hexarouting/issues/30)), for as many seconds as its one argument says. Every cycle fills the session table and every cycle empties it — fifteen seconds of traffic at a rate that fills the burst, then twenty seconds of nothing, which outlasts the UDP timeout and the block hold-down together — and the box is read at the end of each half. **Every trough is the same state of the box**, so two troughs are directly comparable and anything a later one holds is memory the box did not give back: no working set to subtract and no settling to wait out. Asserts the table back at its baseline at every trough, every session created also expired, every block back in the pool, the box's own allocation and release counters equal, the heap and the resident size unmoved between two empty tables, and a real collector's `natEvent` 17 count equal to its 16 count with no allocation left open. Outside `tools/run-all-labs.sh` (`NOT_LABS`) and outside `make test`: four minutes is its shortest run. | M |

### 3.6 BNG, asked for and not scoped - [#170](https://github.com/andrediashexa/hexarouting/issues/170)

Open, and the reason it is here rather than in a phase is that the answer is a
scope decision and not an estimate. VPP 26.06 ships `pppoe_plugin.so` and
`ppp_plugin.so`, both of which already load on every installed box, and they are
**the dataplane half only**: two nodes and three API messages, with no PADI,
PADO, PADR, PADS, LCP, IPCP, PAP, CHAP or RADIUS anywhere in the binary. For
IPoE it is worse rather than easier, because VPP's `dhcp` plugin is client and
proxy only and there is no DHCP server at all, and per-subscriber QoS has a
policer where a BNG needs a hierarchical shaper.

So the missing control plane is larger than everything in this repository
today, which is the argument on the issue for calling it a second product. Two
measured limits are worth carrying here because they bound any answer: the
plugin parses at most one VLAN tag, which is not how this market's access
networks are built, and its link table is keyed on the client MAC alone, so two
subscribers with the same MAC on different ports collide. Running accel-ppp on
a `linux_cp` TAP **MUST NOT** be the shape, whatever else is: `linux_cp` and the
pppoe plugin both claim ethertypes 0x8863 and 0x8864 box-wide and the pppoe
plugin has to win or no session can be created.

| Item | Why | Effort |
|---|---|---|
| **PPPoE subscriber authentication (BNG phase 1), in a container of its own** - [#597](https://github.com/andrediashexa/hexarouting/issues/597), delivered in 0.153.8 to 0.155.11 | Asked by the operator on 2026-10-08, opening the scope that section 3.4 and #170 had kept to CGNAT. accel-ppp-ng and RADIUS in a `prisma-bng` container, not `mgmt` (recreated on every VTY upgrade) or `vpp`. Phase 1: PAP/CHAP against RADIUS, accounting retained and joined to the BPA trail, IPv4 via IPCP, CGNAT per session, after the O(N²) attach fix and a stats segment sized per session (docs/bng.md). Both prerequisites are done: the attach walk #485 had put back is gone (15 ms to 1.3 ms an attach at 50,000 interfaces), and the tuner sizes the segment per thread, counts the linux_cp Linux ends, and takes a session ceiling from `Config.runtime_interfaces()`, which the BNG fills. **Started 2026-10-12. First increment, for 0.154.0 (a Y: a new image and an install.sh change):** the `prisma-bng` container, the VTY's `pppoe` block with the container's files generated from the candidate, PAP/CHAP/MS-CHAPv2 against RADIUS with accounting, IPv4 by IPCP from RADIUS or a pool, each session on a BPA pool, `show pppoe sessions\|summary`, `clear pppoe session`, `lab/pppoe.sh`. SNMP counters (`prBng`: sessions, each RADIUS server's accepts, rejects and timeouts, Disconnect/CoA ACKs and NAKs) for 0.155.3, a patch. The session trail - the box's own append-only, fsynced, hash-chained record of who held which inside address when, `show pppoe history`, joined to a public port by `show cgnat translation ... at` (docs/bng.md 0.7) - for 0.155.4. The container's starts, exits (code or signal) and restarts and each RADIUS server failed and back in `show log`, and PPPoE taken by the dataplane only on the access interfaces with a MAC held by the port its session is on (docs/bng.md 0.4 items 3 and 4), for 0.155.5. The typed API - `pppoe` and `aaa` as GetConfig/SetConfig areas with write-only secrets, the sessions, summary, history and its verify as rpcs, `Clear` by id, user, address or all (docs/bng.md 0.4 item 2) - for the next patch, additive to `prisma.v1`. Phase 1 is complete with the trail's head sent off the box (0.155.11); what came after it has its own rows (#609, #610). | L |
| **RADIUS under `aaa` > `radius`: several servers, failover or round-robin, rate limits, Disconnect and CoA** - [#607](https://github.com/andrediashexa/hexarouting/issues/607), delivered in 0.155.0 to 0.155.2 | Asked by the operator on 2026-10-12, part of BNG phase 1 (#597). RADIUS out of `pppoe` into a hierarchy of its own with up to eight servers, `priority`, `role auth|acct|both`, `mode failover|round-robin` (accel-ppp levels, `backup=<n>` by patch), timeout/retries/dead-time with a dead server marked down (0.154.0 wrote `fail-time=0`), a RADIUS-only change a reload instead of a restart, 0.154.0's `pppoe radius` lines moved at load; per-session rate limits as VPP policers from Prisma's own attributes (vendor 67033, `show aaa radius dictionary`) or Cisco-AVPair, changed by CoA; Disconnect/CoA with a client list. Found on the way: a control plane killed with -9 sent downloads to the wrong subscriber (fixed). A Y: the bng image and install.sh change. docs/bng.md 0.6. | L |
| **SNMP: a GET of prTransceiver (`.20`) or prSensorThresholdTable (`.21`) answered noSuchInstance** - [#608](https://github.com/andrediashexa/hexarouting/issues/608), open | Found building #597's SNMP counters, confirmed on 10.40.200.166 (0.155.2): a walk answered and a GET of the same OID did not, so the Zabbix template's optics and threshold items never had a value. net-snmp 5.9.3 sends a GET under a nested pass_persist registration to the broader one. Fixed for 0.155.3, a patch, with #597's SNMP: one registration for the product's subtree, `.20`, `.21` and `.22` served by the enterprise process and read only when a request reaches them; the upgrade takes the nested lines out of `snmpd.conf` and restarts a running snmpd. | S |
| **IPv6 on PPPoE subscriber sessions: IPv6CP, the WAN /64 by SLAAC, DHCPv6-PD** - [#609](https://github.com/andrediashexa/hexarouting/issues/609), delivered in 0.155.12 and 0.155.13 | Follow-up of #597, which put IPv6 out of phase 1; docs/bng.md section 4 counts it among what a BNG cannot decline. `ipv6 prefix-pool`, `ipv6 delegated-pool <p> length <n>`, `ipv6 dns`, `ipv6 enable` under `pppoe` (none of them: `ipv6=deny`, as before); RADIUS Framed-IPv6-Prefix and Delegated-IPv6-Prefix honoured and both in accounting; the session's policer on IPv6 too; the prefixes in `show pppoe sessions`, the session trail (`show pppoe history address <IPv6>`) and the typed API, additively. Found first: VPP's pppoe plugin decapsulates every PPP-IPv6 frame into ip6-input, so the CPE's RS and DHCPv6 died in the dataplane and accel-ppp's answers died in pppoe-input; the PPPoE guard (`bpa_pppoe_guard.c`) now sends those few to the control plane and takes its answers off the TAP - no change to VPP. For 0.155.x, a patch. docs/bng.md 0.8. | M |
| **Per-subscriber shaping: a queue per PPPoE session, not only a policer** - [#610](https://github.com/andrediashexa/hexarouting/issues/610), delivered in 0.155.15 and 0.155.16 | Asked by the operator on 2026-10-17, after #609; out of #597's phase 1 as its own issue. VPP 26.06 has a policer and no shaper (docs/bng.md 2.2), so a plan is enforced today by dropping, which #607 tuned until TCP holds it. A shaper in our own plugin - the download direction first - with the rate from the same RADIUS attributes, CoA and `rate-profile` the policer takes, shaper or policer chosen by the operator, the queue's depth, delay and drops on `show pppoe session`, the API and SNMP. Measured first: cost per packet and per session at 16,000, memory per queue, several workers, TCP and UDP against the policer on the bench. For 0.155.x, patches. **Built for 0.155.15** (docs/bng.md 0.9): a queue per session behind CoDel in the bpa plugin, `rate-limit download\|upload shaper\|policer` (download shaped by default, upload policed), the queue on `show pppoe session` and the API; at 16,000 sessions a shaped session costs 11-15 µs to set up and an idle one no CPU. On the bench's real card and seven workers with a real CPE: 19.3 Mbit/s on a 20 Mbit/s plan with 79 retransmits against the policer's 4928, at 16 ms of queueing while the plan is full. The shapers' totals over SNMP (`prBngShaper`) and the Zabbix items and triggers on them in 0.155.16; no row per session, measured too slow at 16,000. | L |
| **PPPoE session interfaces leak into the running configuration** - [#634](https://github.com/andrediashexa/hexarouting/issues/634), delivered in 0.156.15 | Broken by 0.156.10 (#626): the running configuration began reading every MSS clamp the dataplane holds, the session hook clamps each session's, and the filter that drops sessions had its own list of per-interface maps without `tcp_mss`. It now drops everything `no interface` removes; `--load` drops the `interface pppoe_session<n>` blocks a file saved on 0.156.10-0.156.14 carries, with one note (such a file failed at boot). lab/pppoe.sh green again. | S |
| **Two labs red on master: lab/nat64 without `api permit-root`, lab/mtu-and-readonly on the container's name** - [#636](https://github.com/andrediashexa/hexarouting/issues/636), delivered in 0.156.17 | Found by the full lab suite on the 0.157.0 tree. lab/nat64 asked ListTop with root's certificate and never committed `api permit-root yes` (#621, 0.156.4). lab/mtu-and-readonly's `hostname` check depended on docker's hex container id starting with a letter, since #516 reports only a name FRR would take; the lab now names its container. No product change. | S |
| **The medium's first boot runs out of memory: 2 GB of hugepages nothing uses, and a netlink warning that looked like a process spinning** - [#639](https://github.com/andrediashexa/hexarouting/issues/639), delivered in 0.156.18 | Found by the 0.157.0 gate: the medium in its 4 GB guest was OOM-killed at 209 s. No process leaked: the watcher, its prober and follow, and prisma-ike-sync were measured flat. VPP's packaged /etc/sysctl.d/80-vpp.conf (`vm.nr_hugepages=1024`) took 2 GB of 2M pages on every boot that reserves none on its command line, all of them free, beside about 980 MB of images in the medium's RAM overlay; 0.157.0's images left 22 MB. The tuner now says `vm.nr_hugepages = 0` when it asks for none and gives back what this boot already holds on the conservative profile. The console's `netlink: 24 bytes leftover` was prisma-ike-sync's XFRM dump request carrying a struct the kernel reads as attributes; it now sends the header alone. | S |
| **lab/pppoe runs past the suite's 900 s and its off run hangs** - [#637](https://github.com/andrediashexa/hexarouting/issues/637), delivered in 0.157.1 | Found on 2026-12-02 running the suite for 0.157.0: the main run prints LAB PASSED with every check but exits 124 past the suite's limit, and the off run waits for ever at section 24 (shaping), which the suite's timeout did not end because the container outlived the shell. A lab defect, not a product one. | S |
| **lab/upgrade types today's pool syntax into v0.79.0's VTY** - [#638](https://github.com/andrediashexa/hexarouting/issues/638), delivered in 0.157.1 | Found on 2026-12-02 running the suite for 0.157.0: the lab configures the old box with `prefix-inside`/`prefix-outside` (#531), which v0.79.0's VTY refuses, so it ends NOT MEASURED. A lab defect, not a product one; the release gate's upgrade from the previous release is what proves an upgrade. | S |
| **VPP's main thread deadlocks: a vat2 from the mgmt container dies holding the API region's mutex** - [#640](https://github.com/andrediashexa/hexarouting/issues/640), delivered in 0.157.2 | Found on 2026-12-03 on a production CGNAT box on 0.157.1, investigating a manager's GetVersion taking 3 to 14 s: VPP reaped a live vat2 from the mgmt container as a ghost, aborted out of memory in its API heap, and after the restart blocked its main thread on the API region's mutex, held by a TID only the mgmt container had. Twice in a day. The VTY starts no vat2 where VPP is outside its PID namespace, tries the socket again instead, and no longer kills a vat2 at its timeout; lab/shm-stranger reproduces the reaping. | S |
| **README: SD-WAN, BNG, the API and prisma-web; the repository description** - [#641](https://github.com/andrediashexa/hexarouting/issues/641), delivered in 0.157.3 | Asked by the maintainer on 2026-12-04. The README still listed docs/sdwan.md as a plan with nothing built, and named neither the gRPC API nor prisma-web. Documentation only. | S |

### 3.7 SD-WAN, delivered in 0.156.9 to 0.157.0 - [#624](https://github.com/andrediashexa/hexarouting/issues/624)

Asked for by the maintainer on 2026-11-30: interconnect a company's
headquarters and branches, with Prisma and third-party peers, configured box
by box, with paths chosen by link quality. The plan, with what was measured,
decided and rejected, is [sdwan.md](sdwan.md). Nothing of it is built. Local
internet breakout at the branch is left out and is the maintainer's to decide.

| Item | Why | Effort |
|---|---|---|
| **SD-WAN, the whole feature** - [#624](https://github.com/andrediashexa/hexarouting/issues/624), delivered in 0.156.9 to 0.157.0 | Parent of the seven below, which are listed in the order they are worked. | L |
| **SD-WAN 1: measure encryption, IKE and routing over tunnels** - [#625](https://github.com/andrediashexa/hexarouting/issues/625), delivered in 0.156.9 | Measured (docs/sdwan.md 2.1): the shipped image forwards nothing encrypted; with `vpp-crypto-engines` one core carries 8.2-9.6 Gbit/s of ESP AES-256-GCM and 5.2-5.5 of WireGuard at 1400 B. VPP's `ikev2` never answers a peer's rekey of an SA it started, so IKE goes to strongSwan. BGP and BFD run over every tunnel type; OSPF not over WireGuard; an underlay VRF works except for WireGuard; the CGNAT needs `bpa bypass` for the overlay. | M |
| **SD-WAN 2: tunnel interfaces and underlay/overlay VRFs** - [#626](https://github.com/andrediashexa/hexarouting/issues/626), delivered in 0.156.10 | `interface tun<n>` with `tunnel mode gre\|ipip`, source, destination and `tunnel underlay vrf`, paired into Linux as a TUN; `tcp-mss` on any interface; `show tunnel` and every screen say NOT ENCRYPTED. `lab/tunnel.sh` runs BGP and OSPF with BFD over a GRE and an IPIP tunnel, underlay in VRF 10, through a save and restart. The CGNAT's bypass of the overlay is said, not automated. | M |
| **SD-WAN 3: WireGuard** - [#627](https://github.com/andrediashexa/hexarouting/issues/627), delivered in 0.156.11 | `tunnel mode wireguard` on `tun<n>`, one peer per tunnel; keys generated on the box, masked on every screen and write-only in the API; handshake age, peer state and bytes on `show tunnel`, `prWgPeerTable` and `ListTunnels` (read by the plugin from VPP's peer struct, at offsets from vpp-dbg); `vpp-crypto-engines` in the dataplane image. `lab/wireguard.sh`: eBGP to a Linux kernel-WireGuard peer behind NAT and box to box, through a save and restart; keepalive measured holding the NAT's mapping. RouterOS 7 not run against the product (#625 ran it against VPP). | M |
| **SD-WAN 4: IPsec IKEv2, route-based** - [#628](https://github.com/andrediashexa/hexarouting/issues/628), delivered in 0.156.12 | `tunnel mode ipsec` on `tun<n>` and `tunnel protection ipsec` on GRE; strongSwan in a new `prisma-ike` container, its SAs mirrored into the dataplane by `src/ike/ikesync.py` - chosen over VPP's `vpp_sswan` adapter by `lab/sdwan-sswan.sh` (docs/sdwan.md 2.2); PSK made on the box, certificates in a store outside the configuration; weak suites and IKEv1 refused with the reason; IKE and CHILD SAs, their bytes and the last failure on `show tunnel`, `show ipsec`, `show log`, `prIpsecTunnelTable` and `ListTunnels`. `lab/ipsec.sh`: strongSwan behind NAT with certificates and box to box with PSK and GRE over IPsec, eBGP, rekeys, DPD, restarts, NAT changes, save and load. RouterOS 7 against the product: see docs/sdwan.md 2.2. The medium does not carry the container yet. | L |
| **SD-WAN 5: BGP over the tunnels, BFD, two hubs** - [#629](https://github.com/andrediashexa/hexarouting/issues/629), delivered in 0.156.13 | `bgp listen range <prefix> peer-group <group>` and `bgp listen limit` on the hub, refused at `commit check` where FRR would refuse or rewrite them; `show bgp summary` and `ListBgpNeighbors` mark the sessions a range accepted. docs/sdwan.md 5.1: eBGP with one private ASN per site, BFD on every session, branch to branch through the hub, the `policy-options` that keeps overlay and underlay apart. `lab/sdwan-hubs.sh`: two hubs, a Prisma branch and a plain-FRR branch; a cut tunnel moves traffic in 819-956 ms, a dead hub in 874-960 ms. | M |
| **SD-WAN 6: path selection by measured link quality** - [#630](https://github.com/andrediashexa/hexarouting/issues/630), delivered in 0.156.16 | `quality probe stamp\|icmp`, `quality threshold loss/latency/jitter`, `quality hold` and `quality hysteresis` under `interface tun<n>`; a prober on the host and a STAMP reflector on every tunnel; a demoted path's routes take local-preference 99, 98, ... by its place among the demoted, and what it announces is prepended with `65535:0`, through `PQ-` route-maps the box makes; `show quality`, `show tunnel`, `show bgp`, `show log`, `prPathQualityTable`, `ListTunnels`. `lab/sdwan-quality.sh`: two WANs between a branch and a hub; +80 ms moved the traffic in 10.5-10.7 s with a 5 s hold (the figure crossing in 4.6-4.8 s, then the hold, then 0.9 s), back in 9.6-9.7 s; no flapping held at the threshold; with both paths bad the traffic on the better. Steering by prefix or DSCP not built. | L |
| **SD-WAN 7: a branch's WAN links (DHCP and PPPoE client)** - [#631](https://github.com/andrediashexa/hexarouting/issues/631), delivered in 0.156.14 | `ipv4 address dhcp` on a dataplane interface by VPP's own `dhcp` client, its default route handed to FRR at `dhcp default-route distance <n>` (VPP's own DHCP route makes two WANs equal paths; measured), the preferred lease's resolvers into resolv.conf; `tunnel source <interface>` for every tunnel mode, made again from the new address by the host's watcher (traffic back in 3.5-5.0 s for GRE and IPIP once the hub is told, 5.0 s WireGuard, 9.5-11.0 s IPsec); `show dhcp client`, `show log kind dhcp`, `Interface.dhcp` in `ListInterfaces`, IP-MIB origin dhcp. A PPPoE client measured and refused (docs/sdwan.md 2.3): the server's `pppoe` plugin takes PPPoE on every interface, and with it removed the session is Linux's only. `lab/branch-wan.sh`. Found on the way: a WireGuard tunnel made again left its far end's route on the old interface index. | M |
| **SD-WAN on the medium: the crypto engines on the host, the IKE directories in install.sh** - [#635](https://github.com/andrediashexa/hexarouting/issues/635), delivered in 0.157.0 | The 0.156.9-0.156.16 patches carried SD-WAN through the artifact's images; the medium's half - `vpp-crypto-engines` among the host's packages, `prisma-ike` among the medium's images, the IKE directories made by `install.sh` - is 0.157.0, approved by the maintainer on 2026-12-01 once SD-WAN is done and tested. | S |
| **SD-WAN 8: steering by prefix and DSCP** - [#642](https://github.com/andrediashexa/hexarouting/issues/642), delivered in 0.157.4 | `traffic-steering` with its LAN interfaces and `rule <name>`: `match destination`, `match dscp`, `via tun<n>`. Measured first (docs/sdwan.md 2.4): `abf` cannot match DSCP and ignores preference for IPv6, so it is the classifier on the LAN's input into policy tables, a rule's prefix a route there, the most specific winning, every steered path followed by a lookup in the interfaces' table. A tunnel down falls back by preference in the dataplane; demoted or BFD down, the path prober takes its paths off. `show traffic-steering`, `show log kind steering`, `prSteeringRuleTable`, `ListSteeringRules`. `lab/sdwan-steer.sh`: +100 ms on a WAN took the steered paths off in 7.5-7.7 s with a 3 s hold, BFD in 0.5-1.3 s. Found on the way: a VPP 26.06 table deleted and made again forwards nothing, so the policy tables are refilled and never deleted. | M |
| **SD-WAN 9: a PPPoE client on a branch's WAN** - [#643](https://github.com/andrediashexa/hexarouting/issues/643), delivered in 0.157.5 | #631 refused it because the server's `pppoe` plugin takes PPPoE on every interface; the PPPoE guard now hands a dialling WAN's discovery and control to pppd on the WAN's Linux pair and carries the session's IP in the dataplane on `pppoe-client<n>` (docs/sdwan.md 2.5). `ipv4 address pppoe`, `pppoe username`, `pppoe password` (masked, write-only in the API), `pppoe service-name`, `pppoe default-route distance` under the WAN; pppd in a `pppoe-client` service of the prisma-ike image, no host package; the host's watcher hands the dataplane each session and FRR the route at the distance, as a lease's; `show pppoe client`, `show log kind pppoe-client`, `prPppoeClientTable`, `Interface.pppoe`. `lab/pppoe-client.sh`. | M |
| **The medium's half of the PPPoE client: prisma-pppoe-client in install.sh** - [#644](https://github.com/andrediashexa/hexarouting/issues/644), delivered in 0.158.0 | 0.157.5 carries the script through the upgrade artifact's appliance/upgrade, because a patch may not change install.sh; a box installed from a medium needs the line there too, at the next release that builds one (a Y, the maintainer's to approve), as #635 was for the IKE container. | S |
| **A WAN that dials by PPPoE on an installed box: ip-up on a noexec /run, an ATTACHED default dropped, show bpa pppoe-access aborting VPP** - [#645](https://github.com/andrediashexa/hexarouting/issues/645), delivered in 0.157.6 | Found on 2026-12-05 running 0.157.5 on a box installed from the medium against MikroTik RouterOS 7.24.5 in EVE-NG. The hooks moved off /run, the default through the concentrator onlink, the show fixed, the files reconciled at boot, `no shutdown` documented; lab/pppoe-client.sh mounts /run noexec and checks the default forwards. | S |
| **SD-WAN: a tunnel sourced from a DHCP or PPPoE WAN leaves by its own WAN** - [#646](https://github.com/andrediashexa/hexarouting/issues/646), delivered in 0.157.7 | Found on 2026-12-05 in the EVE-NG SD-WAN lab (three MikroTik ISPs in eBGP): WAN1 cut, a branch with PPPoE and DHCP WANs lost 92%, WAN2's tunnel leaving by WAN1. The far end of a tunnel that follows a WAN is pinned to it by a /32 the watcher keeps; lab/branch-wan.sh and lab/pppoe-client.sh check it in FRR and the dataplane. | S |
| **show route prints a tunnel route's underlay hop** - [#647](https://github.com/andrediashexa/hexarouting/issues/647), delivered in 0.157.7 | Found in the same lab: the parse read the `stacked-on` line and missed VPP's `[features]` mark. | S |
| **`exit` after a commit says an applied change was discarded** - [#648](https://github.com/andrediashexa/hexarouting/issues/648), delivered in 0.157.8 | Found in the EVE-NG SD-WAN lab: any commit that touched FRR left the candidate as typed, which never matched FRR's merged running configuration. The session keeps what its last full commit applied. | S |
| **SD-WAN quality: a re-created tunnel keeps STAMP sockets on the old device** - [#649](https://github.com/andrediashexa/hexarouting/issues/649), delivered in 0.157.8 | Found in the same lab: the hub read both live WireGuard paths to the PPPoE/DHCP branch as dead, the branch's reflector bound to a vanished index. The prober reopens a device's sockets when its index changes. | S |
| **IPsec: a deleted duplicate IKE SA is not re-created** - [#650](https://github.com/andrediashexa/hexarouting/issues/650), delivered in 0.157.9 | Found on EVE-NG against a CSR1000v: after a collision `close_action = start` re-created the IKE SA the peer deleted, and the CSR's VTI kept one lineage's SAs; 32.6 s lost at a rekey. The IKE daemon restarts only a tunnel with no IKE SA. | S |
| **docs/sdwan.md: IOS-XE interop measured, FortiOS untestable** - [#651](https://github.com/andrediashexa/hexarouting/issues/651), delivered in 0.157.10 | The interop table said "not tested" for both. Measured against a CSR1000v on EVE-NG; an unlicensed FortiGate-VM offers DES only. | S |
| **IOS-XE interop: the rows not tried on EVE-NG** - [#652](https://github.com/andrediashexa/hexarouting/issues/652), delivered in 0.158.3 | Certificates, the peer initiating, the CSR's own rekey, DPD with the path cut, a peer restart and NAT-T were not exercised against the CSR1000v. Pending by the maintainer's decision of 2026-12-07; measured on 2026-12-10 and 11 on EVE-NG's 101-R640 satellite, all yes, finding #654 and #655 on the way. | S |
| **PRISMA-ROUTING-MIB: prPppoeClientGroup on prSteeringGroup's OID** - [#653](https://github.com/andrediashexa/hexarouting/issues/653), delivered in 0.158.0 | Found by lab/snmp's smilint in the suite run for 0.158.0: #642 and #643 both took `{ prGroups 19 }`. The pppoe client's group moves to 20, and a unit test refuses an OID assigned twice, since smilint is in the lab's image only. | S |
| **A tunnel started again is started IKE-only, and IOS-XE refuses it** - [#654](https://github.com/andrediashexa/hexarouting/issues/654), delivered in 0.158.1 | Found on EVE-NG's satellite against a CSR1000v while measuring #652: `swanctl --initiate --ike` opens a childless IKE SA (RFC 6023) that IOS-XE answers with INVALID_SYNTAX, so #650's restart never brought a tunnel back against it. The daemon now starts the CHILD SA (`--child`); 34.3 s to 3.1 s after the CSR cleared its SA. | S |
| **A peer back from another address gets a new outbound SA, sequence from 1** - [#655](https://github.com/andrediashexa/hexarouting/issues/655), delivered in 0.158.2 | Found on EVE-NG against RouterOS 7.24.5 behind a NAT whose address changed: charon re-adds the outbound SA under its new destination, the daemon added it to VPP as new, and the peer's anti-replay dropped all of it (in-state-sequence-errors 887). Moved in place and restacked instead. | S |

## 4. Deliberately out of scope

* **Carrier-grade NAT for IPv6-to-IPv6 (NPTv6)** — no demand in the target
  deployment, and it weakens IPv6's end-to-end property for no gain here.
* **Deep packet inspection beyond ALG needs** — an ALG parses what it must
  rewrite. Anything more is a different product with different obligations.
* **Per-flow logging** — deliberately refused. It is the thing BPA exists to
  avoid; see [logging.md](logging.md).

## 5. Delivery plan

Every item above is tracked as an issue and assigned to a release milestone.
Releases are cut in this order because each one removes a class of problem the
next one would otherwise have to work around, not because of size.

The project stays on `0.x.x` throughout; `1.0.0` is the maintainer's decision,
as stated in [CONTRIBUTING.md](../CONTRIBUTING.md) section 5. A merge happens
only when the maintainer asks for one, and each merge produces a version bump,
an annotated tag, a changelog entry and a published GitHub Release.

### What each release contains

Released rows carry their version. Unreleased ones do not, deliberately: this
table was renumbered three times in as many releases because the numbers were
promises about order that the work then rearranged. What the plan is for is the
**order**, and the order is what these rows still say.

| Release | Theme | Issues | Why here and not later |
|---|---|---|---|
| **v0.2.0** | Foundations already built | [#1](https://github.com/andrediashexa/hexarouting/issues/1) comments in English, [#2](https://github.com/andrediashexa/hexarouting/issues/2) MTU in the VTY, [#10](https://github.com/andrediashexa/hexarouting/issues/10) versioning, [#11](https://github.com/andrediashexa/hexarouting/issues/11) this roadmap | Three of these sit finished in branches. Merging them first means every later release is tagged, changelogged and readable by whoever inherits it. |
| **v0.3.0** | A control plane that reports failure | [#3](https://github.com/andrediashexa/hexarouting/issues/3), [#4](https://github.com/andrediashexa/hexarouting/issues/4), [#5](https://github.com/andrediashexa/hexarouting/issues/5) prismash on the binary API | Everything after this adds configuration. Adding it on top of a `commit` that cannot tell success from failure means each new feature inherits a control plane that lies. This is the one ordering constraint that is not negotiable. |
| **v0.4.0** | Subscriber experience | [#12](https://github.com/andrediashexa/hexarouting/issues/12) per-pool timeouts and half-open state, [#13](https://github.com/andrediashexa/hexarouting/issues/13) extended blocks | The two things an operator notices in the first month: ports held by dead connections, and one customer cut off while the pool is half empty. |
| **v0.5.0** — *released* | Application compatibility | [#42](https://github.com/andrediashexa/hexarouting/issues/42) FTP, [#43](https://github.com/andrediashexa/hexarouting/issues/43) RTSP and [#44](https://github.com/andrediashexa/hexarouting/issues/44) PPTP/GRE ALGs; [#50](https://github.com/andrediashexa/hexarouting/issues/50) full cone asserted. [#15](https://github.com/andrediashexa/hexarouting/issues/15) and [#16](https://github.com/andrediashexa/hexarouting/issues/16) landed earlier, in v0.4.0. | The failures that do not look like NAT failures to the subscriber, and therefore become long calls. [#14](https://github.com/andrediashexa/hexarouting/issues/14) is closed, with TFTP decided against rather than left to build; SIP-over-UDP and ESP shipped later and are in `BPA_ALG_DEFAULT`. |
| **v0.6.0 to v0.8.0** — *released* | Not what this table said | The appliance and its installer, SSH and local accounts, SNMP, the first performance measurement and a hardware lab that carries packets. | The order below was written before the first ISO was installed by hand. Three releases went to making the box installable and observable, which is the reordering the plan itself says to expect. |
| **v0.9.0** — *released* | Inbound | [#17](https://github.com/andrediashexa/hexarouting/issues/17) static port forwarding | The customer who needs a port **in**, answered. The rest of the "inbound and protection" theme this row used to carry moved to v0.10.0: one feature, one release, rather than a milestone that stays open for months. |
| **v0.10.0** — *released* | The log, protected | [#24](https://github.com/andrediashexa/hexarouting/issues/24) uRPF on an interface | A spoofed source translated and attributed to a subscriber who sent nothing is the one failure the record cannot show as a failure. |
| **v0.11.0** — *released* | The ticket that does not look like NAT | [#19](https://github.com/andrediashexa/hexarouting/issues/19) MSS clamping | "Some sites do not load", from a path narrower than the handshake agreed to. |
| **v0.12.0** — *released* | Bounding one customer | [#18](https://github.com/andrediashexa/hexarouting/issues/18) per-subscriber session and rate limits | The infected host that exhausts its own block, and the counter the operator points at when it calls. |
| **v0.13.0** — *released* | Traffic that must not be translated | [#25](https://github.com/andrediashexa/hexarouting/issues/25) bypass lists | The destinations that have to see the real source, and the sources that must keep their own address. |
| **v0.17.0 to v0.18.0** — *released* | Protection and control | [#27](https://github.com/andrediashexa/hexarouting/issues/27) utilisation, [#26](https://github.com/andrediashexa/hexarouting/issues/26) pool selection by VRF | Bounds on the customer who takes too much, and the controls an operator needs before a pool fills. #26's ACL half is what remains. |
| *then* | Compliance | [#20](https://github.com/andrediashexa/hexarouting/issues/20) syslog, [#21](https://github.com/andrediashexa/hexarouting/issues/21) subscriber identity, [#22](https://github.com/andrediashexa/hexarouting/issues/22) trail integrity, [#23](https://github.com/andrediashexa/hexarouting/issues/23) pool-resize procedure | The log already exists and is correct. This makes it usable by the systems and the people who have to act on it. |
| *then* | High availability | [#6](https://github.com/andrediashexa/hexarouting/issues/6), [#7](https://github.com/andrediashexa/hexarouting/issues/7), [#8](https://github.com/andrediashexa/hexarouting/issues/8), [#9](https://github.com/andrediashexa/hexarouting/issues/9) | Deliberately after correctness. HA over a CGNAT with known gaps replicates the gaps. |
| *then* | Performance, measured | [#28](https://github.com/andrediashexa/hexarouting/issues/28) throughput on real NICs, [#29](https://github.com/andrediashexa/hexarouting/issues/29) symmetric RSS, [#30](https://github.com/andrediashexa/hexarouting/issues/30) soak test — *delivered* | The per-packet cost is measured ([#63](https://github.com/andrediashexa/hexarouting/issues/63)); bits per second is not, and needs a NIC DPDK drives natively. The soak needed neither, and shipped first. |
| *not planned* | The way out of CGNAT | [#31](https://github.com/andrediashexa/hexarouting/issues/31) NAT64, DS-Lite, MAP-E/MAP-T, 464XLAT | **Out of scope by decision** — see section 3.4. The row is kept because the reasoning is worth keeping, not because the work is scheduled. |
| *backlog* | | [#32](https://github.com/andrediashexa/hexarouting/issues/32) PCP | PCP's dependency is met now that #17 has shipped; it earns its cost once manual forwards become a volume. |

### The plan for what remains

Written after reading every open issue rather than their titles, and ordered by
what each one costs while it is absent. Phases, not dates — the only honest
schedule is the one produced after the work.

**Where the plan stands, as of 0.100.0**, because eight phases are a long way to
read before learning that: phases 1 to 6 and phase 8 are **delivered**, high
availability last. What remains of the plan is **phase 7, and it needs hardware
this project does not have**: bits per second on a NIC DPDK drives natively
([#28](https://github.com/andrediashexa/hexarouting/issues/28)). The symmetric
hashing, [#29](https://github.com/andrediashexa/hexarouting/issues/29), was
delivered in 0.165.0 for a ConnectX-3.

Everything else still open is one of three things, and none of them is work
waiting for somebody to start it:

* **a decision the maintainer has not taken**, with the evidence already on the
  issue - [#390](https://github.com/andrediashexa/hexarouting/issues/390) the C functions
  behind the VPP boundary. [#396](https://github.com/andrediashexa/hexarouting/issues/396),
  containers, and [#210](https://github.com/andrediashexa/hexarouting/issues/210), the
  per-worker partition, were decided on 2026-09-30 and closed: the stack stays as it
  is, and `bpa rebalance` stays off until #475's bench measures it. [#337](https://github.com/andrediashexa/hexarouting/issues/337),
  the disclosure, was decided on 2026-09-24: not to be made, because the
  maintainer is the only one testing boxes for now.
  [#36](https://github.com/andrediashexa/hexarouting/issues/36), Debian 13, was
  decided on 2026-09-30: not to be made, and closed;
* **blocked on the same hardware as phase 7**
  ([#163](https://github.com/andrediashexa/hexarouting/issues/163),
  [#172](https://github.com/andrediashexa/hexarouting/issues/172)'s last half);
* **deferred by its own issue until there is demand for it** -
  [#32](https://github.com/andrediashexa/hexarouting/issues/32) PCP and
  [#80](https://github.com/andrediashexa/hexarouting/issues/80) pool selection by ACL both
  say so in as many words, and [#170](https://github.com/andrediashexa/hexarouting/issues/170)
  BNG says why it is a second product rather than a feature.

**And one thing that was neither: a defect an operator hit**
([#400](https://github.com/andrediashexa/hexarouting/issues/400), delivered).
In configuration mode this VTY staged any word it did not model for FRR, and
`top` is such a word - so a word typed to MOVE inside the hierarchy became a
routing statement, `vtysh` refused the candidate, and **every commit from then
on failed** on a box whose routing was fine. `ping`, `traceroute` and `mtr`
were the same defect: dispatched in operational mode and in no other. The words
now live in one place that every level calls, `?` offers them wherever they
work, and a refused commit names the statements this VTY handed over unread and
says that `rollback 0` discards the candidate.

It is in this section rather than in a phase because of what it says about the
order above: this was found by the maintainer on a production box in an
afternoon, and it outranked every decision and every phase for exactly one
reason - **a box that cannot commit is worse than any of the work below it**.
The first pass of the fix gave the words to four dispatchers and missed a
fifth, `router static`, and it was `lab/vty.sh` that said so rather than any
unit box: the poisoning only appears at the next commit, which is the argument
for the lab assertion the issue asked for.

**And one correction, which is neither a phase nor a decision** - **delivered**
([#401](https://github.com/andrediashexa/hexarouting/issues/401)). Several
documents, the installer's sizing screen and the boot self-test said this box
**keeps** connection records for the year the Marco Civil asks for. It does
not: it exports them, and `/var/log/prisma-routing` holds the configuration
trail and the exporter's spill and nothing else. The maintainer has decided it
stays that way: this box is not to store records on itself, and the export is
the mechanism. So the product was right and the documents around it were wrong,
which is the dangerous direction: an operator sizing that volume from "one year
of records" was answering a question this box does not ask.

Every document, screen, self-test line, test needle and wiki page now says what
the box does - it exports, and the collector retains - and what the size buys:
how long the box can spill while a collector is unreachable. The default does
not change, because 30 GB is over a year of spilling at the ~80 MB/day
`docs/logging.md` measures. `CHANGELOG.md` is deliberately not swept: its
tagged sections describe media that shipped, and correcting them would be
editing what a box in service was told.

**And four defects the maintainer found on his own box in one afternoon**, by
adding a NIC to it and reading the screens. They are the shape the work takes
between phases, and every one of them is a thing this repository's suites could
not have found, because each is about a box somebody is USING:

* [#403](https://github.com/andrediashexa/hexarouting/issues/403) - **fixed.**
  `show interface` listed the `linux_cp` TAPs and `local0`, so a box with one
  card, one sub-interface and one loopback reported five interfaces that can
  forward. Every claimed card was counted twice, once as itself and once as
  its TAP. A sub-interface's TAP reached the SAVED configuration besides,
  because the shape test for a TAP did not know about `tap4096.100`.
* [#404](https://github.com/andrediashexa/hexarouting/issues/404) - **fixed.**
  A loopback got no `linux_cp` pair unless `linux-name` was typed, so FRR
  called it a pseudo interface and could not bind the address the loopback
  exists to carry. `lab/routing.sh` had been asserting that behaviour as the
  product's ordinary one.
* [#405](https://github.com/andrediashexa/hexarouting/issues/405) - **fixed.**
  A NIC added after boot was invisible, and three screens said something untrue
  about it: `show hardware` said the dataplane claims it, the VTY said the box
  has no such interface, and nothing said the card is claimed at the next boot.
  All three say that now. There is still no live path, on #336's reasoning -
  taking a card in restarts the dataplane, which stops forwarding for everybody
  on the box - and the screens say so rather than leaving it to be discovered.
* [#406](https://github.com/andrediashexa/hexarouting/issues/406) -
  **fixed.** Sub-interfaces and loopbacks worked and could not be discovered:
  `?` offered the interfaces the box already has, so the list read as the
  complete set of what may be typed, and the shape that CREATES one was stated
  only inside a refusal an operator reaches by guessing wrong first. It is now
  under the list, on the screen somebody is looking at while they type.

**And a fifth, found on 0.105.0 the day the other four shipped**
([#407](https://github.com/andrediashexa/hexarouting/issues/407), **fixed**): a
VLAN sub-interface created under a shut-down card made **every** commit fail,
whatever it was about, because VPP refuses to bring a sub-interface up while
its parent is down and failing does not change what the configuration wants.
The same shape as #400 from the dataplane's side, and found the same way - by
the maintainer, using the box.

**And the waiting itself, measured and then attacked**
([#408](https://github.com/andrediashexa/hexarouting/issues/408),
[#409](https://github.com/andrediashexa/hexarouting/issues/409),
[#410](https://github.com/andrediashexa/hexarouting/issues/410)). A release
takes 36 minutes and about 30 seconds of that is compiling this product:
`docs/build-timing.md` has the measurement and the pipeline behind it. The
time is in a Debian filesystem built from nothing on every release, three QEMU
boots, and a container that installs its own tools four times. The maintainer
set the rule that follows from it - a **Z** release publishes the upgrade
artifact and no medium, and may change only what that artifact carries - and
the three issues are the order: a clock on every step first, then the
versioned base rootfs, then the gate learning which digit moved. The clock
then re-aimed #409: `make iso` was 16% of a release and the three QEMU boots
79%. With the maintainer's agreement (2026-09-24) #409 was closed by running
the three at once, which took the block from 3597 s to 1868 s, measured. The
versioned rootfs is not built, because what it could save is 7.6% of a release.

A plan that says this out loud is worth more than one that reads as if work
were queued: what this product needs next is a box with a real NIC in it and a
maintainer's answer to five questions, not another phase.

**What the releases since have been, so the sentence above is not read as
"nothing is happening":** the work that arrives once a plan is delivered is
the work the plan cannot schedule - a defect the suite found, a document that
describes a smaller product than the one that exists, a check that passes a
configuration the commit cannot apply. 0.91.0 to 0.99.0 are nine of those,
and the two largest came from the same full suite run: `lab/upgrade.sh` had
been measuring nothing for eleven releases, and the gate now takes the upgrade
an operator takes ([#398](https://github.com/andrediashexa/hexarouting/issues/398))
rather than only the one a fixed tag describes.

#### Phase 1 — pay the debt before it multiplies

| Issue | Why it goes first |
|---|---|
| [#69](https://github.com/andrediashexa/hexarouting/issues/69) in-place per-pool settings through the VTY — *delivered, v0.14.0* | Every setting added **after** this inherits the right behaviour for nothing. Turning on a mitigation during an incident no longer tears down the pool. |
| [#35](https://github.com/andrediashexa/hexarouting/issues/35) roles in the VTY — *delivered, v0.15.0* | Read-only, CGNAT operator and administrator, mapped onto system groups and checked where the change is applied. The boundary it does **not** draw — every role still needs the VPP CLI socket, which is total control — is [#76](https://github.com/andrediashexa/hexarouting/issues/76). |
| [#54](https://github.com/andrediashexa/hexarouting/issues/54) warn below the RFC floors — *delivered, v0.16.0* | Accepted and never silent: the warning names the RFC, the floor and what breaks, reaches the operator and the log, and `show bpa timeouts` marks the state for somebody who did not know to ask. |
| [#76](https://github.com/andrediashexa/hexarouting/issues/76) the VTY off the VPP CLI socket - *delivered* | Roles bound what the VTY will do, not what an account can reach, and every role still needed the socket that is total control. The appliance plumbing a non-root operator wants came with it. |

#### Phase 2 — finish protection and control

| Issue | Note |
|---|---|
| [#27](https://github.com/andrediashexa/hexarouting/issues/27) utilisation as a histogram, with a threshold — *delivered, v0.17.0* | `show bpa pool` reports the distribution, and `utilisation-alarm <percent>` logs once per subscriber crossing it — ahead of `natEvent 12`, which only fires once the customer has already lost traffic. |
| [#26](https://github.com/andrediashexa/hexarouting/issues/26) pool selection by ACL and VRF | Split: [#79](https://github.com/andrediashexa/hexarouting/issues/79) VRF — *delivered, v0.18.0*, with the packed key the PPTP ALG made necessary; [#80](https://github.com/andrediashexa/hexarouting/issues/80) ACL remains, and should wait for a deployment that needs it. |

#### Phase 3 — compliance, and it is a sequence

[#35](https://github.com/andrediashexa/hexarouting/issues/35) so an identity exists — *delivered, v0.15.0* → [#34](https://github.com/andrediashexa/hexarouting/issues/34) so the trail records **who**
changed the configuration and not only what — *delivered, v0.21.0*: every entry
carries `by <account> uid <n> via api`, captured from the request at the moment
the change is applied, and an entry that cannot be attributed **says so** rather
than omitting the field. It is an assertion and not proof — the transport is
shared memory, which carries no peer credentials — which is exactly why the
next one matters → [#22](https://github.com/andrediashexa/hexarouting/issues/22) so the trail cannot
be edited afterwards — *delivered, v0.23.0*: each entry is chained to the
previous one by a SHA-256 digest, `show bpa pool history verify` names the first
entry where the chain breaks, and alteration, removal from the middle and
truncation are told apart. What it does **not** do is stop somebody who owns the
box from rewriting the trail and recomputing every digest; the copy that makes
it evidence is the one in the remote syslog, which the entries already reach.

Alongside, and independent of each other: [#20](https://github.com/andrediashexa/hexarouting/issues/20) syslog beside IPFIX,
which today disqualifies the product from deployments for a reason unrelated to
the CGNAT; and [#21](https://github.com/andrediashexa/hexarouting/issues/21) subscriber identity in the log, which is what makes
a record name a person instead of an address.

[#23](https://github.com/andrediashexa/hexarouting/issues/23) — *delivered,
v0.19.0*. It was the sharpest edge in the design and it was undocumented, with
no warning at `commit`. Now `commit` refuses a change that re-maps existing
subscribers until it is asked for by name, saying how many move and where two
of them go, and [pool-resize.md](pool-resize.md) carries the procedure —
including the migration that costs no outage.

#### Phase 4 — the interface becomes a first-class object

Asked for by the maintainer after using the VTY on a real box. An interface
then understood `mtu` and `urpf` and nothing else, so the first thing an
operator needs — an address — sent them back to `vppctl`, which is the tool
this VTY exists to keep them out of.

**Delivered, v0.40.0 to v0.44.0.** `description`, `shutdown`, addresses,
sub-interfaces, VRFs and router advertisements are all modelled in
`Config.interfaces`, completed and read back.
[#128](https://github.com/andrediashexa/hexarouting/issues/128) is the parent.

| Issue | What |
|---|---|
| [#129](https://github.com/andrediashexa/hexarouting/issues/129) | `shutdown` / `no shutdown` and `description` |
| [#130](https://github.com/andrediashexa/hexarouting/issues/130) | IPv4 and IPv6 addresses, secondaries included |
| [#131](https://github.com/andrediashexa/hexarouting/issues/131) | sub-interfaces and VLAN, QinQ included |
| [#132](https://github.com/andrediashexa/hexarouting/issues/132) | binding an interface to a VRF |
| [#133](https://github.com/andrediashexa/hexarouting/issues/133) | MAC, IPv6 RA, and a detailed `show interface` |

**The order is a dependency, not a preference.** Addresses before
sub-interfaces, because a sub-interface is an interface and inherits the whole
block. And VRF **before addresses at apply time**, whatever order they were
written in: binding an interface to a VRF clears the addresses already on it,
so a commit that applies them as written leaves the interface with no address
and reports success.

Deliberately out of scope, and said here so it is a decision rather than an
omission:

* **LACP and bonding** — real, and a phase of its own.
* **Policing and shaping** — likewise.
* **Speed, duplex, autonegotiation.** On a DPDK-bound NIC these are driver
  properties. A knob that silently does nothing is worse than no knob.

#### Phase 5 — BGP, route policy and prefix-lists

Asked for by the maintainer. [#141](https://github.com/andrediashexa/hexarouting/issues/141)
is the plan; the issues below are the work.

**Where it stood when this was written.** BGP worked only in the sense that
FRR did. The VTY staged every routing line verbatim: `router bgp 65000` opened
a block whose contents it never read, and `ip prefix-list` and `route-map` were
not in the grammar at all. No completion, no `?`, no validation — a typo was
FRR's problem, discovered mid-commit.

That was the right call while routing was a supporting feature. It stopped
being the right call the moment an ISP ran its edge on this box.

**The decision, and it was taken: C.** #142 to #148 shipped in v0.48.0 and
v0.51.0 to v0.55.0 — prefix-lists, neighbours and address families,
route-maps, AS-path and community lists, the refusals, RPKI, and the commands
an operator runs while something is wrong. What follows is the reasoning, kept
because the boundary it draws is still the rule for anything added next.

Three ways to go:

| | |
|---|---|
| **A** stay passthrough | cheapest, everything FRR does stays reachable, and none of the refusals below are possible because the VTY cannot see what it applies |
| **B** model all of BGP | every FRR feature must be modelled or become unavailable; the VTY turns into a worse FRR |
| **C** model the path an ISP uses, pass the rest through, **and say which is which** | ← recommended |

C buys the refusals, the completion and the validation where they are worth
most, and makes nothing currently possible impossible. The boundary **MUST**
be visible: a statement passed through unread is not one that was validated,
and a configuration hiding the difference lies about how much it checked.

| Issue | What |
|---|---|
| [#142](https://github.com/andrediashexa/hexarouting/issues/142) | neighbours, peer groups, address families, `show bgp summary` answered by the VTY |
| [#143](https://github.com/andrediashexa/hexarouting/issues/143) | prefix-lists, with the `ge`/`le` sanity FRR does not check |
| [#144](https://github.com/andrediashexa/hexarouting/issues/144) | route-maps: the match and set clauses an ISP edge actually uses |
| [#145](https://github.com/andrediashexa/hexarouting/issues/145) | **the refusals** — the reason to model any of it |
| [#146](https://github.com/andrediashexa/hexarouting/issues/146) | AS-path and community lists |
| [#147](https://github.com/andrediashexa/hexarouting/issues/147) | RPKI origin validation, and what happens when the validator is gone |
| [#148](https://github.com/andrediashexa/hexarouting/issues/148) | the commands an operator runs while something is wrong |

**#145 is the point.** A VTY that only types faster is not worth building.
Three outages this box could refuse:

* **A route-map referenced and never defined.** FRR denies everything. The
  session comes up, carries no routes, and nothing says why. **Delivered**, as
  a refusal, for the three shapes measured to deny everything: `neighbor ...
  route-map ... in|out`, `redistribute ... route-map` and `network ...
  route-map`. A `call` to an undefined map was measured NOT to deny, and is
  reported.
* **A policy that withdraws the prefix carrying the operator's own session.**
  The same failure as the SSH lockout check
  ([#35](https://github.com/andrediashexa/hexarouting/issues/35)), one layer
  down, and the box is the only thing that can see it coming. **Delivered**,
  gated on `commit cutoff` rather than refused, and applied as a confirmed
  commit. The address comes from `SSH_CONNECTION`; a console session is told
  the check could not be made.
* **A pool's public prefix that nothing announces.** Specific to this product.
  Configure `nat cgnat pool clientes outside 200.150.0.16/28` and, unless
  something separately advertises that prefix, every subscriber behind it is
  translated to an address the internet cannot route back to. CGNAT correct,
  BGP correct, service dead. **Delivered**, as a warning and never a refusal,
  for the reason `pool_announce_findings()` measures out.

**Testing.** Counting configuration proves nothing — the lesson this
repository keeps relearning. Every policy issue needs two routers and real
routes, and every assertion is on the **neighbour's table** or the **VPP
FIB**, never on the text of the configuration. Each filter test also asserts
what it must **not** affect, because a policy that applies to everything
passes every test that only checks the routes it was meant to change.

Out of scope, said here so it is a decision: confederations are rare enough
that passthrough is right; route damping is deprecated in practice; and
`vtysh` stays reachable, because this VTY answering some questions does not
mean it should answer all of them. EVPN, VPNv4/L3VPN and MPLS were on this list
until 2026-12-27 and are not now: [#731](https://github.com/andrediashexa/hexarouting/issues/731).

#### What using the appliance turned up, and the order to fix it

Everything in this section was found in one sitting, by booting the ISO and
installing it rather than by reading the code. That is worth saying because it
is the pattern: the labs proved the dataplane for months while the box lied
about itself on the console, and no amount of packet-level testing was going to
find that.

**1. [#99](https://github.com/andrediashexa/hexarouting/issues/99) — an
installed box ships with `bgpd`, `ospfd` and `isisd` disabled.** First because
it is the most severe and among the cheapest: the VTY offers all three, `?`
lists them, `commit` accepts them, and the daemon is not running. The product's
own documentation claims BGP, OSPF and IS-IS. What hid it is that
`lab/routing.sh` starts those daemons **by hand** — the lab and the product
disagree about what is running, and the lab is the optimistic one.

**2. [#100](https://github.com/andrediashexa/hexarouting/issues/100) — the lab
suite runs 35 labs in series on a machine at 15% load** — *delivered, v0.28.0*.
**35 minutes to 12m45s**, with identical verdicts across two runs, which was
the condition rather than a bonus. It also brought `make release-gate`: the
release procedure as one command, after the same person got it wrong three
times in one evening and every one was caught by a rule rather than by
attention.

**3. [#98](https://github.com/andrediashexa/hexarouting/issues/98) — the VTY
does not complete what the box knows** — *delivered, v0.29.0*. `interface <TAB>` offers `<word>`, so
the operator leaves the VTY for `vppctl` or `ip link` — the two tools it exists
to keep them out of — at the first argument. And there is no `show this` to see
the hierarchy being edited. Large, and paid every single day someone uses the
box.

**4. [#83](https://github.com/andrediashexa/hexarouting/issues/83) — the
installer**, whose management address was dropped from scope and came back as
[#303](https://github.com/andrediashexa/hexarouting/issues/303), *delivered in v0.74.0*. The **log
volume** is *delivered in v0.30.0*; **verifying the disk that was just
written**, **answers from a file** and the **mirror** are all *delivered*.
It was led by the log volume because: in dynamic mode the allocation log *is*
the connection record the Marco Civil requires for a year, and it currently
shares a filesystem with everything the box needs to keep working.

**5. [#97](https://github.com/andrediashexa/hexarouting/issues/97) — the
twenty-three second wait** — *delivered, v0.31.0*. with nothing on the console saying what is being
waited for. Smallest, and last, because it is cosmetic next to the four above —
but it is on the first screen anybody sees.

#### Seeing what the box is actually doing

[#95](https://github.com/andrediashexa/hexarouting/issues/95) — *delivered,
v0.26.0*. `show route` reads the **VPP FIB**, and `show route verbose` compares
it against FRR's table and marks the disagreements. `show ip route` in vtysh
answers from FRR, which is the table where a route looks correct on a box that
is dropping the traffic.

Static routes are configurable and discoverable, and `commit check` refuses a
next hop on no connected network rather than accepting a route that would never
reach the FIB.

Two things this turned up, both filed rather than folded in:
[#99](https://github.com/andrediashexa/hexarouting/issues/99), that an
installed box ships with bgpd, ospfd and isisd **disabled** while the VTY
offers all three — hidden because the routing lab starts them by hand; and
[#98](https://github.com/andrediashexa/hexarouting/issues/98), that the VTY
completes keywords and stops at the first argument, so `interface <TAB>` offers
`<word>` instead of the interfaces this box has.

#### The first five minutes with the box

Three defects reported from a real boot on real hardware, and one found while
fixing them —
[#93](https://github.com/andrediashexa/hexarouting/issues/93) and
[#94](https://github.com/andrediashexa/hexarouting/issues/94), both
*delivered, v0.25.0*.

The console looked hung: the self-test wrote to `/dev/console` and the getty
drew the VTY prompt on the same screen with nothing ordering them, so the
report printed on top of the prompt. The install asked for a device path and
then asked for it a second time to confirm — the one moment where a typo is
destructive, transcribed twice.

And underneath both, the one that had been failing on every box since the
appliance existed: `install.sh` writes `!\n! Prisma Routing\n!` as the default
configuration, the parser did not treat `!` as a comment, so `prismash --load`
refused the file and `prisma-routing.service` **failed on the first boot of every
install**. The self-test reported `Prisma Routing ready.` anyway, because it
measured the dataplane, the routing, the tuning and the VTY, and never the unit
whose job is to apply the configuration. Each defect hid the other.

Two items were still open from the same area, and both have since shipped:
[#83](https://github.com/andrediashexa/hexarouting/issues/83), the installer's
missing questions, and
[#95](https://github.com/andrediashexa/hexarouting/issues/95) — the routing
table could not be shown from the VTY and a static route could not be configured
in it (*delivered, v0.26.0*). The second mattered more than it sounds:
`show ip route` reaches FRR's RIB,
and the table that forwards packets is VPP's FIB. An operator debugging *"the
traffic is not flowing"* is shown the table where the route is present and
correct, on a box that is dropping it.

#### The VTY an operator actually types at

Reported from a box in use, in one message, and the first item was reported
**twice** — which is the part worth recording. `show interface` listing nothing
but `local0` was answered both times with "run these five commands and tell
me". That answer is the defect: `local0` alone is the truth and it is not an
answer, and the two files that know are not where the operator is looking.

| Issue | What it is | State |
|---|---|---|
| [#190](https://github.com/andrediashexa/hexarouting/issues/190) | `show interface` says WHY it has no interface — first boot with DPDK off, no interface named, a name that does not resolve, or the interface carrying the default route, refused on purpose (until #385 removed that refusal) | *delivered* |
| [#191](https://github.com/andrediashexa/hexarouting/issues/191) | pipe filters on any `show`: `include`, `match`, `exclude`, `section`, `count`, `first`, `last`, without shelling out to `grep` | *delivered* |
| [#192](https://github.com/andrediashexa/hexarouting/issues/192) | `show interface terse` / `description` / `utilization`, the last sampling the counters and graphing them | *delivered* |
| [#193](https://github.com/andrediashexa/hexarouting/issues/193) | CGNAT under `nat`, static routes under `router static`, both old spellings still accepted | *delivered* |
| [#194](https://github.com/andrediashexa/hexarouting/issues/194) | `start shell` in the command tree — it existed and was hidden | *delivered* |

Three properties these share, and they are the reason the work is grouped
rather than listed:

* **A pipe is not a shell.** Implemented over the text the command already
  produced, after its redactions, because a filter that hands the output to
  `grep` is a shell escape wearing a filter's clothes — reachable by a
  read-only account, on a product that restricts the shell to administrators on
  purpose.
* **A hierarchy that moves must still read the box's own file.** Every box in
  service has a saved configuration and up to twenty rollback revisions in the
  old spelling, and `prisma-routing.service` replays that file at every boot on a
  machine nobody is watching.
* **A rate is a difference, and the difference is measured.** On a box loaded
  enough to be worth asking about, a two-second sleep is not two seconds.

Two more came out of doing it, both about the labs and the product rather than
the VTY:

| Issue | What it is | State |
|---|---|---|
| [#196](https://github.com/andrediashexa/hexarouting/issues/196) | six labs started an FRR the product does not ship — no mgmtd, no staticd, so any statement mgmtd owns was silently dropped | *delivered*: one `start_frr` in `lab/lib.sh`, used by every lab that starts FRR |
| [#197](https://github.com/andrediashexa/hexarouting/issues/197) | `commit` reported success for a statement FRR dropped: `frr-reload` exits 0, its own log noticing on a second pass that the line is still missing and sending it again | *delivered*: the static-route half first, then the general read-back check promoted from a warning to a refusal in v0.66.0 |

#197 was ahead of everything else in this section, and it landed in two halves.
The reachable half was that a static route is neither a `router` line nor a
policy statement, so both existing daemon checks - the one from
[#99](https://github.com/andrediashexa/hexarouting/issues/99) and the one from
[#155](https://github.com/andrediashexa/hexarouting/issues/155) - walked
straight past it, and a default route is the most common statement there is on
an edge box. That is refused now, at `commit check` as well as at `commit`.

The class was the harder half: `frr-reload` exits 0 having dropped a statement,
and the product believed it. The general answer is a read-back check - a
statement the candidate holds that is not in FRR's running configuration
afterwards is a failed commit whatever the exit status said, the same argument
`show bgp summary` already makes about the FIB. `statements_frr_dropped()` in
`prismash.py` shipped printing `warning:`, with the promotion condition written
into the code rather than left to anybody's confidence: it becomes a refusal
once the full lab suite has run clean with it refusing. That suite ran with the
refusal in force, 79 runs over 57 lab files and not one of them losing a
`commit complete` it used to have, and **v0.66.0 carries the refusal**. What had
held it back was a measured false positive rather than a missing idea: FRR omits
a statement from its read-back when the value equals a default, so
`poll-interval 60` typed explicitly came back absent (recorded in
`lab/igp.sh`), and refusing on that would have been worse than the bug. The
exception list beside the function is what that measurement became.

v0.68.0 then added the half
[#227](https://github.com/andrediashexa/hexarouting/issues/227) asked for: the
refusal carries the same `<- not checked` mark `show configuration` uses, and
one line saying what the mark means. A statement this VTY walked through its own
grammar and one it forwarded word for word were the same five lines before that,
and those two need different first moves.

`commit` returning success is the one thing in this product an operator has to
be able to trust, because every diagnosis they make afterwards starts from it.

#### What running the labs the way the product ships found

The labs proved the forwarding path single-threaded while every appliance with
more than one core runs VPP workers. Running the whole suite with
`LAB_WORKERS=1` found three defects, and the work that followed found four more of the same
family. They are grouped here because the family is the point: **every one of
them is the product claiming something it did not do, with a counter saying it
had.**

| | | |
|---|---|---|
| [#199](https://github.com/andrediashexa/hexarouting/issues/199) | every translated packet blackholed, on every appliance | *fixed, v0.63.0* |
| [#200](https://github.com/andrediashexa/hexarouting/issues/200) | every cross-worker hairpin dropped | *fixed, v0.63.0* |
| [#201](https://github.com/andrediashexa/hexarouting/issues/201) | an ICMP error steered to a worker that had never heard of the session, and a counter that blamed the internet for it | *fixed, v0.63.0* |
| [#207](https://github.com/andrediashexa/hexarouting/issues/207) | a session pointer held across a second `pool_get`, twice | *fixed* |
| [#206](https://github.com/andrediashexa/hexarouting/issues/206) | `alg <x> off` on the pool line accepted and ignored, taking a lab's whole `off` mode with it | *fixed* |
| [#209](https://github.com/andrediashexa/hexarouting/issues/209) | UDP IPFIX export has never worked on an installed box | *fixed* |
| [#210](https://github.com/andrediashexa/hexarouting/issues/210) | a subscriber refused while blocks stand free, and the pool reporting capacity it cannot deliver | **fixed**: the pool states the capacity it can deliver, a block moves between workers since 0.112.0 (`bpa rebalance`, off by default by the maintainer's decision until #475 measures it) |

**#209 was the one to do next and it is done.** In dynamic mode the allocation
log *is* the connection record — kept a year, on its own filesystem, and what
answers a court order under the Marco Civil. A CGNAT that cannot say which
subscriber held a public port at a given moment cannot answer the one question
it exists to answer, and over UDP it could not export at all: VPP's own IPFIX
exporter needs a collector and nothing in the product ever set one.
`nat cgnat logging udp <collector> src <source> [port <n>]` is the statement
that was missing; it goes to VPP's own `set_ipfix_exporter` over the binary
API, and the read-back stays in the plugin so the statement is saved, rolled
back and audited like every other.

It survived because `lab/ipfix.sh` configured the exporter itself, with
`vppctl`, because it needed one: the lab performing the product's missing step,
for the fifth time in this repository
([#99](https://github.com/andrediashexa/hexarouting/issues/99),
[#168](https://github.com/andrediashexa/hexarouting/issues/168),
[#182](https://github.com/andrediashexa/hexarouting/issues/182),
[#184](https://github.com/andrediashexa/hexarouting/issues/184) were the
others). The lab now contains no `vppctl set ipfix exporter` anywhere, and one
of its assertions greps the lab file itself so the trap cannot come back
quietly. **#182 was the one still open in that family, and it is closed.** It
had the widest blast radius of any of them: nothing in the product created a
`linux_cp` pair, so FRR had no interface for the dataplane port and every
routing feature this product ships was configurable and inert on a box
installed from the ISO. `linux-name <name>` under `interface` creates it over
the binary API, and the name is the operator's rather than derived, because
FRR, `ip` and their own scripts act on it.

Asking out loud whether the pair survives a reboot found two more, and both
ended with the box coming up with **no configuration at all**: `save` wrote the
pair's own TAP into the file, and a loopback was shut down *before* it was
created, so every loopback survived exactly until the next reboot. The family
is closed, and the pattern it taught is the one worth keeping: **a lab that
performs the product's missing step proves nothing**, six times over.

The boot self-test now reports the state this defect lived in. It reads what
the box was **told** at boot against what the dataplane **has**, from two
different places, and configures nothing: a check that arranges the condition
it is checking for cannot report its absence ([#184](https://github.com/andrediashexa/hexarouting/issues/184)).

#### PMTUD inside a tunnel, which is the only signal a tunnel has

A subscriber behind CGNAT with an IPsec or PPTP tunnel had a tunnel that
authenticated, carried small packets, and hung on the first large transfer,
with nothing anywhere saying why. Neither protocol has an MSS to clamp, so the
ICMP *fragmentation needed* is not one signal among several — it is the only
one, and it was being dropped.

| | | |
|---|---|---|
| [#203](https://github.com/andrediashexa/hexarouting/issues/203) ESP | an ICMP error about an outbound IPsec packet dropped | *fixed, v0.64.0* |
| [#203](https://github.com/andrediashexa/hexarouting/issues/203) GRE | an ICMP error about an outbound PPTP packet dropped, and before [#201](https://github.com/andrediashexa/hexarouting/issues/201) looked up on a **constant** | *fixed* |

The GRE half is worth a note beyond its line, because it is the third time the
same thing has been found in this plugin: the session key was read at offset 0
of the embedded GRE header, which is the flags and version word. The reverse
lookup was built out of `0x3001` and matched nothing, on any box, for the life
of the project — and no assertion anywhere could have caught it, because
nothing sent an ICMP error into a tunnel.

ESP turns out to be the easy one and that is the opposite of how it looks: it
has no identifier this box may key on, which is what makes its binding global,
and being global is what makes it reachable from an error that landed on
whatever worker the internet happened to choose. GRE *has* an identifier and
still could not be steered, because the server's Call ID is not drawn from the
subscriber's port block.

#### The checks that fire on correct configurations

A second family, found by asking one question of every finding function: *can
this fire on an ordinary, correct configuration?* The answer was yes four
times, and `docs/routing.md` already says why that matters more than it sounds
— an alarm that is always on is one nobody reads, and these findings are this
box's strongest claim, the diagnoses FRR cannot make.

| | | |
|---|---|---|
| [#198](https://github.com/andrediashexa/hexarouting/issues/198) | the IS-IS IPv6 warning, disproved by this repository's own lab on every run | *withdrawn* |
| [#205](https://github.com/andrediashexa/hexarouting/issues/205) | the OSPF check silenced by the wrong spelling of `passive-interface` and fired by the right one | *fixed* |
| [#208](https://github.com/andrediashexa/hexarouting/issues/208) | BGP unnumbered refused, failing the whole commit | *fixed* |
| — | `route_map_findings` evaluating clauses in written order where FRR uses `seq`; `undefined_policy_lists` refusing a forward reference FRR accepts; an `IndexError` on a half-typed statement | *fixed*, folded into #208 |

#208 mattered beyond its own line: it refused the **whole commit**, so a CGNAT
change in the same candidate was refused with it, over a BGP statement the
operator may not have touched. And the only way round it was `vtysh`, which is
the tool this VTY exists to keep them out of — a routing change made there is
invisible to `commit`, `rollback` and the audit trail.

Two of the issue's claims did **not** reproduce against FRR 10.7.1 and nothing
was changed for them: definitions are already collected in a pass of their own,
so a route-map written above its lists was never order-dependent; and FRR
answers both legacy `ip community-list` / `ip as-path access-list` spellings
with `% Unknown command`, so tolerating them would be tolerance for a statement
FRR rejects. Both are now asserted in `lab/bgp-policy.sh`, so the measurement is
recorded rather than rediscovered by whoever reads the issue next.

It left one thing behind, and it was a dataplane defect rather than a VTY one:
[#213](https://github.com/andrediashexa/hexarouting/issues/213), now fixed. An
unnumbered session did not reach Established because the peer's Router
Advertisement never reached the Linux side of the pair, and FRR learns an
unnumbered peer's address from that advertisement and from nothing else.

The issue named the cause as an IPv6 multicast punt gap and the measurement
disagreed: IPv6 multicast reaches the TAP, an OSPFv3 packet to `ff02::5` on a
pair with no address on either end included. The gap is one node. ICMPv6 is a
protocol VPP handles itself, and the node registered for type 134,
`icmp6-router-advertisement`, is declared with exactly one next node -
`ip6-drop` - while its sibling `icmp6-neighbor-advertisement` is declared with
`ip6-punt`, which is where linux_cp's per-pair redirect is waiting. There is no
configuration for it, so the product's plugin now registers type 134 to a node
of its own that punts. OSPFv3 and IS-IS over IPv6 were never affected, so #213
was not the dependency of
[#187](https://github.com/andrediashexa/hexarouting/issues/187) it was filed
as. Nor was ordinary IPv6 ND: a neighbour advertisement already punted to the
kernel, and a neighbour solicitation is answered by VPP itself, which holds the
same addresses as the TAP through `lcp-sync`. The router advertisement was the
one ND message with nowhere to go.

#### The box an operator is handed, in the first five minutes

Found by giving `lab/install-iso.sh` a console driver
([#189](https://github.com/andrediashexa/hexarouting/issues/189)) and then
using it the way an operator does rather than the way a test does.

| | | |
|---|---|---|
| [#211](https://github.com/andrediashexa/hexarouting/issues/211) | the getty offers a login before the box is ready, and the first `configure` poisons every commit in that session | *fixed* |
| [#212](https://github.com/andrediashexa/hexarouting/issues/212) | `commit confirmed` dies with the session that made it, so it protects nothing | *fixed* |

#211 was two defects wearing one hat. The VTY half: `Vpp.run` ignored
`vppctl`'s exit status, and `vppctl` exits 0 whenever VPP *answered*, a refusal
included - so the error text came back as though it were configuration. The
getty half: the ordering drop-in, which the live image has had since
[#93](https://github.com/andrediashexa/hexarouting/issues/93) and an installed
box had never had, because the ordering and the autologin shared one file and
the installer correctly deletes the autologin. Both fixed, and the drop-in is
two files now so the installer can take one and leave the other.

What made it worth a release of its own is the lab. `lab/install-iso.sh` had a
comment DESCRIBING this defect, stepping around it, and telling whoever came
next not to move the wait earlier without dealing with the bug first. The lab
now starts at the first prompt the box offers, which is where the operator
starts, and both assertions were shown red on a full ISO build, install and
second boot before the fix.

#### The assertions that could not fail, and the report one was hiding

[#151](https://github.com/andrediashexa/hexarouting/issues/151) is this
project's own core rule turned into an audit. Its finding is not the count:

> `routes.vpp_host_interfaces()` looked for a literal `host` token and took the
> next field. No line VPP prints has such a token, so it returned an **empty
> set on every box** — and `compare()` reads an empty set as "VPP owns no
> interface", which suppresses every route FRR holds that the FIB does not. So
> **`in RIB, not in FIB` found nothing, on every box, in silence.**

The claim "the old positional parse cannot work" *was* written down, and
demonstrated against an inline **copy** of the parse rather than against the
function. The copy was wrong, the assertion was green, and the function
shipped. That is the shape: an assertion that reimplements the thing it is
checking is checking itself.

The issue's own list is stale — every Tier 1 and Tier 2 item already carries a
fix. A fresh audit found **52** findings in almost entirely different places,
17 that cannot fail at all and 35 weaker than they read, out of 597 lab
assertions, 529 Python and 203 C. Twelve are fixed. `lab/utilisation.sh` is
the one to remember: **a box with no histogram at all, and an alarm naming the
wrong subscriber every time, passed the shipped lab with 9 green**, because
the needle was the `sed` range's own start anchor.

The largest single gap in the machinery was that **`tools/run-all-labs.sh`
never ran any lab's `off` mode** — the header that proves a lab can fail at
all, and nothing automatic ever asked. That is closed: `OFF_MODES` in that
file names the off run for every lab that has one, the suite runs them beside
the ordinary run, and `report_off()` inverts the verdict so an off run that
passes is a failure.

#### Filed while doing something else, and not folded in

Each of these was measured during another change and written up rather than
fixed in passing. A fix that rides along in somebody else's commit is a fix
nobody reviewed, and the issue is the only place the measurement survives.

| | | |
|---|---|---|
| [#213](https://github.com/andrediashexa/hexarouting/issues/213) | a received Router Advertisement is dropped by VPP instead of punted, so an unnumbered BGP session reaches Active and never Established | *fixed* - and the cause in the title was wrong: IPv6 multicast punt works, ICMPv6 type 134 was the hole |
| [#214](https://github.com/andrediashexa/hexarouting/issues/214) | a public port can be forwarded once per **pool** rather than once per public address, so on an interleaved pool with N addresses only one subscriber in N can hold a forward at a given offset | *fixed* |
| [#215](https://github.com/andrediashexa/hexarouting/issues/215) | deleting a pool emits no `natEvent 17`, so every block it held stays **open** in the retention log — the answer to a court order then names a subscriber who had already been disconnected | *fixed* |
| [#217](https://github.com/andrediashexa/hexarouting/issues/217) | and a box that is **stopped** does the same, on every planned reboot — with a second allocation and no release between them when it comes back | *fixed*, drain and marker together |
| [#219](https://github.com/andrediashexa/hexarouting/issues/219) | TCP bytes still in `outbuf` when the box stops may go with the process - written from reading the path, and reproduced afterwards with 1501 blocks held | *delivered*, and the measurement is further down this file |
| [#218](https://github.com/andrediashexa/hexarouting/issues/218) | `make test` failed twice under a release suite and nothing recorded which assertion | *delivered*, v0.67.0: a runner that reads each suite's verdict line, and the race it then named |
| [#216](https://github.com/andrediashexa/hexarouting/issues/216) | `bpa_dyn_active()` has no callers; either it is unnecessary or a call is missing, and nothing in the code says which | *fixed* — and it was neither: calling it would have leaked a block |

#215's fix also covers a pool being **replaced**, which was not obvious: a
`commit remap` is applied as a delete and an add, so it went through the same
hole.

#217 closed the third, and it needed two pieces rather than one for a reason
worth keeping. **A power loss can never emit the drain**, so a graceful-stop
drain alone would *look* like a fix and leave a collector unable to tell an
allocation the box **died holding** from one **still in force** — which is the
ambiguity that makes the log unreadable after exactly the failures where it
matters. The marker is proposed rather than decided: IE 160
`systemInitTimeMilliseconds`, IANA-registered and already in VPP's element
table, with four rejected alternatives argued in `bpa_log.h`.

The marker then spent four releases on the wrong side of its own replay, and
that was [#282](https://github.com/andrediashexa/hexarouting/issues/282) - *fixed*.
`bpa_log_enable()` queued the pins and only afterwards checked the marker, so
this boot's allocations went out ahead
of this boot's marker and a collector had to read them as the previous
incarnation's - which is the exact attribution the marker exists to settle.
Nothing inside the plugin could show it, because the marker travels in one
report's buffer and the block records in another, so it was read off a real
collector, both ways, before it was believed. `docs/logging.md` also stops
promising a UDP reader an ordering no box can keep: over TCP the stream
delivers in order, over UDP it is the order the box puts them on the wire in
and nothing more.

**Where the drain hangs was measured, not chosen.** With only the in-process
exit hook, a UDP record is written, the counter advances, and it never reaches
the collector — VPP's UDP export is not a kernel socket, it is a packet the
*dataplane* sends, and the graph has already stopped. Over TCP the hook works.
So the drain that covers UDP has to be asked for while the graph is still
running, which is what an `ExecStop` is. A drain only in the hook would have
looked like a fix and lost exactly the transport the product uses by default.

#213 was the one that mattered most, for the reason that puts anything at the
top of this file: **the product accepted the configuration and could not
deliver it.** The VTY took an unnumbered neighbour, FRR held the statement, and
the peer stood in `show bgp summary` at `Idle`, `remote AS 0`, forever.
`lab/routing.sh` now asserts the session reaches Established on both sides over
a link-local address neither box was told.

It was also recorded as a dependency of
[#187](https://github.com/andrediashexa/hexarouting/issues/187), and it is not:
the section below has the measurement.

#### The machinery that checks the product, checked

Two findings, and the second is about the suite itself rather than the box.

**Seventeen labs take an `off` mode and the suite never ran one.** Each of
those headers names the number of checks that **must** go red with the feature
disabled, which is the only evidence a lab can fail at all — and nothing
automatic had ever asked. Every one was run: **every one fails as its header
says**, so the worst case (an off mode that passes, which is an assertion that
cannot fail sitting inside the machinery meant to catch exactly that) does not
exist today. Three headers are exact; three counts in `TESTING.md` were stale
and are now the measured values.

The cost was **measured rather than estimated**, which changed the decision:
`+25%`, not the doubling that kept it out. `1524/4` and `1907/5` are both 381 —
at `LAB_JOBS=16` the clock is batches times the slowest lab in a batch, and the
estimate had counted runs.

**A lab whose dataplane never came up is not a failure, it is a lab that could
not be run**, and the suite said both in the same words. Measured on a release
run: one lab ended in a VPP startup panic with no `[FAIL]` line at all, another
was `connect: Connection refused` on every call with six assertions failing on
empty values, and both passed in isolation — one of them three times. That is
now a `NO VPP` state of its own, counted separately and still failing the
suite, because a suite that could not run two labs has not cleared them.
`lab/install-iso.sh` had already made this distinction and said why: a driver
that cannot tell *the box never answered* from *the box answered and refused*
is worse than no driver, because both look like a timeout and they need
opposite work.

It matters most in the `off` path, which is why the two landed together: an
off run whose VPP never started fails every check, which is exactly what the
inverted verdict would otherwise call a pass.

**The verdict was right and empty**, which cost a second release run two
months later
([#253](https://github.com/andrediashexa/hexarouting/issues/253)). Telling the
reader to look at the machine is only half an instruction: a box too slow to
bring a dataplane up and a dataplane that died are different repairs, and the
one artefact that separates them was `/tmp/vpp.log` inside a container
`tools/lab.sh` throws away. So the lab now prints the tail of it on its way
out, whenever it ends without passing and `vppctl` can no longer reach
anything, and the suite prints that under the verdict with which of the two it
was. The tail is evidence and not a verdict: a lab that measured something
first and then lost its box stays a `FAIL`, because reclassifying that would
excuse a real crash.

**A third finding, and it is the same shape one level down: `make test` could
not say which check had failed.** The report was "about one run in three under
a lab suite", and the only evidence anybody could keep was a count of summary
lines - because the `make test` recipe read each suite's **exit status**, and a
suite that was killed, crashed or never started reported exactly like one that
had been read and failed. Naming the check took a runner that reads the verdict
line instead and reports four states: `pass`, `FAIL`, `NOT MEASURED` and
`NO VERDICT`, the last of which did not exist.

With that in place the defect was named in one run and then measured without
any race at all: `wait-for-vpp` counted **polls** and printed them as
**seconds**, so a quiet period of three ended at 2007 ms and a thirty second
timeout gave up at 29069 ms while printing "within 30s". The check that lost
stimulates a two second wait; the banner fell 9 ms after the stimulus, and
which won was decided by how long a `fork` took. Pure CPU saturation never
reproduced it, because that slows the poll loop too.

It also produced the third state for a timing check, the same shape `NO VPP`
took: `test_boot_wait.sh` measures the **stimulus** rather than the run, so a
dataplane that answered on time and was announced anyway is a failure, while
one that answered late says nothing about the product. `NOT MEASURED` is not a
pass - the run still exits non-zero - so a quiet period that shrank cannot
reach green by waiting for a busy machine.

#### What the box says about its own cores, and a file this product does not own

[#172](https://github.com/andrediashexa/hexarouting/issues/172) part 3 -
*delivered*. The console had reported `corelist-workers 1-7` since the tuner
existed, and that is the **file**. Nothing on an installed box had ever read
what the dataplane **got**. The two come apart with no symptom: a VPP running
since before the profile was rewritten keeps the cores it started with, and a
kernel command line that did not get updated leaves a poll-mode worker sharing
its core with the scheduler. The box forwards either way, and a thread that
never sleeps reads 100% busy either way.

The self-test now compares `/etc/vpp/startup.conf`, `/proc/<vpp pid>/task/*/status`
and `/sys/devices/system/cpu/isolated` - three places, none of them the one
that made the decision, and deliberately not `vppctl show threads`, which is
VPP reporting on itself.

The CPU **bound** the issue asked for turned out to be already applied, by the
kernel, and the lab records it rather than the documentation asserting it: on a
two-cpu box with `isolcpus=1`, pid 1 itself has `Cpus_allowed_list: 0` and
`bgpd` has `ppid 1` and the same mask. Inherited, not enforced: `taskset` onto
the isolated core is accepted. So no cpuset is shipped, and the refusal rests
on the size of that residue rather than on a claim that there is none. One
earlier run read `0-1` and has **not** been explained; it predates the two
lines that would settle it, and both are now read on every run of the lab.

[#220](https://github.com/andrediashexa/hexarouting/issues/220) came out of the
same week and is worth its own line because of what it touched: the version
stamp marked the repository as a git safe directory on **every** run, with no
de-duplication, in `~/.gitconfig` - a file this product does not own. Measured:
2325 copies of one entry, and 552 of the distinct paths were `/tmp` clones that
no longer exist.

#### Half the cost of translating a packet was arithmetic done per packet

[#63](https://github.com/andrediashexa/hexarouting/issues/63) - *delivered*,
**470 to 346 clocks, 26%**. The checksum correction for a session is constant
for the life of that session: the subscriber always sends from the same address
and port and the session always rewrites them to the same pair. It is worked
out once at creation now, and added per packet.

That idea had been tried and reverted once, measuring a 28% reduction and
producing wrong checksums, and the report said the one's-complement semantics
could not be reconciled. They could: **`ip_csum_add_even()` subtracts.** VPP
names both primitives for what happens to the DATA, while the value they
operate on is the checksum, which is the one's complement of the sum over that
data, so a field that ENTERS the data LEAVES the checksum. Applying a delta
with the function whose name says "add" subtracts it, and misses by exactly
twice the delta - which is why the failing packet's checksum was neither right
nor random.

**The mechanism was in the test harness**, which is why nothing caught it.
`test/bpa_tcp_shim.h` defined both primitives the intuitive way round and
composed `ip_csum_update` the other way round to compensate. The composite
agreed with VPP, so every suite passed, and anything that reached for a
primitive directly got the opposite of what the box does with no test able to
see it. The shim mirrors VPP now instead of correcting it.

Three things came out of the measuring rather than the fix. A standalone
program comparing forms over 200000 random packets said the reverted attempt
was wrong on **199988** of them, and named two more would-be bugs beside it
(host-order operands, and one delta used for both checksums). The per-packet
form being replaced could fold to exactly zero and write `0x0000` into a UDP
checksum, which on the wire means "not computed"; the new form cannot reach
zero at all. And the first "after" run read 440 with `ip4-input` at 51 - a busy
box, discarded, and visible only because the lab measures its own baseline
beside the number it is there to take.

#### A command the box had and its own help hid

[#221](https://github.com/andrediashexa/hexarouting/issues/221) - *delivered*,
and it belongs beside #187 rather than in a tidiness section. `show this` is
the only way to read back what has been typed into a block before committing,
it works inside every block this VTY has, and `?` and TAB listed it in three of
six. The three where it was hidden are the blocks this product models itself: a
pool, a user and an SNMP user are **modes** rather than FRR context entries, so
the line that injects `show` never reached them - while the comment beside that
line said "every block". The pool is this product's whole subject and the block
the wiki uses as its example, so the box was hiding a command its own
documentation tells an operator to type.

The word alone was not the whole of it. `show ?` inside a block offered
nothing, in **every** block, so `this` could still only be reached blind.

What found it is worth more than the fix: `test/test_doc_commands.py` types
every command the wiki, `docs/` and `README.md` tell a reader to type at the
command tree, in the mode and the block the prompt says the reader is in. It
walks each one as far as the tree enumerates and stops at arguments, which is
the same boundary `?` and TAB have, and it says so rather than implying it. It
also found four transcripts no box produces, two of them in `docs/`. The
`install` exception is a pair: the page has to explain why an installed box
does not have the command, or the exception fails with it.

#### Records the box wrote and did not send

[#219](https://github.com/andrediashexa/hexarouting/issues/219) - *delivered*.
The stop drain closed the retention log
([#217](https://github.com/andrediashexa/hexarouting/issues/217)) by writing
one `natEvent 17` per block still held, and over TCP those records went no
further than a buffer inside the VPP process. The socket is non-blocking and
the spill to disk only triggers above 1 MB, so between "the collector stopped
reading" and "1 MB has piled up" there is a window where the records exist in
one place only, and the process leaves with them. Measured with 1501 blocks
held: 15372 bytes in the buffer, the drain reporting every block released, and
**none** of the 3012 records arriving, while the UDP control delivered all of
them.

It is not only a stalled collector: with the collector reading as fast as the
box writes and nothing wrong anywhere, the same measurement found 70020 bytes
still in the buffer at the exit, because the drain writes every record in one
go and services the socket once. A box with enough subscribers reaches that on
an ordinary reboot.

The fix is a flush at exit and the bound is **one `write()`**, with no timed
wait, because the collector that leaves bytes there is the one that has stopped
reading: its window is shut, so a wait sends nothing and costs a reboot the
time.

Behind it was an older defect the fix would have made routine. A non-blocking
`send()` stops mid-message and the buffer was advanced by the byte count, so
the spill file could begin at the tail of a message: 82917 bytes written,
82917 replayed, **one record decoded out of them**. The 1 MB spill and the 60
second template refresh could both reach that on a live box today.

#### A protocol the box offered and could not run

[#187](https://github.com/andrediashexa/hexarouting/issues/187) - *delivered*.
The class that goes above everything else here, and the same one as #99 one
protocol later: **the product offered something it could not do.** `router
ospf6` was a word the VTY did not model, so it went to FRR untouched, committed,
and `ospf6d` was enabled in no file the product shipped. The statement was
reachable only by typing it blind - `?` never listed it and TAB never completed
it - and `lab/igp.sh` asserted the resulting refusal as though a protocol the
box refuses were a finished feature.

**The dependency on #213 did not exist, and refuting it is what unblocked
this.** It was recorded from "IPv6 multicast is not punted over a `linux_cp`
pair", which is true of ICMPv6 and false of OSPFv3. Measured on the lab's own
pair, with tcpdump on the TAP:

| sent at the pair | arrives on the TAP |
|---|---|
| IPv4 proto 89 (OSPFv2) to `224.0.0.5` | yes |
| IPv6 proto 89 (OSPFv3) to `ff02::5` | **yes** |
| ICMPv6 type 134 (RA) to `ff02::1` | no |

VPP has no local handler for protocol 89, so an OSPFv3 packet falls through
`ip6-local` to `ip6-punt`, where `linux_cp`'s per-pair punt redirect hands it
out of the TAP - the same reason OSPFv2 has always worked. ICMPv6 is the
exception because VPP handles ICMPv6 itself, and that is #213's own scope.

So the answer to the question the issue asked - take it out of the command
tree, or make it work - was decided by the measurement. The adjacency reaches
`Full` and the prefix reaches the VPP FIB, with no punt beyond the one OSPFv2
uses:

```
2001:db8:66::/64 fib:0 index:19 locks:2
  lcp-rt-dynamic refs:1 src-flags:added,contributing,active,
```

The installer and the boot self-test now carry `ospf6d` beside the other three;
the VTY models `router ospf6` and `ipv6 ospf6 …` so both are discoverable; and
the one OSPFv2 finding that is also true of OSPFv3 - the inherited-MTU stall,
which stops an OSPFv3 adjacency short of `Full` in exactly the same way - fires
on an OSPFv3 stanza, while the findings that have no OSPFv3 spelling stay
silent rather than becoming an alarm that cannot be right.

`lab/igp.sh` asserts the prefix in the VPP FIB, and it no longer holds a daemon
list of its own: it runs `appliance/install.sh` into a fakeroot and starts what
the installer enabled. That is the #99 shape one layer up - the lab's copy of
the product's list was what let `ospf6d` go missing for six releases - and it
is now impossible for the two to disagree without this lab failing.

Two things were found on the way and fixed where they were:
`test/test_selftest.sh` carried a **duplicated verdict block**, `exit 0` and
all, so its last third had never run - twelve assertions, including the #182
pair checks, reporting ALL TESTS PASSED without executing; and a claim that
ospf6d *rewrites* `interface <name> area <a>` into the interface stanza was
written into `lab/frr-readback.sh` and then refuted by that lab on its first
run: FRR 10.7.1 answers `% Unknown command`. The probe that produced the wrong
claim had typed the target spelling before looking for it, which is the trap
section 4d of that file already existed to warn about.

#### The one memory figure with an abort behind it

[#288](https://github.com/andrediashexa/hexarouting/issues/288) - *delivered:
the tuner sizes the statistics segment from the interfaces the box is
configured for*. `prisma-routing-tune` computes hugepages, workers,
`buffers-per-numa` and `main-heap-size`, and used to write no `statseg` stanza
at all, so a shipped box ran on VPP's built-in 32 MB. Measured twice, at the
same step: that box aborted between 7,000 and 8,000 interfaces, in `os_panic`
and `SIGABRT`, taking the whole dataplane rather than refusing the interface
that was one too many.

**Where the number comes from is the measurement, divided.** The run printed
`after 7000: 7000 live` and then died creating the next batch, so 32 MiB over
7,000 interfaces - **4,793 bytes each** - is the density that segment was
measured surviving. It is deliberately not the 2.9 kB of counter content
measured at 40,000 interfaces on a 1 GB segment: that figure predicts 12,000
interfaces on the 32 MB default, and the box died below 8,000, because the
counter directory is one contiguous vector that must hold two copies while it
grows.

**What it is sized from is the box, not the subscriber target.**
`/etc/prisma-routing/prisma-routing.conf` is the file `prisma-routing.service` hands to
`prismash --load` at every boot, so the interfaces named in it are the interfaces
the box will create, and the count is taken with **prismash's own parser** rather
than a second reader of that grammar. Sizing from `PRISMA_SUBSCRIBERS` was
rejected on its own arithmetic and stays rejected: on this product's 4 GB RAM
floor it would ask for a further 553 MB, out of the 2 GB the tuner leaves
outside hugepages, for interfaces that never appear - a CGNAT subscriber is a
translation, and 200,000 of them share a handful of ports.

Three things the tuner will not do with that count: write a stanza smaller than
what VPP gives away (below 7,000 interfaces it does nothing at all); override a
`statseg` an operator put in `/etc/prisma-routing/vpp-base.conf`, which is
concatenated **ahead of** the generated stanzas; or say anything about a size
to a box with no interfaces to size for. A box with no saved configuration, one
whose configuration could not be read, and one this program could not reach
prismash's parser from are three different sentences and none of them is a
number.

The self-test still reads the **dataplane's own heap**: a warning at half the
segment, a failed check naming `os_panic` and `SIGABRT` at three quarters, and
the provenance of the size now has three answers - the operator's stanza, the
tuner's, and VPP's default - because reading only `startup.conf` would tell a
box the tuner sized that its operator had sized it.
`appliance/test_tune.py` drives a box configured for 20,000 interfaces, one for
7,000 and one for 3, a box with no configuration, one whose file cannot be
read, one this program cannot find the parser from, and a box whose operator
already chose the size.

The cost this issue quoted for `statseg { size 1G }` is **not** the cost of the
segment, and `docs/appliance.md` holds that correction and is the only document
that names the figure: in the table it came from it is the RSS difference
between 0 and 40,000 sessions on the 1 GB box, so it is the cost of the traffic.
Nothing measured isolates what a larger segment costs an idle box. What remains
open is the **BNG**: a PPPoE session interface is in no configuration file, so
nothing the tuner reads counts it, and
[#170](https://github.com/andrediashexa/hexarouting/issues/170) is the thing
that would know its own subscriber ceiling.

#### What is blocked on somebody else, and on what

Kept short and kept honest, so the rest of this file is read as work that can
actually start.

| | |
|---|---|
| [#210](https://github.com/andrediashexa/hexarouting/issues/210) options (1) and (2) | **done**: option (2) shipped in 0.112.0 behind `bpa rebalance enable`, and on 2026-09-30 the maintainer decided it stays **off** by default until [#475](https://github.com/andrediashexa/hexarouting/issues/475)'s bench measures it on and off under real traffic |
| [#226](https://github.com/andrediashexa/hexarouting/issues/226) whether a dynamic pool's pairing rate is high enough | **delivered.** The allocator prefers a free block on the subscriber's own public address before it takes one off the free stack, and the rate is asserted rather than claimed: 100%, 99.6% and 99.2% at the worst cell of three arrival patterns over 1 to 256 public addresses and 1 to 8 workers, against 0.0%, 0.0% and 0.2% on the allocator it replaced. `n_paired_placed` and `n_paired_missed` are what an operator reads |
| [#337](https://github.com/andrediashexa/hexarouting/issues/337) the disclosure for boxes already in the field | the repair is done ([#248](https://github.com/andrediashexa/hexarouting/issues/248)): a box tells whoever logs in that its host keys were not made on it, names them, says the private half is in the published download and that the session being read can be impersonated, and gives the three commands that fix it. What is left is not code. Nothing here names which releases shipped those keys, and a box that is never taken to a new version never runs the code that would tell it, so where the disclosure is said and whether it names the releases is the maintainer's. **withdrawn on 2026-09-24:** not to be made. The maintainer is the only one testing boxes, so there is nobody to disclose to |
| [#340](https://github.com/andrediashexa/hexarouting/issues/340) the eight release titles that are not their heading | **delivered in 0.80.0.** `tools/release-titles.sh` compares every published release with its CHANGELOG heading, accepts a title that extends the heading and refuses one that is shorter; the three that still differed are corrected and 83 of 83 agree |
| [#345](https://github.com/andrediashexa/hexarouting/issues/345) the rx queues the dataplane really opened, read on a booted box | **delivered.** The reader is in `appliance/selftest`, written from a capture of `show hardware-interfaces`, and the assertion in `lab/install-iso.sh` ran on the gate's own guest in 0.79.0: `rx queues: 1 of 1 on ens9, as requested (1)`, against the dataplane's own row |
| [#28](https://github.com/andrediashexa/hexarouting/issues/28), [#29](https://github.com/andrediashexa/hexarouting/issues/29) | hardware this box does not have: real NICs and a load generator |
| HA [#6](https://github.com/andrediashexa/hexarouting/issues/6)-[#9](https://github.com/andrediashexa/hexarouting/issues/9) | **no longer blocked, and delivered**: the pair runs as two dataplanes in one container, each in its own namespace with its own API segment, so a second machine turned out not to be the requirement. What still needs hardware is one narrow question, and it is [#28](https://github.com/andrediashexa/hexarouting/issues/28)'s: whether a real NIC's driver reports a pulled cable. An af_packet host interface does not, and neither does a VPP tap, so the lab causes that failure in the dataplane as well as at the bridge |
| [#36](https://github.com/andrediashexa/hexarouting/issues/36) Debian 13 | **withdrawn on 2026-09-30**: decided against by the maintainer; the box stays on Debian 12 |

#### Installation - what the installer did not do, and now does

[#83](https://github.com/andrediashexa/hexarouting/issues/83) - *delivered*.
The installer got the hard parts right from the start: it asks everything
before it writes anything, refuses to finish without a root password the
operator supplied, and will not overwrite the medium it booted from. What it
did not do was everything that happens **after** the disk is written, and the
paragraphs below are that list, now worked through.

The management address **was** dropped from the scope by the maintainer, on
the grounds that it is arranged by other means before the box is installed.
That was wrong for the case everybody meets this product in and it is
delivered ([#303](https://github.com/andrediashexa/hexarouting/issues/303)):
on a virtual machine created from this ISO there are no other means, and the
box came back from every reboot with its card `DOWN` and no address, reachable
at its console and nowhere else. The installer asks which card and how it is
addressed, writes `/etc/network/interfaces.d/prisma-routing`, and refuses a disk
whose DHCP answer has no client on it - the medium carried none, because
`ifupdown` merely Recommends one. The boot self-test prints the address on
every boot, which is what makes DHCP usable on a box whose address nobody
chose, and `lab/install-iso.sh` switches the machine off and starts it again
to prove it comes back by itself.

The allocation log — which in dynamic mode **is** the connection record the
Marco Civil requires for a year — used to share a filesystem with everything
the box needs to keep working, and fill it; it has had its own volume since
v0.30.0. Nothing verified the disk that was just written, because the self-test
runs on the live medium *before* the install: the failure mode was a box
reporting success and then booting to a `grub>` prompt. It is now checked
before the success line — GRUB has a kernel, the fstab UUIDs resolve, root can
log in — and the unattended path can take its answers from a **file** rather
than publishing the root password in `/proc/cmdline`.

The **mirror** was what remained, and it is built: the installer offers a
second disk and keeps the records on both. The records and **not** the system,
and the asymmetry is the argument - losing the system disk is downtime and
downtime ends with a reinstall; losing the records ends nothing, because the
box is still answerable for a year of them and no procedure puts them back.

Both halves of that trade are measured in `lab/install-iso.sh mirror` rather
than argued. With the mirror disk detached the box boots, `/proc/mdstat` reads
`[2/1] [U_]`, the records are still mounted from the array on its one leg, a
record written before the disk died reads back, and the console says
`[FAIL] the records mirror is DEGRADED` with nobody logged in. With the system
disk detached the survivor reaches no bootloader at all - and the records on it
were read back on another machine, out of the leg alone, with that box switched
off.

The lab found four defects doing it, all of them in the box around the mirror
rather than in the mirror: a degraded array that never started, so the records
volume did not mount at all; a reinstall that could not rewrite a partition the
medium had assembled an array from; the same refusal again on the second disk,
because releasing both disks once left a window between the two writes; and
then the release bringing back what it had itself removed, because erasing a
superblock re-reads the partition table and udev assembles what it finds. Each
reading named the next, and the last one was only readable because the step
before it had been made to print what was in the way.

A box with **one** disk is untouched, and the default run of the same lab
asserts it: no question, no array, and a self-test that does not mention a
mirror.

This section is NOT empty of work, and saying that it was is what let the
measurement above go three months without being taken. The management address
is back in it, as [#303](https://github.com/andrediashexa/hexarouting/issues/303):
an appliance that cannot be reached after a reboot is not an appliance, and
every box installed from the medium is in that state today.

#### Phase 4 - capacity, and it went through #23

[#23](https://github.com/andrediashexa/hexarouting/issues/23) had to come first
and did, in v0.19.0: `commit` refuses a change that re-maps existing
subscribers until it is asked for by name. That is what made the two rows below
safe to build, and both have since shipped.

| Issue | What it took |
|---|---|
| [#39](https://github.com/andrediashexa/hexarouting/issues/39) a reserve of blocks in deterministic mode - *delivered, v0.69.0* | Carving a reserve **reduces capacity**, which changes `blocks_per_ip`, which re-maps every subscriber - the hazard #23 documents, and the reason this waited for it. Until `reserve <n>` existed, a deterministic subscriber that filled its block was dropped while the box was healthy. |
| [#55](https://github.com/andrediashexa/hexarouting/issues/55) stride and per-pool block-size ranges - *delivered, v0.67.0* | The stride half was independent and small and went in on its own. The block-size half carried the same blast radius, and was then measured to be satisfied by `block-size` with `max-blocks` rather than needing a feature; section 2.2 has the reading. |

#### Phase 5 — applications

[#48](https://github.com/andrediashexa/hexarouting/issues/48) came first and is
done: there is now exactly one sequence-correction mechanism, so the ALG that
lengthens a payload next had nothing to choose between.

[#14](https://github.com/andrediashexa/hexarouting/issues/14) **SIP over UDP**
followed, and is built — the most expensive support call an ISP takes. It
turned out not to need #48's work at all, which is the useful thing to record:
a datagram has no stream to renumber, so the ALG carries none of that
apparatus. **SIP over TCP** is written up as not done rather than half done.

[#67](https://github.com/andrediashexa/hexarouting/issues/67) forwards on
dynamic pools followed and is *delivered*, in v0.9.0: the forward pins the
block that carries it, so it cannot move to another customer while the forward
exists. The one thing here nobody has built is
[#32](https://github.com/andrediashexa/hexarouting/issues/32) PCP, and nothing
stands in front of it any more: the forwarding table it automates arrived with
#17 in v0.9.0, and the per-subscriber bounds it should respect with #18 in
v0.12.0.

#### Phase 6 — high availability

[#9](https://github.com/andrediashexa/hexarouting/issues/9) **first**: the failover lab has to be written before the
implementation and observed to fail on `master`. Written afterwards it would be
shaped by the implementation instead of by the requirement. Then [#7](https://github.com/andrediashexa/hexarouting/issues/7)
VRRP coherent with `linux_cp`, and [#8](https://github.com/andrediashexa/hexarouting/issues/8) configuration equality between
peers — the one part of HA that cannot wait, because in deterministic mode two
peers with different configuration fail **silently**: the failover maps
subscribers to the wrong blocks and both boxes log nothing.

**#8 is delivered too, and its last criterion had to be re-aimed rather than
implemented as written.** "The standby refuses to take over on mismatch" needs
a moment when a box is ABOUT to become master, and RFC 5798 has none: an
election is won by a timer expiring on a box that cannot reach the other one,
and VPP reports the transition after the fact - so a refusal there would be a
takeover, a period of wrong translation and then an outage, in that order. The
refusal is at the commit instead, on the box being configured, where a person
is: `commit` on a box that stands for a service address refuses a change that
would map subscribers differently from its peer, names the pool, and takes
`commit diverge` from an operator who means it.

**#7 is delivered, and it is neither of the two candidates the issue named.**
FRR's VRRP and `keepalived` both run in Linux, which on this box is the
`linux_cp` TAP - and the TAP is not where the packets are, so a pair built on
either of them moves an address in Linux and leaves the FIB and the CGNAT
feature arcs on the box that died. The dataplane had already shipped the
answer: VPP's `vrrp_plugin.so`, RFC 5798, on every box, with no virtual router
on it because nothing asked for one. `interface <name>` now takes
`vrrp <vrid> address|priority|track`, over the binary API, onto the interface
that carries the packets.

**The lab written first did its job, and it is green.** `lab/ha-failover.sh`
was all red at 0.67.0 and all 22 of its checks pass against a pair carrying
virtual routers: a pulled uplink, a stopped dataplane and a killed one are
each survived, every subscriber keeping the same public address and a port in
the same block, and an in-flight connection dropping - which is what this
design claims and says out loud, so that nobody reads the green run as
"connections survived". It is a member of `tools/run-all-labs.sh` now, with an
off run of its own.

Two of the reds were the lab rather than the product, which is worth recording
because both would have been investigated as defects: its probe port never
advanced past the first reading, because the function that incremented it runs
in a subshell; and the pulled uplink was a failure the dataplane never saw, so
the stage had no failure in it at all. `lab/vrrp.sh` measures the mechanism
under all of this - the election, the virtual MAC, the takeover with the
subscriber's ARP cache never flushed, the tracked interface, and the service
moving when the priority moves.

#### Phase 7 — performance, which needs hardware

[#28](https://github.com/andrediashexa/hexarouting/issues/28) on a real NIC
unblocks [#29](https://github.com/andrediashexa/hexarouting/issues/29)
symmetric RSS, and with it the last piece of the per-packet cost: the L4
checksum. [#63](https://github.com/andrediashexa/hexarouting/issues/63) is
closed, having put the checksum correction on the session where it is worked
out once, and the checksum itself is the part a NIC does instead of the CPU.
The line above used to say offload was the only real remedy for the whole of
it, and that was true when it was written and is not now.
[#30](https://github.com/andrediashexa/hexarouting/issues/30) the soak test is **delivered**, and it did run earlier: `lab/soak.sh`
needs no NIC, because a leak is visible at the packet rate a packet generator
reaches. What it still pays most on is a stable base, which is why it sits
here rather than in the release that wrote it.

**What its short run proves and what only a long one does**, because the
difference is the whole design and not a caveat. The default 210 s run is six
cycles and 38208 sessions, and it proves the mechanism: that the table empties
at every trough, that blocks return, that the box's own allocation and release
counters end equal, that one `natEvent` 17 reaches a real collector for every
16, and that each assertion is wired to something that can move. It proves
nothing about a week. A leak is a **rate**, so what the memory assertion can
see is its 1.00 MB margin divided by the sessions the run churned: about 27
bytes per session over 210 s, 0.2 bytes over eight hours, and one byte in 3000
over a week — a leak nothing else in this repository could detect. That factor
is bought with wall time and with nothing else, which is why the duration is
the argument.

Measured on 2026-09-14 over 700 s: 127360 sessions created and 127360 expired,
2532 blocks taken and 2532 given back, 2532 allocation records and 2532 release
records at the collector, and a trough heap that moved by **0.01 MB in
nineteen comparisons** — one step of the smallest size the reading can show —
with resident size unchanged.

**Its control is eight deliberately broken runs, not an off mode**, and that
is a departure from `OFF_MODES` worth stating. There is no feature here to
switch off; a mode that made the box leak on purpose would be the lab
performing the product's step in the other direction. So each assertion was
shown red against an edited plugin — sessions that never expire, blocks that
are never reaped, a `natEvent` 17 that is never exported, a kilobyte leaked
per translated packet, one exported record in a hundred dropped — and against
three mis-set-up runs that turn the lab's own preconditions red. None of them
is left in the tree.

**One of those controls found a defect in the lab rather than in the box**,
which is the argument for running them at all. Breaking the heap parser on
purpose — the shape a VPP release that renames a field would produce — left
the check written to catch exactly that **green**: the empty column shifted
every column after it left, so three assertions were answering about the wrong
number and the one guarding them said yes. The sample line carries a
placeholder for a missing reading now, and the two memory deltas are computed
with a guard, because under `dash` `$(( NA - NA ))` is zero and zero is inside
any margin.

[#163](https://github.com/andrediashexa/hexarouting/issues/163) kernel and boot tuning is also here, and **only** here: it lists the
parameters the tuner does not yet set, each as a hypothesis with a named cost,
and it may not ship any of them before #28 can say whether they do anything.
Applying jitter knobs and declaring an improvement is the failure this
repository is organised against. The same issue records the refusal to ship a
**custom-built kernel** — no argument for one survives the fact that the kernel
is off the packet path, and every one of them gives up Debian's security
updates on an appliance shipped to providers.

#### Outside the queue

[#36](https://github.com/andrediashexa/hexarouting/issues/36) Debian 13 - **decided on 2026-09-30 by the
maintainer: not to be made; the box stays on Debian 12 (bookworm) and the
issue is closed.** The reasons were already on the issue and did not change:
the move has no measured benefit, the only ways past the blockers are to strip
package authentication (`[trusted=yes]`) or to maintain a VPP build of our
own, and neither is a trade for a version number. What stood in the way when
it was open: fd.io
publishes no trixie suite. **Re-tested 2026-09-09 against v0.51.0 and both
blockers still hold** — with a stronger datum than the first measurement: two
newer release trains have shipped since (`fdio/2510`, `fdio/2602`) and neither
added a trixie suite, so this is no longer an absence about to be corrected.
The second blocker is the harder one and is a property of the fd.io key itself:
Debian 13 verifies with `sqv`, which rejects the key's SHA-1 binding signature,
so it would survive trixie packages appearing under the same key. Reopening it
takes a new argument - a benefit measured on this box - not upstream catching
up alone.

#### Upgrading a box

[#291](https://github.com/andrediashexa/hexarouting/issues/291), and it was
ahead of the rename below rather than part of it. `appliance/install.sh` says
on its fourth line that it is the path "for updating a box in production
without reinstalling it", and the repository asserted upgrade-safety in at
least five places with no red light behind any of them. `lab/install-iso.sh`
installed a box and booted it; `lab/in-place.sh` changed a setting on a running
one; **nothing installed one version and then put another on top of it**.

`lab/upgrade.sh` does now. It compiles a released tag's dataplane plugin, runs
that tag's own `install.sh`, configures the box through the VTY that install
put there, then runs the current tree's `install.sh` over it and asserts the box is
still configured. The central assertion is the file the old version saved being
accepted whole, because `prismash --load` refuses it whole or not at all: a
statement the new VTY does not accept does not degrade an upgraded box, it
unconfigures it, at a boot nobody is watching.

**The old side is ONE FIXED TAG, and that is both the point and the gap**
([#398](https://github.com/andrediashexa/hexarouting/issues/398)). Fixed, its readings
are comparable across releases and it measures the upgrade machinery itself.
Fixed, it also means the upgrade an operator actually performs - the release
they are on to the one being published - has never been measured by anything,
and a fixed tag ages: this one aged out of the supported path entirely when
the rename shipped, and the lab reported NOT MEASURED on every run for eleven
releases before a full suite run read it. #398 is the gate running the same
lab a second time against the previous published release, with the cost
measured rather than estimated. Renaming one pool statement out
of the new tree's grammar takes **17 of its 35** checks red and leaves the box
with no pool and no addresses. This paragraph said *nineteen* and was the only
place that did: `lab/upgrade.sh`'s own header and `TESTING.md` both say 17, and
the lab is where the number was taken. Both figures were written on 2026-09-14,
so this was a copy that never matched its source rather than one the tree moved
out from under it. The live count is not re-taken here, because the lab needs a
container to run at all, and `lab/upgrade.sh` has taken six commits since - so
35 is the reading of that day and not a promise about today's run.

The plugin's version was the constant `"0.1"`, unmoved in seventy-one releases,
so `show plugins` could not tell an operator which dataplane they were running,
which is the one question an upgrade leaves open. It carries its build stamp
now, from the same calculation `install.sh` uses for the VERSION file, and
`show version` prints both and says when they differ.

**Found by measuring the path rather than by reading it**, and each row says
where it stands.

| | |
|---|---|
| [#291](https://github.com/andrediashexa/hexarouting/issues/291) item 3 - *fixed* | `install.sh` behaved identically on a second run and closed with a first install's sentence, so an operator who had already tuned the box read "and reboot so that isolcpus and hugepages take effect" as nothing to do. It reads the stamp before overwriting it now, names both versions, and on a box with systemd names which services are still the older build and what restarting each costs. It still restarts nothing: the default was never the defect, the silence was |
| [#295](https://github.com/andrediashexa/hexarouting/issues/295) - *fixed* | **and the path itself did not exist where an operator is.** Measured on a real appliance: no `install.sh`, no source tree, no toolchain. The in-place route served the release gate and `lab/upgrade.sh`, which have a build tree; anybody holding a published medium had only a reinstall, which erases the volume carrying a year of connection records. The claims were corrected and the wiki given a page first; the mechanism is option A, an upgrade artifact published beside the medium. `appliance/build-upgrade.sh` packs the four directories the ISO installs from with the built plugins inside, and `appliance/upgrade` runs the same `install.sh` out of it - one implementation, so an operator's upgrade is the one the gate already drives. It carries no packages, so a release that moves the VPP or FRR `build-iso.sh` pins is refused on the box, naming both versions, before anything is written. What is still open: nothing takes a **booted** box from one release to the next except `lab/upgrade.sh`, which runs out of a source tree |
| [#293](https://github.com/andrediashexa/hexarouting/issues/293) - *fixed* | in that window the new VTY could not create a pool, because the API message grew fields the running plugin does not have, and the refusal named `bpa_pool_add_del` rather than the upgrade that caused it. It now says which dataplane answered and what clearing it costs |
| [#294](https://github.com/andrediashexa/hexarouting/issues/294) - *fixed* | `prismash --load` refused the **whole** configuration over a static route that was correct, because the next-hop check read the live FIB while the address making the next hop reachable was in the file being loaded. What a boot survived on was FRR's own copy of the route, in another daemon's file |
| [#296](https://github.com/andrediashexa/hexarouting/issues/296) - *fixed* | the same path read the other way, and the dangerous direction: a pool whose public range held one of the box's own addresses was refused when typed and became one line in VPP's log when the same file was loaded at boot. Driven on a real dataplane both ways before anything was changed. The VTY refuses it in one code path now; the plugin's live walk stays, because it catches an address the candidate does not describe |
| [#301](https://github.com/andrediashexa/hexarouting/issues/301) | an install that cannot find the vat2 plugin warns on **stderr**, keeps the previous version's, writes the new `bpa_plugin.so` over the old one, and stamps the box with the new version. The box then asserts a build it has only half of, with a vat2 plugin older than the dataplane plugin beside it - which is the skew #293 measured as unable to answer a message that grew a field. Three shapes on the issue and none chosen |

#### What the box said about itself, and what it was

Four findings from one afternoon of driving a real appliance and then reading
what the checks around it could actually see. They are one shape: a green line
about a box that was not in the state the line described.

[#297](https://github.com/andrediashexa/hexarouting/issues/297) - *fixed*. The
boot self-test printed `[warn] no dataplane interface: VPP was given no NIC to
forward on` and ended with `Prisma Routing ready.` Warnings were never counted:
`bad()` incremented a failure count and a warning was a bare `say`, so a box
with five warnings ended identically to a box with none. That last line is the
one that survives a scrolling console. There are three outcomes under
`fail = 0` now, because a box that is installed and healthy and cannot forward
is a third thing, and is the ordinary state of one on the day it is racked.

[#298](https://github.com/andrediashexa/hexarouting/issues/298) - *fixed*, and
it is why #297 nearly shipped a check that could not fail. `test/test_selftest.sh`
arranged 105 boxes and **every one of them failed something** - its own count
line said `105 of 105`. So the summary every healthy appliance prints had never
been executed, and the assertion written for #297 went green and then stayed
green under both mutations of the thing it was testing. There is a box that
passes now: **33** checks green, no `[FAIL]`, no `[warn]` and no `[info]`. It
was 30 when this was written; `sh test/test_selftest.sh` prints
*"33 checks pass on it and not one goes red"* today, because the fixture
gained checks and nothing came back here. The
suite had the failing half of the control and not the passing one, which is
the argument `lab/nat-behaviour.sh` already makes about its own off mode.

[#300](https://github.com/andrediashexa/hexarouting/issues/300). Found by
building that fixture, by reading rather than by anything failing: `*connected`
matches `disconnected` and is tested first, so a box whose retention records
are spilling to disk because the collector is unreachable prints
`[ ok ] TCP export ... connected`. Neither arm of that `case` has ever run,
because every fixture has the TCP transport disabled - #298's argument one
layer down.

[#299](https://github.com/andrediashexa/hexarouting/issues/299) - *fixed*. On a box whose dataplane held only `local0`, a pool committed cleanly
and `show cgnat pool` reported `capacity 504 subscribers (usable 504)`. Nothing
was attached to CGNAT, so no packet could reach it in either direction. The
figure now carries the reason beside it and names which half is missing, under
the rule the worker-sharding caveat three lines above it already follows: a
line that appears on a correctly attached box is one people learn to skip, and
then they skip the real one too. Not a refusal, because pools before interfaces
is what `--load` does at every boot. The self-test's own
`[ ok ] 1 CGNAT pool(s) configured` for that same pool, six lines below the
warning saying the box could not forward, went with it: it says the count and
the consequence now, as `[info]` rather than a second `[warn]`, because the
box is already warned about the cause and a count an operator acts on stops
meaning anything when one cause contributes to it twice.

#### What a box can say about itself, and what it cannot

[#302](https://github.com/andrediashexa/hexarouting/issues/302). `show version`
prints one line about the whole box and can verify exactly one of the files
that box is made of. Measured on the appliance the maintainer supplied: the
stamp reads `0.70.0 (f10a3ed)`, `prismash.py` and `bpa_plugin.so` are from that
install, and `/usr/bin/prisma-routing-tune` is from 0.71.0. Nothing on the box
says so, and `show version` is right about the only thing it checks.

That box reached the state honestly - one file was copied onto it to prove the
page-size fix on a CPU that was available - and the point is not that it
happened. It is that nothing on the box can tell you it happened.

[#291](https://github.com/andrediashexa/hexarouting/issues/291) item 2 gave the
dataplane plugin a real build stamp and made `show version` compare it, which
was the right first move and covers one file. `install.sh` puts about twenty
on a box and the other nineteen carry no version at all.
[#301](https://github.com/andrediashexa/hexarouting/issues/301) is the instance
of this with a sharp edge, where the file that is wrong is the interface the
VTY needs to learn that a configuration was refused.

`install.sh` is the only thing that knows what it installed. A manifest with a
checksum per file is the cheap shape; **where it is read back and what a
mismatch means are the decisions**, and the second is the harder one - a file
that differs is not necessarily wrong, since an operator may have edited a
conffile `install.sh` deliberately does not overwrite, and a check that
shouted about every deliberate edit is one somebody switches off.

#### A box can say which of its own files are not from the version it claims

[#302](https://github.com/andrediashexa/hexarouting/issues/302) - *fixed*.
`show version` printed one line about a box made of about twenty files and
could verify one of them. Measured on a root stamped `0.70.0 (f10a3ed)` with
v0.68.0's `prisma-routing-tune` copied onto it: the self-test report was
**identical line for line** to the same box untouched, 42 lines each.

`appliance/install.sh` records what it installed as it installs it, through a
wrapper around `install`, so nothing is enumerated and there is no second list
to fall out of date. The boot self-test checks it with `sha256sum -c` and takes
the verdict from the **exit status**: `<path>: FAILED` is coreutils' wording
rather than ours, and a needle for it would stop matching the day coreutils
rephrased, silently and in the direction that reports a broken box as healthy.

The three files the installer deliberately does not overwrite are named with no
checksum at all, because a checksum nobody may act on is an invitation to start
acting on it. There were three and not the two anybody would guess:
`prisma-routing.conf` was a `printf` of a banner rather than a copy.

Measured and printed by the suite on every run rather than left as a number in
a commit message, which is what makes the drift readable: this said **18 ms at
every boot over 31 files and 2.5 MB**, and `sh test/test_manifest.sh` now
prints 32 files and about 2.7 MB. The exact byte count is left to the suite
rather than written here, because it moves with every commit and a number that
rots on the next merge is the thing this sweep is about. The milliseconds are
the machine the suite happened to run on and are not comparable between two of
them, which is why the line prints the CPU beside them.

#### A box installed from the medium could not be reached, and a box with one card could not forward

[#303](https://github.com/andrediashexa/hexarouting/issues/303) - *fixed,
v0.74.0*. Escalated three times by the maintainer, from a fresh install on a
real VM, and it is two defects that meet on the same machine.

The installer wrote nothing under `/etc/network/`. Measured on a 0.72.0
appliance: `/etc/network/interfaces.d/` empty, `networking.service` enabled
with nothing to do, the card up with no address, and the `ip` commands typed at
the console gone with the power. The installer asks now, with the other
questions and before the first write, which card the box is managed on and how
it is addressed, and the boot self-test reads that same file back on every boot
and reports what became of it. The medium also carried no DHCP client at all -
`ifupdown` only *Recommends* one and `debootstrap` installs no Recommends - so
the default answer was a file that read perfectly and did nothing.

And that VM has one card, so `dataplane interface ens18` was refused with
advice naming a card the box has not got. The refusal keeps its ground
everywhere it can be followed; where it cannot, the card goes to the dataplane
and the management address goes with it onto the `linux_cp` pair, MAC and all,
as a confirmed commit that puts the configuration back and restarts the box if
nobody confirms. All of that is history now: the box claims its cards by itself
(#378), and the refusal, the record and the confirmed commit went with #385.

**Why the gate never caught it**, measured rather than shrugged at: the gate's
box has one NIC, it never contacts the box over the network, and it never asks
the box to accept a dataplane interface. `lab/install-iso.sh` now power-cycles
the machine and reaches it from outside, and the one-NIC lab, `one-nic`,
carried the handover against a real dataplane until
[#385](https://github.com/andrediashexa/hexarouting/issues/385) removed the
handover it modelled.

**And nothing had ever performed the bind.** Handing a card over means
unbinding it from its kernel driver and binding it to `vfio-pci` or
`uio_pci_generic`. The `one-nic` lab modelled that step and said so in its own
header, because a container has no PCI device to give DPDK; `lab/install-iso.sh`
booted a real guest with a real virtio card and never asked the box to take it.
So what was proven was the decision and the boot-time replay, and the driver
change itself was unmeasured - on the path most smaller deployments will run.
Its PHASE 4 and 5 ask the box, through the VTY, with the one statement an
operator has on a single-card machine, and then require four things to be true
together: the card is on a driver DPDK can use and not the one it started on,
the name it was reached on is now the pair rather than the card, the management
address is back on that name, and the dataplane holds an interface that is not
`local0`. The network reading is taken before the phase logs in at all, because
a box that takes its card and stops answering has eaten its own management port
([#329](https://github.com/andrediashexa/hexarouting/issues/329)).

It went red on its first run and found two defects that no unit test could have.

[#332](https://github.com/andrediashexa/hexarouting/issues/332) - *fixed*. The
boot after the handover made no pair at all, so the box came back holding its
card with no address on anything and nobody could reach it. `commit` writes the
card and its management path into the tuner's file, and that file is what
performs the handover; the pair is made by `prismash --load` out of
`/etc/prisma-routing/prisma-routing.conf`, which **`commit` does not write - only
`save` does**. So the boot replayed a file that had never heard of the card.
The record has a second home now, and a boot where the card is on neither side
refuses, naming the card, the MAC and the address, instead of returning success
in silence.

[#336](https://github.com/andrediashexa/hexarouting/issues/336) - *fixed*. And
the reason that state existed: `commit` bound the card **immediately**, while
printing "NOT IN EFFECT YET: the dataplane claims its card when it starts, and
this commit does not restart it". Naming the card restarts `prisma-routing-tune`,
that unit runs `apply-tuning`, and `apply-tuning` performs the bind - which is
right at boot, where VPP is ordered after it, and wrong from a commit, where
nothing starts VPP afterwards. Measured on a booted guest: the driver read
`uio_pci_generic` and the netdev was gone three lines under that sentence. The
bind now runs only when the dataplane is positively known not to be up, and
"nobody here can be asked" is its own third answer, because that is a chroot or
a container rather than a box starting.

With both in, a guest hands its only card over and comes back reachable, with
the dataplane holding the port and the pair, and the address back on the name
it was always reached on.

The wiki was the third half. The requirements page listed RAM and an
instruction set and said nothing about network cards - the one resource the
appliance exists for - and the install and getting-started pages assumed two.
All three say it now.

#### The installation medium told the operator to reboot

[#305](https://github.com/andrediashexa/hexarouting/issues/305) - *fixed,
v0.74.0*. Two lines apart on the same screen: the banner said nothing there
survives a reboot, and `show interface` said to reboot once the tuning has been
applied. The explanation decided from the startup file alone, and that file is
identical on a medium and on an installed box's first boot, where the advice is
right. `running_from_live_medium()` was already in the same file and the boot
self-test already used it in four places.

**Nothing tested it**, which is the part worth keeping: `lab/boot-iso.sh`
booted the medium and only ever read, and the gate read the self-test's line,
which is correct on a medium. The one sentence that was wrong was the one
nothing asked for. That lab now writes on the console - waiting for the prompt
rather than guessing when it arrives - and refuses both a medium that answers
with a reboot and a run where the question was never asked.

#### The VTY refuses its own `prohibit-password`

[#304](https://github.com/andrediashexa/hexarouting/issues/304) - *open*.
`sshd -T` answers `permitrootlogin without-password` for the
`prohibit-password` the VTY offers and writes; the VTY reads its own setting
back, does not recognise the spelling sshd replies with, and refuses. A box
configured that way fails to load its own saved configuration at boot.

Not reachable as the product ships, because `appliance/install.sh` writes
`PermitRootLogin yes`. Reachable on any box whose operator tightens it, which
is the box most likely to be tightened for a reason. Found while building the
one-NIC lab, where a fixture worked around it - and a workaround in a fixture
is a defect somebody will meet without one. **Measure first**: if the refusal
does not reproduce against a real `sshd -T`, the issue is closed rather than
fixed.


#### A count that answers a different question from the line above it

[#306](https://github.com/andrediashexa/hexarouting/issues/306) - *fixed,
v0.74.1*.
`show interface` on a box with no dataplane interface says "the dataplane has
no interface to forward on" and then, four lines down, "1 interface(s) on the
dataplane". The one it counts is `local0`, VPP's own null interface, which can
never forward. Read off the console of the 0.74.0 medium during that tag's
release gate.

It is the third instance of one shape in two releases, and each of the first
two was found on a real box rather than by a test:
[#299](https://github.com/andrediashexa/hexarouting/issues/299), where the
self-test reported a configured pool six lines under a warning that the box
could not forward, and
[#305](https://github.com/andrediashexa/hexarouting/issues/305), where the
medium was told to reboot two lines under a banner saying nothing there
survives one. **A count an operator acts on stops meaning anything when it
counts something that does not count**, and the pattern is that the wrong
sentence is always the one nothing was asking about.

The decision is the work and it is not obvious. `local0` should still be
listed, because a listing that hides an interface the dataplane has stops
being what people reach for when something is off. It is the count that claims
to be about forwarding. Whichever way it goes, the box must not be able to say
both things about itself in one screen.

#### The gate installed a medium it had not booted

[#307](https://github.com/andrediashexa/hexarouting/issues/307) - *fixed,
v0.74.1*. `make test-install` depended on the phony `iso` target, so
`tools/release-gate.sh` built a medium, booted it, and then built a second one
over the same path and installed that. Measured on the v0.74.0 run: the boot
finished at 18:02:23 and the file's mtime is 18:07:51.

The gate's own argument for the install phase is that booting a medium and
installing it are different claims about **the same medium**, and the `sha256`
it prints for publication is taken at the end - so it described the build
nobody booted. The boot phase goes through `tools/lab.sh`, which does not
rebuild; the install phase went through `make`, which does. The asymmetry is
what hid it for the life of the script.

`tools/iso-ready.sh` decides between absent, current and stale, and the gate
records the medium's checksum before the boot and compares it after the
install, so a second cause is caught too. **v0.74.0 was published after its
artifact was booted on its own**, because the gate's live boot had run against
the other build.


#### Ten things the product said and did not do, found by looking for them

*Fixed, v0.74.1.* Five defects of one shape had been found in two releases, each
one on a real box by a person rather than by anything in this repository:
[#303](https://github.com/andrediashexa/hexarouting/issues/303) (no management
network), [#305](https://github.com/andrediashexa/hexarouting/issues/305) (the
medium told to reboot),
[#306](https://github.com/andrediashexa/hexarouting/issues/306) (a count that
answered a different question from the line above it),
[#307](https://github.com/andrediashexa/hexarouting/issues/307) (the gate
publishing a medium it had not booted) and
[#295](https://github.com/andrediashexa/hexarouting/issues/295) (an upgrade path
that does not exist on an installed box). **Five of one shape is a pattern, and
a pattern is something to go looking for rather than to keep meeting.**

So the shape was swept for deliberately, with every candidate reproduced before
it was written down. Ten held, and roughly sixty-six were discarded:

* [#311](https://github.com/andrediashexa/hexarouting/issues/311) - the release
  gate accepted a medium whose self-test said the box was **not ready**, and
  reprinted that line under its own "is ready to publish". `said_a_good_verdict()`
  had been in the holder since it was written, for exactly this, and nothing
  called it.
* [#312](https://github.com/andrediashexa/hexarouting/issues/312) -
  `commit confirmed 0` armed nothing, wrote nothing, printed no deadline and
  answered `commit complete`. `600` armed ten hours. The help had always said
  `<1-60>`.
* [#313](https://github.com/andrediashexa/hexarouting/issues/313) - the audit
  trail's tamper check had no VTY spelling, and the page that sends an operator
  to it puts it at the last step before the disk is erased.
* [#308](https://github.com/andrediashexa/hexarouting/issues/308),
  [#309](https://github.com/andrediashexa/hexarouting/issues/309),
  [#310](https://github.com/andrediashexa/hexarouting/issues/310) - a command
  that does not exist, a refusal the box stopped making, and #305 living on in
  a second message.
* [#314](https://github.com/andrediashexa/hexarouting/issues/314) - three pages
  confirming a port forward with a command that cannot print one.
* [#315](https://github.com/andrediashexa/hexarouting/issues/315),
  [#316](https://github.com/andrediashexa/hexarouting/issues/316),
  [#317](https://github.com/andrediashexa/hexarouting/issues/317) - a CI that
  does not exist, a first-page command that rewrites the peer machine and then
  dies, and three numbers stated as measured.

**What the shape actually is**, now that there are fifteen of them: a sentence
that is true of one box and false of another, printed by a path that never asked
which box it was on. #305 and #310 are the same startup file on a medium and on
an installed box. #309 is the refusal that holds with two cards and not with one.
#312 is the value that is falsy and the value that is out of range taking the
same branch. It is not carelessness in the wording; it is a missing question.

**What was checked, and what deliberately was not.** Every command a message
quotes is now walked against the command tree; every path any document names is
resolved against the filesystem; the off-run counts in `TESTING.md` are compared
against the floors the suite enforces; and every reader the verdict holder
defines must have a caller. What has no check is whether a command answers the
question a page is asking, and that is written into
[#314](https://github.com/andrediashexa/hexarouting/issues/314) rather than
approximated: the general version of it was measured at 12 false findings out of
193 lines, which is the rate `test/test_doc_copies.py` records getting a check
switched off.

**Then those three were swept too**, because a section nobody measured is how
#303 happened and writing "not swept" is not the same as measuring it.
`docs/architecture.md`, `docs/routing.md` and `docs/logging.md`, 7,126 lines,
read end to end: five more held, about forty candidates were checked and
discarded.

* [#320](https://github.com/andrediashexa/hexarouting/issues/320) is the
  expensive one and it is not technical. The **commercial argument** was stated
  two ways: `docs/logging.md`'s opening said per-flow NAT costs ~2.4 GB/day and
  its own volume table said ~1.6 GB for the same 40 million records at the ~40
  bytes the page states as its premise. The wiki's table, which is what an
  operator sizes hardware with, said 2,4 GB directly under a premise line
  saying 40 bytes. The ratio between those rows read as 30x in one place and
  20x in the other.
* [#318](https://github.com/andrediashexa/hexarouting/issues/318) - a page
  describing a refusal the box stopped printing that way, where the commit that
  changed it rewrote the section the sentence points at and left the sentence.
* [#319](https://github.com/andrediashexa/hexarouting/issues/319) - two numbers,
  **each repeated in a test comment beside an assertion that disagreed with
  it**.

And one the sweep found and set aside as a rule question: `docs/` was outside
the English-only check's scope entirely, for the sake of one file that quotes a
Brazilian-Portuguese wiki's titles. Three sections of `docs/routing.md` were in
Portuguese. 33 lines, translated; the one file excused by name instead of the
directory being excused for it.

**Then four of those seven were swept too**, and this paragraph said otherwise
for a day. `docs/appliance.md` and `docs/context.md` were read against the box,
and `CONTRIBUTING.md` and `README.md` fell out of the English rule's own scope
question. Six statements did not hold, and they are release 0.74.2:

* [#321](https://github.com/andrediashexa/hexarouting/issues/321) -
  `docs/appliance.md` says two refusals fire at the prompt, over a table of
  three. The third is the one #303 added.
* [#322](https://github.com/andrediashexa/hexarouting/issues/322) - the two
  unattended-install tables on that page list **seven** answer keys where the
  installer accepts **eleven**, and the four missing ones are exactly
  `mgmt-interface`, `mgmt-address`, `mgmt-gateway` and `mgmt-dns`. An
  unattended install written from those tables answers nothing about the
  network and takes the DHCP default, which is #303's box reached by reading
  the documentation instead of by the installer being wrong.
* [#323](https://github.com/andrediashexa/hexarouting/issues/323) - the English
  rule binds every `*.md` and the check read **11 of 54**. `CONTRIBUTING.md`,
  `README.md` and `TESTING.md` sat outside every one of them.
* [#324](https://github.com/andrediashexa/hexarouting/issues/324) -
  `docs/context.md` invariant 1.8 says every merge into master is a release,
  and **222 of 300 merges were not**.
* [#325](https://github.com/andrediashexa/hexarouting/issues/325) - the same
  file justifies publishing no throughput figure with a 3% bench resolution
  that is measured nowhere.
* [#326](https://github.com/andrediashexa/hexarouting/issues/326) -
  `docs/appliance.md` quotes a tuner report line that #290 rewrote three hours
  later.

**Still not read end to end:** `docs/bng.md`, `docs/ha.md` and
`docs/pool-resize.md` - 1,140 lines. `docs/bng.md` still describes something
that does not exist ([#170](https://github.com/andrediashexa/hexarouting/issues/170)),
so the shape to expect there is a page written in the present tense about a
feature nobody has built: a sentence true of a box somebody imagined and false
of every box that exists. `docs/ha.md` is now half of each - the virtual
router ([#7](https://github.com/andrediashexa/hexarouting/issues/7)) and the
configuration comparison ([#8](https://github.com/andrediashexa/hexarouting/issues/8))
exist and are measured, and everything the page says about session
synchronisation is still a design nobody has built - which is the harder
version of the same risk, because a reader cannot tell the halves apart by
tone.


#### A box in a VM, which is where most of these will run

*Fixed, unreleased.* The maintainer's ask, translated: **what hurts today is
making it work in a VM, because many of the smaller deployments will run that
way**. Production is bare metal or SR-IOV passthrough; the smaller
installation is a guest with one virtio card, and that box could not be brought
up. Eleven defects, every one of
them found on a real guest rather than by reading.

The blocker was
[#330](https://github.com/andrediashexa/hexarouting/issues/330): the tuner
wrote a dataplane configuration for hardware it never looked at - **7 receive
queues and MTU 9000 on a card with one queue and a maximum MTU of 1500**. VPP
refused the interface and the box had no dataplane. It reads the card now, and
says so when it could not.
[#331](https://github.com/andrediashexa/hexarouting/issues/331) is the same
path asked the other way: a box with no dataplane card at all was told its card
is `(not a PCI device)`, a sentence about a card that does not exist. Three
states now, and the third is `none, because no card has been given to the
dataplane on this box`.

Then the handover.
[#332](https://github.com/andrediashexa/hexarouting/issues/332): `commit` bound
the card to DPDK and never created the `linux_cp` pair, so the guest came back
with its only card owned by VPP, no address anywhere, and nobody able to reach
it. [#336](https://github.com/andrediashexa/hexarouting/issues/336) is the half
that makes that unrecoverable: the box bound the card **immediately** while
printing a message saying it had not, so an operator who read the message and
rebooted found a NIC neither stack owned. It binds at boot now, and the three
answers it can give - bound, not bound, cannot tell - are distinct, because "I
could not ask systemd" is not "the dataplane is down".

What the VTY said about all this was worse than useless.
[#327](https://github.com/andrediashexa/hexarouting/issues/327): `show
interface` listed what is not there and never said where to see what is, so the
operator left the VTY for `ip l`.
[#328](https://github.com/andrediashexa/hexarouting/issues/328): `show
hardware` told a one-card guest that **DPDK cannot take a NIC through it**,
which is false - the install binds it - and the sentence was printed by a path
that had not asked which box it was on. The same shape as the fifteen above.

And the instruments hid all of it.
[#329](https://github.com/andrediashexa/hexarouting/issues/329): **no lab had
ever bound a NIC.** The driver change every box makes at boot was modelled in
four places and performed in none, which is how #330, #332 and #336 could all
be true at once with a green suite. `lab/install-iso.sh` does it on a booted
guest now: the card on `uio_pci_generic`, `ens9` as the pair, the address back
on it, and `GigabitEthernet0/9/0 tap4096` in the dataplane.
[#334](https://github.com/andrediashexa/hexarouting/issues/334): the self-test's
pair check only looked at boxes running a routing protocol, so a plain handover
box - the one the maintainer has - was warned instead of failed.
[#335](https://github.com/andrediashexa/hexarouting/issues/335): two self-test
checks had never been seen to fail, because the vat2 stub answered a constant
and no box in any fixture got a manifest that did not match.
[#333](https://github.com/andrediashexa/hexarouting/issues/333): a test that
word-matched kernel parameter names **in prose**, so it went red on work that
was right.

The measurement that matters is that the guest boots, binds and forwards, and
that it took three runs to get there. **Each red was a different defect**,
which is what a lab that performs the step is for.

#### The instruments, measured against themselves

*Fixed, unreleased.* A test that cannot fail is worse than no test, and there
are now enough of them here to know the shapes by name: a constant stub, a
fixture that answers by accident, a needle matching a label, an empty haystack,
and an assertion whose expected value is computed by the function under test.
`TESTING.md` records the ways a **mutation** lies, which is the other half
and cost more time this week than the defects did. There are **five** since
[#430](https://github.com/andrediashexa/hexarouting/issues/430): the fifth is
*a needle that matches the sentence describing the thing, instead of the
thing*, and it is there because the habit the first instances produced -
strip the comments before grepping - did not catch the third. That one
matched the release gate's own **refusal**, which carries the command it
greps for because a good refusal tells an operator how to reproduce it. The
entry also says out loud that there will be no reader for it: the general
form is *the needle matched text the target says about itself*, so a
detector fires hardest on the files that document themselves best, and an
automated attempt scored 0 hits against all three known instances.

* [#338](https://github.com/andrediashexa/hexarouting/issues/338) -
  `appliance/test_startup_conf.sh` and `appliance/test_tuned_conf.sh` ran only
  from a docker target, so everything they assert sat outside `N suites: N
  passed` with nothing saying so. Every run now counts the harness files in the
  tree, says how many it read, and names the rest. Discovered, not listed.
* [#339](https://github.com/andrediashexa/hexarouting/issues/339) -
  `release_disk()` answered "free" when it meant "I could not look", and both
  callers discarded the refusal under it. A disk nobody could ask about is not
  a disk that is free.
* [#341](https://github.com/andrediashexa/hexarouting/issues/341) -
  `wiki-pull.sh`'s "nothing came back" guard was `[ -s docs.json ]`, and an
  answer holding no published documents reads out as `[]`, which is two bytes
  and passes a size test. Measured against a stub: the rewrite ran, **every
  page in the mirror was deleted**, `wiki/.ids` came back empty, `wiki/.pulled`
  was written empty, and the script exited 0 saying `0 pages`. The guard is the
  document count now. That script's whole first half exists to stop `wiki/`
  being emptied.
* [#342](https://github.com/andrediashexa/hexarouting/issues/342) - the
  eight-hour soak's two hardest checks were red on a box that had done nothing
  wrong. The collector had a budget fixed before the run, 822 cycles drift
  about 80 seconds past their own arithmetic, and it stopped listening inside
  the final cycle. It reported **104,227 allocations against 104,181** while
  the box's own counters read 104,227 against 104,227 with zero blocks in use.
  A collector outlived by its exporter reports what it did not wait for as
  allocations nobody ever released, which in the log an operator is obliged to
  keep is indistinguishable from a leak. The caller says when to stop now, and
  the collector says which of the two ended it.
* [#151](https://github.com/andrediashexa/hexarouting/issues/151) - a floor
  **below** what the off run measures was silent. `lab/ipfix-outbuf.sh` sat at
  8 while two runs measured 9, because the commit that repaired the ninth
  assertion wrote "the floor is unchanged by this" into the header and nothing
  asked the off run whether that was still true. The suite says when a floor is
  behind its lab, by how much, and what raising it buys.

The sweep for assertions that cannot fail is complete over `appliance/`,
`tools/`, the VTY, the labs and the 34 Python suites - **1,744 assertion sites
in the last of those, 108 anchored product mutations, one defect**: the only
check in the tree about the `match` pipe filter compared one product-backed
call with itself.

An instrument is only worth the next defect it refuses, not the one it found.
Four findings on 2026-09-15 came out of that distinction, and #359, #360, #361
and #362 are closed: the console rule is on the file now rather than on the
screens each earlier fix had measured, the shape `?` promised for `block-size`
is enforced where the request is made, `ports` has the three refusals it never
had, and seven verdict rows fit the console. What each of them measured is
below; what two of them explicitly did NOT cover is
[#363](https://github.com/andrediashexa/hexarouting/issues/363), which is open.

**The console rule holds 131 rows and not the 296 that carry a value**
([#363](https://github.com/andrediashexa/hexarouting/issues/363)). That is the
majority, and it cannot be closed by reading the source: the width of those
rows is not a property of it. `error: neighbour {peer} does not keep what it
received` is 48 columns plus the peer, which fits an IPv4 address and does not
fit a full-length IPv6 one - and that is not hypothetical, because #349
shortened two headlines for exactly that, measured on an IPv6 peer. The method
is the one #276 used for `say_finding`: drive each site with the widest value
that can actually reach it, taking the widest MEMBER of a closed set where the
value comes from one, and where the value is genuinely unbounded - an
operator's route-map name - put it on a row of its own so a fold costs nothing,
which is what `say_finding` and #362's pool refusal already do. What is wanted
is not 296 fixes but the reader that refuses the 297th site.

The two that are closed, and what they measured:

* [#359](https://github.com/andrediashexa/hexarouting/issues/359) - the console
  width was fixed three times, on the screens each fix had measured, and never
  on the file. #252, #271, #349 and #355 split thirty-odd rows between them; a
  static sweep of `src/prismash/prismash.py` for `print()` calls whose argument is
  FULLY literal finds **fourteen more at 82 to 135 columns** on a console of
  79, and reports the 177 carrying an interpolated value that it cannot bound
  that way. Two of the fourteen are the `configure` refusal on a box whose
  dataplane has not answered yet, where the advice - `show version` says which
  daemons are up, and this clears within a minute of boot - sits at the end of
  a 129-column row. That is the screen a VM meets while it is still starting.
  The fix is mechanical; the rule belongs on the file, because a check that
  drives fourteen screens is a check the fifteenth walks past.
* [#360](https://github.com/andrediashexa/hexarouting/issues/360) - `?` says
  `block-size` is a **power of two** and nothing in the VTY enforces it.
  #350 through #354 swept all 23 numeric ranges at 45 sites and stopped at the
  ranges: `block-size 100` is inside `<64-32768>`, is taken at the prompt,
  staged, written to the file, and refused by the dataplane at commit. It is
  the mirror of #352's expensive half, where the refusal named a number the
  operator never typed - here it names the number they did type, and still
  arrives one step too late, after a candidate is built.
* [#361](https://github.com/andrediashexa/hexarouting/issues/361) - and the
  statement beside it, `ports`, was enforced by **nothing at all**: a max below
  the min, both ends above 65535, and a negative one were taken at the prompt
  and staged, on a field the dataplane carries as a u16. Three refusals, not
  one, because they are three different mistakes - and the third, a range too
  narrow to hold one block, is asked of the finished pool at the commit rather
  than at either line, because `block-size` and `ports` can be typed in either
  order and a guard at either would refuse the first half of a correct pool.
* [#362](https://github.com/andrediashexa/hexarouting/issues/362) - seven
  refusal VERDICTS at 83 to 217 columns, which is the row `err` must never
  fold. The 217-column one was the `nat cgnat logging` usage line, and it did
  not take a reflow: it is built from `CGNAT_CONFIG` now, and deriving it
  showed the hand-written copy had already drifted from `?` in two spellings.
  The same commit found the FRR-silent sentence written out twice, character
  for character, at two call sites.

The dataplane plugin's C suites were swept on 2026-09-15, and the sweep is now
complete over every body of assertions this repository has. Ten harnesses,
7,577 lines, **570 `CHECK (...)` sites, 108 anchored product mutations, seven
defects**. A static pass over the same files flagged exactly one candidate -
`bpa_dyn_block_of` on both sides of a comparison in `test_bpa_dyn.c`, which is
three calls each compared against zero and not a defect - so the number a
static reading produces here is 1 and the number anchored mutation produces is
7. Every mutation compiled under `-Wall -Wextra -Werror`; a build failure is
not a red check and none is counted among the 108.

Six of the seven are one shape: **a fixture that answers for a second reason**.
`test_bpa_rtsp.c` asked a non-SETUP request and a non-200 reply to be refused
with messages carrying no Transport header at all, so both were refused by the
absence and stayed green with the method test and the status test each deleted.
`test_bpa_rewrite.c` asserted that GRE's Call ID travelled untouched and the
Call ID sits at offset 26, where the delta for a GRE session folds to zero - so
the early return could be deleted, the packet fall into the UDP branch, the
flags word at offset 20 be overwritten, and all 41 checks pass.
`test_bpa_icmp.c` measured the embedded port from the embedded header's length
and every fixture quoted a 20-byte embedded header. `test_bpa_sip.c` had the
sent-by span guard and the port ceiling unprobed from either side.
`test_bpa_dyn.c` never quietened a subscriber holding an extension, so the walk
over `d->extras` in `bpa_dyn_idle()` ran over an empty list, and never asked a
subscriber holding two blocks for an ordinary flow, so `by_sub` naming the
primary was a claim nothing could contradict.

The seventh is not in a harness at all. **Five of the ten recipes did not name
`src/plugins/bpa/bpa_seq.h`**, which they reach through `test/bpa_tcp_shim.h` -
so the serial-number arithmetic the FTP ALG rests on could be changed and
`make test_bpa_ftp` would answer "is up to date". Measured: the signed
comparison in `bpa_seq_delta_at()` cut to a plain `>` and all five suites
green. That is `TESTING.md`'s *a mutation that does not reach the compiler* as
a standing property of the build rather than as an accident of one campaign,
and it is the only finding here that was invisible to every assertion in the
tree by construction.

**And the sweep is over ASSERTIONS, which is not the same as over what a
program can SAY** ([#364](https://github.com/andrediashexa/hexarouting/issues/364)).
`appliance/selftest` has a reader that refuses a message no box prints - 118
messages, a box for every one, read out of the product's own source - and it
was written after a hand sweep found seven branches nothing in this repository
had ever executed. `appliance/prisma-routing-install` has 139 printed lines and no
such reader, and measured on 2026-09-15 against a full run of all four suites
that touch it: **113 of its 117 lines carrying a needle of twelve or more
literal characters are printed by no run of anything here.** That is 97%, and
the 113 are the interactive half - the disk list, the two *"there is no disk"*
refusals an operator meets after mistyping a letter, the management-network
paragraph #303 added, and `EVERYTHING ON THE DISK YOU CHOOSE IS DESTROYED`,
which is the one sentence standing between an operator and somebody else's
data. The four suites drive that program through an answer file, which is the
non-interactive path and is not what a first install uses.
`appliance/bind-dataplane-nic` (39 lines) and `appliance/apply-tuning` (24)
had the same gap.

**Closed, and the count went up rather than down.** All three have the reader
now, over a shared `test/say-coverage.sh` rather than a third per-component
copy: **193 messages over 129 boxes** for the installer, 39 over 17 for the
bind, 31 over 22 for the tuner, both halves, no allowlist and no remainders.
(181, 37 and 30 when #364 closed. The extraction now also takes a printer
called inside a `$(...)`, which is how every question in the installer is
asked, and the two prompts that then had no box - `Hostname` and `Timezone` -
have one: #367 needed the questions to be messages before it could tell a
prompt row from the refusal captured beside it.)
181 and not 117 because the extraction is a strict superset of the scan that
produced that number - it takes `die` and `fatal` refusals and printers called
as the body of a `case` arm or after `||`, and drops what is not a screen. Six
branches had never run anywhere; five have a box, one of them the bind that
SUCCEEDS, which no box could reach before because a static fake sysfs cannot
move a device. The sixth had no box to arrange and could not fire on any input,
and is gone.

**The last output body with no reader is the dataplane's own CLI**
([#366](https://github.com/andrediashexa/hexarouting/issues/366)).
`src/plugins/bpa/bpa_cli.c` is what `show bpa ...` prints, which is what an
operator types when a customer calls, and **36 of its 58 messages carrying a
usable needle are named by no lab, no suite, no wiki page and no document.**
Named by nothing is weaker than printed by nothing and the difference is
stated on the issue - but the 36 include `BEYOND CAPACITY: the pool has no
block for`, `this answers for NOW ONLY. The block belonged to somebody else`
and `port refusals are not a box fault`, which are the sentences that stop an
operator attributing traffic to the wrong subscriber and stop a support ticket
becoming a hardware RMA. The stronger measurement could not be taken when
that was written: `tools/run-all-labs.sh` wrote each lab's output to a
`mktemp -d` and deleted it on exit, so the corpus that would answer the
question did not survive the run that made it. That was the first half of
#366, and it is done: `LAB_OUTPUT=<dir>` keeps every lab's transcript, the
run names the directory at its end, and `tools/plugin-says.sh` reads it.

**Both measurements are standing checks now, and the weaker one has a
ceiling.** `test/test_plugin_cli_says.py` reads the same call sites in
`make test`, searches the tree for each needle whole, and refuses a count
named by nothing above the number it carries with its date: **28 of 69 on
2026-09-17**, down from 37 the same day, because `lab/troubleshoot.sh`,
`lab/extblocks.sh` and `lab/forward.sh` now assert nine of the sentences
whole on screens the kept corpus of 2026-09-15 shows them printing - the
formula sentence, the NOW ONLY sentence, `port refusals are not a box
fault`, `no live state` and the pinned block's reason among them. Over that
corpus, 13 of the 28 are printed by no lab either; those are the branches
that need a box arranged, and the list is on the issue. The number only goes
down, and quoting a sentence in a lab that does not drive it is the one way
of lowering it this check cannot see, so it is the one way that is refused
by rule rather than by code.

**And the 79-column budget is a rule about the VTY and about nothing else**
([#367](https://github.com/andrediashexa/hexarouting/issues/367)). #359, #362
and #363 put it on `src/prismash/` three ways - literal rows by a static sweep,
verdict rows once the `error: ` prefix is counted, and the 296 interpolated
ones by driving each site at its widest value. The appliance prints to a BOOT
CONSOLE, which is a serial line or a VGA text screen: 80 columns hard, no
reflow, no scrollback, and the installer's rows are read by somebody while
they decide what to type. Nothing had measured any of it. #364's boxes made
the corpus exist, so it could be measured for the first time: **2,143 real
rows**, of which most that exceed 79 are an artefact of how the corpus is
captured - `ask` prompts use `printf` with no newline, so a prompt and the
message after it land on one captured row - and **five are genuine**, at 88,
99, 120, 137 and 141 columns on a real box. The widest is `error: missing
tools:` with all ten missing, which is what an operator meets on a medium
built wrong, and the one at 137 is the management path `bind-dataplane-nic`
records, holding an interface name, an address and a MAC. The method is
#363's, one component over; the fix is usually to move the value off the row
rather than to wrap the verdict, because `say_list` and `say_prose` already
fold and the scripts choose between them on purpose.

**And the third thing they found is a warning that reaches nobody**
([#372](https://github.com/andrediashexa/hexarouting/issues/372)). Making
`bpa_reserve_warn()` run for the first time showed it has **one caller, and it
is the `vppctl` handler**. The binary API path prismash uses calls the other two
warn functions and not this one, so an operator who configures `reserve` from
the VTY - which is every operator, since the VTY exists so nobody has to drop
to `vppctl` - sees it neither on the terminal nor in the log. And the pool
configuration page tells them the box warns at pool creation. The cost is
concrete: workers holding no reserve at all, whose subscribers can never be
given a second block, so a customer who fills their block stays full on a box
that reports a reserve. This was the highest-priority open defect by this
file's own rule - a claim the product fails to deliver comes above everything
else - **and it is fixed**. The warning is said at `bpa_pool_add()`,
which is where creation AND every later change arrive, because `reserve` is
not a setting that can be edited in place; prismash reads it back from
`show bpa pool` for the pools a commit created or recreated and prints it at
the prompt. The wiki page needed no correction: it described what the product
intended, and the box now does it.

#### The installed box did not forward, and one release made it worse

Reported by the maintainer against 0.75.0, installed to a disk on a VM, and
this section is open work rather than history.

**The keyword that stopped the dataplane**
([#380](https://github.com/andrediashexa/hexarouting/issues/380)) - *fixed in
0.75.1*. The tuner wrote `mtu <n>` into the dpdk `dev` stanza. VPP has no such
keyword, refuses the whole file and exits, and `vpp.service` restarts it until
systemd gives up. Every box past its first boot, on any card reporting a
maximum below 9000, which is every virtio guest. What matters more than the
keyword is that **nothing here had ever given the tuned profile to a real
VPP**: the container suite runs untuned and emits no dpdk stanza at all, the
release gate boots an installed disk exactly once and that boot is untuned,
and the 89-lab suite passed on the broken tree. A check now hands the
generated stanza to the VPP binary.

**VPP stops after the card is named by hand**
([#377](https://github.com/andrediashexa/hexarouting/issues/377)) - answered
by #380. What remains is whether anything else on that
path is wrong once the keyword is gone, measured on a guest rather than
argued.

**A box stranded by a dataplane that will not start**
([#379](https://github.com/andrediashexa/hexarouting/issues/379)) - *fixed*.
The issue was filed on a premise that turned out to be wrong, and the
correction is the useful part: `apply-tuning` does NOT bind in FIRST BOOT
mode, because the conservative profile names no device and the binder binds
what `startup.conf` names. Nothing asserted that, so it held by construction
and by nobody's decision; `test/test_bind_nic.sh` asserts it now.

The real exposure was one step over. With a `dev` line - every boot after the
first - the card is handed over **before anything has found out whether VPP
will start with the file beside it**, and if it does not the box has no kernel
interface and no dataplane interface. `appliance/give-the-card-back` runs on
`OnFailure` from `vpp.service` and puts the card back, so a dataplane that
cannot start costs a reboot rather than a drive to the site.

**The lab's guest had a card no hypervisor produces**
([#381](https://github.com/andrediashexa/hexarouting/issues/381)) - *fixed*.
`lab/install-iso.sh` created its NIC without `host_mtu`, so qemu negotiated no
MTU feature and the guest reported a maximum of 65535. The tuner only says
anything about MTU below 9000, so **that branch was unreachable here and
reachable on every real VM**. Measured over a complete gate run: `grep -i
"max MTU"` across the whole guest console returned nothing at all. The lab was
otherwise in exactly the right place - PHASE 5 boots the installed disk with
the card already in the dataplane - and passed because its card was easier
than any real one.

**And a screen quoted in `docs/` was compared against nothing**
([#384](https://github.com/andrediashexa/hexarouting/issues/384)) - *done on
the issue branch, awaiting merge*.
`test/test_wiki_screens.py` drove the product and compared every screen the
public wiki quotes - 25 character for character, another 34 by template - and
covered `wiki/` and nothing else. `docs/routing.md` carries a screen verbatim
and `test/test_doc_copies.py` reads that file only for column-width claims, so
a transcript there that the box has stopped printing was caught by no one.
Measured while working out what would catch the one #378 is about to make
obsolete. The same reason put three sections of that file in Portuguese once:
`docs/` was excused from a check that covered everywhere else, and an excused
directory is a directory nobody measures.

Sized first: 38 of `docs/`'s 175 fenced blocks carry a verdict the box
prints, 44 screens on 12 pages, 28 in `docs/routing.md`; the wiki reader
pointed at it unchanged attributed 29 and skipped 15. The reader reads both
trees now and says so on every run, per directory, and each skip is printed
with where the reading stopped. The 15 were read one at a time: four were
pages folding rows the box writes whole and are corrected, three are driven,
two were installer rows the shell reader did not read past, one was history
and is quoted as history. The fold itself is a finding now, read off the
driven runs - the shape #365 found on the wiki by hand, twice. Seven remained,
and the review of the branch attributed four of them by hand in an afternoon,
which is the reading the file is for: the session-table refusal, the revert
that could not be armed and the re-mapping refusal are driven now, through the
product's own API client answering a canned return code and log line and a
fake dataplane answering `remap:` rows built from the plugin's own format
strings, and the pool refusal was a fifth fold, quoted as the box prints it.
A second review attributed two more with the branch's own machinery and the
wiki's timeout-floor row with them: `--load` of a saved file is driven with
the file answered from memory at the box's own path, so the operator's line
printed whole is a driven row, and the fake dataplane answers `show bpa
timeouts` with `bpa_timeouts_show`'s own format, floor and RFC. What is left
says why with a line to go and read: one under `docs/` and four on the wiki,
each a self-test row whose value the shell reader cannot fold or a template
under the floor. The same reading found two pages held by nothing: a wiki
screen quoting a refusal #385 removed, which the run that typed it had
stopped printing without anyone noticing, and the #121 boot failure quoted
with the rows between its two refusals left out, which the template tiling
accepted because every row was the box's. A run that prints no row and a row
missing from the middle of the box's screen are each a failure now.

**And the rows that refusal quotes were the plugin's sentences passed through
whole** ([#391](https://github.com/andrediashexa/hexarouting/issues/391)) -
*done on the issue branch, awaiting merge*. The moment #384 drove `commit`
over the fake dataplane, the width reader in `test/test_prismash_refusals.py`
counted a row nothing had driven before: the VTY printed each `remap:` row as
it came, and the sentence saying every session on the pool ends is 178
columns with its indent, on a console of 79. The ceiling went up to 26 with
that row named and is back at 25. Each row is folded between words now, the
way every other paragraph the VTY prints is, so an address with its port
range moves whole to the next row and can still be grepped for; the four
pages quoting the screen show the fold, and the `folded` finding refused all
four until they did.

**Two gaps of the same kind, closed in 0.80.0**
([#383](https://github.com/andrediashexa/hexarouting/issues/383)). The guest
had two CPUs where the reporting box has eight, so it got one worker, and the
queue cap, the pinning, the per-worker partition and the reserve arithmetic
were generated in the lab and never run. And
it had no IOMMU, so the bind always fell back to `uio_pci_generic` and the
`vfio-pci` path, the one this product prefers because it takes the device
through the IOMMU, was never taken. It now has eight CPUs and an IOMMU:
`isolcpus=1-7` with seven workers, and `0000:00:09.0:vfio-pci` on the
installed box. Measured before deciding, one run at a time on the machine that
cuts the releases: 687 s for the old guest and 692 s for the new one, both
green, so the wall-clock argument for the easier guest was five seconds. RAM and the hugepage count do agree,
so the memory arithmetic the lab exercises is the one a real box runs.

**The interface comes up in `error` state at 9000**
([#382](https://github.com/andrediashexa/hexarouting/issues/382)) - open, and
it is the maintainer's original report. On a card whose maximum is 1500 the
box takes the card, puts the address on the pair, and the dataplane interface
sits in `error` at MTU 9000 and forwards nothing. Every structural check
passes; the box is assembled correctly and cannot pass a packet. #330 saw this
and was right about it; its remedy was a keyword VPP has not got, which is
#380. So 0.74.x forwarded on such a card by accident of never setting an MTU,
0.75.0 could not start, and 0.75.1 starts and does not forward. The product
already has the mechanism - `sw_interface_set_mtu` over the binary API, on the
interface and its TAP - and nothing calls it unless an operator configured an
MTU. `lab/install-iso.sh` PHASE 5 reproduces it and is red until this lands.

**The box claims its card without being told**
([#378](https://github.com/andrediashexa/hexarouting/issues/378)) - *done in
0.76.0*. The maintainer's decision, and their reason: a box is always set up
from its console when it is new, so the machinery built to keep it reachable
over the network during that first step was protecting nothing and was what
stood between a fresh install and a box that forwards. The rule: the dataplane
claims every card except one the box was installed with a management network
on, and never the last one; `dataplane interface <name>` stays as an exclusive
override. The way back is computed at boot off the live card rather than
recorded at a commit, and a card whose way back cannot be read is not claimed.

Proven on an installed box that nobody typed anything into: it claimed, bound,
kept its address and its route across a power cycle, and answered from
outside. Four lab runs were needed and two of them found real defects in the
work - a default route with no author, which nearly hid because the guest's
gateway sits on its own wire, and a computed record leaking into the saved
configuration and winning on the next boot.

**And the apparatus is gone**
([#385](https://github.com/andrediashexa/hexarouting/issues/385)) - *done on
the issue branch, awaiting merge*.
The confirmed-commit window and its restart went in 0.76.0, because they undid
nothing: the revert cleared the setting and the next boot claimed the card
again, so the window arrived where it began and charged a reboot for it while
the console said the card was going back. The rest went one step per commit,
each with its check shown failing, once the computed way back had been seen
working on an installed box: the tuner's refusal of the named management card
and `--keep-management`, the binder's refusal, the prompt's refusal (the
spelling one stays), the VTY's own record and its precedence over the
tuner's, the commit-time writer, the `dataplane management` statement - a
0.76.x file carrying one loads with the line dropped and a note - the key
`PRISMA_DATAPLANE_MGMT` from every reader, and the `one-nic` lab, whose
surviving claims are held offline or by the installed box. The maintainer's direction
throughout: a box is configured at its console when it is new, so a guard on
the card it is reached over guards a step nobody takes over the network.

**Two more from the maintainer's own box, a day into 0.76.0**

**A console-installed box said it was reached at its console, over ssh**
([#387](https://github.com/andrediashexa/hexarouting/issues/387)) - *fixed*.
The install answered `none` to the management-interface question and the
self-test turned that answer into a claim about the present, printed on a box
carrying a default route, an address and the session reading it - on a card
added after the install. Since #378 that is worse than a wrong sentence: a
card nothing reserves is claimed at the next boot, and on a box installed this
way the reserve can never exist, because `none` writes no `iface` line. Driven
with that box's file and both cards present, the tuner answered *"claiming all
2 card(s); none is reserved for Linux"*. The self-test asks the box now, names
the card Linux holds, says what becomes of it, and prints the stanza that
reserves it. The guard is the half worth reading: real cards only, never the
`linux_cp` pair a one-card box is reached on, or it would cry wolf on the
commonest box there is.

Whether the tuner should also *decline* a card it is about to take from under
the box's own address is the refusal #123 wrote and #378 removed on the
maintainer's decision. Reopening it is theirs.

**No interface could leave `shutdown` on an installed box, and the card
now carries its Linux name**
([#389](https://github.com/andrediashexa/hexarouting/issues/389)) - on the
branch. VPP named a claimed card after its PCI address,
`GigabitEthernet0/13/0`, and FRR 10.7.1 refuses any interface name over 16
characters, so every `interface` block on a real card failed at the routing
reload and rolled back; the labs never met it because their interfaces are
`pg0` and `host-veth-vpp`. The tuner now writes `name <linux name>` into
every claimed `dev` block, the card with an `interface` block is paired into
Linux as itself, a name FRR cannot take is refused before FRR is handed it,
and `--load` matches a saved `GigabitEthernet0/13/0` to the card by address.
What remains is the proof a lab cannot fake: `lab/install-iso.sh` bringing the
claimed card up at the console and reading `ens19` off `ip link` and FRR, and
`appliance/test_startup_conf_shapes.sh` handing the stanza to a real VPP.

**Eight published release titles were not the CHANGELOG heading**
([#340](https://github.com/andrediashexa/hexarouting/issues/340)) - on the
branch. The gate compares the release it is cutting and said nothing about the
eighty already published, four of which were truncations announcing half of
what the release fixed. `tools/release-titles.sh` reads them all; a title that
extends the heading is right and one that is shorter is the defect; the three
that still differed are corrected on their pages and 83 of 83 agree.

**And it compared the sentence and never the shape**
([#402](https://github.com/andrediashexa/hexarouting/issues/402)). 0.101.0 was
published as the sentence alone, with no version in front of it, where all 104
before it carry one - and that check passed it, because the normaliser strips
the version before comparing, so a title with none is indistinguishable from
one that has it. The gate could not have caught it either: it checks the title
of the release it is cutting, and at cut time that release is not published
yet, so the title is typed at the one moment nothing is looking. It now refuses
a title that does not begin with its version in one of the three shapes the 104
already use, and `test/test_release_titles.sh` drives every refusal over a
table of releases instead of GitHub - because until then the only way to watch
one fire was to publish a release with the defect in it, which is how this one
was found.

**The installer's management-network default is `none`**
([#394](https://github.com/andrediashexa/hexarouting/issues/394)) - shipped
in 0.78.0. The question offered the card the medium is reaching the network
through, and an operator who pressed Enter got one card kept back from the
dataplane without having decided that. Since 0.76.0 the box claims every card
it has and a new box is configured at its console, so the default is `none`
and naming a card is the decision it always was. The medium's own card is
still named on the list. An unattended install takes `none` too, unless it
asks for an address, which is an install saying it wants a management network
- and is how `lab/install-iso.sh` installs the box it then reaches over ssh.
**Docker: the control plane, the agent and the dataplane in containers**
([#396](https://github.com/andrediashexa/hexarouting/issues/396)) - **done and
closed on 2026-09-30.** The dataplane and the control plane have run as
containers since 0.117.0 (images in the medium, no container privileged, each
capability measured), the VTY in its own since 0.138.0 (#448); the maintainer
decided the SNMP agent and the telemetry get no container of their own, since
they read the host's /proc, /sys and the statistics segment and the isolation
would be nominal. What follows is the reading the issue opened with. Most of what the proposal asks for is
already here without Docker: dedicated cores, hugepages, `vfio-pci`, FRR as
control plane, VPP as dataplane, an agent that touches no packet, and a
failure boundary that keeps forwarding up when the control plane restarts.
What Docker would add is packaging - dependency pinning as an image digest and
an atomic upgrade with a rollback - and what it costs is written on the issue:
the linux_cp pairs decide the namespace, so `--net=host` and the isolation is
mostly nominal; the VTY is a host tool; the tuner, the bind and the self-test
cannot be containers at all; and the medium would have to carry the images,
because an appliance installs with no network guaranteed. The NUMA gap that reading claimed to find was
not one: the tuner has taken its workers from the NIC's own node since it was
written, and `appliance/test_tune.py` drives it. What is not placed per node
is finer - the 1G reservation is global on the kernel command line and VPP is
told `buffers-per-numa` - and whether that is worth anything is a throughput
question behind #28.

**What of it ships now**: the medium carries `docker.io`, `docker-compose` and
the two images (`make images` writes the 118 MB tarball on the host, because
`build-iso.sh` runs in a container with no daemon), the installer puts
`compose.yaml` and `prisma-routing-containers.service` on the disk, and
`lab/install-iso.sh` asserts on the INSTALLED disk that all four arrived and
that the unit is `disabled`. A box still boots `vpp.service` and
`frr.service`: the unit conflicts with both, and enabling it in the release
that first ships it would ask an operator to take the packaging and the
change of what runs on one upgrade. **And since 0.117.0 the box BOOTS on them**, which was
[#426](https://github.com/andrediashexa/hexarouting/issues/426): the
installer enables the container stack and disables `vpp.service` and
`frr.service`, and every phase of `lab/install-iso.sh` - install, the VTY,
roles on a real account, a pool committed, the configuration read back, the
card handed over - now runs against a box whose dataplane is a container.
The way back is two commands and the same lab drives them.

**And the first thing an operator found that no lab could**
([#427](https://github.com/andrediashexa/hexarouting/issues/427)): the
upgrade artifact carries no images, so a box upgraded from before 0.113.0
was moved to a dataplane it had no image for. Every lab installs from a
medium of the release under test - so do the gate's install and upgrade
steps - and the images are therefore always there and always match. The
default follows the images since 0.118.0, and since 0.125.0 the artifact
carries them, by the maintainer's decision of 2026-09-24. That makes it about
120 MB instead of 5.

**And the second thing an operator found that no lab could**
([#428](https://github.com/andrediashexa/hexarouting/issues/428)): a fresh
install of 0.118.0 came up with no dataplane at all. Everything the box did
was what it was built to do - the container failed, Docker gave up on the
fifth attempt, `watch-the-dataplane` handed the card back, which is the
`ens18: renamed from eth0` an operator reads at 120 seconds as a boot - and
nothing recorded WHY. `docker logs prisma-routing_vpp_1` answered nothing by
the time anybody ran it, because the operator had rebooted and the reboot
took the container's log. Since 0.118.13 the watcher takes the copy first,
into `/var/log/prisma-routing/why-the-dataplane-stopped`, and both the VTY
and the self-test read it.

**And then the box said it**, and what it said was that this appliance had
never started a dataplane on any machine without 1G hugepage support. Not
once, in its whole life. `lab/install-iso.sh` gives its guest `-cpu host` on
a build machine that has `pdpe1gb`, so every box this repository had ever
booted took the 1G path; the 2M fallback had a unit test and no box. The
first machine to walk it was a customer's, and a Proxmox VM on the default
CPU model - `kvm64`, no `pdpe1gb` - walks it on every install.

Four things were wrong on that path, and three of them were invisible:

1. **The pool was shrunk after the kernel reserved it.**
   `/etc/sysctl.d/80-vpp.conf`, shipped by VPP's own package, sets
   `vm.nr_hugepages=1024` - a knob that addresses whichever page size is the
   default. On 1G it asks for a terabyte and is ignored; on 2M it asks for
   2 GB and is obeyed. 0.119.0 restates the count in a file that sorts after
   it: `HugePages_Total` went from 1024 to 2560 on the box.
2. **The dataplane had nowhere to write its log**, on every box this product
   has ever installed, because nothing created `/var/log/vpp`. That is why a
   dataplane that would not start had only ever printed two lines about why.
   0.119.0 creates it and mounts it from the host.
3. **The card could not be addressed.** DPDK picks IOVA-as-VA behind an
   IOMMU; on 2M pages `rte_eal_init` then fails with ENOMEM. 0.120.0 writes
   `iova-mode pa` on a 2M box and only there.
4. **And then the container could not read a physical address, nor reach a
   legacy card's I/O ports.** `CAP_SYS_ADMIN` for `/proc/self/pagemap`,
   `CAP_SYS_RAWIO` for `iopl()` - both of which `vpp.service`, running as
   root, has always had for free. 0.120.0 and 0.121.0.

The last two are the same shape as the two the container flip itself found,
and the shape is worth the name: **what root has for free, a container has
to be given, and there is no line on the unit path to compare against.**
`test/test_two_dataplanes_one_shape.sh` holds both rows now.

**And since 0.122.0 the gate installs on one of them on every X/Y release**
([#429](https://github.com/andrediashexa/hexarouting/issues/429)), because a
lab nothing runs is a comment: the state after the fix was the state before
the report - that path had a reader only when somebody remembered. The
second guest is the no-IOMMU one, since a stock Proxmox VM has no virtual
IOMMU and that is the shape that was broken worst. It costs about 23
minutes and takes a release from 36 to 59; `docs/build-timing.md` carries
the number and `GATE_2M=0` turns it off deliberately.

Both shapes of a 2M guest pass the whole install lab on the 0.121.0 medium -
1398 s with no IOMMU, 1400 s with one - and either is reproduced in one
command:

```sh
BOOT_NO_1G=1 sh tools/lab.sh install-iso              # vIOMMU, vfio-pci
BOOT_NO_1G=1 BOOT_IOMMU=0 sh tools/lab.sh install-iso # no IOMMU, uio_pci_generic
```

What it cost to get there is the part worth reading: nine releases, and six
runs of that lab before it passed once. The two defects the flip itself
found were both invisible to every check in this repository - an operator
account told *the dataplane is not answering* by a dataplane that answered
root, because a bind-mounted socket carried the container's gid; and a
self-test counting the entrypoint's threads instead of VPP's, so a box with
seven workers was told it had none. Both are the same shape: a container
boundary that numbers do not cross by themselves.

**And the distributed version of the same proposal**
([#399](https://github.com/andrediashexa/hexarouting/issues/399)) - four planes, a
state plane, two-node HA, active/active by shard ownership, and a logical
router across nodes. Read against what is already here, four things in it are
ambiguous enough that two engineers would build different products, and they
are on the issue: **active/active contradicts its own cluster-link rule**
(ownership by subscriber hash, but the return flow is steered by somebody
else's ECMP hash, so the packet lands on the wrong node and the only ways out
are forbidden or are full replication - partitioning by the public prefix is
what makes the return arrive by routing); **what the state plane buys** is
connections and not addresses, because in deterministic mode the mapping is a
function of the configuration and `lab/ha-failover.sh` already measures a
failover keeping every subscriber's address and block with no state
exchanged; **the witness cannot be independent while it runs with the UI**;
and **control-plane redundancy names no arbitration mechanism**. The
throughput figure in it has no baseline in this repository - bits per second
are #28 - and the one obligation the document does not mention at all is the
one that is legal rather than technical: the export every node owes its
collector, the chained trail and the subscriber identity, which in a cluster
need an answer to "which node answers the court order".

**The log can name the subscriber**
([#21](https://github.com/andrediashexa/hexarouting/issues/21)) - on the
branch, in the half that needs no second system: a static map a provisioning
system writes, read whole or refused whole, and the identity copied into the
record at the instant of the allocation rather than resolved when the log is
drained. `lab/syslog.sh` rewrites every name between the allocation and the
drain and asserts the records carry the first set. It is personal data, so the
count is all any screen says. All three sources are in - a static map, an ISC dhcpd
lease file, and the accounting stream a BNG already sends - and the identity
reaches both wires, with IPFIX element 371 read off the IANA registry. What
remains is the question the lab raised: what a BLOCK-RELEASE record should
name when the table changed between the allocation and the release.

**The block log as RFC 5424 syslog**
([#20](https://github.com/andrediashexa/hexarouting/issues/20)) - on the
branch. Many ISP collectors speak syslog and nothing else. The event set does
not change; the transport does. It rides the exporter that already exists -
one implementation of the socket, the spill file and the replay in order, with
the wire as a field - and frames by RFC 6587 octet counting. The timestamp is
the IPFIX instant at the IPFIX resolution, so the two logs corroborate each
other; the enterprise number is the operator's and the statement is refused
without one, because RFC 5424 reserves an unsuffixed structured-data name for
IANA. `lab/syslog.sh` is that lab - a collector on the far
side of a veth, counting what arrives - and it earned its place on the first
run: every event was being dropped before it reached the stream, because the
queue accepted one only when UDP or TCP was enabled. 3 of 3 allocations, 3 of
3 releases, the boot marker and nothing malformed on the fix; its off run goes
red on three.

**`ping`, `traceroute` and `mtr` at the prompt**
([#395](https://github.com/andrediashexa/hexarouting/issues/395)) - shipped
in 0.78.0. Reachability is the first question anybody asks of a router and this
VTY could not answer it: `start shell` was the only way, administrators only,
every capability at once to ask about a packet. The three statements run
Debian's own tools through an argument vector built in `probe_argv` and
executed with no shell in the path, bounded by default and deadlined, with
`count` and `source`; every account may run them, read-only included. The
image carries the three packages and the boot self-test warns about one that
is missing, because a statement whose tool is absent is a promise the box does
not keep. `lab/install-iso.sh` types `ping <gateway> count 2` at
the installed box's own VTY and counts the replies, reads back the refusal of
a count this VTY does not take, and fails the medium that is missing one of
the three tools - written and owed a run, like every lab.

**`no shut` was handed to FRR in silence, and the interface stayed down**
([#393](https://github.com/andrediashexa/hexarouting/issues/393)) - shipped
in 0.77.1. On the maintainer's box, running 0.77.0, `interface ens18` / `no
shut` / `commit` left the card down: the VTY had no grammar for any
abbreviation of its own statements, so `no shut` was staged as an FRR
statement with nothing printed, FRR accepted it inside its own `interface`
stanza and kept nothing, and the operator was shown a paragraph about
statements this box never read. The card's name was right - that is #389 -
and what was wrong is that the box would not read the word.

An unambiguous abbreviation of this VTY's own statement words now resolves to
the full word, once, before dispatch, so every reader downstream - the
handlers, the candidate, `show this` and the file `save` writes - sees the
full spelling and no abbreviation reaches any of them. The resolution walks
`TREE`, the same completion tree `?` and TAB answer from, so what the box
reads and what the box offers cannot disagree; an ambiguous abbreviation is
refused at the prompt naming its candidates rather than resolved by position.
Three places resolve - the operational prompt, the top level of configuration
mode and an `interface` block - and every other FRR block is handed over
untouched, because this tree models a part of each of those grammars and
resolving a prefix against a partial model would change a statement FRR was
going to act on.

Nothing FRR uses is shadowed, and that was measured rather than argued: every
statement written inside an `interface` block in `lab/`, `docs/` and `wiki/`,
plus FRR's own spellings this tree names, comes back exactly as written.
`test/test_prismash_units.py` builds that corpus from the tree on every run, so
a statement added later cannot introduce a shadow quietly. A saved file keeps
refusing them, and the argument for that is in `config.py` beside the
refusal. What remains is the proof a lab cannot fake: `lab/install-iso.sh`
typing the maintainer's own transcript at the console of a real card.

**The operator's card is `ens18` and every screen calls it
`GigabitEthernet0/12/0`** ([#386](https://github.com/andrediashexa/hexarouting/issues/386))
- subsumed by #389. Its subject was a box printing both names of one card,
`GigabitEthernet0/12/0 (ens18)`, because the two were one card and nothing
said so; with the card carrying its Linux name there is one name and no
second to print. What survives of its branch is the one reader of VPP's old
spelling, which `--load` uses to match a saved name to a card.

**Reboot and shutdown from the VTY, under a `system` menu**
([#388](https://github.com/andrediashexa/hexarouting/issues/388)) - *done on
the issue branch, awaiting merge*.
An operator who needed either dropped to `start shell` and typed `systemctl`,
which is the shape `docs/context.md` argues against: an operator who has to
leave the VTY for the thing they came to do is one for whom the VTY is
decoration. `system reboot` and `system shutdown` are now operational-mode
statements, offered by `?` and TAB like every other; refused for a read-only
or CGNAT account in the same rendered sentence `start shell` gives, before
systemd is asked; and root is the account that can restart the box today,
because the VTY runs as whoever logged in and the appliance installs neither
sudo nor polkit (measured over `appliance/build-iso.sh`'s package lists and
their dependencies), so a `prisma-admin` member who is not root reads the cost
and then systemd's own refusal. Each says what it costs - every session ends,
the dataplane stops, and since #378 the box comes back claiming its card by
itself - before it acts, and two costs are measured rather than recited:
what is running and the boot's replay of the saved file would not put back is
lost at boot (measured against the replay, not the file: an empty or absent
file replays nothing, so a fresh appliance holding root and the installer's
sshd drop-in is warned of nothing, and the same box with a pool committed
is), and a `commit confirmed` nobody confirmed brings the box back reverted;
each is a `warning:` row said before the ask, and neither refuses. The action
is `systemctl reboot` / `systemctl poweroff` through the `Shell.sys` seam the
product already calls systemd through, so the suites drive it without
rebooting the machine running them, and a `systemctl` that fails becomes a
refusal in systemd's own words rather than a prompt that came back over a box
that is still up - the verdict on one row, systemd's rows wrapped under it.
The plain verb is what puts `vpp-stop-drain.conf`'s `ExecStop` on the
path (measured on systemd 252: `reboot.target` requires `systemd-reboot.service`
which requires `shutdown.target`, and a default-dependency unit conflicts with
`shutdown.target`, so vpp.service is stopped and drained on the way down);
`systemctl reboot --force` would skip it and is not what is asked for. Held by
`test/test_prismash_system.py` driving both statements through the seam and
asserting on what was printed and what systemd was asked, the refusals suite,
the completion suite, and `test/test_prismash_batch.py` for `prismash -c
"system reboot"` not being gated by #376's commit rule. The end-to-end proof -
`lab/install-iso.sh` typing `system reboot` at the VTY where PHASE 3 typed
`systemctl poweroff` at the console, and finding the box back on the network -
is written and owed a run, like every lab.

**Six report rows carry an unbounded value with the VTY's words behind it**
([#392](https://github.com/andrediashexa/hexarouting/issues/392)) - *found by
#390, open*. Four route-table rows and two count rows of `show` screens run
past the console when their values are widest, and the width reader could not
count them because no box had ever produced them: the unit tests for the
Shell's read-only methods drive them now. No product line changed with them
(the reader run at a ceiling of 0 gives 50 before those tests and 56 after),
so the ceiling carries the six with that measurement beside it until they are
folded.

**Every function has a unit test, and a reader refuses the one that does not**
([#390](https://github.com/andrediashexa/hexarouting/issues/390)) - *the next
version's content, by the maintainer's word on 2026-09-17*. The suites here are
by behaviour, so a function can exist with nothing calling it and only a
skeptic with a profiler finds out; #385 had two checks that stopped running
without going red, found that way. The rule comes first, as a reader in `make
test` that enumerates every function (447 Python, 201 C, 56 shell, measured
that day) and refuses each one no unit test names, with the ones that cannot
be tested alone saying why at their definition and counted apart; then the
tests, in batches by file, each shown failing against a mutation of the
function it holds; the reader's floor moves down with every batch and never
up. The rename ([#202](https://github.com/andrediashexa/hexarouting/issues/202))
ships after it, alone.

**Where it stands.** The reader shipped and batches A to I brought every
Python and shell function to zero and every C function a plain-cc harness can
reach with it. What was left was 171 C functions behind the VPP boundary, and
they are not one population - which is why the maintainer's answer, delegated
and recorded on the issue, was **both**, split by file: the datapath and
`bpa_session.c` get a harness built against the real VPP, and `bpa_cli.c`'s
rendering half is excused at its definitions, because a wrong sentence there
is already caught by `test_plugin_cli_says.py` and by the labs that capture
the screens on a running box.

**Step 1 of that is done**: forty-one functions in `bpa_cli.c` - thirty
`VLIB_CLI_COMMAND` bodies, eight format functions over a `va_list` and two
that write through `vlib_cli_output()` - carry the marker with the class they
belong to, and the argument is made once in that file's header rather than
forty-one times in the report. The ceiling went 171 to 130. The arithmetic in
the same file is deliberately **not** excused and waits for the harness. Step
2, the reader learning to print the four states apart, it already half does:
it says how many of the untested are behind the VPP boundary and how many a
plain-cc harness could reach. Steps 3 and 4 - `make test-plugin-vpp`, starting
with `bpa_session.c`'s arithmetic, then the datapath - are the work that is
left, and they need the dev container rather than `make test`, so the ceiling
they lower is a different ceiling.

**And two the stride work uncovered, both open**
([#375](https://github.com/andrediashexa/hexarouting/issues/375),
[#376](https://github.com/andrediashexa/hexarouting/issues/376)).

#375: `block-stride` is accepted on a **deterministic** pool, `show bpa pool`
prints the layout promise it makes, and the allocator never applies it.
`bpa_dyn.c:235` is the only read of the setting and it is guarded on
`!d->reserve`; `bpa.c:1622` sets `reserve = p->mode != BPA_MODE_DYNAMIC`, so
the guard is false for every deterministic pool at every worker count. The
counters that would show it doing nothing print only for dynamic pools
(`bpa_cli.c:2560`), so there is no screen an operator could discover it from.
The product already refuses the mirror image, a reserve on a dynamic pool, and
`bpa_pool.c:175` says why: *"Refused rather than accepted and inert, so that a
pool moved from deterministic to dynamic says what it is losing."* Since #373
the box will also warn about such a stride naming the wrong reason, worker
sharding, and name a nearest stride that no worker count makes work. The
warning uncovered this rather than caused it.

#376: a `prismash -c` batch whose statement is refused keeps going and commits
what it could, printing `commit complete`. `main()` runs the batch as
`for c in cmds: sh.feed(c)` and discards feed's return value, which the REPL
thirty lines above honours, and nothing on the commit path reads `self.failed`.
Observed: `error: invalid argument: block-size 16: expected 64-32768` followed
by `commit complete`, with the pool created carrying the default block size.
The exit status is 1, so a script that checks it is not misled; a script that
logs the output, or a person reading it afterwards, is. `Shell.load()` answers
the same question the other way for a saved configuration file and writes down
why: it refuses rather than trimming, because the difference between the file
and the running configuration would be discovered later by somebody reading
both. What had to be decided first was whether `-c` is one command or a
script, and the answer is *both, and the word that settles it is `commit`*:
`commit` now refuses while a statement of the same invocation was refused and
applies nothing, the batch still runs to its end so that every refusal is named
at once, and an interactive session and a batch that only asks questions are
untouched. `docs/routing.md`, under "`prismash -c`: one command, or a script?",
carries the argument and the measurement behind it - two of this repository's
283 `prismash -c` invocation sites change behaviour.

**The same shape one statement over, and wider**
([#373](https://github.com/andrediashexa/hexarouting/issues/373)). The wiki
says the box warns at pool creation when a `block-stride` cannot be honoured
on this box's worker count, and quotes the three rows. `bpa_stride_warn()` has
two call sites: the `vppctl` handler, and `bpa_pool_settings_set()` with
`vm = 0`, which reaches the log alone. `bpa_pool_add()` never calls it.
`block-stride` sits behind the `in_place` guard in `Config.Pool.lines()`, so
the VTY path goes through `settings_set`, and nothing in prismash reads it back:
no `show` in the plugin prints that sentence, so there is nothing to relay.
An operator who creates that pool from the VTY sees **nothing at all** - the
reserve at least reached the log on its path, and this does not. The stride is
what keeps a subscriber's extra blocks near their first one, so an investigator
reads one holding instead of two unrelated ranges; when it cannot be honoured
that property silently stops applying, and the warning names the stride that
would work.

**Three of `README.md`'s ten state-table rows had nothing holding them, and one
was false** ([#374](https://github.com/andrediashexa/hexarouting/issues/374)) -
*done*. That table is what a reader consults to decide whether to trust this
product, and two of its rows had already been found wrong by reading, in this
same cycle. The Throughput row said *"NOT measured - every performance figure
is untested"*, and had said it for 66 releases: `lab/throughput.sh` has measured
what a packet costs the translation nodes since v0.8.0, the release suite runs
it, and section 3.5 of this file states the **346 clocks** it produced. Bits per
second really are unmeasured and [#28](https://github.com/andrediashexa/hexarouting/issues/28)
stays open for them. Four rows are held now, each with the owner of the truth
and the reader of it in different files. Rows 2 to 5 are verified by labs that
need a running VPP and are deliberately left unheld, because `make test` runs
offline and anything written there would assert that a lab file exists rather
than that a route reached a FIB.

**And `appliance/install.sh` has no message reader, unlike the four that got
one** ([#371](https://github.com/andrediashexa/hexarouting/issues/371)). It is
the program that puts files on the box, on a first install and on every
upgrade, and **44 of its 75 messages are printed by no run of the five suites
that run it**. The 44 include the manifest header the boot self-test reads,
the last thing an operator sees after an install, and the whole of what the
box says about upgrading while it is running - the #291 and #293 work that
stopped a box reporting a new version while forwarding through the previous
dataplane. That measurement took two attempts and the first was wrong: those
suites redirect the program's output to a file by design, so a corpus built
from suite stdout sees almost none of it and reports 71. The corpus behind the
44 is the program's own output.

**The first two things those readers found are warnings an operator would
act on, and neither had ever been printed**
([#370](https://github.com/andrediashexa/hexarouting/issues/370)).
`bpa_audit.c`'s plural tamper branch was one and is fixed. The other is
`bpa_reserve_warn()`: three rows telling an operator that some of this box's
workers hold no reserve at all, so **the subscribers those workers own can
never be given a second block** - a customer who fills their block stays full,
on a box that reports a reserve. Nothing produces it, and the reason is
measurable rather than mysterious: the guard needs a reserve pool on a box
with more workers than reserve blocks, `lab/detreserve.sh` is the only lab
that sets a reserve, and it is not in `BOTH_WAYS` so it never runs with
workers. Whether that absence is deliberate is the first thing to establish -
its arithmetic may depend on single-threading the way `lab/crossaddr.sh`'s
does, in which case what is missing is the marker and not the entry.

**And a reader that names a branch as never run can be wrong about that**
([#369](https://github.com/andrediashexa/hexarouting/issues/369)).
`tools/plugin-says.sh` found its first product-facing defect within a day of
landing - `bpa_audit.c`'s plural tamper branch, the half of *"N entries were
removed from the middle"* that no lab had ever produced, on the screen
somebody reads when they are asking whether the configuration trail was
altered. `lab/audit.sh` removes two adjacent entries now and produces both
halves. **And the reader went on naming it.** Reproduced at four indentations:
the same row is attributed at nought and two spaces and reported unseen at
four and six, and the labs indent a screen by two with `sed 's/^/  /'` as a
matter of house style. So the corpus is the LAB'S RENDERING of the box's
output rather than the box's output, and a lab being tidy may be
indistinguishable from a branch never running. The 38 and the 48 those readers
name are an upper bound until that is fixed, and the re-measurement afterwards
is the real worklist.

**It was not the indentation, and the labs were never the problem.** The
matcher finds every fragment of a message with `index()` and anchors nowhere,
so columns added in front of a row cannot remove a match: indenting every line
of all 89 transcripts by two more leaves the unseen list byte for byte
identical, and stripping the leading whitespace instead takes it from 38 to 64.
What defeated it was the walk that spends a row on its most specific message -
it cut out that message's SPAN, and a format string's span swallows every
value interpolated between its fragments, `entr%s` among them. It strikes out
the winner's fragments now and leaves the values, which is also stricter than
what it replaced: the cut glued the text in front of a match to the text behind
it and could match a needle across that seam. Re-measured over the same corpus,
**37 over `bpa_cli.c` and 46 over the plugin**, and both messages that moved
were really printed.

**And a reader can be right about most screens and blind to one word**
([#365](https://github.com/andrediashexa/hexarouting/issues/365)).
`test/test_wiki_screens.py` compares every screen the public wiki quotes
against what the product builds - by driving it where it can, 25 screens
character for character, and by template for another 34 - and it caught two
pages the same session broke, within the hour. It did **not** catch a third:
the BGP page carried `error: neighbour 200.150.0.2 does not keep what it
received` after the noun was taken out of that verdict, and the reader passed
on it before and after. The product builds that row as `f"{peer} does not keep
what it received"`, so the template OPENS with a hole, a hole is matched as
`[^\n]+?`, and `neighbour 200.150.0.2` goes into it whole. **199 of the
corpus's templates open with a hole.** The file's four existing defences are
all about a template being MOSTLY hole and this one is 60% literal, so it
passes every one of them correctly; the question is not how much of a row is a
hole but what a hole is allowed to contain, and the reader knows each slot's
expression from the AST. What has to be measured before that rule goes in is
what it costs in false reds, because a check that goes red on correct work is
one people learn to run around.

**Vector provenance.** Only `test_bpa_pool.c` reads `test/bpa_vectors.h`, and
its 21,072 lines come from `ref/gen_vectors.py` over `ref/bpa_model.py` - pure
Python, no `ctypes`, no `subprocess`, nothing that calls into the C. The other
nine harnesses generate their own inputs and check them against arithmetic
written out a second time inside the harness: a full one's-complement
recomputation in `test_bpa_mss.c`, `test_bpa_ftp.c` and `test_bpa_rewrite.c`, a
whole-array walk in `test_bpa_auto_mss.c`, and a simulation of the mechanism
rather than a restatement of the closed form in `test_bpa_pool.c`'s capacity
section. `test/bpa_vec_shim.h` is VPP's `vec_*` API and not test data.

**What could not be anchored, stated as limits rather than dropped.**
Sixteen product behaviours survived a mutation with every check green, and each
is a cost or a shortcut rather than an answer: the `opt_end < opt` and
`len < 2` guards in `bpa_mss.h` (the harness says so itself, and deleting the
second one hangs the suite instead of giving a wrong answer); the two `nd == 0`
refusals and the `len < 12` bound in `bpa_rtsp.h`; the `n_free == 0` and
`n_free < 2` shortcuts and the rotating cursor in `bpa_ports.h`, where the scan
reproduces the shortcut's answer and the cursor changes which free port comes
back rather than whether one does; the rescan's `n_at_min` in
`bpa_auto_mss.h`, which is only ever consumed by a later rescan;
`bpa_sip_eol()`'s insistence on a CR before the LF, which no fixture carries;
`bpa_owner_worker()`, which no C harness calls; and five in `bpa_dyn.c` - the
hold-down's exact duration, which the fixtures separate by a factor of ten
rather than by one second; the alternation of the paired walk's two directions,
where the third arm and the second walk find the same blocks in a different
order; the unconditional removal from `extras` in `bpa_dyn_pin()`, which needs
a subscriber holding an extension and no primary at all; `n_exhausted` on the
primary acquire path, counted only on the reserve path; and the stride's
worker-slice arm, which both stride sections run at one worker on purpose. The
last two are gaps a fixture could close and are worth an issue; the other
fourteen are properties no input can name.

#### The wiki an operator reads is the wiki this repository holds

[#277](https://github.com/andrediashexa/hexarouting/issues/277) - *delivered*.
The token arrived and the backlog went out: **32 pages published**, one of them
a page the wiki did not have at all, created and moved under its parent. The
one that was wrong rather than merely stale is corrected - the published page
said a refused `commit` applies nothing, which stopped being true when the
read-back check became a refusal, and is read by somebody deciding what state
their box is in.

The interlock was **checked and not assumed**. `wiki/.pulled` exists so that a
page edited on the wiki by a human is not overwritten by a push from here, and
the backlog was old enough that somebody could have. Every page's `updatedAt`
was read before anything was written, the one human edit found that way was
fetched, and it was proved carried forward into the text that went out. Only
then was `.pulled` advanced. All 32 were verified afterwards by a needle from
their own content and not by a checksum: the wiki normalises markdown on the
way in, so a digest comparison answers about the normalisation and not about
the page.

#### Phase 8 - the rename to Prisma Routing - *delivered*

[#202](https://github.com/andrediashexa/hexarouting/issues/202). The product
is **Prisma Routing**, two words for a person to read, `prisma-routing`
wherever a machine reads it - a path, a unit name, a package, the group prefix
- and `prisma` at the prompt, which is the one word an operator types beside
all day.

It landed in two releases and the second is what makes it a rename rather than
a coat of paint.

**The first renamed what a person reads and nothing a box holds**, which was
the reversible answer: the banner, the prompt, `show version`, the boot
self-test's header and its four verdict sentences, the installer's screens,
the medium's boot menu and volume label, the unit descriptions, the medium and
artifact filenames. Measured rather than swept - 1,907 lines carrying the old
name were classified by the shape of the token, and the 1,726 that were a
path, a unit, a key or an identifier were left alone on purpose.

**The second moved everything else, as a clean break the maintainer chose**
on 2026-09-17 with the five decisions the issue said had to be made first:

* `/etc/hexarouting` -> `/etc/prisma-routing`, with the saved configuration and
  the rollback store under it; `/usr/lib/hexarouting` and
  `/usr/share/hexarouting` with them;
* every systemd unit, `hexarouting.service` -> `prisma-routing.service` and the
  rest by the same rule;
* `hexash` -> `prismash`, which is the login shell recorded in `/etc/passwd`
  for every account the VTY created;
* `hexa-admin` and `hexa-cgnat` -> `prisma-admin` and `prisma-cgnat`;
* the `HEXA_*` environment -> `PRISMA_*`, and the `hexarouting.*` kernel
  command-line keys -> `prisma-routing.*`;
* `/var/log/hexarouting` -> `/var/log/prisma-routing`, the records volume.

**Nothing migrates, and the upgrade artifact refuses a box that carries the old
name** - before it writes anything, naming what is on that box and what the
route is instead. That route is a reinstall from the medium. The records
volume is the one thing that survives it, and the procedure for keeping it -
note the filesystem's UUID, keep its disk out of the install, mount it at the
new path, write that into `fstab`, and read the self-test's records row on the
next boot - is on the wiki page about taking a box to a new version, because a
mountpoint moved under a year's retention obligation is a procedure somebody
performs and not something a package does while nobody is watching.

**What was deliberately left alone**: the repository and the remote, so every
issue URL already written down goes on resolving; the files of releases already
published, which keep the names they shipped under; and `Hexanetworks`, which
is the company.

**The width rule caught two rows on the way through**, and they are the
measurable cost of a name two characters longer: `apply-tuning`'s refusal put
`/etc/prisma-routing/tune.env` at 80 columns on a console of 79, and the
self-test's manifest warning did the same. Both were reworded to put the path
on a row of its own rather than raise a ceiling.


#### If only three were possible

[#35](https://github.com/andrediashexa/hexarouting/issues/35), [#23](https://github.com/andrediashexa/hexarouting/issues/23) and [#69](https://github.com/andrediashexa/hexarouting/issues/69). The first two are not features —
they are things that are already wrong and that only announce themselves by
causing damage. The third is what stops the debt growing with every issue added
after it.

### Dependencies that actually constrain the order

Most of the plan could be reordered. These four links cannot:

```mermaid
flowchart LR
    A["#3 binary API<br/>errors are reported"] --> B["#12 #13<br/>new configuration"]
    A --> C["#17 port forwarding"]
    C --> D["#32 PCP"]
    E["#15 conformance lab"] --> F["#16 hairpinning"]
    G["#28 throughput harness"] --> H["#29 symmetric RSS"]
    G --> I["#163 kernel tuning<br/>each knob measured"]
```

* **#3 before any new configuration.** A feature added while `commit` reports
  success on a dataplane that refused it inherits that defect permanently.
* **#17 before #32.** PCP is the automated path onto the forwarding table; the
  table has to exist first.
* **#15 before #16.** Hairpinning changes which packets are delivered. Without
  the conformance lab asserting the current mapping and filtering behaviour
  first, a hairpinning regression is indistinguishable from a design choice.
* **#28 before #29.** Symmetric RSS is an optimisation. Optimising before the
  harness exists means the improvement is asserted rather than measured, which
  is how this project has been wrong before.
* **#23 before #39 and before the block-size half of #55.** Both change a
  pool's capacity, and changing capacity re-maps every existing subscriber. A
  change with that blast radius must not arrive as a side effect of a feature
  about something else.
* **#48 before the SIP ALG in #14.** A third mechanism that lengthens a payload
  would have to choose between the two sequence-adjustment implementations that
  already exist, and whichever it chose, the other would become dead weight
  nobody dares remove.
* **#9 before #7 and #8.** The failover lab is the acceptance test for HA and
  MUST be observed to fail before the implementation exists; written
  afterwards, it tests what was built rather than what was required.
* **#28 before #163.** Every tuning parameter in that issue is a hypothesis
  about jitter on a path nobody has measured. Shipping one without the harness
  does not make the box faster; it makes the claim unfalsifiable.

Everything else is a preference and may be reordered on demand from a real
deployment. A provider blocked on SIP moves #14 forward; that is a better
reason than this table.

### Working rules for each release

1. Every issue gets its own branch, cut from `master`, per
   [CONTRIBUTING.md](../CONTRIBUTING.md) section 3.
2. A branch is not ready until it carries a test that **fails without it**.
   For items in section 1 of this document — behaviour that already holds —
   the test MUST be observed to pass on `master` first, since there it
   confirms rather than proves.
3. Nothing merges until the maintainer asks. Branches accumulate; that is
   intended, and it is why each one has to stand on its own.
4. A release is cut when its milestone is empty, or when the maintainer
   decides what remains can wait.
5. **This file is compared against the tracker when a release is cut**, with
   `sh tools/roadmap-state.sh`. It prints every issue named here with its
   state, flags the ones a section still discusses as work that remains while
   they are closed, and flags open issues this file never mentions.
   [#292](https://github.com/andrediashexa/hexarouting/issues/292) is why: on 2026-09-14 the file named 116 issues, 99 of
   them closed, and had never mentioned seven that were open - two of which an
   operator was exposed to that day. A roadmap wrong in both directions is
   worse than no roadmap, because it is the document people check instead of
   the code. The tool is deliberately **not** part of `make test`, which has to
   work with no network. It **is** part of `make release-gate`, and this said
   the opposite: "deliberately not part of `make release-gate`: whether a
   stale roadmap should refuse a release is the maintainer's call". The gate
   grew the call at `tools/release-gate.sh:401` and nothing came back here, so
   this file told a reader that a stale roadmap cannot stop a release when it
   can. `tools/roadmap-state.sh`'s own header carried the same sentence and was
   corrected first, which is how this one was found. The concern the old
   sentence raised is answered where the call is: the gate skips the check
   loudly when `gh` cannot answer, so a release is never refused because GitHub
   was unreachable, and `test/test_wiki_roundtrip.sh` holds the gate and the
   tool to the same answer. The gate is the one thing here that has caught
   every release mistake this project has made, and it is where a document
   nobody re-measures belongs.

### What this plan does not promise

* **Dates.** Nothing here is estimated in time. The S/M/L marks are relative
  to work already in this repository, and the only honest schedule is the one
  produced after the first two releases are done.
* **That the order survives contact.** The first real deployment will
  reprioritise this list, and it should. What the plan buys is that the
  reordering is a decision rather than a discovery.
