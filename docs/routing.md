# Prisma Routing - Routing and VTY

## TL;DR

FRR provides BGP, OSPF and IS-IS. VPP's `linux_cp` mirrors each dataplane
interface as a Linux TAP, so FRR sees ordinary netdevs and needs no
modification; `linux_nl` carries the routes FRR installs back into the VPP FIB.
`prismash` is one CLI for routing and CGNAT: CGNAT under `nat`, static routes in a
`router static` block, and both of those hierarchies translated here because
neither VPP's plugin nor FRR has them — the older spellings (`cgnat ...`,
`ip route ...`) stay readable forever, because every box in service saved its
configuration in them.

Two failures found in the lab, both silent: OSPF stalls in `Exchange` when the
TAP inherits a different MTU, and IS-IS never comes up unless OSI passthrough
is explicitly enabled.

> The key words **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, **MAY** and
> **RECOMMENDED** in this document are to be interpreted as described in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | Integration of FRR's control plane with the VPP dataplane, plus a unified configuration shell. |
| **Why** | A CGNAT box on a provider's border is a router; it must speak the provider's IGP and EGP. |
| **Who** | Network operators who already know FRR syntax and expect it to work unchanged. |
| **When** | Routes propagate to the VPP FIB within seconds of adjacency establishment. |
| **Where** | Control-plane packets are punted to Linux TAPs; the dataplane keeps forwarding. |
| **How** | `linux_cp` mirrors interfaces; `linux_nl` listens to netlink; `prismash` forwards routing commands to `vtysh`. |
| **How much** | No measurable dataplane cost: punt only affects protocol packets, not transit. |

## The table you can see is not always the table that forwards

Three tables hold routes and only one of them moves packets:

```mermaid
flowchart LR
    RIB["FRR's RIB<br/>what FRR decided"] --> K["kernel FIB<br/>what FRR installed"]
    K -->|"netlink / linux_nl"| VFIB["VPP FIB<br/>what forwards"]
```

`show ip route` in `vtysh` answers from the **first**. That is the command an
operator reaches for when traffic is not flowing, and it is the table where the
route is present and correct on a box that is dropping the traffic. Nothing in
that output says the FIB was ever asked.

So the VTY has its own:

```
prisma> show route
  Destination          Next hop          Interface    Kind
  0.0.0.0/0            10.0.0.2          host-veth-vpp forward
  10.0.0.0/24          connected         host-veth-vpp connected
  203.0.113.0/24       10.0.0.2          host-veth-vpp forward

  3 entries carrying traffic
```

It reads **VPP's FIB**. `show route verbose` reads both and marks every prefix
where they disagree, with the count and what it means — two lists side by side
and a reader left to compare them is not an answer.

### What it deliberately does not show

* **Per-neighbour adjacencies.** VPP creates a `/32` for every resolved
  neighbour, whose only next hop is its own address. On a box with a dozen
  neighbours they are most of the table, and a routing table that is mostly ARP
  is a routing table nobody reads. `verbose` shows them, marked `neighbour`.
* **Housekeeping entries** — the drops and local addresses VPP creates per
  interface address. Also in `verbose`, marked for what they are.

### What it deliberately does not flag

* **A local address.** Traffic to it is received, not dropped. Calling that
  "not forwarding" is wrong.
* **A route through an interface VPP does not own.** On a real box that is the
  management port, which **MUST NOT** be handed to VPP — so every route through
  it is in FRR and absent from the FIB, correctly and permanently. Flagging
  those would leave a standing alarm on every machine, and an alarm that is
  always on is one nobody reads.

The VPP column reports **what VPP holds** — `forward`, `connected`, `local`,
`neighbour`, `drop` or `absent` — rather than yes/no. A prefix VPP is
explicitly dropping and a prefix VPP has never heard of are different
situations with different causes, and reporting both as "no" is a false
statement in the one table whose job is to settle a disagreement.

## The VTY offers what the box has

`?` and TAB complete keywords from the command tree. Where the tree takes a
**name**, the tree knows only that a word goes there — the box knows which
words:

```
prisma# [edit] interface ?
  TenGigabitEthernet0/8/0  interface (up)
  host-veth-vpp            interface (up)
  pg0                      interface (up)
  <interface>, or a name that creates one
    a name this box has not got is how one is made: <parent>.<tag> creates a
    VLAN sub-interface - its parent has to exist - and loop<n> creates a
    loopback. Anything else is refused at the commit, naming what the box has.
```

Interfaces come from the dataplane; pools, accounts and SNMP users come from
the **candidate**, so they complete what is being edited rather than only what
is committed.

**And the line under the hint is the whole of
[#406](https://github.com/andrediashexa/hexarouting/issues/406).** Typing a
name the box has not got is how a VLAN sub-interface and a loopback are made —
both have worked for releases — and `?` offered only the interfaces that
already existed, so the list read as the complete set of what may be typed. A
maintainer asked for sub-interfaces to be implemented on a box that had had
them all along. A feature nobody can find is a feature nobody has, and the
place to say so is the screen somebody is looking at while they type.

The shapes are in `HINT_NOTES`, keyed by the marker they belong under, and are
folded to the console by `console_prose` — the sentence is 90 columns and this
is a screen read on a serial console. `show interface <name>` and `interface
<name>` under `nat` > `cgnat` keep the plain `<interface>` marker: those take a name the
box HAS, and offering "or invent one" there would be offering a name they
refuse.

Before this, `interface <TAB>` answered `<word>` — true and useless. It told
the operator what they already knew and sent them to `vppctl` or `ip link` in
another window, which are the two tools this VTY exists to keep them out of, at
the first argument ([#98](https://github.com/andrediashexa/hexarouting/issues/98)).

### What `no` names, what may still follow, and when a statement is done

**After `no`, what is configured here completes**
([#557](https://github.com/andrediashexa/hexarouting/issues/557)). Removing a
statement means typing it exactly as it is, and that is when completion helps
most: `no ipv4 address <TAB>` inside an interface inserts the address it has,
`no neighbor <TAB>` the session, a pool's `no prefix-outside <TAB>` its
prefix, `no user <TAB>` the accounts. The values come from the candidate - the
same lines `show this` prints - beside what the level's `no` grammar takes, so
`no shutdown` is still offered on an interface that never had one. What the
box refuses to remove is not offered: a physical port, `root`, the
backplane's VRF, and `no hostname` never takes the name.

**A positional argument's optional words complete, one step at a time.** A
hint such as `<next-hop> [distance <1-255>] [tag <1-4294967295>] [description
<text>]` is read as grammar: once the next hop is typed, `distance`, `tag` and
`description` are offered and complete (`d<TAB>`); one already on the line is
not offered again; after a keyword its own value hint follows (`<1-255>`), and
a `<text>` takes the rest of the line. The same reading serves every hint with
optional words - BGP `network`, `aggregate-address` and `maximum-prefix`, the
OSPF, OSPFv3 and IS-IS statements, route-maps, RPKI caches, the CGNAT's
`logging` exports.

**A statement complete as typed says so.** `?` and a double TAB print an
`<Enter>` line where nothing more is needed - beside the optional words when
there are some - instead of an empty list or "(no known options here; the
command is passed to FRR)", which read as "not known". That line stays for a
path this VTY has no grammar for; it is never shown for one it has.

```
prisma# [edit router static] 10.77.0.0/16 next-hop 10.9.9.2 ?
  bfd          optional
  description  optional
  distance     optional
  tag          optional
  <Enter>      the command is complete: Enter runs it
```

**Addresses complete from what the box knows.** A static route's next hop
offers the neighbours the dataplane has resolved, the BGP neighbours and the
next hops other routes use - each only on a network an interface is
configured on - and `blackhole`, `reject`, `Null0`. `ssh`, `snmp` and `api`
`listen-address` offer the box's own addresses. Where nothing is known, the
hint shows the shape: `<A.B.C.D/M>`, `<X:X::X:X/M>` (which `ipv6 address`
did not, until now), `<A.B.C.D|X:X::X:X>`. The dataplane's neighbour table is
asked once in five seconds, not once per key: measured in lab/complete.sh, a
first TAB 2 ms, the next ones under 1 ms.

`local0` is never offered: it is VPP's own loopback and configures nothing.

Inside a block, `?` offers **only what is valid there**:

```
prisma# [edit interface GigabitEthernet0/12/0] ?
  cgnat        this interface's side of the CGNAT
  commit       apply the candidate configuration
  description  what this interface is for
  dhcp         what this interface's DHCP lease is worth
  exit         leave the interface
  ip           routing-protocol settings FRR owns on this interface
  ipv4         IPv4 addressing
  ipv6         IPv6 addressing
  isis         IS-IS settings on this interface
  linux-name   another name for FRR and 'ip' to see this interface by; without one it is its own
  mac-address  the MAC this interface answers to
  mpls         forward MPLS labels on this interface (dataplane and its pair)
  mtr          ping every hop of the path, as a report
  mtu          MTU, on both the dataplane interface and its TAP; unset is 1500
  no           remove a statement from this interface
  ping         send echo requests and say what came back
  pppoe        this interface's PPPoE session, as a client
  replace      a regular expression substituted across this level
  rollback     load a committed revision into the candidate
  save         write the running configuration to disk
  show         display information
  shutdown     take the interface administratively down
  tcp-mss      lower the MSS of TCP handshakes crossing this interface, both ways; IPv6 gets 20 less
  top          go to the top of the configuration
  traceroute   the path to a host, one row per hop
  up           go up one level, or <n> levels
  urpf         drop packets whose source does not route back this way
  vlan         VLAN tag, on a sub-interface
  vrf          the routing table this interface's addresses live in; 0 takes the interface back out of one
  vrrp         stand for a service address together with the peer (RFC 5798), on the dataplane interface where the packets are
```

It used to offer the whole configuration tree - fifteen options, of which
three were valid there. Offering the level above invites somebody to type
`cgnat pool` inside an interface and find out afterwards what that meant. The
list it offers today is a different one: every statement in it is valid inside
an interface, because the interface became a first-class object.

Six of those rows are not statements at all. `top`, `up`, `ping`, `traceroute`,
`mtr` and `replace` are **words every configuration level owns**, and they are
offered wherever they work - which is every level, blocks included
([#400](https://github.com/andrediashexa/hexarouting/issues/400),
[#585](https://github.com/andrediashexa/hexarouting/issues/585)). `top` and
`up` are left out at the top of configuration mode, where there is nothing
above to go to and the box refuses them: a `?` that offers a word the next
keystroke refuses teaches the operator that the list is a guess. `rename` is
offered by the same rule only where something can be renamed from: the top,
`nat`, `cgnat`, `nat64` and `router bgp`.

An FRR block offers `exit` and `show`, those six words, and nothing else. This
VTY does not model FRR's statements, and offering some of them would be **a
guess presented as a grammar**.

Completion **ignores case** and always inserts the machine's spelling: `ten`,
`TEN` and `TenGig` all complete to `TenGigabitEthernet0/8/0`. Demanding the
right capitalisation before it will help is completion that only works for
somebody who already knows the answer.

**A source that cannot answer offers nothing and says so.** A VTY that becomes
unusable when the dataplane is down is a VTY that cannot be used to fix it — so
a dead or missing source leaves the `<interface>` hint in place and completes
nothing, rather than hanging or raising.

## `commit`, `rollback` and `save` at every level (#658)

The three words that finish a piece of work are taken, listed by `?` and
completed by TAB at **every** configuration level, and each answers its own `?`:

```
prisma# [edit interface ens16.3002] save ?
  <Enter>  the command is complete: Enter runs it
```

Before this, at `interface ens16.3002` the `?` list had 26 words and none of the
three: `commit` worked there unlisted, `rollback` was taken at some levels, and
`save` was a word of the operational prompt only, answered inside a level with
`not a statement FRR accepts here`. #464 had given `commit` to three block
modes for the same reason and stopped there: *a word the handler takes and `?`
does not offer is one the operator never learns is there.*

* **`save` writes what is in effect, never the candidate**, as it does at the
  operational prompt. When the candidate holds changes that are not committed
  it **warns and saves**, and does not refuse: refusing would strand the work
  the operator typed `save` to protect, and saving the candidate would write
  something that is not in effect. The message says which of the two happened.
* **One list.** `FINISH_WORDS` is read by `level_words()` (what `?` offers), by
  the two grammar walks (what follows the word) and by `owns_word()` (what
  answers it), and each description and argument is the root's own, from
  `TREE["config"]`, so a level cannot say something different one step down.
* **`rollback` is not offered inside a pool, an account or an SNMP user.** It
  replaces the candidate those blocks are editing, and none of them has a
  handler that leaves safely when it does. It is refused there as it was.
* `save` keeps its refusal while a card the boot left out is pending (#575),
  and its warning inside a `commit confirmed` window: it is the same function.

## `commit at` and `system reboot at` (#666)

An action the box carries out by itself at a moment the operator named. The
schedule is a file (`/etc/prisma-routing/schedule-commit`, `schedule-reboot`),
not a deadline in the session that typed it, and `prisma-routing-schedule.timer`
polls it every 15 s - the arrangement `commit confirmed` has had since #212,
and for the same reason: the operator who schedules a 03:00 change is asleep at
03:00, and arming a transient unit from their session would grant every role
account the power to make the box run units.

```mermaid
flowchart LR
    T["commit at 03:00"] --> C["check now: apply(check_only)"]
    C --> F["schedule-commit: when, who, base hash, candidate"]
    F -->|"timer, every 15 s"| D{"due?"}
    D -->|"not yet"| F
    D -->|"more than 10 min late"| X["dropped, said"]
    D -->|"yes"| H{"running config = base?"}
    H -->|"no"| R["refused, said, cleared"]
    H -->|"yes"| A["apply the candidate"]
```

**Decided, and why.** A scheduled commit applies the candidate *as it was when
typed*, bound to the running configuration it was written against (a SHA-256 of
its text): a box somebody else changed in between is refused rather than
overwritten. It is checked twice, once at the prompt so a refusal is read by a
person, and again at the moment. A box that was off at the moment does not
catch up (`schedule.LATE_SECONDS`, 600 s): a reboot scheduled for 03:00 that
finds the box coming up at 09:00 is the one it has just done. One of each kind
at a time, so what is pending is one screen. `<when>` is the box's local time,
from one minute to 30 days ahead; `schedule.parse_when` has the grammar.

`show schedule`, `clear schedule [commit | reboot]`, the event history
(`kind schedule`) and the API (`GetSchedule`, `CommitRequest.at`,
`SystemActionRequest.at`, `Clear` targets) are the rest of it.

## `show interface` - the dataplane's own

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  GigabitEthernet0/12/0      up     9000   203.0.113.1/24      wan0
  TenGigabitEthernet0/8/0    up     1500   -                   -

  2 interface(s) on the dataplane can forward
```

It answers from the **dataplane**. It used to be handed to `vtysh`, which sees
only what `linux_cp` has mirrored: on a box with a `GigabitEthernet0/12/0`
configured, the answer was `lo`
([#112](https://github.com/andrediashexa/hexarouting/issues/112)). Same shape as
`show ip route` answering from the RIB.

The **Linux** column carries the Linux end of the `linux_cp` pair, because that
is the name FRR and `ip` know the interface by. `-` is an interface with no
pair. The pair's TAP was printed beside it, `tap0 ens19`, until
[#753](https://github.com/andrediashexa/hexarouting/issues/753): a name this
product makes and Linux has no netdev by.

**On an installed box the names are the cards' Linux names.** The tuner names
every card it claims after the netdev Linux had - `ens19`, `enp3s0f0` - so
that is what this listing, the prompt and FRR call it, and a card with an
`interface` block is paired into Linux under that same name
([#389](https://github.com/andrediashexa/hexarouting/issues/389),
`docs/appliance.md`). The `GigabitEthernet0/12/0` spelling in the transcripts
here is VPP's own for a device nobody named, which is what a lab's `pg0` and
a hand-edited `startup.conf` still get; FRR refuses a name over 16 characters,
and the commit check says so before FRR is handed one.

* **What is listed is what an operator configured**: cards, VLAN
  sub-interfaces and loopbacks. `local0` is not - it is VPP's null interface
  and takes no configuration of any kind - and neither is the TAP half of a
  `linux_cp` pair, which this product creates and destroys
  ([#403](https://github.com/andrediashexa/hexarouting/issues/403)).

  Both were listed until 0.103.0, on the argument that hiding an interface the
  dataplane reports is this command deciding what the operator may see. That
  argument holds for interfaces the box HAS; it does not hold for an artefact
  of VPP or for half of a pair, and the cost of keeping them was a count that
  was wrong by the number of cards - each one counted twice, once as itself
  and once as its TAP. The half of the argument that was about diagnosis
  survives: a TAP named OUTRIGHT still answers, so `show interface tap4096` on
  a box whose pair is broken shows what is there.

  `routes.operator_interfaces()` is the one place that decides it, and it is
  the same reading `Config.drop_lcp_taps()` already used to keep a TAP out of
  the configuration read back from the box - so a name cannot be configuration
  in one screen and noise in another.
* FRR's view of the same interfaces stays at `show ip interface`.
* With the dataplane down it says it could not ask. An empty table would read
  as *"this box has no interfaces"*, which is a very different statement.

### `terse`, `description` and `utilization`

Three views on the same interfaces, each existing for a question the table above
answers badly.

**`show interface terse`** prints one line per interface with **two** state
columns:

```
prisma> show interface terse
  Interface                  Admin  Link   Proto  Local
  GigabitEthernet0/12/0      up     up     inet   203.0.113.1/24
  TenGigabitEthernet0/8/0    up     down   -      -

  2 interface(s) on the dataplane can forward
  TenGigabitEthernet0/8/0: configured up, link down - that is the wire or the far end, not this configuration
```

Admin and link are two facts, and the difference between them is the fault.
`show interface` reports the admin flag — what somebody configured — and an
operator reading `down` there cannot tell whether a colleague ran `shutdown` or
the fibre is cut. **Up/down is a wire; down/down is a person.** One "state"
column cannot say which, and this is the listing people reach for when something
is wrong, so it says both and then names the mismatches, which is the one
conclusion the view exists to make reachable without being read for.

The link state comes from `show hardware-interfaces brief`, a different command
from the one the admin state comes from. A sub-interface is not hardware and the
dataplane reports no link for it, so it takes its **parent's** — an ISP
terminates subscribers on sub-interfaces, and a blank column exactly there would
be a blank column everywhere it matters.

**`show interface description`** puts the descriptions next to the same two
columns:

```
prisma> show interface description
  Interface                  Admin  Link   Description
  GigabitEthernet0/12/0      up     up     ASSINANTES PON-3
  TenGigabitEthernet0/8/0    up     down   TRANSITO Vivo AS26599

  2 of 2 interface(s) described
```

The description is the dataplane's own interface tag, read back from the box, so
it survives a restart of the VTY and says the same thing to anything that asks
VPP directly. It is set over the API and not with `vppctl set interface tag`,
which truncates at the first space — `lab/vty.sh` asserts a description with two
spaces in it for that reason.

This command used to print the table and then a line saying the dataplane
carries no per-interface description. That was true when it was written and
stopped being true when `description` began to be stored as the tag, and it was
left saying so — which is worse than never having answered, because a reader
stops looking for a feature that exists.

**`show interface utilization [<name>] [interval <s>] [count <n>]`** samples the
counters and graphs the rate:

```
prisma> show interface utilization
  sampling every 2s, 5 time(s) - 10s in total; Ctrl-C stops early

  Interface                             rx            tx  rx history tx history
  GigabitEthernet0/12/0        8.40 Mbit/s   3.10 Mbit/s  ▁▁▁▂▁      ▁▁▁▁▁
  TenGigabitEthernet0/8/0    675.56 Mbit/s   1.24 Gbit/s  ▃▄▄▅▄      ▆▇▇█▇

  bars are each interface's share of its own line rate
    GigabitEthernet0/12/0      0.8% of 1.00 Gbit/s
    TenGigabitEthernet0/8/0   12.4% of 10.00 Gbit/s
```

`show interface` prints a counter, which is a total since boot. Nobody wants the
total; they want to know whether the link is busy **now**, and the only way
there from a total is two of them divided by the time between. So the command
takes time to answer and says how much before it starts, rather than appearing
to have hung.

* **The elapsed time is measured, not assumed from the sleep.** On a box under
  the load worth asking about, a two-second sleep is not two seconds, and a rate
  computed from the nominal interval would be wrong in exactly the conditions the
  question gets asked in.
* **A bar needs a capacity.** Where the dataplane reports a link speed the bar
  is that interface's share of its own line rate and the percentage is real.
  Where it does not — every virtual interface says `unknown` — the bar is scaled
  to the busiest sample in the run and the footer **says so**, because a
  percentage of a capacity the box does not know is a number nobody could
  defend.
* Traffic that rounds to nothing is drawn at the lowest level rather than at the
  baseline: a trickle and silence are different answers, and on a graph scaled to
  a 10G peak they would otherwise be the same character. Index 0 of the ramp is a
  visible baseline, not a space, for the same reason.
* The ramp is Unicode blocks when stdout is UTF-8 and ASCII otherwise: an
  appliance is also operated over a serial console that may be answering in
  ASCII, and a row of question marks is worse than no graph.
* An interface that appeared **mid-sample** is skipped rather than reported: its
  counter is a total since it was created, and printing that as a rate would
  invent a spike out of an interface somebody just made. A counter that went
  backwards means something ran `clear interfaces` during the sample; that step
  reads as zero and the footer says it happened.
* `lab/vty.sh` asserts the rate against a packet generator set to a known
  800 kbit/s — a window wide enough for a software generator, narrow enough that
  reporting bytes instead of bits, or per-sample totals instead of rates, falls
  outside it — and asserts the graph by comparing a run with traffic against a
  run without, rather than by looking for a particular character, which would be
  an assertion about the terminal.

### `drops` — why an interface dropped what it dropped

**`show interface drops`** (#656) answers the question `show interface` leaves
open: the drop counter is there, and nothing says what it is made of.
`show cgnat drops` explains what the CGNAT dropped, and nothing joined the two.
This is the screen as the first production box printed it, three days in:

```
prisma> show interface drops
  ens16
      dropped 1231331 of 58646859 received (2.1%)
      366820 of them are this port's own; the rest its sub-interfaces'
          174860  labelled MPLS, which this box does not route     look
            9101  LLDP, which is off on this port                   expected
            8743  link-layer frames nothing here speaks             expected
             424  the card would not take it at transmit            look
          173692  not explained by any counter read

  ens16.3002
      dropped 856016 of 45753584 received (1.9%)
          689458  aimed at a block nobody holds                     expected
          161137  aimed at a port in no block                       expected
            3910  a reply with no session                           expected
            1016  GRE that is not PPTP's                            expected
             395  a protocol the CGNAT does not translate           expected
              67  malformed: cut short                              look
              33  not explained by any counter read
```

* **The threads are summed.** `vppctl show errors` prints its table once per
  worker thread, so on a box with seven workers every reason appears seven
  times, and the first forty lines of it, which is what a person reads, are a
  partial sum. The figures an operator was first given on this box were partial
  for exactly that reason.
* **The last row of each interface is a number, never a sentence.** A reason is
  credited to an interface only where the counters alone settle which: the
  CGNAT's `in2out` node to the one interface carrying `in2out`, a transmit node
  to the interface in its name, a link-layer node to the one physical port.
  What no counter read accounts for is printed as it is: 173,692 of the parent's
  own 366,820 here. "All of it is explained" is the sentence this screen is
  built to be unable to say falsely.
* **A physical port's counter includes its sub-interfaces'**, so theirs are
  taken out before the port is compared with its own reasons.
* **`expected`** is what a box in service counts: a probe from the internet at
  a block nobody holds, LLDP on a port where it is off. **`look`** is a counter
  that, when it grows, is somebody's to find - the 174,860 labelled frames here
  came from a neighbour's management channel and were correctly dropped, and the
  box said nothing about it until this screen.
* Where two interfaces carry the same CGNAT direction the reasons are listed
  under *not tied to one interface* instead of being guessed onto one of them.
* Only the reasons in `dropshow.DROP_REASONS` are read, and that is a
  decision: a counter VPP names that is not in the table is not a drop this
  screen can say is one (`packets translated` sits in the same table), so it
  stays in the remainder.
* It costs a few dumps of the dataplane and no packet capture, on a box that is
  carrying subscribers. It is not yet in the API or SNMP.

### `monitor interface` — the same counters, live

**`monitor interface [<name>...] [interval <s>]`** is the view that stays
([#519](https://github.com/andrediashexa/hexarouting/issues/519)): one screen,
redrawn in place at every sample until `q` or Ctrl-C, a chart per interface for
each direction. This is `lab/monitor-interface.sh`'s screen, pg0 carrying a
stream set to 800 kbit/s:

```
monitor interface   every 1s   page 1/1   q quit  l scale  n/p page    07:17:26
pg0   scale 1.00 Mbit/s, auto
  1.00 Mbit/s┤                                      ▂ ▂▂ rx 822.98 kbit/s
             │                                      █▄██    1029 pps
             │                                      ████
            0┤                                      ████ errors 0
  1.00 Mbit/s┤                                           tx 0 bit/s
             │                                              0 pps
             │
            0┤                                      ···· drops 0
```

* **The keys.** `q` or Ctrl-C leaves, and the terminal is given back exactly as
  it was - its modes, the screen under the view, the cursor; `lab/monitor-
  interface.sh` compares them before and after, including after the dataplane
  was stopped mid-view. `l` switches every chart between its own scale and its
  line rate; `n`, space, the right or down arrow and Page Down turn the page,
  and `p`, `b`, left, up and Page Up turn it back.
* **The scale is always printed.** By default each interface is scaled to its
  own busiest sample on screen, rounded up to 1, 2 or 5 times a power of ten,
  so a 10 Mbit/s trickle on a 10G port is visible; `l` draws it against the
  line rate instead and the title says `line rate 10.00 Gbit/s: rx 12.4% tx
  0.1%`. An interface whose dataplane reports no speed says `no line rate
  known` and stays on its own scale.
* **Beside each chart**: the latest rate in bit/s and in packets per second,
  and the errors (`rx-error`, `tx-error`) and drops (`drops`, `rx-miss`,
  `rx-no-buf`) summed over the samples on screen. Before the second sample
  there is no rate, and the column says `--`, never 0.
* **The window scrolls**: as many samples as the terminal is wide, the newest
  on the right. The rows are four per direction, eight levels to a row, in
  Unicode blocks when stdout is UTF-8 and in ASCII otherwise. Interfaces that
  do not fit the terminal's height are on further pages, never cut.
* **A name** is that interface; a word that is no interface's name is every
  interface it starts. With none, every interface but `local0`.
* **The same sampler** as `show interface utilization`, so the two cannot
  disagree about a rate: the rate over the measured time between readings, an
  interface that appeared mid-sample skipped, a counter that went backwards read
  as zero and said on the bottom row. A dataplane that stops answering does not
  end the view: the chart holds its last sample and the bottom row says since
  when.
* **Not in a script.** `prismash -c`, a pipe or a file gets a refusal naming
  `show interface utilization`, which samples and prints once, and no escape
  sequence.
* **What a sample costs**, measured before the default of one a second was
  chosen: on 201 interfaces with traffic, `show interface` took 4 ms (41 ms at
  its worst), 3 ms of the reader's CPU and 2.2 ms of VPP's main thread; the
  statistics segment read through `vpp_get_stats` took 10 ms, 9 ms and 0.3 ms.
  Either is under 1% of a core at one a second, and the CLI is the one
  `show interface utilization` already reads.

## `show hardware` — the NICs the box has, before the dataplane has any

`show interface` answers from the dataplane, and that is the right source for
every question except one. On a fresh appliance VPP has been given no NIC, so
the table is empty — and that is exactly the moment an operator needs to see
what NICs the box has, in order to choose one. The only screen that could tell
them was the one that had nothing to say, and the way to the list was to leave
the VTY and read `/sys` or run `ip link`. For an appliance whose whole argument
is that it is driven from `prismash`, a first setup step that is a shell is a VTY
that is decoration
([#283](https://github.com/andrediashexa/hexarouting/issues/283)).

```
prisma> show hardware
  the dataplane has no interface to forward on: no interface was named, so VPP
  was given no NIC.
  Name it here: 'configure', 'system', 'dataplane', then
  'interface <name>' and 'commit'. A name this box has not got is
  refused, and the refusal says which ones it has.
  'show hardware' is where the names come from: it lists this box's cards as
  Linux has them, and marks the one carrying the default route.

  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to a driver DPDK can use, chosen at boot
      from whether this box has an IOMMU; this VTY could not ask
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   ixgbe            down           -
    b4:96:91:0d:1e:2f  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to a driver DPDK can use, chosen at boot
      from whether this box has an IOMMU; this VTY could not ask

  2 NIC(s) on this box, as Linux has them
  The dataplane claims all 2. No card is reserved for Linux: this box was
  installed with no management network, so it is reached at its console.
  'interface <name>' under 'system', 'dataplane' claims that card alone instead.
  'eno1' carries the default route: it is how this box is reached. If the
  dataplane takes it, named or claimed, its address moves onto the linux_cp
  pair the dataplane keeps for it, and this box is then reached through the
  dataplane rather than beside it.
  This box will claim 'eno1' anyway when the dataplane next starts, because
  nothing reserves it: it is not the management network this box was
  installed with.
```

### A card the box has and the dataplane has not

The rule above is in the **future** on purpose — the dataplane claims its cards
when it starts — and the tense was not enough
([#405](https://github.com/andrediashexa/hexarouting/issues/405)). A second NIC
went into a running box; this screen said *"The dataplane claims all 1"*, and
the VTY then said *"interface ens19: this box has no such interface"*. Both
sentences were true and the pair of them is not readable.

So the screen names the cards that are **not on the dataplane yet**, under the
rule, and says what hands them over:

```
  The dataplane does not hold ens19 yet: a card is claimed when the dataplane
  starts, and the cards it claims are computed on that start.
  Until the dataplane starts again it cannot be given one: it is started with
  an allowlist naming the cards the box had then, so a card added since is
  outside the process entirely.
  'system dataplane restart' does it without a reboot, and says what it costs
  first.
```

**There is no path that leaves the dataplane running, and that is a decision
rather than an omission.** The tuner writes one `dev` stanza per claimed card
into `startup.conf` and VPP is started with an EAL allowlist naming exactly
those, so a card that appeared afterwards is not merely unclaimed — it is
outside the process, and nothing the VTY can send reaches it. Taking it in
means starting the dataplane again, which stops forwarding for every
subscriber on the box. `system dataplane restart`
([#453](https://github.com/andrediashexa/hexarouting/issues/453)) does that
without a reboot: `prisma-hot-card restart-dataplane` hands every card back to
its kernel driver and restarts `prisma-routing-tune.service`, which reads the
PCI cards afresh and writes the allowlist again, so a card added since the
boot is claimed by the same rule as at boot. Until then a hotplugged card
forwards through AF_XDP, when the hotplug could attach it. These messages said
`system reboot` until [#618](https://github.com/andrediashexa/hexarouting/issues/618):
they were written for #405, before #453 gave the restart that job.
[#336](https://github.com/andrediashexa/hexarouting/issues/336) decided that
the binding is the operator's decision, and that holds here: a box that moved
a card to a userspace driver by itself, on a timer, would be a box that can
lose the card it is reached over while nobody is watching.

**The count is the box's, not Linux's list**
([#605](https://github.com/andrediashexa/hexarouting/issues/605)). A card the
dataplane holds is gone from `/sys/class/net`, so on a box with a management
card and two claimed data cards Linux lists one card - and this screen counted
that one as the box: it called the management card *"the only card this box
has"*, said the dataplane claims it, and listed it as waiting for the next
boot. The reserve held and nothing was taken. The screen now adds the cards
the tuner claimed on this boot - the `name` of each `dev` stanza in
`startup.conf`, which is there whether or not the dataplane answers - and
applies the same rule the tuner did, so that box reads *"The dataplane claims
2 of this box's 3 cards"*, names both under `Claimed by the dataplane:` and
the management card under `Reserved for Linux:`, and lists no reserved card as
waiting.

The refusal at the prompt says the same thing rather than denying the card
exists:

```
error: interface ens19: the dataplane does not hold this card
    the box has it and Linux still does; the dataplane claims a card when it
    starts, and the cards it claims are computed on that start
    'show hardware' lists it, and 'system dataplane restart' is what hands it
    over
```

and the boot self-test says it too, as a **warning** — the box forwards, its
configuration is sound, and what is wrong is that a card somebody installed is
doing nothing:

```
  [warn] a card this box has is not on the dataplane
         ens19
         the dataplane claims its cards when it starts, and it is
         started with a list naming the ones it had then - so a
         card added since is outside it until it starts again.
         'show hardware' lists it; 'system dataplane restart'
         hands it over, without a reboot.
```

Three screens, one sentence, because an operator reads whichever one they were
already looking at.

Every value is read from a file, through a seam that a test can point somewhere
else: `Shell.SYS_CLASS_NET` and `Shell.PROC_NET_ROUTE`, the way
`Shell.STARTUP_CONF`, `Shell.TUNE_ENV`, `Shell.PCI_DEVICES` and
`Shell.PCI_DRIVERS` already are. Nothing shells out to `ip link`, which is one
of the two tools this VTY exists to keep the operator out of, and the
assertions run against a `/sys` tree built in a tempdir rather than against a
stubbed method.

* **PCI address** is `device` resolved and then **walked up** until a component
  is shaped `0000:3b:00.0`; a link with no such ancestor is **skipped**. `lo`,
  a bridge, a tap and a virtio-mmio NIC all fail that test, and none of them is
  a device DPDK could be given. A **virtio guest's NIC passes it**: the
  `device` link there points at the virtio bus device, whose parent is the PCI
  one, so a reading that stopped at the basename answered "not PCI" for every
  NIC in every VM and this screen told a virtio guest it had nothing to choose
  from ([#286](https://github.com/andrediashexa/hexarouting/issues/286)). DPDK
  drives virtio through its own poll-mode driver and the card was always
  eligible. It is the same walk `nic_pci()` in `appliance/prisma-routing-tune`
  does, so a NIC this screen offers is a NIC the tuner can resolve - the two
  cannot disagree about what is a candidate.
* **Driver** is `device/driver` resolved, and it is the driver holding the NIC
  *now*, not a guess. `vfio-pci`, `uio_pci_generic` and `igb_uio` are the three
  DPDK can take a device through; everything else is a kernel driver and is
  said to be one. `mlx5` is the exception in practice — it is bifurcated and
  works kernel-bound — which is what makes this look intermittent across
  hardware rather than broken.
* **Speed** is `speed`, which the kernel writes as `-1` for a link that is down
  and refuses to answer for at all on some drivers. Both come out as `-`: a
  negative megabit printed as a number is a number somebody reads past.
* **The MAC** is on its own line, whole. It is what gets matched against a label
  on the port or a lease in the DHCP server, so it stays one greppable token
  rather than being wrapped into a sixth column.

### The default-route mark is the point of the screen

The card carrying the default route is the one this box is reached on, and
what happens to it when the dataplane takes it is the one thing an operator
has to know before typing: the address moves onto the `linux_cp` pair, and the
box is reached through the dataplane afterwards.
[#123](https://github.com/andrediashexa/hexarouting/issues/123) made the tuner
refuse that NIC by name, and the mark was written so the refusal did not
arrive after the operator had chosen. The refusal went in
[#385](https://github.com/andrediashexa/hexarouting/issues/385) - a box is
configured at its console when it is new - and the mark stays, because the
choice still has a consequence worth reading first.

It is read from `/proc/net/route`, destination `00000000`, the same file and the
same field the tuner reads. The route file is ordered in the test so that a
reading which took the first row naming an interface names the **wrong** NIC
rather than passing by luck.

A box with no default route at all is told so, rather than being left with an
absent mark to interpret:

```
  no interface carries a default route on this box, so none of them is the
  management path by that test.
```

And a default route on something this list cannot hold - a bridge, a bond, a
VLAN, a NIC with no PCI address - is **named**:

```
  1 NIC(s) on this box, as Linux has them
  none of these carries the default route. It is on 'br0', which is not a PCI
  NIC, and that is still the path this box is reached over.
```

An unmarked list would otherwise read as "none of these is the management
path", and that reading is the one that costs the box.

### A box with one NIC: the card moves and the address goes with it

The mark above says what the choice means. On a box with **one** card it also
used to say the box could never forward: the refusal's advice - name the card
carrying subscriber traffic instead - named a card that does not exist, and a
VM with one virtual NIC is how most people first meet this product
([#303](https://github.com/andrediashexa/hexarouting/issues/303)).

That refusal is gone from every box now
([#385](https://github.com/andrediashexa/hexarouting/issues/385)): naming the
card carrying the default route is accepted with a second card present as it
was without one. What made the one-card box possible is what makes every box
reachable afterwards: the dataplane has what a real router uses for this,
`linux_cp` keeps a TAP paired with the port, and the management address lives
on the TAP. The box is then reached **through** the dataplane rather than
beside it. The card keeps its MAC across the handover - DPDK takes the device,
address and all - so nothing upstream has to learn a new one.

**Nothing is written down at the prompt any more**
([#385](https://github.com/andrediashexa/hexarouting/issues/385)). Until
0.76.1 naming the only card made the VTY read three things off Linux at that
moment - the address and prefix from `ip -4 -o addr show dev <card>`, the MAC
from `/sys/class/net/<card>/address`, the gateway from `/proc/net/route` -
print them back, add `ip route 0.0.0.0/0 <gw>` to the candidate, and write the
record beside the card in `tune.env` as a second line, so the boot after the
commit could put the address on the pair. The tuner reads the same
three things off the live card on the boot that claims it, whichever box it is
on and whether or not the card was named, and leaves them in
`/run/prisma-routing/dataplane-management`; a record taken at the prompt was a
second copy of a fact the box recomputes, and one that could be a day older
than the boot that used it. So `interface <card>` under `system` > `dataplane` is accepted like
any other statement, and the commit says what it says for every card: the
dataplane claims it when it starts, and this commit does not restart it.

A card whose way back the tuner cannot read is **not claimed**, and the
journal says which of the three was missing. An address it cannot see is an
address it cannot put back, and a handover it cannot undo on the far side is
the walk to the console. Two addresses on the card is the same answer: choosing
between them is choosing which address the box comes back on.

The address reading is the one thing in that path that is not a file. Linux
publishes an interface's own address nowhere under `/sys` or `/proc` in a form
that names the interface - `/proc/net/route` carries the subnet and not the
address, `/proc/net/fib_trie` carries the address and not the interface holding
it - so the tuner asks `ip`, through the seam its suite drives.

**And the boot replay puts back the record the tuner computed, whatever the
saved file says, which is
[#332](https://github.com/andrediashexa/hexarouting/issues/332) and half of
[#385](https://github.com/andrediashexa/hexarouting/issues/385).** The pair is
made by `prismash --load`, out of the configuration file
`prisma-routing.service` replays - and `commit` does not write that file. Only
`save` does. So a box that did what the VTY tells it to do, commit and reboot,
came up replaying a file that had never heard of the card: on a fresh appliance
the three comments the installer ships, which `Config.is_empty()` returns on
before `apply()` is reached at all. Measured on a booted guest by
`lab/install-iso.sh`: the bind worked, `virtio-pci` to `uio_pci_generic`, the
netdev gone, the dataplane holding `GigabitEthernet0/9/0` - and no pair, no
address on any interface, and nobody able to reach it. `load()` takes the
card from its holder when the file being replayed names none, and puts the
way back from `/run` on the pair on every boot that has one - on the empty
file, on a file that names the card, on a file saved before it was named -
because the record's existence is the tuner's statement that this boot gave
the card away. Until #385 the VTY's own record in `tune.env` was read first,
and only where the file named no card, so a file that named the card and
carried no record was a boot that put nothing back.

**A card the dataplane has not got means two different boots, and they are
told apart by asking Linux.** While Linux still has the card the handover has
not happened yet - the boot before the operator reboots into it, the one after
a rollback gave the card back - and there is nothing to do and nothing to say,
which is what `prismash --load` running on every boot requires. Once Linux has
given the card up and the dataplane has not got it, the card is on neither side
and the address has nowhere to go, and the box says so on the console rather
than returning success:

```
error: the card this box is reached on was handed over and nothing took it
    Linux no longer has ens18 and no interface the dataplane holds has
    52:54:00:00:00:01, so there is no pair for 192.0.2.10/24 to go on
```

Read from `/sys/class/net` by MAC, because the Linux name is the one thing that
does not survive the handover and a device DPDK has taken is not under that
directory at all. A tree with no `/sys/class/net` in it - a developer's box,
this VTY's own suites - is "cannot look" and not "the card is gone", the same
posture `dataplane_if_refusal()` takes about an empty card list.

### The handover arms nothing, and nothing needs undoing

The box does not lose the session at the commit. It loses it at the restart
after it, and for two releases that made this a confirmed commit whether or
not the operator asked - a thirty-minute window, longer than the ten an SSH or
account change gets, because it had to cover a reboot and a login rather than
a reconnection
([#212](https://github.com/andrediashexa/hexarouting/issues/212)).

**That window was removed in
[#378](https://github.com/andrediashexa/hexarouting/issues/378), because it
stopped undoing anything.** Since the box claims its own card, the state its
revert produced - `PRISMA_DATAPLANE_IF` empty, on a box with one card - is
exactly the state that claims that card. An operator who came back and
confirmed, and one who did nothing, ended in the same place; the second paid a
reboot to get there. The screen was wrong twice over: it said the card goes
back to Linux, and it implied that not typing `commit` would lose it. The card
stays either way.

What the window was for is done earlier, on every boot, without a reboot:
`prisma-routing-tune` reads the card's address, MAC and gateway off it in the
window before anything is unbound, and this VTY puts them back on the
`linux_cp` pair. A card whose way back cannot be read is not claimed at all,
and a dataplane that will not start hands the card to Linux
([#379](https://github.com/andrediashexa/hexarouting/issues/379)).

So naming the card by hand on a one-card box is a statement of intent and
nothing else. The box records nothing for it and arms nothing, and the commit
says what it says for any card: the dataplane claims it when it starts, and
this commit does not restart it.

`commit confirmed <minutes>` is still there for an operator who wants a window
around any change, and its revert still puts the configuration back. What it
no longer does is restart the box: a revert is a configuration, and the one
restart this ever had gave back a card the next start re-claims.

A revert that gives back no card restarts nothing, which is what keeps every
other unconfirmed commit on every other box from rebooting it. Nor does one
whose card never moved: the window runs from the commit and the commit does
not move the card, so an operator who commits and waits before rebooting has
the deadline pass while the box is still on its old path. There the revert is
an ordinary one - the setting goes, and restarting would be this feature
rebooting a box that was reachable the whole time. The dataplane is asked
whether it actually holds the recorded MAC before anything is restarted.

What proves the whole of it is `lab/install-iso.sh`, PHASE 4 and 5, on an
installed box: the card claimed and bound by the box itself, the address on the
pair and the route back after a power cycle, and an SSH banner read from
outside. The one-NIC lab, `one-nic`, used to model the handover in a container
- the card named at the prompt, the bind stood in for with a `tc` drop, the
boot replay, a ping and a TCP session from off the box's subnet - and went with
[#385](https://github.com/andrediashexa/hexarouting/issues/385): every claim it
could still make is either the prompt accepting a name, which
`test/test_dataplane_if.py` holds without a box, or the boot replay putting the
way back on the pair, which it could only have held by writing the tuner's
`/run` record itself - the product's work, which its own header forbade it to
do - and which the installed box holds with the real tuner.

### What the dataplane holds is said once, and first

A NIC VPP has claimed is **not under `/sys/class/net` at all** — the device has
been taken off the kernel. A list that quietly omitted it would read as a
missing NIC, which is a hardware fault and a different afternoon. So the state
of the dataplane is stated before the list:

```
prisma> show hardware
  the dataplane holds TenGigabitEthernet0/8/0. A NIC VPP owns is no longer
  listed by Linux, so it is not in the list below.
```

When the dataplane holds nothing, the sentence is
`Shell.why_no_dataplane_interface()` — the same reading, in the same order, in
the same words as `show interface` and the boot self-test. Two diagnoses of one
fact that disagree are worse than one, so this screen reuses that one rather
than writing a second.

A dataplane that cannot be asked says that, and is not reported as empty.

### A tree with no NIC in it must not read as a healthy box

```
  no PCI NIC is visible to Linux on this box, and the dataplane has none
  either, so there is no card here to give it.
  A virtio card in a virtual machine does resolve to a PCI address and is
  eligible, so a missing one here is missing from Linux too.
```

The second line is there because the reading it corrects is the one somebody
makes on the box where this screen matters most. A guest's NIC **is** a
candidate ([#286](https://github.com/andrediashexa/hexarouting/issues/286)), so
"none here" on a VM means Linux has no card either, and not that virtio was
passed over.

Whether the dataplane could be **asked** changes the sentence, because it
changes what can be concluded. With the dataplane unreachable a card it had
taken is missing from this reading too, so a box that handed every card over
and a box that never had one read alike - and the screen says so, and names
where the reason the dataplane is silent is written on this box: the same
advice `dataplane_journal_advice()` gives every screen, so an installed box,
whose dataplane runs in a container, is not sent to `systemctl status vpp`
(a unit nobody started there, which reads "inactive (dead)") -
[#618](https://github.com/andrediashexa/hexarouting/issues/618).

"Nothing to show" and "nothing is wrong" look identical on a screen, and this
screen is read on a box that forwards nothing. The check that the empty case
says something is one of the assertions, and it was shown failing by making the
command print its table header for a box with no NICs.

The path the values were read from is deliberately **not** in any of these
sentences. It is a seam, so on a box under test it would name a directory that
exists nowhere, and a transcript an operator is comparing against their own box
would be comparing against scaffolding.

## An interface name this box has not got is refused

```
error: interface Ten0: this box has no such interface
    it has: GigabitEthernet0/12/0, TenGigabitEthernet0/8/0
    (a linux_cp pair answers to both its dataplane name and its Linux one)
    the statement would commit and do nothing
```

`interface Ten0` - a typo for `TenGigabitEthernet0/8/0` - used to create an
FRR stanza for something that is not there: it committed cleanly, appeared in
the running configuration, and did nothing
([#105](https://github.com/andrediashexa/hexarouting/issues/105)).

The refusal **lists what the box has**, because it already knows - it is the
same source the completion reads - and somebody handed a bare "no" has to go
and look.

It holds for all four ways of naming an interface: the FRR block,
`cgnat interface`, and the `mtu` and `urpf` statements, which this VTY models
outside the routing section.

* **`prismash --load` refuses the whole file**, not statement by statement. It
  runs at boot with nobody watching, and applying half a file leaves the box
  holding half of it.
* **With the dataplane unreachable the check is skipped, not failed.** A VTY
  that cannot commit while the dataplane is down is a VTY that cannot be used
  to fix it.

## An interface is more than its MTU

```
prisma# [edit interface GigabitEthernet0/12/0] ?
  cgnat        this interface's side of the CGNAT
  commit       apply the candidate configuration
  description  what this interface is for
  dhcp         what this interface's DHCP lease is worth
  exit         leave the interface
  ip           routing-protocol settings FRR owns on this interface
  ipv4         IPv4 addressing
  ipv6         IPv6 addressing
  isis         IS-IS settings on this interface
  linux-name   another name for FRR and 'ip' to see this interface by; without one it is its own
  mac-address  the MAC this interface answers to
  mpls         forward MPLS labels on this interface (dataplane and its pair)
  mtr          ping every hop of the path, as a report
  mtu          MTU, on both the dataplane interface and its TAP; unset is 1500
  no           remove a statement from this interface
  ping         send echo requests and say what came back
  pppoe        this interface's PPPoE session, as a client
  replace      a regular expression substituted across this level
  rollback     load a committed revision into the candidate
  save         write the running configuration to disk
  show         display information
  shutdown     take the interface administratively down
  tcp-mss      lower the MSS of TCP handshakes crossing this interface, both ways; IPv6 gets 20 less
  top          go to the top of the configuration
  traceroute   the path to a host, one row per hop
  up           go up one level, or <n> levels
  urpf         drop packets whose source does not route back this way
  vlan         VLAN tag, on a sub-interface
  vrf          the routing table this interface's addresses live in; 0 takes the interface back out of one
  vrrp         stand for a service address together with the peer (RFC 5798), on the dataplane interface where the packets are
```

**`description` lives in the dataplane**, as a VPP interface tag returned by
`sw_interface_dump`, and is mirrored to the Linux side as the interface alias.
It is therefore read back from the box like the MTU and the uRPF mode, rather
than remembered between invocations — which this VTY deliberately does not do.
A description only the VTY knows is a description that disagrees with every
other tool on the box.

**`shutdown` reaches both sides of the `linux_cp` pair.** Shutting the VPP
interface alone leaves FRR holding adjacencies over a port that has stopped
forwarding: the neighbour believes the link is fine until its own dead timer
fires, and traffic is black-holed in the meantime. Same split as the MTU, and
this project has now shipped it twice.

Applied **down first, up last**, with everything else in between: an interface
being taken down should stop carrying traffic before its configuration changes
underneath it, and one being brought up should come up already configured.

### MPLS (#733)

`mpls`, inside an interface, lets labelled packets in on it. Both halves, because a port with one of them forwards a label and drops the reply: the dataplane's MPLS on the interface, and `net.mpls.conf.<pair>.input` on its Linux pair, where LDP and BGP learn their labels. `no mpls` takes both away.

What the box says is read from both: an interface is in `show running-config` with `mpls` when the dataplane has it **and** the kernel accepts labels on the pair. The kernel needs `mpls_router` loaded and a label table (`net.mpls.platform_labels` above zero); without them the statement is refused and says which. A label stack of more than 10 is not something this statement allows: VPP takes it on the CLI and sends nothing (measured on `lab/mpls-spike.sh`).

The kernel's half is read and set on the **host**, through the doors (`doors.MPLS_READ`, and `sysctl -q -w net/mpls/conf/<pair>/input=0|1`): the VTY runs in a container with no network of its own, and `/proc/sys/net` answers for the namespace of whoever reads it, so the container's own is not the box's. The first version of this statement read the container's, and `lab/mpls-interface.sh` could not see it because the lab runs the VTY on the box.

#### LDP (`mpls ldp`, #731 stage 2)

```
mpls ldp
  router-id 10.0.0.1
  address-family ipv4
    discovery transport-address 10.0.0.1
    interface vppwan0
    exit
  exit-address-family
  exit
```

FRR's own block, kept whole. `address-family` nests in it and `interface` nests in that: an interface LDP runs on, which is not the box's port of the same word (nothing typed under it is `mtu` or `shutdown` of the port, and an empty one is kept, because that IS the statement). LDP advertises a connected prefix only on an interface it runs on, so the interface that faces the subscribers needs its Linux pair and a line here, or the neighbour has no label for the subscribers' network and drops the return traffic (`lab/mpls-ldp.sh`, runs 10 to 14). `ldpd` is started by the routing container's entrypoint, as `bfdd` is.

What the box says about LDP and its labels, in the VTY (#741), read from FRR's
own JSON and drawn in the box's columns: `show mpls ldp neighbor`, `show mpls
ldp binding`, `show mpls ldp discovery` and `show mpls table`. `imp-null`
stays that word (the label a neighbour asks for to have the packet popped one
hop early, which "3" would read as a label on the wire), a binding's `in use`
is yes or no, and an ldpd that does not answer is said to be silent rather
than reported as "no neighbour": the two have different first questions. The
API's `GetMpls` carries the same rows, and `ldp_unreadable` tells silent from
empty. `lab/mpls-ldp.sh` asserts each screen against the sessions it set up.

#### BGP labeled-unicast (`address-family ipv4 labeled-unicast`, #736)

```
router bgp 65001
  no bgp default ipv4-unicast
  neighbor 10.0.0.2 remote-as 65002
  address-family ipv4 labeled-unicast
    neighbor 10.0.0.2 activate
    redistribute connected
    exit
  exit
```

The neighbour carries a label for each prefix (RFC 8277); the labels reach the kernel as `encap mpls` routes and VPP pushes them (`lab/mpls-bgp-lu.sh`). Three things measured on FRR 10.7.1 that the obvious configuration gets wrong:

* **`no bgp default ipv4-unicast` first.** FRR activates a neighbour in IPv4 unicast on its own and then refuses labeled-unicast too ("Cannot activate peer for both").
* **`redistribute connected`, not `network`.** A `network` statement in this family is accepted and stored and puts nothing in the table.
* **Leave the block with `exit`.** vtysh's validation pass refuses `exit-address-family` right after a `redistribute` in a labeled-unicast block and takes `exit`.

A prefix a router originates itself goes out with implicit-null, which is no label: the label a box pushes is one a transit neighbour allocated.

#### L3VPN: BGP VPNv4 in a VRF (#738)

```
vrf red table 10
interface GigabitEthernet0/12/0
  vrf 10
  ipv4 address 10.7.7.1/24
  exit
router bgp 65001
  no bgp default ipv4-unicast
  neighbor 10.255.0.2 remote-as 65001
  neighbor 10.255.0.2 update-source vppwan0
  address-family ipv4 vpn
    neighbor 10.255.0.2 activate
    exit
router bgp 65001 vrf red
  address-family ipv4 unicast
    redistribute connected
    rt vpn export 65001:10
    rt vpn import 65001:20
    label vpn export auto
    rd vpn export 65001:1
    export vpn
    import vpn
    exit-address-family
```

`lab/mpls-vpn.sh` runs it against a real FRR PE through a P that swaps nothing
but the transport label: the PE's `ipv4 vpn` route reaches the box's VRF, a
host in `red` pings the PE's customer and the reply comes back, and the capture
reads what VPP put on the wire - the transport label and, under it, the VPN
label (`label 100 / label 16`). Both halves of the VPN go through the kernel:

| | What zebra writes | What VPP needs |
|---|---|---|
| **Ingress**: a route learned over `ipv4 vpn` | `10.9.9.0/24 encap mpls 100/16 via 10.0.0.2 dev vppwan0`, in the VRF's table 10 | arrives by linux-nl: the VRF's FIB holds both labels |
| **Egress**: the box's own VPN label | `16 dev red` | **does not arrive**: the way out is the VRF device, and linux-nl gives VPP no interface for one |

The second row is the same hole [#541](https://github.com/andrediashexa/hexarouting/issues/541)
found for a route leaked between VRFs, one layer down, so it is closed in the
same place: `prisma-routing-leaks` reads `ip -j -f mpls route show`, and for
each label whose way out is a tenant VRF puts `mpls local-label add eos 16 via
ip4-lookup-in-table 10` in VPP (`ip6-` for a label that serves IPv6, below), and takes it out again when the kernel's goes.
Without it the reply died at the box (measured: label 16 not in VPP's MPLS FIB,
the request seen at the customer and no reply on the wire).

Measured and written here because each one cost a lab run: a route target set
in a `bgpd.conf` read at start came out as the RD, so the PE side is configured
by `vtysh` like the box; `label vpn export allocation-mode per-nexthop` does
not help a connected route, which has no next hop to label.

**IPv6 customers: `ipv6 vpn` (VPNv6), over an IPv6 core ([#749](https://github.com/andrediashexa/hexarouting/issues/749)).** The
same statements under `address-family ipv6 vpn` and, in the VRF, `address-family
ipv6 unicast`. `lab/mpls-vpn6.sh` pings from a host in `red` to the PE's IPv6
customer and back. The core has to be IPv6 on the links and on the PEs' session
addresses. The kernel writes the box's label as `16 dev red` whichever family it
serves, so `prisma-routing-leaks` asks bgpd (`show bgp ipv6 vpn detail json`, the
VRF's own routes, only while a label is not known from it) and puts it in VPP as
`via ip6-lookup-in-table 10`; a label bgpd has not named yet is taken as IPv4's.

**Two things FRR 10.7.1 does to a VRF's VPN routes, and what the box does.** Both
hold for IPv4 as well, and both leave a running configuration that looks right:

* **The export route target becomes the RD.** A VRF instance with no `bgp
  router-id` takes one from the first IPv4 address the VRF gets, and bgpd then
  frees the export RT and puts the RD there, configured or not (fixed in FRR's
  development branch, not in 10.7). A commit now gives the box's own `bgp
  router-id` to each VRF instance that has `export vpn` and names none, and it
  shows in the configuration. When the default instance has no `bgp router-id`
  either there is none to give, so it SHOULD be typed.
* **The same RD said twice withdraws the routes.** `rd vpn export X` over the X
  already there takes them out of the VPN table and returns, and frr-reload sends
  each added line twice. After a commit that changed a VRF's instance the box says
  its export route target once more, which exports everything again.

**Not offered: 6PE, and VPNv6 over an IPv4-only core** ([#742](https://github.com/andrediashexa/hexarouting/issues/742)):

* **The dataplane can.** VPP takes an IPv6 prefix with an IPv4 next hop and an out-label (`ip route add 2001:db8:8::8/128 via 10.0.0.2 host-veth-vpp out-labels 100`) and a ping through it passes with the label on the wire. What cannot is the kernel path that feeds it: Linux refuses `via inet <v4>` on an IPv6 route.
* **FRR cannot.** `address-family ipv6 vpn` on a session whose update-source has no IPv6 address makes bgpd send Cease/Unspecific straight after the OPEN, forever ("No local IPv6 address, and zebra does not support V6 routing with v4 nexthops").

#### BGP FlowSpec: what bgpd holds, and what the dataplane drops (#730)

`show flowspec` lists every FlowSpec rule bgpd has received, from both
families, with its peer, its action, its components and a state: `received`,
`pending`, `enforced` or `refused`. FRR 10.7.1 receives and keeps every
component and action of RFC 8955/8956 (measured with ExaBGP announcing rules
of each kind), but its own installation is zebra's policy routing into the
Linux kernel, which does not carry this box's traffic (VPP does): every rule
reads "not installed in PBR" there, so that is NOT used and the box never says
"installed" on that evidence.

Enforcement is the box's own (stage 2). Off by default:

    flowspec interface vppwan0
    flowspec peer 10.0.0.2
    flowspec peer 10.0.0.2 maximum-rules 200
    flowspec maximum-rules 500

`flowspec maximum-rules` is the box's ceiling (1000 unless said) and
`flowspec peer <address> maximum-rules <n>` one peer's share of it, so a peer
that announces thousands does not use up what the others need. A peer without
one is held to the box's only. What counts is a rule that is enforced: one
refused for another reason takes no place. The first ones in bgpd's order are
enforced and the rest are refused by name, `more than 200 rules from 10.0.0.2`.
It bounds the dataplane and not bgpd's memory.

`show log kind flowspec` keeps what happened: a rule enforced (once the
dataplane read it back), refused, no longer confirmed, or removed, each with
the peer, the rule and the reason. More than 10 rules of one peer doing the
same thing in one pass are one event with the count: the record holds about
1500 events, and a session that flaps with 1000 rules would push out the rest.
A rule of a peer that is not accepted is not an event.

`prismash --watch-events` (the host's watcher, a tick every 10 s) reads
`/etc/prisma-routing/flowspec.json`, asks bgpd for its rules, and keeps ONE
ACL in VPP's ACL plugin (tag `prisma-flowspec`) equal to the rules of the
accepted peers: a deny entry per rule, the box's own addresses inside an
attacked prefix let through first, and a permit-everything entry per family
last (an ACL with no match is a deny). It is applied on the INPUT of each
listed interface through the binary API (`acl_add_replace`,
`acl_interface_set_acl_list`), which does not stop the workers. A withdrawal or
a lost session takes the entry out at the next tick; no entry at all takes the
ACL off the interface rather than leaving a permit-everything one on the path.

`enforced` is only said for a rule the watcher chose AND whose entries the
dataplane read back, on every listed interface; a rule chosen and not
confirmed is `pending`. Which side of the NAT: an input ACL runs when the frame
arrives, so on a WAN interface it sees a packet to the public pool BEFORE the
reverse translation (the attacked address is the destination) and on a LAN
interface a subscriber's packet BEFORE the translation (the private address is
the source). A rule written for what the upstream sees belongs on the WAN
interface, which is what this stage is for.

What the dataplane says, measured on VPP 26.06: drop; source and destination
prefix; protocol; source, destination or either port; ICMP type and code (the
ACL's port fields); one TCP flag bit. A component with more than one operand is
refused by name because FRR prints the RFC's AND and OR bits the same way
(`= 53 , = 80` is an OR, `>= 1024 , <= 2000` an AND) and the box does not
guess. The flow label is the classifier's; a rate and a marking are the
policer's and a redirect the input classifier's (below). A rule is never widened or narrowed to fit. A rule bgpd
itself cannot parse (an `!=` operand on a port, measured) makes FRR 10.7.1
reset the peer's session with an UPDATE error; that is bgpd's, and cannot be
avoided here.

**What the ACL plugin cannot say, the input classifier does (stage 3a).** A
drop rule with a packet length, a DSCP, a fragment kind or a RANGE of ports,
lengths, types or codes goes to a chain of classifier tables
(`classify_add_del_table`, `classify_add_del_session`,
`input_acl_set_interface`, still the binary API), on the same
interfaces, beside the ACL. Measured with real UDP: the classifier reads from
the start of the FRAME, so an IPv4 field is at 14 plus its place in the header
(DSCP at byte 15, length 16-17, flags and offset 20-21, protocol 23, source
26-29, destination 30-33, transport 34, TCP flags 47); a session is a
mask/value on those bytes, so a range is written as a cover of aligned blocks
(200 to 1500 is 12 sessions, at most two per bit of the field) and a port that
is "source or destination" doubles them; a rule that would take more than 64
sessions is refused by name, never approximated. Over the API a session key
carries the vectors the table skips (without them VPP answers `invalid value`
for any table that skips). A table's first all-zero vector is NOT part of what
the CLI shows, which is why the box builds the tables itself. Packets with a
VLAN tag are four bytes off and IPv4 options shift the transport header: only
untagged, option-free IPv4 is classified. `show flowspec` says `enforced` for these only when the sessions
were read back (`classify_session_dump`) on every listed interface. The lab
(`lab/flowspec.sh`) drops a 1200-byte datagram, DSCP 46 and a fragmented
datagram and passes the near misses (800 bytes, DSCP 40 and 0, unfragmented).

**IPv6 through the classifier (RFC 8956).** The same frame and another header:
traffic class and flow label at 14-17, payload length 18, next header 20, source
22-37, destination 38-53, transport 54. The packet length a rule names counts the
40 bytes of header, which the field does not. A port or a protocol may sit behind
a fragment header, so such a rule is written twice, once for each place, and the
one behind it asks for the first fragment where it names a port. **A packet with
any other extension header is not matched by a rule on a protocol, a port or an
ICMP type**: less than was asked, never more. A don't-fragment rule and a prefix
at an offset are refused by name, and so is a redirect of an IPv6 rule. The
IPv6 rules are a chain and a set of policers of their own (`fv<n>-...`, beside
the IPv4 `fs<n>-...`) on the interface's IPv6 table. `lab/flowspec-v6.sh` sends
packets built by hand, five of each, over a session with an ExaBGP peer.

**What a rule on a port means with no protocol.** RFC 8955 has a port, a TCP flag
and an ICMP field be false for a packet of any other protocol and for a later
fragment. The classifier compares bytes, so the box adds both to such a rule.

**What each rule matched, and one chain for all that a policer says
([#730](https://github.com/andrediashexa/hexarouting/issues/730)).** `show flowspec` prints under each enforced rule `matched <n>
packets, <n> bytes; dropped <n>`, since the rule was first enforced. The figures
come from the statistics segment, which is shared memory: no worker stops for
them. An ACL entry has its own counter there (`/acl/<n>/matches`, once
`acl_stats_intf_counters_enable` was sent) and so has a policer (`/net/policer/`),
and a classifier session has none. So a drop only the classifier can match
(length, DSCP, fragment, a range) is a policer that always drops, in the same
chain as the rates and the markings: it is counted, the order of RFC 8955 section
5.1 holds between them, and `traffic-steering` may share the interface with
them. The watcher adds up what it reads every 10 seconds, because the dataplane
starts from zero whenever an ACL or a policer is written again; what a rule
matched between the last reading and a rewrite in the same pass is lost.
`lab/flowspec.sh` sends 5 datagrams to a rule of each kind and finds 5 more.

**Redirect to a VRF.** A rule whose only action is `redirect VRF <rt>` sends its
traffic to be looked up in the VRF that says it receives it, FRR's own statement:

```
router bgp 65001 vrf red
 address-family ipv4 unicast
  rt redirect import 65001:100
```

What a VRF imports for its VPN (`rt vpn import`) is not taken as that: it says
whose routes the VRF takes, not that it wants an attack's traffic. No VRF, or two,
with the route target refuses the rule by name. It is the input classifier with
the action "look this packet up in that table", so it is one per interface with
`traffic-steering`, IPv4 only, and not counted: the dataplane keeps no figure for
it outside a CLI command. This box's own addresses go on as they were. A redirect
to an IP address, or with a rate or a marking beside it, is refused by name.

**Rate and marking, by a policer (stage 3b).** A rule whose only action is one
`rate` or one `mark` becomes a VPP policer (`policer_add`, 1R2C, in kbit/s) and
a classifier chain whose sessions name it, attached with
`policer_classify_set_interface`: a rate conforms to a transmit and exceeds to
a drop, with a burst of a tenth of a second and never under 3000 bytes (a
1000-byte burst at 8 kbit/s passed 2 of 5 datagrams of 400 bytes); a marking
transmits everything and marks it, at 40 Gbit/s so that it can never become a
limit by accident. Measured: in a table of the policer classifier the
session's `hit_next_index` IS the policer's index (an earlier spike used
policer 0, where that and an opaque index of 0 look the same), and the table
reads from the start of the FRAME exactly as the input ACL's does. The
first reading, from a CLI spike, had it reading from the IP header; a table
built that way through the API never hit, every packet being a miss
(`policer_index -1` in the trace of `ip4-policer-classify`). The policers are
named `fs<generation>-<n>` and read back BY NAME, because `policer_details`
carries no index; the swap is described below. A rule with `drop` beside a rate, or with a redirect or a
sample, is not one policer and is refused by name; a rate is 1 byte per second
to 12.5 GB/s and a DSCP 0 to 63.

Two rules that one packet matches are met in the order of RFC 8955 section 5.1
(the longer destination first, then the source, then the rule with the field
the other lacks) and the first decides. That order holds among policed rules;
a drop of the ACL's (what it can match: prefixes, ports, protocol) is enforced
before any of them, so a narrow rate or marking inside such a drop does not
rescue its traffic. A policer is shared by every listed
interface and by every worker.

**One rate for every worker (#759).** VPP's `ip4-policer-classify` meters with
no lock, and a worker whose clock is one period behind the last writer's fills
the bucket again (`policer.h`, an unsigned subtraction). The `bpa` plugin has a
node in its place, `bpa-ip4-police` and `bpa-ip6-police`: the same tables, the
same policers and counters, a lock for each policer, and a time that never goes
back. Measured with a rate of 1 Gb/s, packets of 512 bytes:

| Offered | Workers | VPP's node | The plugin's |
|---|---|---|---|
| 3 Gb/s | 2 | 2.50 Gb/s | 1.00 |
| 10 Gb/s | 2 | 9.07 Gb/s | 1.00 |

With 128-byte packets and all of them over the rate, one worker took 6.65
million a second against 6.18, and four took 14.3 against 9.5.
`lab/flowspec-rate.sh` holds 10 Mb/s and 1 Gb/s to 5 per cent on 1, 2 and 4
workers. `bpa_police_get` says which table an interface has, so an attachment
is read back, and `bpa_police_set` replaces one in a single message.

**Changing the rules (#744).** VPP answers `ok` to an attach on an interface
that already has a classifier table and changes nothing (`in_out_acl.c`,
`policer_classify.c`, v26.06). 0.162.6 trusted it: after a change the new rules
did nothing, the withdrawn ones went on and the screen said `enforced`. The old
chain now comes off before the new one goes on, so between two API messages
that interface enforces no classifier rule. Tables are deleted with a mask of
`match_n_vectors` vectors: without one VPP refuses the delete (-7) and the
table stays, 1 MB each. `enforced` also asks which table the interface uses
(`classify_table_by_interface`), and of the policer `bpa_police_get`: VPP's
`policer_classify_dump` measures a vector from its middle and MUST NOT be sent. None of these messages is `mp_safe`: each one
stops the workers for as long as it takes, which is short and not measured.

One interface has one input classifier. If `traffic-steering` holds it the rule
stays `pending` and says so. On a sub-interface, a tunnel or a loopback these
rules are refused: the bytes are not where the tables look. The ACL's rules are
not affected by either.

**This box's own addresses.** Until 0.162.6 a classifier rule had no protection
for the box's own addresses: a rule whose destination was one of them dropped
the box's BGP and management traffic, and a prefix that merely contained the
gateway dropped it too. A rule whose destination IS an address of the box is
now refused by name; an address merely inside the attacked prefix is let
through first, by a PERMIT session at the head of the classifier chain or by an
unmetered policer at the head of the policer chain. `lab/flowspec.sh` answers a
1400-byte ping to the box's own address in a prefix that a length rule drops.

**Who may say what about whom.** FRR 10.7.1 keeps any FlowSpec rule from any
peer it has the session with; its manual says the validation procedure "is not
available". The box asks the questions itself (`src/prismash/flowvalid.py`), of
bgpd's unicast table, for the peers `flowspec peer` accepts:

| Condition (RFC 8955 section 6, RFC 9117) | Refused with |
|---|---|
| the rule has a destination prefix | it has no destination prefix |
| its peer is the source of the best-match unicast route for that prefix, or its AS_PATH is empty (made inside this network) | the route to its destination is from `<who>`; or, no unicast route covers its destination |
| over eBGP, its left-most AS is that route's | its first AS is not the one of the route |
| no more specific unicast route comes from another neighbouring AS | `<prefix>`, inside its destination, is routed by AS `<n>` |

`flowspec peer <address> validation off` takes a peer at its word. It is for a
mitigation system in another AS, which has no route to what it protects; one
inside this network passes the second condition as it is. Two limits: bgpd's
JSON does not carry a FlowSpec path's ORIGINATOR_ID, so behind a route reflector
the reflector is the source compared; and an answer about a prefix is kept for
60 seconds, so a withdrawn route takes the rule's right with it that much later.

**One rule, two peers (#748).** bgpd prints the paths of a rule in one array and
its peers in another table, in the same order; that order is the join. When both
peers are accepted the action of bgpd's best path is the one enforced and the
other rule is refused naming it.

#### RSVP-TE (#739)

FRR 10.7.1 has no RSVP-TE (its `pathd` is segment routing, another protocol),
so `prisma-routing-rsvp` is the box's own, a service of its own like
`prisma-routing-leaks`. It speaks RFC 3209 to its neighbours over raw IP
protocol 46 and writes the kernel's MPLS table, which is the path stages 1-5
proved reaches VPP: the daemon never touches the dataplane.

| Role | What it writes in the kernel |
|---|---|
| head end | `ip route replace <prefix> encap mpls <label> via <next hop> dev <port> proto 210 metric 5`, for the tunnel's end and for each prefix steered into it |
| transit | `ip -f mpls route replace <in> as <out> via inet <next hop> dev <port>`; label 3 (implicit null, the tail's own request) is a pop and has no `as` |
| tail | nothing: it asks for implicit null, so the hop before it pops |

It is configured in the VTY, under `mpls traffic-eng`, and a commit writes
`/etc/prisma-routing/rsvp.json`, which the service reads again whenever it
changes:

```
mpls traffic-eng router-id 10.0.0.1
mpls traffic-eng tunnel to-tail destination 10.0.1.2
mpls traffic-eng tunnel to-tail path 10.0.0.2 10.0.1.2
mpls traffic-eng tunnel to-tail steer 10.8.8.8/32
mpls traffic-eng tunnel to-tail refresh 30
```

`path` is the explicit route, each address the next router on its link, ending
at the destination; `steer` is a prefix sent into the tunnel (any number of
them); `refresh` is the seconds between Paths, 30 when unsaid. `commit` refuses
a tunnel with no router-id, no destination, no path, or a path that ends
anywhere but the destination, so the statements may be typed in any order.
`show mpls traffic-eng tunnel` lists the LSPs this box is part of - at the
head, the transit or the tail - from the service's own state. The file the
service reads is:

```
{"router-id": "10.0.0.1",
 "label-base": 1000,
 "tunnels": [{"name": "to-tail", "destination": "10.0.1.2",
              "hops": ["10.0.0.2", "10.0.1.2"],
              "prefixes": ["10.8.8.8/32"], "refresh": 30}]}
```

`hops` is the explicit path, each the address of the next router on its link,
ending at the destination. A router with no tunnel is still a transit or a tail
for the ones other routers set up through it. What it holds is in
`/run/prisma-routing/rsvp.json`.

`lab/mpls-rsvp.sh` runs three copies of the daemon (the head on the VPP box, a
transit and a tail in namespaces) and nothing else that speaks RSVP: the Path
goes down, the Resv with the labels comes up, the head writes `encap mpls
1000`, a host pings through the LSP with VPP putting label 1000 on the wire and
the transit popping it (the capture at the tail reads plain IP), the soft state
survives four refreshes, and removing the tunnel from the configuration takes
the route, the transit's label and VPP's entry away with it (8 of its checks
go red without the tunnel).

**What it does not do**, so nobody reads more into it than is there: no CSPF
and no TE database (the path is the operator's), no bandwidth accounting (the
objects are carried, nothing is reserved), no fast reroute, no
make-before-break, no loose hop that is not adjacent, no IPv6, no integrity
object. **No Router Alert**: VPP's ip4-input drops any IPv4 packet with
options ("ip4 options present", measured: the first Path left the kernel's tap
and never reached the wire), so every message goes to the neighbour it is for
without one, and a peer that insists on Router Alert cannot be spoken to
through the dataplane. It was written against its own three-router lab and the
RFC, not against another vendor's router: that comparison is still to make.


#### IPv6 over labels (#737)

VPP pushes a label onto an IPv6 packet when the kernel's route says so and has an IPv6 next hop (`lab/mpls-ipv6-label.sh`). What does not exist yet is the other shape, 6PE and VPNv6 over an IPv4 core: Linux refuses an IPv4 next hop on an IPv6 route (`IPv6 does not support RTA_VIA attribute`), and the path the box uses (zebra, the kernel, linux_nl, VPP) goes through exactly that. FRR 10.7.1 also cannot originate an IPv6 labeled-unicast prefix: that family has no `redistribute`, and a `network` statement is stored and puts nothing in the table. Both are the reasons these are not offered as working features.

### A layer-2 segment over VXLAN (#758)

A segment carries Ethernet frames between places joined by an IP network: the
hosts at each end are on one LAN. It is stage 1 of
[#746](https://github.com/andrediashexa/hexarouting/issues/746): the far ends
are typed by hand, and no protocol runs. It is off until a segment is written.

```
segment office vni 100
segment office source 10.0.0.1
segment office remote 10.0.0.2
segment office remote 10.0.0.3
segment office interface enp2s0.7
```

| Statement | What it is |
|---|---|
| `vni <1-16777214>` | the number both ends share; one segment has it |
| `source <address>` | the address of this box the tunnels leave from |
| `remote <address>` | a far end, IPv4 or IPv6 like the source; 64 at most |
| `interface <name>` | a port: a whole card, or a VLAN sub-interface; 32 at most |
| `mac-limit <1-65536>` | the MAC addresses it learns, 4096 when unsaid |

A box has 256 segments at most. A VLAN port gives its tag up on the way in and
takes it on the way out, so each end may use a VLAN of its own for the same
segment. A MAC address nobody has spoken from for 5 minutes is forgotten.

**What a commit refuses**, by the segment's name: no `vni`, one `vni` or one
port in two segments, a `remote` with no `source` or of the other family, and a
port that has an address, a VRF, DHCP, a side of the CGNAT or a bundle over it.
A port is bridged or it is routed. It has no Linux end, so FRR does not see it.

**What it does not do.** VXLAN DOES NOT ENCRYPT: over a network that is not
yours, put it inside IPsec or WireGuard. What crosses a segment is not
translated by the CGNAT. A frame that came from one far end is never sent to
another, so every far end MUST list every other one (a full mesh). There is no
spanning tree: two boxes that join the same LAN to the same segment are a loop.

**The network underneath MUST carry 50 bytes more than the segment** (70 over
IPv6). A commit warns when it does not: the frames still arrive, as fragments,
at twice the packets.

`show segment` lists each port and far end with its packets, and says `NOT IN
THE DATAPLANE` for what is configured and was not read there. It does not say
that a far end answers: nothing in VXLAN tells. `show segment <name> mac` lists
the MAC addresses heard and what each is behind.

That list is VPP's `l2_fib_table_dump`, which walks the whole table. VPP held
every worker for it: 4.6 ms with no MAC and 25 ms with 16384, measured on 26.06
at 2.4 GHz. The `bpa` plugin marks it as safe to run beside the workers, as
VPP's own ageing scan does, and `lab/vxlan.sh` reads in VPP's event log that no
worker stops.

`lab/vxlan.sh` runs it against VXLAN endpoints of Linux: two segments on two
VLANs of one card, two far ends, a broadcast that arrives once and only in its
segment, a far end that does not reach the other through the box, a 1500-byte
packet, IPv6 underneath, a far end taken away and put back, and a dataplane
that starts again, and the API's two calls over gRPC. 12 of its checks go red
without a segment. **Not measured**:
another vendor's endpoint, and the throughput of a segment.

### Addresses

```
interface GigabitEthernet0/12/0
  ipv4 address 200.150.0.1/24
  ipv4 address 200.150.1.1/24
  ipv6 address 2001:db8::1/64
  exit
```

Repeatable, with `no ipv4 address <prefix>` removing one. Over
`sw_interface_add_del_address`, which carries **one prefix field for both
families** and infers the family from the value. So the VTY checks that the
keyword and the prefix agree:

```
error: '10.0.0.1/24' is not an IPv6 prefix
```

Without that check the dataplane would take `ipv6 address 10.0.0.1/24` and
quietly configure something nobody wrote.

Three details that are decisions, not accidents:

* **Removals are applied before additions.** An operator replacing
  `10.0.0.1/24` with `10.0.0.2/24` expects one address at the end, not both for
  the moment in between.
* **The delta compares sets**, so adding an address does not re-apply the
  others. Re-applying is not free — it removes and re-adds — and on the
  interface carrying the session that is a disconnection nobody asked for.
* Removing one address **must not** take the others. `del_all` is one field
  away from the one being set, and "remove this address" turning into "remove
  every address" would drop the adjacency and the management path together.
  The lab adds two, removes one, and asserts the other two survived.

### Sub-interfaces and VLANs

```
interface GigabitEthernet0/12/0.100
  vlan 100
  ipv4 address 100.64.0.1/22
  exit

interface GigabitEthernet0/12/0.200
  vlan 200 inner 10
  exit
```

`no interface <name>.<n>` removes one, and takes what was on it — an address
left behind would describe a port that does not exist.

**The suffix must equal the outer tag.** VPP names a sub-interface after its
`sub_id`, so accepting `Gi0/12/0.7` with `vlan 100` would produce a box calling
it `Gi0/12/0.100` while the configuration called it `.7` — and the running
configuration is read from the box. The two names have to be the same name.

Sub-interfaces are created **before** anything can be put on them and destroyed
**after** everything has been taken off, which is why they are their own part
of the delta rather than another dictionary keyed by interface name.

The interface-existence check from
[#105](https://github.com/andrediashexa/hexarouting/issues/105) had to learn
about them: a sub-interface the configuration **creates** is not one the box is
missing, and without that the check refused the very commit that would have
brought it into existence. A sub-interface whose *parent* is absent is a
different error and says so.

#### A parent that is shut down

**VPP will not bring a sub-interface administratively up while its parent is
down.** Its own CLI says so — `set interface state: super-interface pg0 must be
up` — and over the binary API the same refusal arrives as
`VNET_API_ERROR_UNSPECIFIED`, which is what reached an operator as *"the
dataplane refused it: unspecified error"*
([#407](https://github.com/andrediashexa/hexarouting/issues/407)).

That refusal used to fail the whole commit, and **failing does not change what
the configuration wants**: the sub-interface had no `shutdown`, so it was
wanted up, so the next commit carried it again and failed too. Measured on a
box in service: an `ipv4 address` on a different card could not be committed at
all, because a VLAN sub-interface of a second, shut-down card was in the
candidate. A box that cannot commit is the worst thing this product can be, and
[#400](https://github.com/andrediashexa/hexarouting/issues/400) is the same
sentence from the VTY's side.

Three things now:

* **The parent's `no shutdown` is applied before the child's**, so a commit
  that brings both up works in one pass.
* **A child whose parent will still be down is not attempted**, and the box
  says so rather than failing:

  ```
  warning: interface pg1.300: left shut down
      the dataplane will not bring a sub-interface up while its parent is down,
      and pg1 is shut down; 'no shutdown' on pg1 brings both up
  ```

* **Its being down is not written into the configuration.** A `shutdown` nobody
  typed would say the interface is *meant* to be down, and the candidate an
  operator loads is read back from the box — so bringing the parent up later
  would leave the child behind, for a reason nothing on the screen explains.
  `device_admin_down()` leaves a child out while its parent is down;
  `device_admin_down_raw()` is the unfiltered reading, and the apply uses it,
  because a set neither configuration holds cannot come out of the delta of
  them.

**Measured, and it is what decides the shape above:** a sub-interface does
**not** follow its parent up. With the child down and the parent brought up,
the child stays down — so the configuration saying "up" is the only thing that
will ever bring it up. It does not follow the parent *down* either: the child
reads `up` in `show interface` while the parent is down, forwarding nothing.

`lab/subif.sh` drives the whole sequence on a real dataplane: a sub-interface
created under a shut-down parent, a commit about a different interface that has
to succeed, and the parent's `no shutdown` bringing the child up with it.

**A QinQ sub-interface also matches frames carrying more than two tags**, and
the VTY says so every time it creates one:

```
warning: pg0.700 also matches anything carrying more tags
    it is outer 700 inner 900, and VPP's ethernet input reads three or more
    tags as two, so a QinQ sub-interface on this box cannot be made to refuse
    them (#136)
```

Two separate reasons, and only one of them was known when
[#136](https://github.com/andrediashexa/hexarouting/issues/136) was filed.

`create_subif` takes `sub_if_flags`, which VPP declares as an `enum` although
every member is a bit, and `vat2` generates a parser for an `enum` that
compares **one** name whole. Anything else is a null-pointer dereference:
`20`, `0`, `null` and `["A","B"]` all segfault it, while `"A|B"` and `"A,B"`
exit 0 having sent nothing. A type declared `enumflags` instead — `tunnel_flags`,
say — generates a loop over a JSON array and ORs the members, so the multi-bit
value **is** expressible in vat2's JSON and these two types are simply declared
with the wrong keyword upstream. `SUB_IF_API_FLAG_TWO_TAGS` therefore goes
without `SUB_IF_API_FLAG_EXACT_MATCH`.

Sending it would change nothing an operator could see. Measured on
`vpp 26.06-release` with the packet generator: a three-tag frame lands on a
QinQ sub-interface created by the VPP CLI **with** `exact-match` exactly as it
lands on one created without. `eth_input_tag_lookup()` in
`vnet/ethernet/node.c` — the path a sub-interface on a real port takes — reads
"three or more tags" as two and never asks for `SUBINT_CONFIG_MATCH_3_TAG`.
The flag is honoured on a *single*-tag sub-interface, where `dot1q 60
exact-match` does drop a two-tag frame that `dot1q 50` accepts; the VTY needs
nothing there, because `create_vlan_subif` takes no flags and VPP already
makes that sub-interface exact-matching.

`lab/subif.sh` asserts the over-match rather than describing it, so a VPP that
ever stops taking the three-tag frame fails the lab and the warning comes out.

**The client refuses what it cannot say.** `vppapi.py` checks the shape of
these flag fields before starting `vat2`, and reports a `vat2` that died or
refused as `cannot-send` — "the dataplane never saw it" — rather than as
`not-running`, which used to send the operator to restart a dataplane that was
answering perfectly.

### An interface in a VRF

```
interface GigabitEthernet0/12/0
  vrf 7
  ipv4 address 10.7.0.1/24
  exit
```

Numeric, the same way a pool's `vrf` is numeric. Two ways to name the same
table would be two things to keep in step, and they would disagree. Table 0 is
the default and needs no statement, so it is not written for every port on
every box.

Pools have carried a VRF since v0.18.0 and there was no way to put an
**interface** in one, so the feature was half-built: the pool named a table
nothing could be bound to
([#132](https://github.com/andrediashexa/hexarouting/issues/132)).

**VPP refuses to move an interface that still holds addresses** — `retval
-114`. It does not silently clear them, which is what this issue was written
expecting; the behaviour was measured rather than assumed, and the assumption
was wrong. The practical consequence is the same either way: the move is
**remove, move, re-add**, as one operation.

So an interface whose VRF changes is taken out of the ordinary address delta
and has its addresses applied once, inside the move. Treating it as two
independent deltas produces the refusal; doing the move first and the
addresses second produces a port that is briefly in the new table with nothing
on it.

The lab asserts the address is in that table and **not** in the default one,
then moves the interface to a second VRF and asserts the address followed and
left the first. That second pair is what catches a commit that moves the
interface and leaves its addresses behind — which reports success and produces
a port in the right table with nothing on it.

### A VRF's Linux device

```
vrf red table 10
interface GigabitEthernet0/12/0
  vrf 10
  ipv4 address 10.10.0.1/24
  exit
```

`vrf <name> table <id>` makes the Linux VRF device `red` on table 10, the
number the interface's `vrf 10` puts it in, and puts the interface's Linux end
(its linux_cp TAP, or its `linux-name`) in it. That device is what FRR calls
the VRF: `router bgp 65000 vrf red`, `vrf red` with its static routes, and
`show vrf` all find the table through it, so after the commit they work with
no step on the host
([#540](https://github.com/andrediashexa/hexarouting/issues/540)).

Before #540 a tenant VRF had a table in VPP and no device in Linux: FRR's
`router bgp 65000 vrf red` stayed inactive, and `lab/policy-c.sh` made `red`
and `svc` by hand with `ip link add red type vrf table 10`. It does not any
more; it commits the statement and asserts what the host holds.

It is told from FRR's `vrf red` block by its `table`: FRR has no `vrf <name>
table`, so the words cannot be one of FRR's statements, and `vrf red` alone is
still FRR's block, handed to FRR as before.

| Done | On the host | In VPP |
|---|---|---|
| `vrf red table 10` | `ip link add red type vrf table 10`, then up | nothing: the table is the interfaces' `vrf 10` |
| an interface's `vrf 10` | its Linux end `master red`, while its addresses are off | the interface into table 10, as before |
| an interface's `no vrf` | its Linux end `nomaster`, while its addresses are off | the interface back to table 0 |
| `no vrf red table` | its members taken out first, each with its addresses off, then `ip link del red` once zebra has let go of it | nothing |
| `vrf red table 11` over 10 | `red` removed as above and made again, before any interface moves into it: a device's table is fixed when it is made | nothing |

**Through the host's doors, not a shell.** From the management container the
same `ip link` would act on the container's own interfaces, so each of these
is a door of `src/prismash/doors.py`, with its words checked. A name does not
say what a device is - `ip link del dev eth0 type vrf` deletes eth0, measured
on Debian's 6.1, the `type` is not a filter - so the daemon asks the host
before it opens the door: only a VRF is removed, a member is taken out only of
a VRF, and nothing goes into or out of `prisma-bp` or out of a bridge.

**The box's own VRF is not one of these.** `prisma-*` names are refused
(`prisma-bp` is the containers' backplane, #447), `show running-config` does
not list them, and a table one of them holds - `prisma-bp`'s 128 - is refused
at `commit check`, read off the host rather than assumed. The kernel's own
tables, 253 to 255, and the name `default` are refused too.

**Read back, not remembered.** `show running-config` lists the VRF devices the
host has, so a device made by hand appears there, and a `--load` or a
`rollback` to a configuration without it removes it. The members are converged on every
commit that has a VRF device, from what the host says: a dataplane restart
makes every TAP anew, and the next commit puts each back in its VRF.

**At boot.** `prisma-routing.service` runs `prismash --load` after the
containers and FRR, so FRR starts with `router bgp 65000 vrf red` and no `red`;
the load makes the device and FRR activates the VRF when it appears.
`lab/policy-c.sh` measures exactly that: it removes `red` and `svc` from the
host, loads the saved file, and asserts the devices, their members, red's BGP
session and a packet across the leak come back.

### Management in a VRF of its own

```
vrf mgmt table 100
interface enp1s0
  vrf 100
  exit
vrf mgmt
 ip route 0.0.0.0/0 192.0.2.1
 ip route 198.51.100.0/24 192.0.2.1
 ipv6 route ::/0 2001:db8:6::1
 exit
router static
 0.0.0.0/0 next-hop 203.0.113.254
 exit
system
 management
  vrf mgmt
  exit
 exit
```

The management card goes into a VRF like any other interface (the device and
the `vrf 100` above), and its routes with it, in FRR's `vrf mgmt` block: both
families' defaults and any other network the box is managed from, such as
the NOC's 198.51.100.0/24 here. `router static` is the main table only (FRR's
top-level `ip route`); a VRF's static routes are written in its `vrf <name>`
block, closed by `exit` or FRR's `exit-vrf`. The main table's default is then
free for the subscribers' - the upstream at 203.0.113.254 here - while SSH,
the API and SNMP stay on the management addresses, 192.0.2.10 and
2001:db8:6::10, behind the management gateways
([#580](https://github.com/andrediashexa/hexarouting/issues/580)).

`system` > `management` > `vrf mgmt` is what makes the box's own services
follow it. Without it the card is in the VRF and the box is not reachable on
it: `lab/mgmt-vrf.sh off` is that configuration.

**What arrives.** sshd, the API's socket and snmpd listen in the main table.
Five kernel settings, set at the commit and at every boot:

| Setting | Why |
|---|---|
| `net.ipv4.tcp_l3mdev_accept`, `udp_l3mdev_accept` = 1 | a main-table listener answers a connection that arrives on a VRF, IPv4 and IPv6; a TCP reply follows its connection's VRF |
| `net.ipv4.ip_nonlocal_bind`, `net.ipv6.ip_nonlocal_bind` = 1 | a listener that NAMES the management address can bind it. Once the card is in the VRF its address is local in the VRF's table, not the main one, and `bind()` answers EADDRNOTAVAIL: measured on Debian's 6.1, snmpd 5.9.3 on `snmp listen-address 192.0.2.10 2001:db8:6::10` exited with "Error opening specified endpoint", and sshd with a ListenAddress the same. The API's socket says `FreeBind=yes` already |
| `net.ipv6.conf.all.keep_addr_on_down` = 1 | the card's IPv6 address survives its move into the VRF. Enslaving a device cycles it, and IPv6 drops its addresses on the way down: measured, the IPv4 address (192.0.2.10/24 here) stayed and the IPv6 address was gone, while the dataplane still had it. Only ever turned on: the move back out is the same cycle |

Listening in the main table was chosen over binding each service into the
VRF: no unit changes, and a service started before the commit answers after
it - `lab/mgmt-vrf.sh` keeps a TCP session open across the commit that moves
the card and asks it again after. The cost is that a main-table listener also
answers on a tenant's VRF device, if a tenant VRF has a Linux end that can
reach the box's address.

**What leaves.** Two policy rules for what the box itself originates (`iif
lo`), below the backplane's l3mdev rule (1000) and above main's (32766):

| pref | rule | why |
|---|---|---|
| 31000 | `iif lo lookup main suppress_prefixlength 0` | the main table without its default: a peer or a collector the main table has a specific route to is still reached by it |
| 31001 | `iif lo lookup 100` | everything else by management's routes |

The same pair for IPv6. Every socket the host, FRR and the containers that
share its network open goes through them, so each service is decided by where
its far end is, with no setting of its own. `lab/mgmt-vrf.sh` asserts the ones
marked:

| Traffic | Follows | Note |
|---|---|---|
| DNS (`dns server`) | management, unless main has a specific route to the server | asserted |
| NTP | likewise | the host's |
| `system upgrade`'s downloads | likewise | `download_to()`, asserted over IPv4 and IPv6 |
| prisma-web and the API | management | it connects in; the reply follows the connection; asserted |
| SNMP queries and traps | management | snmpd is the host's; a query over each family and snmpd's coldStart asserted |
| `system logging` (the events watcher) | management, unless main has the route; a destination with `vrf mgmt` is sent through the VRF whatever main has | the watcher's own pass, UDP over IPv4, TCP over IPv6 and a `vrf mgmt source-address` one, asserted |
| the log container's syslog and IPFIX over TCP | management, unless main has a specific route to the collector | `network_mode: host`; a collector on a subscriber-side network is reached by its route in main |
| IPFIX over UDP sent by the dataplane | **the main table** | VPP builds those packets and sends them through its FIB 0; it never sees the host's rules. A collector behind management needs a specific route in main, or the TCP export |
| RADIUS | as its socket: the host's, so management unless main has the route | |

**In the dataplane too.** An interface's `vrf <id>` now moves its IPv6 with
its IPv4 (#580). Before, only IPv4 moved, so an interface in a VRF kept its
IPv6 in table 0 - the subscribers' - which forwarded to management's IPv6
subnet, and the VRF's IPv6 routes went to a table no interface was in.

**And it answers neighbour solicitations there (#594).** VPP 26.06 moves an
interface whose IPv6 is enabled - and a paired interface's always is, by the
TAP's link-local that linux_cp mirrors - without moving its Accept on the
solicited-node, all-nodes, all-routers and MLDv2 groups: they stayed in the
old table, and the new one dropped every multicast solicitation for the
interface's own addresses ("Multicast RPF check failed" in `show errors`).
A neighbour that still had the box's address kept reaching it by unicast; one
whose entry had gone - the move cycles the card, and a router's entry goes
with the link - could not learn it again until the box solicited it first,
which in `lab/mgmt-vrf.sh` took from 0 s to over 30 s right after `system
management vrf`. The plugin now moves those four paths with the interface on
every IPv6 table move, whatever made it - management, a tenant VRF (#540),
`--load`, `vppctl` - so a neighbour that asks afresh is answered at once:
measured, the first solicitation, in every phase of that lab and for a tenant
card. IPv4 never had it: ARP is a broadcast, not a multicast group.
`vppctl show ip6 mfib table <id> ff02::1:ff00:0/104` lists the interface as
`Accept` in the table it is in.

**And zebra keeps up with it (#595).** A card used to change Linux VRF with
its addresses on - after they came back, or when the kernel took it out of a
VRF device being deleted - and zebra, which hears links and routes on two
sockets and processes its RIB later still, could lose track of the prefix
route that crossed with it. Measured with zebra's debug on, in 2 runs of
about 51 of `lab/mgmt-vrf.sh` with many labs at once: the expired `commit
confirmed` deleted `mgmt` with the card in it; zebra kept a kernel route for
2001:db8:200::/64 in table 100 with its next hop in a VRF that no longer
existed (`vrf Unknown` in `show ipv6 route vrf mgmt`), and the VRF was
disabled while that route's node was queued. FRR 10.7.1 then leaves the node
marked queued for good, and keeps table 100's nodes for the next VRF on that
table: the next move's connected route and static default on that prefix were
never processed, so table 100 had no IPv6 default until zebra restarted. So
every change of an interface's VRF is now, in order: the VRF's device made
if it is new; the addresses off; zebra seen to have dropped them (`show
interface <linux end> json`, and each prefix in the VRF zebra holds it in);
the Linux end moved; zebra seen to hold it in its new VRF; the dataplane's
table; the addresses back. A VRF device is removed only after its members
are out and zebra lists none of their routes in it and nothing of it in the
FIB. Each wait is bounded by 10 s (`PRISMA_VRF_SETTLE_S`); past it the commit
goes on, prints a warning and records a `vrf-settle` event with what zebra
still held, for `show log`. Management and a tenant VRF (#540) take the same
path, and IPv4 the same waits as IPv6.

**When it is applied.** At commit, through the host's doors
(`doors.management_argvs()`: the old rules removed, the settings, the new
rules; a rule already absent is not a failure, one that cannot be added fails
the commit and is named), BEFORE any interface moves between tables. The name
and the table go to `tune.env`, and `apply-tuning` puts the same set in at
every boot, before the dataplane, snmpd, sshd and the API's socket start and
before the VRF device exists - a rule names a table, not a device. So snmpd
binds the management address at boot before any interface has it, which is what #591
had to retry around; the retry after the interfaces stays, and with management
in a VRF it is not needed. `prismash --load` puts the set in again, for a boot
whose tuner did not run.

`commit check` refuses `vrf <name>` naming a VRF this configuration does not
make, and - in a commit that sets it - a VRF no interface is in: zebra gives a
VRF's table an unreachable default, so the box's own traffic would go nowhere.

**The way back follows it.** At boot `--load` puts the management default into
Linux before anything else (#332). With management in a VRF that route goes
into the VRF's table, and again once the apply has put the card in the VRF:
enslaving the pair flushes every route through it, that one included. Into
main at metric 0 it would have beaten FRR's default (metric 20) and taken the
subscribers to the management gateway.

**A management card the dataplane does not own (#613).** On a virtual
machine the management card is usually a virtio NIC Linux keeps beside the
cards DPDK claims (`ens18`, addressed by the installer's
`/etc/network/interfaces.d/prisma-routing`). It goes into the VRF the same
way, with `interface ens18` / `vrf 100`, and the box moves its Linux device
alone - the dataplane has no table to move for it:

1. its default routes in the table it leaves - ifupdown's `gateway` (proto
   boot) or dhclient's (proto dhcp), never a routing daemon's or a router
   advertisement's - and its permanent global addresses, both families, are
   taken off;
2. zebra is seen to have dropped them, the device is enslaved to the VRF
   device, zebra is seen to hold it in the VRF (the #595 waits above);
3. the addresses go back, and the defaults go into the VRF's table: the way
   back, as `--load` puts a paired card's there.

Taking it out (`vrf 0`, or a `commit confirmed` that expires) is the same in
reverse: the defaults go back into the main table and the box answers SSH
there again. The VRF membership is read back off the VRF device the card is
in, so `show running-config` has the `vrf 100` and the next commit does not
move it. That makes any Linux interface put into a tenant VRF by hand part of
the configuration, as a hand-made VRF device is: a `rollback` to a revision
without it takes it out (`lab/api-grpc.sh`'s dummy in `red` was one, and is
now put there through the VTY). Without this the commit passed `commit check` and failed at apply
("interface ens18: the dataplane does not have it"), and with management left
in the main table ifupdown's default - a kernel route, distance 0 in zebra -
beat every `router static` default: measured on 0.155.17, zebra kept `S
0.0.0.0/0` unselected and the dataplane's FIB 0 default was `dpo-drop`.

Such an interface takes `vrf` and nothing else: an address, an MTU, a
description or a routing block on it are the dataplane's to apply, and
`commit check` refuses them ("Linux's, so 'vrf' alone applies"); its
addresses stay in `/etc/network/interfaces.d`. The check also refuses a `vrf`
on a name neither the dataplane nor Linux has, and a Linux-only interface's
`vrf` on a table no `vrf <name> table <id>` makes. At boot a Linux-only
interface with only `vrf` is not a missing card (#575): it is applied, not
left out pending.

**Seeing it.** `show system management` (and GetSystem's `management`):

```
configured:
  management VRF       mgmt, table 100
in effect:
  the box's own        by table 100, after main without its default
  listeners            answer on a VRF, and may bind its addresses
  IPv6 addresses       kept when a card moves between VRFs
  interfaces in it     enp1s0
```

**A commit that breaks reachability.** Use `commit confirmed 10`. If the
session that typed it cannot reach the box any more, nobody confirms, and the
rollback takes the VRF move, the rules and the settings back out with it -
`lab/mgmt-vrf.sh` lets one expire and asserts SSH, the API and SNMP on both
families on the main table afterwards. The revert treats an snmpd that cannot
bind as a boot does (#591), a warning tried again after the interfaces: it
used to stop the revert there, before the card left the VRF - measured with
the card moved without `system management`, whose snmpd cannot bind. Taking management out of the VRF ends
the SSH sessions opened through it; the box answers new ones on the main
table.

**What the lab proves.** `lab/mgmt-vrf.sh`, against VPP, FRR, a real sshd and
snmpd and the API's socket as `api-configure` writes it, on IPv4 and IPv6,
after: a `commit confirmed` that expires and one that is confirmed; another
commit; `system dataplane restart` as prisma-hot-card does it (the tuner, the
cards claimed again, the way back, `--load`); the containers restarted behind
the VTY (`--reapply`); a boot (no VRF device, no rules, the tuner, the host's
services started before the load, `--load`); a boot whose tuner did not
run; and a tenant VRF moved, taken away by a `commit confirmed` and given
back, its routes of both families in its table again. `lab/mgmt-vrf.sh
loaded` runs it all with zebra's RIB queue held a second (`zebra
work-queue 1000`) and every core busy, the shape of the runs that lost the
IPv6 default (#595); `unsettled` is the same with the box not waiting for
zebra, and is red. `lab/mgmt-vrf.sh linux` has the management card a plain
Linux interface the dataplane never gets (#613): the trap before as a
control (zebra's kernel default, FIB 0's default `dpo-drop`); the commit
refusing a name neither side has and an MTU on the Linux card; a `commit
confirmed` that expires - the card out, ifupdown's defaults back in main,
SSH, the API and SNMP on the main table - and one confirmed with a session
open across it; another commit, which does not move it; and a boot with
ifupdown's state and `--load`. In each the main table's default is the
upstream's, selected by zebra and forwarded by FIB 0, and the way back is in
table 100. Not proven there: a reboot of a real box, systemd's own ordering of the
units, and a card whose MAC changes, which a real one does not.

### What the lab asserts, and why the second one is the point

```
pg0.100 rx: 0 -> 1     [ ok ] the tagged frame landed on the sub-interface
pg0.100 rx: 1 -> 1     [ ok ] a frame with a different tag did NOT land on it
```

Frames are injected at `ethernet-input`, not `ip4-input`, because the whole
question is whether the L2 tag steers the frame onto the right sub-interface
and injecting at L3 skips exactly that. Without the second assertion, a
sub-interface that swallowed every frame regardless of tag would pass
everything else in the lab.

### A box with no FRR could not configure an interface

Writing that lab found it. Entering an interface block stages `interface
<name>` as an FRR stanza, so **every** commit touching an interface triggered
routing validation — and on a box where FRR is not running, that failed and
rolled back the whole commit, CGNAT half included
([#137](https://github.com/andrediashexa/hexarouting/issues/137)).

`Frr.available()` existed, said *"A box may run CGNAT with no routing"* in its
own docstring, and was never called.

No lab caught it because **every lab that drives `prismash` also starts FRR**.
The product's own supported configuration — CGNAT without routing — was not one
any test ran. `lab/subif.sh` does not need FRR, so it did not start it, and the
defect surfaced immediately.

`real_routing()` now tells apart the statements an operator wrote from the
interface stanzas the VTY stages itself, and the check path and the apply path
share it so they cannot drift.

## LACP bundles (#455)

`interface ae<n>` is a bundle, created by being named like a loopback, with
`member <port>`, `lacp mode active|passive`, `lacp rate fast|slow` and
`load-balance l2|l23|l34` (defaults active, slow, l34) in its block. The model
is `Config.bundles`, and `config.bundle_statement()` is its one reader for
the file and the prompt. On the dataplane it is a bond in LACP mode
(`bond_create2`), at the instance the name carries, **renamed to `ae<n>`**
(`sw_interface_set_interface_name`) so the configuration, `show interface`
and the linux_cp pair FRR routes over all say one name - VPP's own
`BondEthernet<n>` would need a translation for one kind of interface
everywhere else. Members join with `bond_add_member`, carrying the mode
(`is_passive`) and the rate (`is_long_timeout`), which is why a change to
either rebuilds the bundle, and so does the hash, fixed at creation. A new
bond starts down and is brought up in the same commit. It is read back with
`sw_bond_interface_dump` and `sw_member_interface_dump`; a bond with any other
name is not this configuration's and is left alone. `commit check` refuses a
member the box does not have, a port in two bundles, and a member with
configuration of its own. `show lacp` is the dataplane's `show lacp details`.

Measured in `lab/lacp.sh`, configured through the VTY against a Linux
802.3ad bond in a peer namespace: both members reach collecting-distributing
on both ends, traffic crosses, and still crosses with one member cut; the
running configuration reads the bundle back. The off run puts the address on
one port with no bundle, and five checks go red.

## Tunnels: GRE, IPIP, WireGuard and IPsec (#626, #627, #628)

```
interface tun0
  tunnel mode gre
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel underlay vrf 10
  ipv4 address 10.255.0.1/30
  ipv6 address 2001:db8:ff::1/64
  mtu 1400
  tcp-mss 1300
  exit
```

`interface tun<n>` (tun0 to tun1023) is a tunnel, created by being named the
way a loopback (`loop<n>`) and a bundle (`ae<n>`) are, and removed with
`no interface tun<n>`. What makes it a tunnel and not something else is its
`tunnel` statements, which only a `tun<n>` block takes:

| Statement | What it is | Default |
|---|---|---|
| `tunnel mode gre\|ipip\|wireguard\|ipsec` | the encapsulation: GRE (RFC 2784), IP in IP (RFC 2003), WireGuard or IPsec (below) | none: a tunnel with no mode is refused at `commit check` |
| `tunnel source <address>\|<interface>` | this box's end, the outer packets' source; an interface's name follows whatever address it holds (*A branch's WAN*, below) | none, required |
| `tunnel destination <address>` | the far end | none, required, of the source's family |
| `tunnel underlay vrf <id>` | the table the **outer** packets are routed in (VPP's `outer-table-id`) | 0, the default table, written as no statement |

Everything else in the block is any interface's statement and means what it
means on a port: `ipv4 address`, `ipv6 address`, `vrf <id>` - the table the
tunnel's own addresses, and so the **overlay**, are in - `mtu`, `shutdown`,
`description`, `urpf`, and FRR's `ip ospf ...`. The new `tcp-mss <n>`
(536-9000) is any interface's too: the MSS of a TCP handshake crossing the
interface is lowered to `n` both ways, IPv6's to `n - 20`, through VPP's
`mss_clamp` plugin.

**Why the kind is a statement and not the name.** WireGuard (#627) and IPsec
(#628) are further tunnel modes of the same object: an IPsec tunnel is, in
VPP, an IPIP tunnel with SAs protecting it, and every other statement - the
addresses, the overlay VRF, the MTU, the clamp, the routing protocols - is
the same for all of them. One object with a mode keeps `tun<n>` one
interface in the configuration, `show interface`, SNMP and the API whatever
it carries. VPP's own names (`ipip0`, `gre0`) would be two kinds of name for
one kind of thing, so the tunnel is renamed `tun<n>`, as a bundle is renamed
`ae<n>`; it is created at the instance its name carries (`tun3` is `gre3`
before the rename). `tun1023` is the last one because linux_cp names the
dataplane end of a TUN pair from `tun4096` up (measured: the first pair on
VPP 26.06 was `tun4096`), and `_is_lcp_tap` reads those as a pair's inside
the way it reads `tap4096`.

**Two tunnels of one mode with the same ends and table are one tunnel** to
the dataplane, which refuses the second with -79 ("exists"): measured, tun1
made GRE on the GRE tun0's ends failed its commit that way. `commit check`
refuses it first (`config.tunnel_twins`); a GRE and an IPIP tunnel between
the same two addresses coexist, and the lab runs exactly that.

**Why the underlay table is numeric.** It is the number an interface's `vrf`
takes and the number VPP keys the FIB by; `vrf <name> table <id>` names the
same table for FRR. The WAN interface is put in it with its own `vrf <id>`.

**What the commit does**, in order: the underlay table is made if it is not
there (`ipip_add_tunnel` with `table_id 77` and no table 77 answered -3, and
made nothing), the tunnel is created (`ipip_add_tunnel` or
`gre_tunnel_add_del`, P2P, no flags), renamed, brought up, paired into Linux,
and only then addressed - an address configured before `lcp create` never
reached Linux (measured for #625). The pair is a **TUN**: linux_cp refuses a
tunnel a TAP with -73, and `Shell.lcp_host_type()` is the one place that
chooses. Like a loopback's, a tunnel's pair is made under its own name
whether or not the block says `linux-name`, because a tunnel is there to
carry the routing protocols, and they run in Linux.

**A change of mode, ends or underlay table rebuilds it.** Neither message
can change any of the four in place. `Config.delta_to` deletes the tunnel
and creates it again, and takes the delta from a running configuration that
never had anything on it - so its addresses, its pair, its MTU, its clamp and
its overlay VRF come back in the same commit. Deleting a tunnel takes its
pair with it (measured: the TUN device leaves Linux and `show lcp` with it).

**What `commit check` asks.** A tunnel with no mode, no source or no
destination, ends of two families, or one address as both ends is refused
(`config.tunnel_error`). A source that no interface in the underlay table
holds is a warning, not a refusal - the dataplane creates the tunnel and
sends from that address, and nothing that comes back reaches it:

```
warning: interface tun0: its source is not held here
    no interface in table 0 holds 192.0.2.1; the dataplane sends from it
    anyway, and what the far end answers reaches nothing
```

### An unencrypted tunnel is said to be one

docs/sdwan.md section 4: GRE and IPIP MAY be offered without encryption, and
the screen MUST say so. `?` says it where the mode is chosen (`gre  GRE (RFC
2784), NOT encrypted`), `show interface` under its table (`tun0: tunnel, gre,
NOT ENCRYPTED; 'show tunnel' says more`), `show interface tun0` on its
`tunnel` row, and `show tunnel` - a screen of its own:

```
  tun0  gre, NOT ENCRYPTED
    source        192.0.2.1
    destination   192.0.2.2
    underlay vrf  10
    state         up
    addresses     10.255.0.1/30, 2001:db8:ff::1/64
    mtu           1400, 1424 on the underlay (24 bytes of gre)
    linux         tun4099 tun0
    tcp-mss       1300
    encryption    none: what this tunnel carries crosses the underlay in clear
```

The API says it as `TunnelConfig.encrypted`, false for both modes.

### A tunnel on a box that also translates

Measured for #625 (docs/sdwan.md 2.1, `lab/sdwan-cgnat.sh`), all twelve rows:
the tunnel's own outer packets are not touched by `out2in` on the WAN, but
**traffic a subscriber sends into the tunnel is translated** - the far side
sees the pool's address - and the far side cannot reach the subscriber,
unless the pool exempts the far side with `bypass destination <prefix>`. This
release does not add that exemption by itself; `show tunnel` says it on a box
with a pool:

```
    cgnat         a subscriber's traffic into this tunnel is translated
                  unless the pool has 'bypass destination <far side>'
```

### MTU and the clamp

A tunnel registers at VPP's 9000 and is set to the box's default (1500) at
creation, like every interface the commit creates. Its packets are then the
underlay's MTU plus the overhead - 24 bytes for GRE over IPv4, 20 for IPIP,
44 and 40 over IPv6 (`config.TUNNEL_OVERHEAD`) - so on a 1500-byte WAN they
leave in fragments. `mtu 1476` (GRE) or `mtu 1480` (IPIP) makes them fit, and
`tcp-mss` lowers what TCP asks for: measured in `lab/tunnel.sh`, a SYN that
Linux sent with MSS 1360 (its own, at an MTU of 1400) arrived at the far end
with 1300 under `tcp-mss 1300`.

### SNMP and the API

IF-MIB lists a tunnel as a row of its own, ifType `tunnel(131)`, under its
`tun<n>` name - the statistics segment keeps the name an interface was created
with (`ipip0`), so the agent names the row by `show interface`'s index, for a
tunnel only (`renamed()`; a bundle keeps `BondEthernet<n>`, which
IEEE8023-LAG-MIB's rows are keyed on). The TUN end of the pair is not a row,
as a TAP is not.

The API: `InterfaceConfig.kind` is `"tunnel"` and `InterfaceConfig.tcp_mss`
is the clamp; the tunnel's own statements are `TunnelConfig` (mode, source,
destination, `underlay_vrf`, `encrypted`), GetConfig area `tunnels`, read as
fields and written as lines - the arrangement `BundleConfig` has.
`ListInterfaces` carries a tunnel unchanged, as any interface, and the new
`ListTunnels` is `show tunnel` typed (`Shell.tunnels_data()`, one reading for
both): state, addresses, MTU, overhead, clamp, the pair, and
`cgnat_translates`.

### Measured

`lab/tunnel.sh`: two dataplanes, each in its own namespace with its own FRR,
everything typed at each box's VTY: a GRE and an IPIP tunnel, the WAN in table
10 and the tunnels with `tunnel underlay vrf 10`, eBGP with BFD over both
tunnels, OSPF point-to-point with BFD on both. BGP Established and OSPF Full
on both tunnels, BFD up across both, BGP's and OSPF's routes in the dataplane's
table via the tunnels, and pings sent by VPP across each tunnel (IPv6 inside
GRE too) and between the loopbacks: 5/5 each. Then `save` on both, both
dataplanes and both FRRs stopped and started empty, and `prismash --load`:
the same again. Then `no interface tun1` and `rollback 1`; then a GRE tun1
on tun0's ends, refused by `commit check`, and tun1 made GRE between second
WAN addresses - a rebuild of its kind and both ends at once: its address and
MTU kept, OSPF Full again, traffic across it. 65 checks, green on
2026-12-01. The off run (`tunnel off`) leaves `tunnel underlay vrf 10` out:
the outer packets are routed in table 0, the WAN is not there, nothing
crosses, the commit check warns that the source is not held there, and 34
checks go red.

Two things the lab had to learn, both about the lab and not the product: a
WAN made with af_packet gets a new random MAC at every creation, which the
running configuration reads back as `mac-address` and the saved file then
gives the restarted box - the rewrites carried the old MAC and the far end's
frames were dropped as `l3 mac mismatch` - so its WANs have fixed MACs, as a
card has; and a SYN aimed at the far loopback crossed whichever tunnel BGP
preferred that run, so the clamp is proven on a SYN to tun0's own far end.

### WireGuard (#627)

```
interface tun0
  tunnel mode wireguard
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel wireguard private-key generate
  tunnel wireguard peer-public-key 3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
  tunnel wireguard keepalive 10
  tunnel wireguard preshared-key generate
  ipv4 address 10.255.0.1/30
  mtu 1420
  exit
```

`tunnel mode wireguard` is the third mode of the same `tun<n>`: everything a
GRE tunnel's block takes except `tunnel underlay vrf`, and the statements
WireGuard adds, all under `tunnel wireguard`:

| Statement | What it is | Default |
|---|---|---|
| `tunnel source <address>` | this end's address, the one the peer sends to | none, required |
| `tunnel destination <address>` | the peer's endpoint | none: the endpoint is **learned** from the peer's handshake - a hub does not know where a branch behind NAT will come from |
| `tunnel wireguard listen-port <1-65535>` | the UDP port this end listens on | 51820, written as no statement; one tunnel per port |
| `tunnel wireguard private-key <key>\|generate` | this end's key, base64 | none, required |
| `tunnel wireguard peer-public-key <key>` | the peer's public key | none, required; one tunnel per peer key |
| `tunnel wireguard peer-port <1-65535>` | the peer's port, with a destination | 51820 |
| `tunnel wireguard allowed-prefix <prefix>` | a prefix the peer may send from, repeatable | any (0.0.0.0/0 and ::/0) |
| `tunnel wireguard keepalive <1-65535>` | seconds between keepalives | off |
| `tunnel wireguard preshared-key <key>\|generate` | a second, symmetric key both ends hold | none |

**One peer per tunnel.** A tunnel is a point-to-point interface of the
product, routed over like a GRE one, and VPP counts packets per interface and
not per peer - so a peer's bytes are its tunnel's only while it is the
tunnel's one peer. A hub has a tunnel per branch, each on a port of its own.

**The keys.** `generate`, typed at the prompt, makes the key on the box
(`wgkeys.py`: 32 bytes from the kernel's CSPRNG, clamped, and the public half
by X25519, held to RFC 7748's vectors by `test/test_wgkeys.py`; the box has no
wireguard-tools). A generated private key is never printed - its public key
is, which is what the peer is given. A generated preshared key IS printed,
once, at that prompt: both ends must hold the same one. A file cannot say
`generate` - it would make a new key at every boot - so the stored
configuration holds the key itself, as it holds a RADIUS secret, under the
configuration's umask (660 measured). Every screen blanks both keys -
`show running-config`, `show configuration`, `show this`,
`show configuration compare` (a changed key is a `-` and a `+` line, both
`<set, not shown>`), the commit's output - through `system.redact`, the one
function they all pass. The API's typed reads return neither
(`TunnelConfig.private_key_set` and `preshared_key_set` say whether each is
set, `public_key` is derived), and its lines read `<set, not shown>`
(`typedcfg.shown_lines`); the configuration's TEXT - `GetRunning`,
`ShowCandidate` - is the text the box holds, keys included, as it is for an
SNMP community or a BGP password (docs/api.md, #597): it is what a client
saves and restores.

VPP itself prints both keys in clear in `show wireguard interface` and
`show wireguard peer`, and hands them back to a dump asked with
`show_private_key` and to every peer dump. Nothing in this product reads those
two screens: the VTY reads the dumps, and the SNMP agent reads the plugin's
own `show bpa wireguard`, which carries no key.

**What the commit does.** `wireguard_interface_create` at the instance the
name carries, with the key, port and source; renamed `tun<n>`; brought up;
`wireguard_peer_add_v2` with the peer, its endpoint (0.0.0.0 and port 0 when
there is no destination), its allowed prefixes, keepalive and preshared key;
paired into Linux as a TUN; addressed; and then **a route to the far end via
itself**. VPP's WireGuard interface is NBMA (`VNET_HW_INTERFACE_CLASS_FLAG_NBMA`
in `wireguard_if.c`): a packet reaches a peer through an adjacency to a next
hop that the peer's allowed prefixes cover, and the connected prefix an
address installs is a glean with none - measured for #625 and again here, a
ping to the far end of the /30 went 0/3 until `<far>/32 via <far>` existed.
So a WireGuard tunnel's addresses are /30 or /31 (/126 or /127 in IPv6) and
`commit check` refuses any other, naming it: only those say which address the
far end is (`config.wireguard_far_end`). Routes FRR learns over the tunnel
arrive "via the peer" through `linux_nl` and need nothing. Any change to a
WireGuard tunnel's statements rebuilds it, as a change of mode does: neither
the interface nor the peer has an update message.

**The endpoint as configured** is kept in `/etc/prisma-routing/wireguard-endpoints`
(`PRISMA_WG_ENDPOINTS`), written by commit and read back by the running
configuration, as a static route's description is: VPP follows the address a
peer's authenticated packets come from (`wg_peer_update_endpoint_from_mt`),
which is what makes NAT work and what makes the dump useless as the
configuration - a peer behind NAT reads back as the NAT's address and port.

**What `commit check` refuses and warns.**

```
error: interface tun0: tunnel underlay vrf on a WireGuard tunnel
    the dataplane's WireGuard sends and receives in table 0 only, so its WAN
    must be in the default table
error: interface tun1: 10.255.2.1/24 has no far end
    a WireGuard tunnel's addresses are /30 or /31 (/126 or /127 in IPv6): the
    dataplane reaches its peer through a route to the other address, and only
    those say which
```

The underlay refusal is #625's measurement (docs/sdwan.md 2.1): VPP 26.06's
`wireguard create` has no table option, and with the WAN in table 10 the
tunnel pinged 0/5. Two WireGuard tunnels on one port, or with one peer key,
are refused as twins (VPP took a second interface on port 51820 with retval
0, which leaves the port's packets to whichever; it refuses a peer key twice).
A warning when OSPF runs on the tunnel without `ip ospf network
non-broadcast` (or `point-to-multipoint non-broadcast`) and a `neighbor`:
**OSPF's multicast hellos do not cross WireGuard** - 224.0.0.5 is in no
peer's allowed prefixes, and #625 counted them blackholed; unicast hellos to
a configured neighbour formed the adjacency. BGP needs nothing. And a warning
when the dataplane lists no crypto engine but `sw_scheduler`, on which a
WireGuard tunnel forwards nothing (below).

**The crypto engines.** The dataplane image of this release carries
`vpp-crypto-engines` at the VPP pin (`build/Dockerfile.vpp`): #625 measured
the image without it forwarding no WireGuard packet ("Keypair error" in
`wg4-output-tun`), and with it 5.2-5.5 Gbit/s at 1400 B on one core.
`sh tools/build-images.sh check` asks the image as built: `native`, `ipsecmb`
and `openssl` listed, and two VPPs inside it, joined by memif, forwarding 5/5
across a WireGuard tunnel. The images travel in the upgrade artifact (#427),
so a box on the containers gets them from a patch release. A box with no
container images runs the host's `vpp.service`, whose packages come from the
medium: the medium carries the engines since 0.157.0, and a box installed from
an older one has none until it is reinstalled or given the package, which
`commit check`'s warning tells it.

### What a WireGuard tunnel shows

```
  tun1  wireguard
    source        192.0.2.1
    destination   -
    underlay vrf  0 (default)
    listen-port   51821
    public key    hSDwCYkwp1R0i33ctD73Wg2/Og0mOBr066SpjqqbTmo=
    private key   set, not shown
    peer          3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
    peer port     learned from its handshake
    allowed       any (0.0.0.0/0, ::/0)
    keepalive     off
    preshared key none
    peer now      192.0.2.3:51149
    peer state    established
    handshake     4 s ago
    received      0 s ago
    bytes         in 1968, out 2814 (23 and 19 packets)
    state         up
    addresses     10.255.1.1/30
    mtu           1420, 1480 on the underlay (60 bytes of wireguard)
    linux         tun4097 tun1
    tcp-mss       not clamped
    encryption    WireGuard: ChaCha20-Poly1305, keys agreed by Curve25519
```

`peer now` is where the dataplane sends now - here the NAT in front of a peer
this box was never told the address of. **The last handshake is not in any
VPP message, screen or counter**: VPP keeps it in its peer struct
(`wg_peer_t.session_derived`) and exposes nothing. The plugin reads it there
(`show bpa wireguard`, `src/plugins/bpa/bpa_wireguard.c`) at offsets
`tools/wg-symbols.sh` takes from vpp-dbg for the pinned build - the
arrangement #590's transceiver read has with DPDK - and refuses a build whose
id is not the one the offsets were read from, which `show tunnel` then says
(`handshake     not readable: the dataplane says ...`) rather than print a
wrong age. Bytes are the tunnel interface's counters, which are its one
peer's; a keepalive is a packet of no bytes.

The same reading is `ListTunnels` (`public_key`, `listen_port`,
`peer_public_key`, `peer_endpoint`, `peer_state`, `handshake_age_seconds`,
`last_received_seconds` - -1 for never or unreadable - `rx_bytes`,
`tx_bytes`, `rx_packets`, `tx_packets`, `keepalive`, `allowed_prefixes`) and
PRISMA-ROUTING-MIB's `prWgPeerTable` (`prTunnel 1`): interface, state
(established 1, handshaking 2, dead 3), endpoint, handshake age, last
received, octets in and out. The Zabbix template discovers it and raises a
problem for a peer not established and for a handshake older than three
minutes (WireGuard renews keys every 120 s while anything flows and drops
them at 180 s).

### Measured (`lab/wireguard.sh`)

Box a, box b and a Linux peer (the kernel's WireGuard and wireguard-tools,
the third party) behind a masquerading NAT whose UDP timeout is 20 s. Box a's
two private keys and the a-b preshared key made by `generate`, box b's typed
whole; box a's tunnel to the Linux peer has no destination. eBGP over both
tunnels: Established, each far loopback's route in box a's dataplane via its
tunnel, pings sent by VPP between loopbacks 5/5 and from the Linux peer to box
a's loopback 3/3; box a learned the peer at the NAT's address and port. Every
screen above, the commit's output, the API's two readings, the agent's rows
and both dataplanes' logs searched for box a's two private keys, box b's and
the preshared key: none found (the preshared key appears once, at the prompt
that made it). Then save, both boxes' dataplanes and FRRs stopped and started
empty, `prismash --load`: the same again, the same public keys. Then BGP to
the Linux peer shut on both sides and the tunnel left idle 45 s: with the
peer's keepalive at 10 s box a reached it 5/5; the off run (no keepalive)
0/5 - **behind NAT, keepalive is what holds the mapping**, and the NAT's own
UDP timeout is the most a tunnel may sit idle without one. 53 checks, green
on 2026-12-01; the off run goes 1 red, that one.

`lab/tunnel.sh` (GRE and IPIP) runs unchanged.

### IPsec (#628)

```
interface tun0
  tunnel mode ipsec
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel ipsec preshared-key generate
  ipv4 address 10.255.0.1/30
  mtu 1400
  exit
interface tun1
  tunnel mode ipsec
  tunnel source 192.0.2.1
  tunnel ipsec certificate hub
  tunnel ipsec ca lab-ca
  tunnel ipsec local-id hub.example
  tunnel ipsec remote-id branch1.example
  ipv4 address 10.255.1.1/30
  mtu 1400
  exit
```

`tunnel mode ipsec` is the fourth mode of `tun<n>`: an IPsec tunnel
negotiated by IKEv2, route-based - the tunnel is an interface, its
selectors are everything (0.0.0.0/0 and ::/0), and the routing decides what
crosses it, which is what lets BGP and BFD run inside it (docs/sdwan.md 5).
A GRE tunnel can be protected the same way, for a peer that expects GRE
over IPsec: `tunnel protection ipsec` on a `tunnel mode gre` tunnel, and the
same `tunnel ipsec` statements.

| Statement | What it is | Default |
|---|---|---|
| `tunnel source <address>` | this end's address, where IKE listens | none, required |
| `tunnel destination <address>` | the peer's address; with one this end initiates and keeps the tunnel up | none: **any peer that authenticates** - a hub's tunnel to a branch behind NAT or on a dynamic address |
| `tunnel ipsec preshared-key <key>\|generate` | the key both ends hold, 16 to 128 characters | none; this or a certificate |
| `tunnel ipsec certificate <name>` | this end's certificate and private key, by name in the store (below) | none |
| `tunnel ipsec ca <name>` | the CA the peer's certificate is checked against | none; required with a certificate |
| `tunnel ipsec local-id <id>` | the identity this end sends | its source address |
| `tunnel ipsec remote-id <id>` | the identity the peer must authenticate as | any |
| `tunnel ipsec ike-proposal <proposal>` | an IKE suite, in strongSwan's syntax; repeatable, in order | `aes256gcm16-prfsha384-ecp384`, `aes256gcm16-prfsha256-ecp256`, `aes256gcm16-prfsha256-modp2048`, `aes256-sha256-modp2048` |
| `tunnel ipsec esp-proposal <proposal>` | an ESP suite; repeatable; a DH group in it is PFS | `aes256gcm16`, `aes256-sha256` |
| `tunnel ipsec ike-lifetime <60-86400>` | seconds between IKE SA rekeys | 14400 |
| `tunnel ipsec sa-lifetime <20-86400>` | seconds between CHILD SA rekeys | 3600 |
| `tunnel ipsec dpd <0-3600>` | seconds between dead-peer checks; 0 is off | 10 |
| `tunnel ipsec local-selector <prefix>`, `remote-selector <prefix>` | the CHILD SA's traffic selectors, repeatable - for a policy-based peer | everything (0.0.0.0/0, ::/0) |
| `tunnel ipsec ike-version <1-2>` | 2; 1 is taken and refused by `commit check` | 2 |
| `tunnel protection ipsec` | on a GRE tunnel: protect it, transport mode | none |

AES-256-GCM is offered first because #625 measured it the cheapest per
packet on every engine (docs/sdwan.md 2.1); the last IKE and the second ESP
proposal are AES-256-CBC with SHA-256, for a peer without GCM.

#### How it is built, and why so

**strongSwan negotiates; the dataplane carries.** docs/sdwan.md 2.1 measured
VPP's own `ikev2` plugin losing the tunnel at every rekey the peer starts on
an SA VPP initiated, and section 2.2 measured VPP's strongSwan adapter
(`vpp_sswan`) failing a hub whose branches are behind NAT. So charon - Debian
12's strongSwan 5.9.8, unmodified - runs with its own `kernel-netlink`: each
CHILD SA it agrees goes into Linux's XFRM table in the dataplane's network
namespace, where no policy points at it and no ESP packet arrives. That
table is the record, and `prisma-ike-sync` (`src/ike/ikesync.py`) keeps
VPP's SAD equal to it: on every XFRM event it reads the table again, adds
what charon added (`ipsec_sad_entry_add_v2`), updates in place what moved -
a NAT's new port, a branch's new address (`ipsec_sad_entry_update`) - and
deletes what charon deleted or the kernel expired. The tunnel of an SA is
its XFRM `if_id`: `tun<n>` is `if_id` n + 1, written by the VTY into the
connection, so no other mapping is kept anywhere.

**The tunnel is VPP's IPsec interface** (`ipsec_itf_create`, at the instance
the name carries, renamed `tun<n>`), protected by tunnel-mode SAs that
carry the outer addresses - so a hub's tunnel needs no destination: the SA
has it, and it follows the branch. A GRE tunnel with `tunnel protection
ipsec` is VPP's GRE protected by transport-mode SAs, the CHILD SA's
selectors GRE between the two ends. Each tunnel is protected by its newest
outbound SA and its four newest inbound ones (VPP's `ITP_MAX_N_SA_IN`):
during a rekey the peer may still send on the old SA for a moment.

**A GRE tunnel is never in clear.** Without a protection VPP's GRE sends
plain GRE - measured, the far end received it - so the commit protects a GRE
tunnel with two blocking SAs (no algorithm: VPP drops what they would
carry, "no Encrypting SA") before bringing it up, and the IKE daemon puts
them back whenever the tunnel has no negotiated pair. An IPsec interface
needs none: it has no encapsulation of its own and drops what it has no SA
for, and VPP refuses a blocking SA as its first protection (-58, "Invalid
dst address").

**A branch that changes address is followed by the plugin.** VPP stacks an
IPsec interface's adjacency on its outbound SA's destination through a
midchain delegate, and a delegate once made keeps the destination it was
made with (`adj_midchain_delegate_stack` reuses it, and unstacking leaves
it): measured, charon followed a branch to its new address and so did the
new SA, and box a went on ARPing for the old one. So when a tunnel's
outbound SA reaches another address than the one before it, the IKE daemon
asks the plugin's `bpa ipsec restack <tunnel> sa <id>`
(`src/plugins/bpa/bpa_ipsec.c`), which removes the delegate and stacks the
adjacency again on the new far end.

**A peer that comes back from another address keeps its SAs** (#655). When
a peer behind a NAT changes address with its SAs kept, charon re-adds the
outbound SA in the kernel under the new destination - XFRM keys a state by
it - with its replay state copied. The IKE daemon takes an outbound SA of
the same SPI and tunnel whose old state is gone for that SA moved, not a
new one: it updates it in place (`ipsec_sad_entry_update`) and restacks the
tunnel on it. Added as a new SA its ESP sequence started at 1, and a peer
with anti-replay dropped every packet: measured against RouterOS 7.24.5,
`in-state-sequence-errors` 887, nothing received until the next CHILD
rekey.

**What the commit does**: the interface, renamed, blocked if GRE, up, paired
into Linux as a TUN, addressed - as any tunnel - and then strongSwan's
configuration, `/etc/prisma-routing/ike/swanctl.conf`, written whole with
the record the running configuration reads the IPsec statements back from
(`tunnels.json`): the dataplane holds none of them. The IKE daemon looks at
the file every second; a connection that changed has its IKE SA ended
before the new configuration is loaded (charon keeps an established SA on
the configuration it was made with), and an initiator is started again. A
change of an IPsec statement does not rebuild the interface - its
addresses, routes and routing stay - but `tunnel protection` does, so a GRE
tunnel's protection is never taken off while it carries traffic.

What strongSwan is told, and why each:

* `policies = no`: Linux installs no XFRM policy, so the box's own traffic
  is never diverted into the kernel's IPsec.
* Selectors `0.0.0.0/0,::/0` both ways, unless `local-selector` and
  `remote-selector` say otherwise: route-based, the routing decides. A
  policy-based peer - RouterOS as it is usually set up - answers
  TS_UNACCEPTABLE when this end proposes everything (measured in
  `lab/ipsec-chr.sh`: RouterOS logged "no policy found/generated", charon
  "no CHILD_SA built"); as the responder charon narrows to what such a peer
  proposes by itself. The selectors are then set to the peer's policy.
* `mobike = no`: charon updates a peer's address from its IKE messages only
  without MOBIKE; with MOBIKE it waits for the kernel's `XFRM_MSG_MAPPING`,
  sent when ESP arrives from a new port - and ESP never reaches the kernel
  here. Measured (docs/sdwan.md 2.2): with MOBIKE on, a peer whose NAT
  mapping moved was answered at its new port and its SA kept the old one.
* `unique = no`: two Prisma boxes that both have a destination initiate at
  once, and with `replace` each deleted the other's IKE SA as a duplicate -
  measured, neither stayed. With `no` both are kept and the dataplane takes
  either; `show tunnel` then lists two IKE SAs, and a restarted peer's
  INITIAL_CONTACT still ends its old ones.
* `keep_alive = 10s` (the image's `strongswan-prisma.conf`): charon's
  default, 20 s, lost the mapping of a NAT whose UDP timeout was 20 s.
* `retransmit_tries = 3`, `retransmit_timeout = 2`: a peer that stopped
  answering is declared dead about 24 s after the first unanswered message,
  not charon's 165 s.
* `dpd_action = restart` and `start_action = start` with a destination;
  `clear` and nothing to start without one. `close_action = none`: a tunnel
  with a destination that is left with no IKE SA at all - the peer deleted
  it, or the last attempt gave up - is started again by the IKE daemon
  within about two seconds, and one that still has an IKE SA is not.
  Measured against a Cisco CSR1000v (IOS-XE 17.3) whose VTI keeps one SA
  pair: both ends initiated at once, the CSR deleted the IKE SA it had
  initiated, and charon's `close_action = start` made a second one at once;
  at a rekey of that duplicate the CSR dropped its SAs and the box sent on
  them for 30 s, until DPD.
  The daemon starts the tunnel's CHILD SA (`swanctl --initiate --child`),
  never the IKE SA alone: `--ike` makes strongSwan open an IKE SA without a
  CHILD SA (RFC 6023), whose IKE_AUTH carries no SA or traffic selectors,
  and the same CSR answered every one INVALID_SYNTAX - the tunnel came back
  only when the CSR initiated, 34 s after it cleared its SA; started with
  its CHILD SA it was back in 3 s (#654).
* `keyingtries = 0` (for ever) with a destination.
* The preshared key's secret names both ends' identities - the peer's being
  its remote id, else its destination, else any. A responder looks its key
  up before it knows its own identity (the initiator sends no IDr unless it
  names one): measured, with this end's identity alone charon logged "no
  shared key found for '%any' - '192.0.2.2'" and sent AUTHENTICATION_FAILED.

#### The suites, and what `commit check` refuses

docs/sdwan.md 4: AES-GCM, or AES-CBC with SHA-2, with DH groups 14, 19, 20
and above; DES, 3DES, MD5, SHA-1 and IKEv1 refused. A weak proposal is
taken at the prompt - so that `commit check` can say why - and refused
there:

```
error: interface tun0: 3des is refused in an ike-proposal
    3des-sha1-modp1024: 3DES is a 64-bit block cipher (RFC 8221: SHOULD NOT;
    refused here)
```

The same for `des`, `md5`, `sha1`, `modp768`, `modp1024`, `modp1536`, the groups 22
to 24, `null`, `aesxcbc` and ChaCha20-Poly1305 (VPP has it; docs/sdwan.md 4
does not offer it), each with its reason; an AES-CBC proposal with no SHA-2
integrity, an IKE proposal with no DH group, and `ike-version 1` ("IKEv1 is
deprecated (RFC 9395); this box speaks IKEv2 only"). Also refused: a static route into an IPsec tunnel by its name alone
(`router static` / `10.20.0.0/24 next-hop tun0`) - linux_nl installs it as a
glean on the IPsec interface and the dataplane drops everything routed by it
(measured: "dpo-drop", "tun0-output blackholed"); its next hop is the far end
of the tunnel's subnet, which need not answer, and with it the same route
carried 3/3 each way. Also refused: no key and
no certificate, or both; a certificate with no CA; a certificate or CA the
store does not hold; GRE over IPsec with no destination; `tunnel underlay
vrf` (IKE runs in Linux's default table, where charon's sockets are); and
two IPsec tunnels charon could not tell apart - the same source,
destination (or none) and remote id. Two tunnels between the same two boxes
- an IPsec one and a GRE one over IPsec - differ by their ids. Warned: no
IKE daemon answering on the box, and a dataplane with no crypto engine.

#### Keys and certificates

**A preshared key** is masked on every screen and in the API's typed reads,
exactly as WireGuard's keys are (`system.redact`, `typedcfg.shown_lines`);
`generate`, typed at the prompt, makes one on the box - 32 random bytes in
base64url, 43 characters every vendor's form takes - and prints it once.
The configuration's text (`GetRunning`, `ShowCandidate`) carries it, as it
carries every secret (docs/api.md).

**Certificates are files, not statements.** A certificate is a page of
base64 and its key a secret; the configuration is lines. `ipsec pki import
certificate <name>` (the certificate and its unencrypted private key, PEM,
pasted at the prompt and ended by an empty line) and `ipsec pki import ca
<name>` write `/etc/prisma-routing/ike/x509/`, `x509ca/` and `private/` -
the directories strongSwan reads - under the configuration's umask; a
tunnel names one. So the running configuration never carries a private
key, a backup of it cannot leak one, and the API's `ImportIpsecPki` takes
the PEM in its request and gives nothing back but the certificate's
subject, issuer, expiry and fingerprint. The import refuses a key that is
not the certificate's (openssl compares their public halves) and an
encrypted one (charon cannot ask for a passphrase). The cost, said plainly:
a configuration restored onto another box needs its certificates imported
again, and `commit check` refuses the tunnel until they are. `ipsec pki
delete <name>` refuses one a tunnel names. Administrators only, at the VTY
and the API.

#### What it shows

```
prisma> show tunnel tun1
  tun1  ipsec
    source        192.0.2.1
    destination   -: any peer that authenticates
    underlay vrf  0 (default)
    ike           IKEv2, certificate hub, CA lab-ca
    local id      hub.example
    remote id     s.example
    ike proposals aes256gcm16-prfsha384-ecp384 and 3 more
    esp proposals aes256gcm16, aes256-sha256
    lifetimes     IKE 14400 s, CHILD 3600 s, dpd 10 s
    ike sa        ESTABLISHED, 5 s old, rekey in 3 h 55 min
    peer now      192.0.2.3:23391 (behind NAT)
    ike suite     AES_GCM_16-256/PRF_HMAC_SHA2_384/ECP_384
    child sa      in ca6db95d out cadec115, INSTALLED, 5 s old
                  AES_GCM_16-256, rekey in 55 min
    bytes         in 2228, out 2076 (18 and 20 packets)
    last failure  none recorded
    state         up
    addresses     10.255.1.1/30
    mtu           1400, 1465 on the underlay (65 bytes of ipsec)
    linux         tun4098 tun1
    tcp-mss       not clamped
    encryption    IPsec ESP, AES_GCM_16-256
prisma> show ipsec
IKE daemon: strongSwan up, 10 SAs in the dataplane
  tunnel  IKE SA      peer                   age       SAs  last failure
  tun0    ESTABLISHED 192.0.2.2:500          6 s       2    -
  tun1    ESTABLISHED 192.0.2.3:23391        5 s       1    -
  tun2    ESTABLISHED 192.0.2.2:500          6 s       2    -
```

Where each figure comes from: the IKE SA - state, age, time to rekey, the
peer as IKE sees it (a NAT's address and port), whether a NAT is between,
the suite - from charon, over vici (`src/ike/vici.py`); the CHILD SAs'
SPIs, ages and suites from charon too; their **bytes and packets from the
dataplane's stats segment** (`/net/ipsec/sa`, by the SA's stat index) -
charon's own counters are Linux's, which never sees a packet. The last
failure is read from charon's log (`/var/log/prisma-routing/ike/charon.log`)
by `failure_from_line()`: a peer's NO_PROPOSAL_CHOSEN, AUTHENTICATION_FAILED
or TS_UNACCEPTABLE, keys that differ, a certificate that failed, a peer
that stopped answering; one that came before charon chose a tunnel (an
identity nobody has) is `show ipsec`'s "unattributed". The daemon writes
all of it to `/run/prisma-routing/ike/sas.json` (0644, no key in it) every
few seconds; a file older than 30 s is a daemon that stopped, and every
screen says so instead of calling the tunnels down. `encryption` is the
suite the CHILD SA was agreed with, or what will be proposed first.

* `show log`: the host's watcher (kind `ipsec`) records an IKE SA
  established - with the peer it was established with, which is how a hub
  learns where a branch is - an IKE SA gone with its last failure, and a
  negotiation that failed; at a boot's first reading, a tunnel with no IKE
  SA is said once as standing.
* SNMP: PRISMA-ROUTING-MIB's `prIpsecTunnelTable` (`prTunnel 2`): the
  tunnel, its IKE SA's state (established 1, connecting 2, none 3, other
  4), the peer, the IKE SA's age, the CHILD SAs, their octets and packets
  in and out, the last failure and its age; no row at all while the IKE
  daemon's state is stale. The Zabbix template discovers it and raises a
  problem for a tunnel with no IKE SA for two readings.
* The API: `TunnelConfig` gains the statements (`ike_preshared_key_set`,
  never the key; `ike_certificate`, `ike_ca`, the ids, the proposals, the
  lifetimes, `dpd`, `protection`); `Tunnel` (ListTunnels) the IKE SA
  (`ike_state`, `ike_peer`, `ike_peer_behind_nat`, `ike_established_seconds`,
  `ike_suite`), `child_sas` and the last failure; and `ListIpsecPki`,
  `ImportIpsecPki`, `DeleteIpsecPki` the store.

The CGNAT note of #626 holds unchanged: a subscriber's traffic into an IPsec
tunnel is translated unless the pool has `bypass destination <far side>`,
and `show tunnel` says so on a box with a pool.

#### Where it runs: the prisma-ike container

charon and `prisma-ike-sync` run in a container of their own,
`prisma-ike` (`build/Dockerfile.ike`, from the dataplane's image, with
Debian's `strongswan-charon`, `strongswan-swanctl`,
`libstrongswan-standard-plugins` and `python3-vpp-api` at the VPP pin;
272 MB, of which 225 MB are the dataplane image's own layers, and 41 MiB
resident with no tunnel, measured with `docker stats`),
for #597's reasons: restarted or upgraded alone, its memory its own, no
IKE daemon or key in the dataplane's image. `compose.yaml`'s `ike` service
shares the host's network namespace (IKE arrives through `linux_cp` on the
pairs there, and the XFRM table is that namespace's), `NET_ADMIN`, the
dataplane's API and stats sockets, the generated configuration read-only,
its own run and log directories. It is always started: with no IPsec tunnel
charon loads an empty configuration. On SIGTERM charon sends DELETE to
every peer; a new charon first removes the SAs a killed one left in the
kernel. `sh tools/build-images.sh check` starts the image and asks charon
for the algorithms - AES-GCM, AES-CBC, SHA-2, ECP and Curve25519 - and
imports the daemon. The images travel in the upgrade artifact (#427), so a
box on the containers gets IPsec from a patch release. **A box that runs
the host's `vpp.service` and `frr.service` (no containers) has no IKE
daemon until a medium carries one**: its tunnels are made and nothing
negotiates them, and `commit check` warns ("no IKE daemon answers").

#### Measured (`lab/ipsec.sh`)

Box a (the hub), box b (a branch, Prisma) and strongSwan 5.9.8 as the third
party, on an XFRM interface behind a masquerading NAT that picks a random
port. Everything on the two boxes typed at their VTYs, certificates
included; each box's IKE daemon is the container's own entrypoint run in the
box's namespace with its own run, configuration and log directories - what
`compose.yaml` mounts. Box a's tun0 to box b with a preshared key made by
`generate`, its tun2 to box b GRE over IPsec with another, its tun1 to the
peer with certificates (a lab CA) and no destination. eBGP over tun0 and
tun1: Established, each far loopback's route in box a's **dataplane** via
its tunnel, pings sent by VPP 5/5 each way, 5/5 across GRE over IPsec; the
suite agreed AES-256-GCM; the peer seen at the NAT's address and port.
Every screen above, the API's readings, the agent's rows, both dataplanes'
logs, both IKE daemons' and charons' logs, `sas.json` and the record of
events searched for the three preshared keys and a line of the hub's private
key: none found. Then:

| Row | Result |
|---|---|
| Weak suites and IKEv1 at `commit check` | refused, each with its reason, every row within 79 columns |
| Box b rekeys every 30 s (CHILD) and 60 s (IKE), 60 s of 0.1 s pings | 600/600 back |
| Box a rekeys every 30 s toward box b | 600/600 |
| strongSwan rekeys every 20 s | 597/600 |
| strongSwan killed and started again | traffic again after 0 s; the dataplane held exactly the kernel's SAs (16 and 16) |
| Box b's IKE daemon restarted (SIGTERM, as `docker stop`) | back after 0 s |
| The path between a and b cut 60 s | box a's DPD saw it in 21 s; traffic 3 s after the path returned; `show log`: "IKE SA gone" and "IKE SA established with 192.0.2.2:500" |
| The NAT forgets the peer: a new port | followed in 12 s, the SA updated in place |
| The NAT's address changes | followed in 45 s, the adjacency restacked by the plugin |
| `save`, both boxes' dataplanes, FRRs and IKE daemons stopped and started empty, `--load` | all of the first section again |

86 checks, green on 2026-12-01. The off run does not start box a's IKE
daemon: the tunnels are made and nothing negotiates them, `commit check`
warns that no IKE daemon answers, and 40 checks go red: every one across a
tunnel.

`lab/ipsec-chr.sh` (a measurement, not in the suite) runs the same box
against MikroTik RouterOS 7.25.2: PSK and certificates either way, rekeys
by either end, DPD and NAT-T all carried traffic, once the box's selectors
were narrowed to RouterOS's policy for the rows where the box initiates;
ESP AES-256-GCM was not agreed by RouterOS (docs/sdwan.md 2.2 has the
table).

Three things the lab had to learn, about the lab: the veth under a box's WAN
answered ARP for the box's address (the VTY pairs the WAN into Linux in the
same namespace), so the other box learned the veth's MAC about half the time
and its frames were dropped as "l3 mac mismatch" - the veths have ARP off;
a strongSwan answered NO_PROPOSAL_CHOSEN does not try again, so the peer is
started after box a's daemon has loaded the commit; and two charons in one
container need a /run each.

`lab/tunnel.sh` (GRE and IPIP) and `lab/wireguard.sh` run unchanged.

### A path chosen by its measured quality (#630)

```
interface tun0
  tunnel mode gre
  tunnel source 192.0.2.11
  tunnel destination 192.0.2.1
  ipv4 address 10.255.1.2/30
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
```

A tunnel is a **path**, and `quality` measures it: loss, latency and jitter,
continuously, over the last 5 s of probes sent every 100 ms (50 probes, so one
lost probe is 2 %). A path whose figures stay past a threshold for the hold
time is **demoted** - the routes BGP learns over it lose local preference, and
what this box announces over it is prepended and carries a community asking the
far end to do the same - and comes back when its figures stay under the
thresholds less the hysteresis for the hold time again. Nothing is withdrawn:
BFD still decides that a path is dead (#629), and quality only orders the
paths that are alive. docs/sdwan.md section 6 is the design and its
measurements.

| Statement | What it is | Default |
|---|---|---|
| `quality probe stamp\|icmp [destination <address>]` | how the path is measured: STAMP (RFC 8762) toward a Prisma, ICMP echo toward anybody else; to the far end of the tunnel's /30 or /31, or the address given | not measured |
| `quality threshold [loss <1-100>] [latency <1-60000>] [jitter <1-60000>]` | past which the path is bad: loss in percent, latency (the mean round trip) and jitter (the mean difference between consecutive round trips) in ms; any of the three | none: measured, never demoted |
| `quality hold <0-3600>` | seconds a path must stay past a threshold before it is demoted, and under its thresholds less the hysteresis before it comes back | 10 |
| `quality hysteresis <0-90>` | percent under each threshold a demoted path must be to come back: with 20, a 60 ms threshold is left at 60 and returned to at 48 | 20 |

Only a `tun<n>` takes them. `commit check` refuses quality statements with no
probe, and a probe with no address to go to (a subnet wider than a /30 and no
`destination`) or none to come from; it warns about a BGP session over a
measured tunnel that has no import policy, because the demotion reaches the
routes through the import map (below).

**STAMP or ICMP, and the screen says which.** Every box answers STAMP on every
one of its tunnels - a session reflector on UDP 862 of each tunnel's Linux
side, never on a WAN - so a Prisma at the far end is measured whether or not it
measures back. STAMP gives the round trip less the time the far end held the
probe, and each direction's loss and jitter: the reflector numbers what reached
it, so a probe lost on the way out is told from a reply lost on the way back,
and the difference of two one-way delays cancels the two clocks' offset. One-way
**delay** is not shown: it needs the two clocks agreed to better than the delay
itself. ICMP echo gives the round trip only, and the screen says so. A third
party that speaks STAMP or TWAMP Light (its unauthenticated test packet is the
same) is answered on a tunnel; it is not answered anywhere else.

**What a demotion does, in the routing.** The paths demoted are kept in order,
best first, and each one's routes take a place in it:

| | Learned over the path | Announced over the path |
|---|---|---|
| The best demoted path | `local-preference 99` | the box's AS prepended once, community `65535:0` |
| The next | 98 | twice, `65535:0` |
| ... | down to 1 | up to ten times |

All of them under FRR's default 100, so a path that is not demoted wins, and
among demoted ones the better one does: **with every path bad, the traffic
stays on the best of them**. Two demoted paths change places only when the
second has been better than the first by more than the hysteresis for the hold
time. `65535:0` is RFC 8326's GRACEFUL_SHUTDOWN, the one community whose
meaning is "prefer another route to this one": FRR lowers a route that carries
it from an eBGP neighbour to local-preference 0 by itself (measured), and other
implementations do with one line of policy. A far end that ignores it still
sees the longer AS path.

It is FRR's own route-maps, made by the box and readable there:

* **Learned.** On a box with a measured path, every import map the policy
  compiler emits begins with a clause that calls `PQ-IN` and goes on to the
  policy's terms (`route-map PO-OVERLAY-IN-IN permit 1`, `call PQ-IN`,
  `on-match next`); `PQ-IN` holds, per neighbour over a demoted path, `match
  peer <address>` and `set local-preference <n>`, and a last clause that lets
  everything else through. It works for a neighbour a listen range accepted.
  A term of the policy that sets local-preference itself comes after it and
  wins.
* **Announced.** A named neighbour over a demoted path is given an export map
  of its own, `PQ-OUT-<address>`: a call of the export it had, then the prepend
  and the community. That order is measured: prepended first, a branch's
  export that accepts only `as-path ^$` (docs/sdwan.md 5.1) rejected its own LAN
  and the hub lost the route. **A neighbour a listen range accepted is not
  prepended** - FRR has no statement for one neighbour of a range - so a hub
  steers its branches by what it learns, and the branch steers the hub by what
  it announces; `show tunnel` says so under the path.

FRR's `match peer` matches the neighbour a route came from on an import, and
on an export it did not match the neighbour the route goes to (a prepend under
`match peer <hub>` in a branch's export reached no hub, measured on FRR
10.7.1) - which is why the two directions are built differently. Each change
is applied with `clear bgp ... soft in` toward the neighbours concerned: a
route-map change alone took 0.6 to 3.8 s to reach the routes (FRR's route-map
delay timer), and asked again, 0.6 s.

The `PQ-` objects are the prober's and not configuration: `show
running-config` and `save` never carry them (`strip_compiled` takes them out,
and a neighbour's export comes back as the one its `PQ-OUT` map calls), and a
commit's reload carries them over, so a commit while a path is demoted neither
saves the demotion nor puts the traffic back on the bad path.

**Who measures.** `prismash --watch-quality`, the prober, runs on the host as a
child of the watcher of events (`prisma-routing-events-watch.service`) while
the box has a tunnel; systemd stops it with the watcher. It sends through each
tunnel's Linux pair and takes the kernel's receive time of each reply. It
writes what it measures to `/run/prisma-routing/quality.json`, which
`show tunnel`, `show quality`, the API and the SNMP agent read, and reads what
to measure from `/etc/prisma-routing/quality.json`, which each commit writes. A
prober restarted keeps the paths it had demoted; after a reboot every path is
measured afresh from good.

```
prisma> show tunnel tun0
  ...
    quality       probe stamp to 10.255.1.1
                  STAMP (RFC 8762), round trip and each direction
    thresholds    loss 5%, latency 60 ms, jitter 30 ms; hold 5 s, hysteresis 20%
    measured      loss 0%, latency 92.5 ms, jitter 3.5 ms (50 probes)
    each way      out: loss 0%, jitter 4.0 ms; back: loss 0%, jitter 3.4 ms
    path          DEMOTED 1 s ago: latency 92.6 ms over 60 ms
    routes        learned over it: local-preference 99
                  announced over it: prepended 1x, community 65535:0
```

```
prisma> show quality
  tunnel  by       loss   latency   jitter  state
  tun0    stamp      0%   13.3 ms   4.1 ms  good
  tun1    stamp      0%   13.2 ms   4.1 ms  good
```

`show bgp ipv4 unicast <prefix>` shows the demoted path's `localpref 99`,
`show log kind quality` each demotion, restoration and change of order with
its reason ("path tun0 demoted: latency 92.6 ms over 60 ms; routes over it now
local-preference 99, announced prepended 1x"), and "every measured path is bad;
traffic stays on the best of them, tun1" when that happens. The API:
`TunnelConfig.quality_*` are the statements, read as fields and written as
lines; `ListTunnels` carries the measurement in `Tunnel.quality_*` - the probe,
state, reason, loss, latency and jitter, each direction's for STAMP (-1 for
ICMP), the local preference and prepend given. SNMP: PRISMA-ROUTING-MIB's
`prPathQualityTable` (`prTunnel 3`, docs/snmp-mib.md), and the Zabbix
template raises a problem for a demoted path.

#### Measured (`lab/sdwan-quality.sh`)

A branch and a hub, both Prisma, joined by two GRE tunnels over two WANs, each
measured by STAMP from both ends, eBGP over both (the hub accepting the
branch from a listen range), and a third party - Linux GRE and a plain FRR -
measured by the hub with ICMP. `tc netem` on the branch's WAN ports; the
thresholds loss 5 %, latency 60 ms, jitter 30 ms, hold 5 s, hysteresis 20 %. A
move is timed from the impairment to the branch's dataplane leaving the
tunnel, read every 0.2 s; two runs on the code as released:

| Change | Moved after | Of which: the 5 s window's figure past its level | the hold | FRR and the FIB |
|---|---|---|---|---|
| +80 ms on WAN1 | 10.7 s, 10.5 s | 4.8 s, 4.6 s | 5 s | 0.9 s, 0.9 s |
| WAN1 back | 9.6 s, 9.7 s | 4.3 s, 4.3 s | 5 s | 0.3 s, 0.5 s |
| 10 % loss on WAN1 | 19.1 s, 8.7 s | 13.2 s, 3.1 s | 5 s | 0.9 s, 0.7 s |
| WAN1 back | 9.6 s, 10.8 s | 3.9 s, 5.1 s | 5 s | 0.7 s, 0.7 s |
| Both bad, then the better one becomes the worse | 10.2 s, 10.2 s | 4.1 s, 4.2 s | 5 s | 1.1 s, 1.0 s |

From the moment the figure crosses its threshold, the move takes the hold
and about a second. Loss can take longer to cross because 10 % of 50 probes
is 5 lost with a spread of 2: the 5 s figure dips under 5 % and the hold
starts again - which is the hold doing its job. **At the threshold**: the
latency held so that the figure read over 60 ms 95 times and under it 85
times in 90 s, and in the second run 167 and 13 (a delay found by reading the
figure, since this host's base round trip drifts), and the route changed path
once in each - demoted, and never back, since the way back is under 48 ms. The off run (`quality hold 0`, `quality hysteresis 0`) changed
path 7 times in the same 90 s, and its two no-flapping checks went red. **Both paths bad** (+150 ms and +90 ms): both demoted, WAN2's path first
(local-preference 99 against 98), the traffic on it and the branch's LAN
reaching the hub's 5/5, `show log` saying "every measured path is bad"; then
WAN1 +80 ms and WAN2 +200 ms, and the traffic went back to WAN1 when the order
swapped. The demotion survived a commit (no reading on the bad path in 5 s)
and a restarted prober; the hub received the branch's route over WAN1
prepended and with `graceful-shutdown`, and FRR gave it local-preference 0.

**Where the prober runs, measured.** In the host's namespace through the
tunnel's Linux pair, not in the dataplane: against VPP's own `ping` over the
same tunnel the prober's STAMP round trip read 12.56 ms against 11.73, and
32.98 against 30.95 with 20 ms added; in four runs it was within 2.1 ms of
VPP's, above it by up to 2.0 ms and in one run below it by 1.0 - the punt into
Linux and back at both ends, inside this shared lab host's own noise, against
thresholds of tens of milliseconds. The hub's prober, probing three paths 10
times a second and answering two, used 0.9 to 1.0 % of a core. A node in
the dataplane would save that fraction of a millisecond and cost a graph
node, a clock and C to maintain.

### Steering by prefix and DSCP (#642)

```
traffic-steering
 interface ens20
 rule BRANCH-B
  match destination 203.0.113.0/24
  via tun1
  exit
 rule VOICE
  match dscp ef
  via tun1
  exit
 rule VOICE-HQ
  match destination 198.51.100.128/25
  match dscp ef
  via tun0
  exit
 exit
```

What the routing table does with a destination, `traffic-steering` overrides
for the traffic a rule matches: a packet that arrives on a listed interface
and matches a rule's destination prefix, its DSCP, or both, leaves by the
rule's tunnel. When that tunnel cannot carry it - down, demoted by its
measured quality (above), or with its BFD session down - the traffic goes
where the routing table sends it. docs/sdwan.md section 2.4 is the
measurement the design comes from, and 6.2 the design as built.

| Statement | Where | What it is |
|---|---|---|
| `traffic-steering` | configuration mode | the level; `no traffic-steering` takes the block whole |
| `interface <interface>` | under it | a LAN the rules apply to, as its traffic arrives; repeatable |
| `rule <name>` | under it | a rule, made by being entered: 1-32 letters, digits, `.`, `_`, `-` |
| `match destination <A.B.C.D/M \| X:X::/M>` | under a rule | the destination prefix it takes; absent is any destination |
| `match dscp <0-63 \| ef \| af11..af43 \| cs0..cs7 \| default>` | under a rule | the DSCP it takes; the two ECN bits are not read; absent is any DSCP |
| `via tun<n>` | under a rule | the tunnel its traffic is sent over |

Each `no` form takes its statement out: `no interface <interface>`, `no rule
<name>`, and under a rule `no match destination`, `no match dscp`, `no via`.

**The most specific prefix decides between rules**, as everywhere else on a
router, because a rule's prefix is a route: in the example an EF packet to
198.51.100.200 leaves by tun0 (VOICE-HQ's /25), any other EF packet by tun1
(VOICE), and anything to 203.0.113.0/24 by tun1 whatever its DSCP
(BRANCH-B). Where a rule for one DSCP and a rule for any DSCP name the same
prefix, the one for the DSCP is used first and the other is its fallback.
The box's own addresses and every subnet it is connected to in the
interfaces' table stay where the routing table sends them, whatever a rule
says: a packet for the box's LAN address with EF is delivered to the box,
not tunnelled (measured, docs/sdwan.md 2.4).

**IPv4 and IPv6.** A rule with a destination steers its family; one with
only a DSCP steers each family its tunnel has an address of.

**What `commit check` refuses**, before anything reaches the dataplane: a
rule that matches nothing (neither a destination nor a DSCP) or names no
tunnel; a tunnel the configuration has not got, or without an address of
the rule's family; two rules with the same match (`dscp ef` and `dscp 46`
are one); a rule for a destination inside a subnet the box is connected to;
an interface that is a tunnel, a loopback or a VLAN sub-interface (the
classifier reads the frame at a fixed offset, and a tag moves the IP header
by four bytes), or one CGNAT is attached to (the two on one interface were
not measured together); interfaces in two tables, or a rule's tunnel in a
table other than theirs; rules and no interface, or an interface and no
rule; and a VRF numbered 2147483000-2147483646, the policy tables' range.

**What the dataplane holds.** Per family, a classifier table on each
listed interface's input that matches the DSCP bits and sends a packet to
that DSCP's policy table, chained to one that sends everything else to the
"any DSCP" table; in each policy table, every rule's prefix with its tunnel
first and a lookup in the interfaces' own table at the next preference,
and a default route that looks up that table. A tunnel that goes down falls
back by that preference in the dataplane itself. A tunnel demoted by its
quality or with a BFD session down is still up to the dataplane, so the path
prober takes its steered paths out of the policy tables and puts them back
when it recovers - the same process that demotes it, a second apart at
most. A commit while a path is off keeps it off. The policy tables are
2147483000 plus the DSCP (EF's is 2147483046) and 2147483064 for any DSCP:
`show ip fib table 2147483046` reads one.

From the lab below, whose LAN is the packet generator's pg0 and whose R1,
R2 and R3 are the example's three rules, with tun1 demoted:

```
prisma> show traffic-steering
  interfaces  pg0
  families    IPv4, IPv6
  rule R1     203.0.113.0/24, any DSCP, via tun1
              FALLEN BACK 5 s ago: tun1 demoted: latency 104.6 ms over 60 ms;
              4000 packets matched
  rule R2     any destination, DSCP ef, via tun1
              FALLEN BACK 5 s ago: tun1 demoted: latency 104.6 ms over 60 ms;
              9000 packets matched
  rule R3     198.51.100.128/25, DSCP ef, via tun0
              steering for 46 s; 2000 packets matched
  classifier  IPv4 dscp 46 9000 packets, IPv4 any 5000 packets, IPv6 dscp 46
              5000 packets, IPv6 any 1000 packets
```

A rule's state is `steering`, or `FALLEN BACK` with why: `tun1 is down`,
`tun1 demoted: <the figure>`, or `tun1's BFD session to <address> is down`.
Its packets are what its routes counted in the policy tables, and the
classifier's what each DSCP's session matched. `show log kind steering`
says each fall back and each return ("rule R2 fell back to the routing
table: tun1 is down", "rule R2 steers over tun1 again"). SNMP:
PRISMA-ROUTING-MIB's `prSteeringRuleTable` (`prTunnel 4`,
docs/snmp-mib.md), and the Zabbix template raises a problem for a rule
fallen back. The API: `ListSteeringRules`, and GetConfig's area `steering`
(`SteeringConfig`), written as lines.

#### Measured (`lab/sdwan-steer.sh`)

One Prisma box, a packet generator as its LAN, two GRE tunnels over two
WANs to Linux, the routing table's default over tun0, tun1 measured by ICMP
(latency 60 ms, `quality hold 3`) and watched by BFD (100 ms x 3), and the
three rules of the example; which tunnel a stream of 1000 packets left by,
off each tunnel's counter. Every rule landed on its tunnel, EF with ECT(1)
too, in both families; the box's own addresses and WAN2's connected subnet
stayed off both tunnels. Three runs on 2026-12-04:

| Change | tun1's steered paths |
|---|---|
| tun1 shut down | the traffic on tun0 at once, by the dataplane's preference |
| +100 ms on WAN2 | removed after 7.5 s, 7.6 s, 7.7 s: the 5 s window's figure past 60 ms, the 3 s hold, then the prober's second |
| WAN2 back | back after 8.1 s, 7.3 s, 7.0 s |
| the far end's bfdd killed | removed after 1.3 s, 1.3 s, 0.5 s: 0.3 s for BFD, then up to the prober's next second and its question to FRR |
| bfdd back | back after 1.6 s, 1.8 s, 1.5 s |

A commit that rebuilt the block while tun1 was demoted left its paths off,
the new rule's too. `save`, both daemons stopped and started empty, and
`prismash --load` steered as before; `no traffic-steering` and `rollback 1`
too. The off run leaves the block out and turns 33 of the 60 checks red.
The prober, probing tun1 ten times a second and keeping three rules - a
dump of the interfaces and a BFD question to FRR each second, the policy
tables read back every 5 s - used 4.7 % of a core over 20 s, against 0.9
to 1.0 % for three paths with no steering (above): the question to FRR is
a vtysh run each second.

One thing the lab had to learn about VPP 26.06, and the build keeps: **a
policy table deleted and made again forwarded nothing.** The new table's
mtrie held no leaf for its default route - `show ip fib` showed the route
and every packet looked up there was dropped - so a commit empties the
policy tables and refills them, and never deletes one.

## A branch's WAN: an address by DHCP, and tunnels that follow it (#631)

```
interface ens19
  ipv4 address dhcp
  dhcp default-route distance 10
  exit
interface ens20
  no shutdown
  ipv4 address dhcp
  dhcp default-route distance 20
  exit
interface tun0
  tunnel mode wireguard
  tunnel source ens19
  tunnel destination 203.0.113.2
  ...
  exit
```

| Statement | What it is | Default |
|---|---|---|
| `ipv4 address dhcp` | the interface's IPv4 address, its default route and the box's resolvers come from a DHCP lease | none |
| `dhcp default-route distance <1-255>` | the distance of the default route the lease gives, against every other route to 0.0.0.0/0 | 254: any route configured wins |
| `tunnel source <interface>` | a tunnel's source is whatever address that interface holds, and the tunnel follows it when a lease changes it; its far end is routed out of that interface (#646) | - |

**A tunnel leaves by the WAN it names** (#646, since 0.157.7). A tunnel
whose `tunnel source` is an interface with a lease or a PPPoE session gets
the box's own route to its `tunnel destination`, a /32 through that WAN -
the lease's router, or the session's peer onlink - tagged like the lease
routes and followed with them. Without it a tunnel's packets carried its
WAN's address and were routed by the default: measured in an EVE-NG lab of
three MikroTik ISPs in eBGP, a branch with WAN1 by PPPoE and WAN2 by DHCP,
WAN1 cut at its ISP, a 10/s ping between two branches lost 92% - WAN2's
tunnel left by WAN1, still the default - while a branch whose static WANs
had the same /32 lost 8 packets (BFD's 0.8 s). The operator could not add
it: the lease's router is on no connected network at commit, and VPP's
WireGuard has no underlay table. Two tunnels to the same far end are
pinned to the first one's WAN.

**The dataplane takes the lease.** `ipv4 address dhcp` turns on VPP's own
`dhcp` client on the interface (`dhcp_client_config`, the box's hostname,
the broadcast flag); measured in `lab/branch-wan.sh`, it took a lease from
dnsmasq in 4.4-4.6 s, put the address on the interface, and lcp-sync put it on
the Linux end of the pair, so FRR sees the prefix as connected. A lease that
changes is followed by the same client: refused at renewal (a NAK), it drops
the address, asks again and takes the new one - 3.1 s without an address in
the lab - and lcp-sync swaps the Linux end's with it. dhclient or dhcpcd on
the Linux end was the alternative weighed and not taken: the DHCP OFFER
arrives at the dataplane, which has no address on the interface yet and
nothing that would hand a UDP port 68 packet to Linux, so it was the
dataplane's client or a plugin change (docs/sdwan.md 2.3).

**The default route is FRR's, at the configured distance.** VPP's client
installs the lease's default route straight into the FIB, as source DHCP,
and two leases there were two equal paths (`pref=0` each, measured): the
dataplane has no way to prefer one. So the box hands FRR a static route per
lease, `ip route 0.0.0.0/0 <router> <the interface's Linux end> tag
3631631631 <distance>`, zebra picks by distance against every other route
to 0.0.0.0/0 - a static, BGP over a tunnel - and linux_nl brings the winner
into the FIB as source `lcp-rt-dynamic`, which outranks source DHCP (0x11
against 0xb0, `fib_source.h` and linux_cp's `lcp_router.c`): measured, the
`lcp-rt-dynamic` path forwarded and the DHCP
paths stood behind it. The interface is named and not only the router,
because two modems on two WANs commonly both answer 192.168.1.1. Those
routes are the box's: `show running-config` leaves them out (by the tag),
every commit's reload carries them through as it carries `agentx`, and an
operator's own route with that tag is refused at `commit check`. A lease
in a VRF is routed in that VRF when a `vrf <name> table <id>` names it;
with no VRF device FRR has nowhere to put it, and `commit check` warns.

**The resolvers** of the preferred lease - the lowest distance, the name
breaking a tie - are written to `/etc/resolv.conf` under a first line of
its own, unless `dns server` owns the file: the configuration's resolvers
outrank any lease's. A management interface whose dhclient also writes the
file is the other writer; whichever wrote last stands.

**Who follows the lease.** The host's watcher (`prismash --watch-events`,
`prisma-routing-events-watch.service`) reads the leases every second
between its ticks (`show dhcp client verbose`, no API connection), records
what changed in `show log` (kind `dhcp`; a loss held 10 s, so a NAK and the
next lease read as one change of address), makes FRR's lease routes and the
resolvers what the leases say - on every change and every 30 s besides -
and runs `prismash --follow-wan`, in a process of its own, when an
interface a tunnel's source follows holds other addresses than at its last
reading. The follow resolves each such tunnel's source again and, where it
moved, puts the configuration in effect back - the delta is then exactly
those tunnels: GRE, IPIP and WireGuard deleted and made again with the new
source, IPsec's strongSwan configuration rewritten (its interface has no
ends to change).

**A tunnel whose source has no address yet** - committed before the lease
came, or loaded at boot before it - is made from a placeholder, an address
of 0.0.0.0/8 (100::/64 for an IPv6 destination) of its own (strongSwan is
told `%any`): the tunnel, its pair, its addresses and FRR's view of it exist
from the commit, it sends nothing, and the follow makes it again from the
address when one comes. One per tunnel, because the dataplane keys a GRE or
IPIP tunnel by its ends: measured, a second GRE tunnel from 0.0.0.0 to the
same destination was refused -79, and two WANs' tunnels to one hub would
have failed the load at every boot. `commit check` says so:

```
warning: a tunnel waits for its source's address
    tun0: ens19 holds none now; the tunnel is made, sends nothing, and is made
    again from the address ens19 takes
```

While the interface has no address the tunnel keeps the one it has: making
it again from nothing would take down what still carries traffic until the
lease expires.

**A GRE or IPIP far end is told nothing.** It keys the tunnel by both ends,
so packets from the branch's new address match nothing there until its
`tunnel destination` is changed - which `commit check` says when such a
tunnel follows a lease. WireGuard learns the new endpoint from the branch's
next handshake, and an IPsec hub with no destination from the new IKE SA:
those are the modes for a WAN whose address moves.

**What `commit check` refuses.** `ipv4 address dhcp` on a loopback or a
tunnel (no link to ask on); beside a typed IPv4 address on the same
interface (the client puts the lease's address beside the others and takes
it away at expiry, so which one the box answers from would depend on the
lease); `dhcp default-route distance` with no `ipv4 address dhcp`;
`tunnel source <interface>` naming an interface the configuration has no
block for, or one with no address, typed or leased; and a tunnel as another
tunnel's source.

### What it shows

```
prisma> show dhcp client
  ens19  bound
    address       192.0.2.106/24
    router        192.0.2.1, default route at distance 10, preferred
    server        192.0.2.1
    resolvers     192.0.2.53
    lease         120 s, renewed at 60 s, expires in 117 s
    followed by   tun0, tun1, tun2, tun3

  ens20  bound
    address       198.51.100.107/24
    router        198.51.100.1, default route at distance 20
    server        198.51.100.1
    resolvers     198.51.100.53
    lease         120 s, renewed at 60 s, expires in 117 s
```

`show interface <name>` has a `dhcp` row (the leased address, its server,
its expiry) and `show tunnel` names the interface a source follows:
`source        192.0.2.106, ens19's, followed`, or `none yet: follows
ens19, which has no address`. The running configuration and the saved file
carry `ipv4 address dhcp` and never the leased address, which is the
lease's: saved, the next boot would type it beside the lease.

* The API: `InterfaceConfig.ipv4_dhcp` and `dhcp_distance` (GetConfig,
  SetConfig), `TunnelConfig.source_interface`, and in `ListInterfaces` each
  interface's `dhcp` (`DhcpLease`: state, address, router, server,
  resolvers, lease, renewal and expiry in seconds, distance, preferred, the
  tunnels that follow it), its leased address first in `addresses` as
  before; `ListTunnels`' `source_interface`.
* SNMP: a leased address in IP-MIB's `ipAddressTable` is
  `ipAddressOrigin` dhcp(4) and `ipAddressStorageType` volatile(2), its
  prefix `ipAddressPrefixOrigin` dhcp(4); a typed one stays manual(2).
* `show log kind dhcp`: a lease taken, an address changed, a lease lost
  (warning), and each tunnel that followed - or could not.

### Measured (`lab/branch-wan.sh`)

Box a, a branch: two WANs by DHCP from two dnsmasq servers (two-minute
leases, dnsmasq's floor), distances 10 and 20, and four tunnels - GRE,
IPIP, WireGuard and IPsec - with `tunnel source` WAN1, committed before
the lease came. Box b, a hub, on a third network behind the same router:
WireGuard and IPsec with no destination, GRE and IPIP pointed by the lab at
whatever address box a leased. Box a runs the host's watcher; every
statement on both boxes typed at their VTYs.

| What | Measured |
|---|---|
| Both leases taken after the commit | 4.4-4.6 s |
| All four tunnels forwarding after the commit that preceded the lease | 14.7-16.9 s |
| FRR's default routes | `[10/0] via 192.0.2.1, ens19` selected, `[20/0]` standing by; the FIB's default leaves by WAN1 |
| WAN1's server restarted with another range: the address changed at the next renewal | 41-43 s after, 3.1 s with no address between |
| Box a's GRE tunnel re-pointed to the new address | 1.4-2.0 s after the change |
| Traffic again across GRE / IPIP, the hub's destination changed 1.2 s after | 3.5-5.0 s each |
| Traffic again across WireGuard, nothing done at the hub | 5.0 s |
| Traffic again across IPsec, nothing done at the hub | 9.5-11.0 s |
| WAN1's server gone: its lease expired, the default moved to WAN2, the hub reached over it, the resolvers WAN2's | 107-113 s after (the lease's remaining time) |
| WAN1's server back: leased again, the default back on WAN1 | 4.4-6.1 s |
| `save`, both boxes stopped and started empty, `--load`: all four tunnels forwarding | 13.0-14.8 s after the load began |

The ranges are four runs on 2026-12-01. Times are from the moment box a's dataplane held the new address to the
first of one-second pings answered across each tunnel, probed every half
second, so each is good to about a second. The off run starts no watcher
on box a: the lease's routes never reach FRR, nothing follows the changed
address, and the resolvers are never written.

Found on the way, in #627's code: a WireGuard tunnel made again left its
far end's route behind - `10.255.2.2/32 via 10.255.2.2` on the old
interface index, unresolved - and when three tunnels were made again in one
commit the new one had another index, so both paths stood in the FIB and
`tun2-output` blackholed every packet. The commit now takes the far-end
routes off before it deletes a WireGuard tunnel.

`lab/tunnel.sh`, `lab/wireguard.sh` and `lab/ipsec.sh` run unchanged.

### A WAN that dials by PPPoE (#643)

```
interface ens19
  no shutdown
  ipv4 address pppoe
  pppoe username branch1
  pppoe password <set, not shown>
  pppoe default-route distance 10
  exit
interface ens20
  ipv4 address dhcp
  dhcp default-route distance 20
  exit
```

| Statement | What it is | Default |
|---|---|---|
| `ipv4 address pppoe` | the interface's IPv4 address, its default route and the box's resolvers come from a PPPoE session this box dials on it | none |
| `pppoe username <name>` | what the concentrator authenticates, by PAP or CHAP as it asks | none, required |
| `pppoe password <password>` | its password: masked on every screen, write-only in the API | none, required |
| `pppoe service-name <name>` | dial only a concentrator offering this service | any |
| `pppoe default-route distance <1-255>` | the distance of the session's default route, against every other route to 0.0.0.0/0 | 254, as a lease's |

**A WAN is shut like any interface until `no shutdown`** (#645): a WAN
left shut never dials, and `show pppoe client` says `Unable to complete
PPPoE Discovery`. Measured on an installed box against RouterOS 7.24.5: with
`no shutdown` the session came up 25 s after the commit.

`pppoe ...` comes after `ipv4 address pppoe`, as `dhcp default-route
distance` comes after `ipv4 address dhcp`, and `no ipv4 address pppoe`
takes every one of them. Inside an interface block `pppoe` is the WAN's
client; at the top it is still the BNG (docs/bng.md).

**Who does what.** docs/sdwan.md 2.5 has the measurement this is built on.
The commit makes the session's interface, `pppoe-client<n>`
(`bpa_pppoe_client_add_del`), on the WAN and its Linux pair: an interface of
the bpa plugin's whose rewrite is the session's Ethernet and PPPoE headers,
up, IPv6 on, router advertisements suppressed, its MSS clamped to 1452, and
paired into Linux as a TUN under its own name so that FRR and the box's own
traffic route through it. It writes pppd's options per WAN and the
credentials (`secrets`, mode 0600, never on a command line) into
`/etc/prisma-routing/pppoe-client`, and asks the host to start the
`pppoe-client` container (`appliance/prisma-pppoe-client`, through the
doors), the prisma-ike image in a role of its own (`PRISMA_IKE_ROLE`):
the host has no `ppp` package, and its packages are a medium's. In it `src/ike/pppoed.py`
runs one pppd per WAN, with rp-pppoe on the WAN's Linux pair - the PPPoE
guard hands pppd the WAN's discovery and control frames and sends what pppd
sends out of the WAN - and writes what each says into
`/run/prisma-routing/pppoe`: `<wan>.state` (the pppd, the session id, the
concentrator, the last failure and when) and `<wan>.ipcp` (pppd's ip-up and
ip-down: the addresses and the resolvers IPCP agreed). ip-up takes the
address off Linux's own `ppp<n>`, which keeps the link (LCP) and routes
nothing. A password or a service changed restarts that WAN's pppd and no
other; the container is restarted by nothing a commit does.

**The host's watcher hands the dataplane the session.** The process that
follows the leases (`prismash --watch-events`) reads those two files every
second; when they say something the dataplane does not hold it runs
`prismash --pppoe-sync` in a process of its own, which gives the dataplane
the session (`bpa_pppoe_client_session_set`: the id, the concentrator's
MAC), puts the session's address on `pppoe-client<n>` as a /32 in place of
the last one, hands FRR the default route through it - `ip route 0.0.0.0/0
pppoe-client0 tag 3631631631 <distance>`, the lease routes' tag and their
arrangement, so the two are one set FRR ranks by distance - writes the
resolvers when that route is the preferred one, and remakes the tunnels
whose `tunnel source` is the WAN. When the session ends, the same in
reverse: the session taken away (the interface's link goes down, and its
route with it), the address off, the route withdrawn, and the next default
forwards. The interface outlives every redial. Every change is said in
`show log kind pppoe-client`: a session up, one lost, and a dial refused
with pppd's own words, once per refusal.

**The password** is held as an IPsec preshared key is: in the saved
configuration, so the box dials at boot, and in
`/etc/prisma-routing/pppoe-client.json`, which the running configuration
reads the WAN's statements back from (the dataplane holds the session, not
the credentials); every screen prints `pppoe password <set, not shown>`,
`GetConfig` never returns it, and `SetConfig` takes it.

**What `commit check` refuses.** `ipv4 address pppoe` on a loopback or a
tunnel; beside a typed IPv4 address or `ipv4 address dhcp`; with no
`pppoe username` or no `pppoe password`; on an interface that is also an
access interface of the BNG (`pppoe` > `interface`) - the guard would hand
its concentrator's frames to the subscribers' control plane; on one with no
Linux pair (pppd dials there and nowhere else); and on one in a VRF, whose
table the session's interface does not follow in this release:

```
error: no pppoe password
    interface ens19: the concentrator asks for a username and a password;
    'pppoe password <...>' gives it
```

#### What it shows

```
prisma> show pppoe client
  ens19  up
    session       1, concentrator 2a:1f:b6:65:8b:b9
    address       100.64.0.10, peer 100.64.0.1
    interface     pppoe-client0, default route at distance 10, preferred
    resolvers     192.0.2.53, 192.0.2.54
    up for        4 s
    username      branch1
    followed by   tun0
```

A dial refused says why, in pppd's words:

```
prisma> show pppoe client ens19
  ens19  dialling: refused
    interface     pppoe-client0, default route at distance 10
    username      branch1
    last failure  PAP authentication failed, 3 s ago
    followed by   tun0
```

`show interface <name>` has a `pppoe` row; `show tunnel` names the WAN a
source follows, as for a lease. The running configuration and the saved
file carry `ipv4 address pppoe` and its statements and never the session's
address, nor a block for `pppoe-client<n>`, which the WAN's statement makes.

* The API: `InterfaceConfig.ipv4_pppoe`, `pppoe_username`,
  `pppoe_password` (write-only: GetConfig answers it empty and
  `pppoe_password_set`), `pppoe_service_name`, `pppoe_distance`; in
  `ListInterfaces` the WAN's `pppoe` (`PppoeClient`: state, session id,
  concentrator, address, peer, resolvers, uptime, the session interface,
  distance, preferred, username, service, the last failure and its age, the
  tunnels that follow), and `pppoe-client<n>`'s own row with the session's
  address.
* SNMP: `prPppoeClientTable` (docs/snmp-mib.md); in IP-MIB the session's
  address is `ipAddressOrigin` other(1), volatile(2).
* `show log kind pppoe-client`.

#### Measured (`lab/pppoe-client.sh`)

Box a, a branch: WAN1 by PPPoE against rp-pppoe's `pppoe-server` (PAP, then
CHAP), WAN2 by DHCP from dnsmasq, a WireGuard tunnel to a hub sourced from
WAN1 carrying eBGP, and the BNG on a third interface with a subscriber
dialling it; everything typed at its VTY, pppd run by the container's own
daemon, the watcher running. The ranges are runs 4-9 of 2026-12-04, the
last of them green with every check; times are from the moment named to the
first one-second probe answered, probed every 0.2 s. The off run starts no
watcher: pppd dials and the dataplane is never given the session.

Found on the way, and fixed in the plugin: when the session ended, Linux
deleted the routes through the session interface's Linux end and told
linux_nl nothing, so the dataplane's default kept the session's path beside
WAN2's, with the ATTACHED flag the interface route gave it - and a
WireGuard tunnel's destination, resolved through that default, was ARPed
for on WAN2 and the hub never reached (0 of 5, `show ip fib` with both
paths). The session's end now takes linux_cp's routes through the
interface out of the FIB itself (`bpa_pppoe_client_session_set`), and the
hub was reached over WAN2 2.5 s after the concentrator went. Two shapes of
the route were tried before that: through the concentrator's address,
onlink, which zebra installs the same way and which left the same stale
path; and the interface taken down before the session, which Linux
answered the same way.

**The default goes through the concentrator's address, onlink** (#645),
since 0.157.6. 0.157.5 gave FRR an interface route, `ip route 0.0.0.0/0
pppoe-client0`, which reaches VPP as an ATTACHED default - and on an
installed box, against RouterOS 7.24.5, VPP put an exclusive drop at
preference 0 beside its path: the default forwarded nothing, while the
box's own pings (which leave by the Linux pair, not the FIB) went through.
The same interface route to any other prefix forwarded, and so did the
default through the peer onlink, which the flush above now takes out as
the session ends like any other path through the interface.

| What | Measured |
|---|---|
| From the commit to the dataplane carrying the session | 9.0-11.0 s (the container started, discovery, PAP, IPCP, the watcher) |
| From pppd's ip-up to the session in the dataplane / FRR's default in its FIB | 1.7-4.0 s / 3.1-5.4 s |
| FRR's defaults | `[10/0] via 100.64.0.1, pppoe-client0 onlink` selected, `[20/0] via 198.51.100.1, ens20` standing by; the FIB's lcp-rt default leaves by pppoe-client0 |
| Traffic sent by VPP through the session | 5/5, PPPoE session frames from WAN1's MAC at the concentrator |
| The concentrator restarted: the session in the dataplane again / traffic through it again | 6.9-10.0 s / 8.9-12.0 s after the concentrator went, pppd's 5 s holdoff included (session id 1 again: rp-pppoe numbers from 1) |
| A wrong password | `last failure  PAP authentication failed` on `show pppoe client`, the default on WAN2, `could not dial` in `show log`; put right, the default back on the session in 3.7-7.8 s |
| The concentrator gone: the default on WAN2 / the hub reached over WAN2 | 0.2-1.6 s / 2.5 s |
| The concentrator back, CHAP: the default on the session again | 3.9-21.2 s - where in pppd's discovery retries it was (5, 10, 20 s apart) when the concentrator answered again |
| The BNG answering a subscriber on another interface | the subscriber's session up, WAN1's carrying traffic beside it |
| `save`, the box stopped, started empty, `--load`: the session in the dataplane / traffic across the tunnel | 7.1-10.6 s / 12.1-15.6 s after the load began |

## Loopbacks, and the pair that makes an interface visible to FRR

### Nothing created a linux_cp pair

`lcp create` appeared in five labs and nowhere else in this repository. Nothing
in `appliance/` and nothing in `prismash` paired a dataplane interface into the
kernel. The `linux-cp` settings in the startup configuration — `lcp-sync`,
`lcp-auto-subint` — govern how an **existing** pair behaves; `lcp-auto-subint`
creates a pair for a sub-interface of an interface that is *already* paired.
Neither creates the first one.

So on a box installed from the ISO, VPP owned the NIC and FRR saw no interface
for it. **BGP, OSPF and IS-IS were configurable and inert.** The labs created
the pair by hand, which meant they proved a box nobody received — the third
instance of that shape, after the routing daemons (#99) and OSI passthrough
(#168).

```
interface GigabitEthernet0/12/0
  linux-name vppwan0
  ipv4 address 200.150.0.1/24
  exit
```

`linux-name` is what the kernel, `ip` and FRR see the interface by. Linux
refuses a name over 15 characters and cannot have `/` in one at all — which
matters here because VPP's own names are full of them, and copying one across
is the obvious mistake to make, so it is refused with that sentence rather than
with the dataplane's bare return code.

The pair is **read back** from the box, not remembered. That is the lesson
#161 cost: a state that can be set and never read is one the operator cannot
turn off, and one the running configuration will not admit is on.

TAP rather than TUN, and not as a default: the routing protocols this product
carries are not all IP. IS-IS is OSI straight over the link, and a TUN pair has
no link layer to carry it.

### Loopbacks

```
interface loop0
  ipv4 address 10.99.0.1/32
  description router-id, which a port cannot take with it
  exit
```

**Nothing says `linux-name` there, and the loopback is still visible to FRR.**
A loopback with an `interface` block is paired into Linux under its own name by
default, the way a claimed card is
([#404](https://github.com/andrediashexa/hexarouting/issues/404)). It has to
be: the address a loopback carries is the address FRR announces and binds to,
FRR sees only what Linux has, and until this defaulted the one interface whose
whole purpose is to be reachable by the routing daemons was the one they could
not see. Measured on a box in service — four statements, `commit complete`, the
address on the dataplane, and `vtysh` calling `loop0` a *pseudo interface*.

The default is put into the model at apply, so the next commit does not take
it away, and it is **not written** when it is the interface's own name
([#461](https://github.com/andrediashexa/hexarouting/issues/461)): the
maintainer called `linux-name ens19` under `interface ens19` useless, and it
said nothing a block does not. Since #461 the default covers **every**
interface with a block whose name Linux can take and does not already hold for
something else - a sub-interface and a hot card as well as a card and a
loopback. `linux-name <other>` overrides it and is the only form the text
carries; `no linux-name` takes the override back rather than unpairing, which
the prompt says as it is typed. A file with the old same-name line is read, and
an interface whose block held nothing else keeps its block and its pair.
A loopback's name is free in Linux for a different reason than a card's — a
card's is free because the card left Linux, while `loop0` is a name VPP invents
for an interface Linux never had, its own loopback being `lo` — and either way
it is there to be taken.

Naming a loopback is what **creates** it, the way naming a sub-interface is —
there is nothing else on the box to create it from. `loop<n>` is VPP's own
spelling, so the configuration and `show interface` cannot disagree about what
the thing is called, and the instance number in the name is the instance number
VPP is given: a configuration saying `loop3` produces `loop3`, not whatever was
next free.

`no interface loop0` takes the whole path back down — address, pair, interface.
A physical port is still refused, because that is not something a configuration
can remove and accepting the words for one would promise what the commit cannot
deliver.

**Why a router needs one.** An address on a physical port disappears with the
port. A BGP `router-id`, an OSPF or IS-IS router-id, an iBGP `update-source`
that survives a link failure, and an SNMP or logging source address that does
not move all want an interface that is always up. Until this existed the VTY
could **refuse** `neighbor X update-source Loopback0` for not existing and
offered no way to make one — which is worse than not offering the statement.

### How it is tested

No lab that exercises the VTY creates a pair by hand any more. Every one that
needed a pair — `lcp`, `routing`, `vty`, `igp`, `bgp-policy`, `ipfix-tcp` — now
gets one the way a box gets one, by committing `linux-name` through the VTY.
Two labs that are about the log rather than about the VTY still run `vppctl
lcp create` to stand their topology up: `lab/ipfix-outbuf.sh` and
`lab/ipfix-stop.sh`. While those lines existed each of those labs performed the
product's missing step, and a lab that does that does not test the product; it
tests a box nobody receives. That is the same conclusion as the routing
daemons ([#99](https://github.com/andrediashexa/hexarouting/issues/99)) and OSI
passthrough ([#168](https://github.com/andrediashexa/hexarouting/issues/168)).

The loopback section is where the pairing is proved end to end, because a
loopback is created and paired entirely by the product: there is no NIC and no
veth behind it, so nothing but the product could have made it. It is committed
with **no `linux-name`**, which is the assertion since #404. The rest are that
the interface is on the dataplane, the kernel has it, the address is on it, FRR
holds it, and the pair is in the running configuration read back from the box —
and in the candidate, which is what says the default was written rather than
implied. Then removal, asserted on both the dataplane and the kernel.

And the negative half, without which none of that shows the **pair** is what
did it. That half is now built with `vppctl loopback create-interface`, behind
the product's back, because a loopback configured through this VTY is paired
and the unpaired state can no longer be reached by typing at it. Before #404
the two states were *with* `linux-name` and *without*, and this lab asserted
the unpaired one as the product's ordinary behaviour — a lab pinning what the
box did wrong, which is how this reached a maintainer's box with a green suite
behind it. One measurement changed how that is asserted. `vtysh -c "show interface"` **does** list an unpaired interface —
configuring one stages an `interface` stanza into FRR, and zebra makes a
placeholder object for any interface its configuration names. What FRR does
not have is a real one, and it says so in those words:

```
Interface loop1 is down
  vrf: default
  pseudo interface
```

against the same interface once the product has configured it, with nothing
typed about the pair:

```
Interface loop1 is down
  vrf: default
  index 10 metric 0 mtu 9000 speed 10 txqlen 1000
  flags: <BROADCAST,MULTICAST>
```

`pseudo interface` is therefore the marker both halves are asserted on. The
word the positive half used to look for — `Unknown` — appears in no FRR output
either way, so that check passed on a box with no pair at all.

### And the pair has to survive a reboot

`prisma-routing.service` runs `prismash --load /etc/prisma-routing/prisma-routing.conf`,
which is the same apply path a commit takes — so the pair a box has at boot is
the pair its saved file names. `lab/lcp.sh` asks that out loud: pair a
loopback, save, take it down, and hand the box back the file it wrote.

It found two defects, both of which ended with the unit failing and the box
coming up with **no** configuration at all.

The dataplane reads report every interface VPP has, and once the product makes
pairs one of them is the pair's own TAP — so `save` wrote `interface tap4097`
into the file, and at the next boot, against a VPP with no pairs yet, the
interface-existence check refused the file whole. The Linux end of a pair is
now out of the configuration at both ends: off the device, so no new file
carries one, and out of a file the box is handed, so boxes that already saved
one still boot. Which TAPs those are is read off the box and never guessed
from the name — `tap<n>` is equally what an operator's own `create tap` makes,
and `lab/hw-vpp.sh` runs its whole WAN over one.

And a loopback is created administratively **down**, so its saved
configuration carries `shutdown` — while the apply order shut interfaces down
*before* it created them. The first statement applied named an interface the
dataplane did not have yet, and every loopback this product can create
survived exactly until the next reboot. An interface the same delta is about
to create is now shut down after it exists.

Since 0.156.10 the commit that creates a loopback also brings it **up**
unless the block says `shutdown`. Before, nothing did: `admin_up` is what the
running configuration had down, and a loopback that did not exist had
nothing, so `interface loop0 / ipv4 address ... / no shutdown` committed with
loop0 down - FRR saw no connected route and BGP announced nothing - and a
saved file with no `shutdown` under a loopback came back from `--load` down.
Measured in `lab/tunnel.sh` (#626), where the loopbacks carry the prefixes
the tunnels route.

### MAC, router advertisements, and one interface in detail

```
interface GigabitEthernet0/12/0
  mac-address 02:aa:bb:cc:dd:ee
  no ipv6 nd suppress-ra
  exit
```

`mac-address` matters on a card swap: the upstream's ARP cache, DHCP
reservations and any L2 filtering all key on it.

**VPP advertises this box as a router by default. This product does not.**
Measured on a running dataplane, not assumed: an interface holding an IPv6
address sends a router advertisement every 200 seconds, with a 600-second
lifetime, plus three initial advertisements when advertising starts. On a
subscriber-facing port that is a second default gateway for every subscriber
who gets their prefix by DHCPv6-PD, which is why the default here is the
opposite of VPP's.

So suppression is applied when an IPv6 address is added, and `no ipv6 nd
suppress-ra` is the **exception** an operator writes on the ports that should
advertise — an uplink, a transit link, a port facing routers rather than
subscribers. `ipv6 nd suppress-ra` is accepted too, and says out loud what is
already true.

`is_no` in `sw_interface_ip6nd_ra_config` undoes a previous configuration
rather than meaning "not suppressed", so resuming advertisements is `is_no` on
the suppression and not `suppress = 0`.

The state is **read back** from `sw_interface_ip6nd_ra_dump` (`send_radv`, and
`cease_radv` unset), like every other interface attribute. It was not, once,
and the consequence was not a cosmetic one: the running configuration always
claimed "suppressed", the difference against a candidate that also said
"suppressed" came out empty, and an operator who had enabled advertisements
could not turn them off again — with `show running-config` not admitting they
were on (#161). `show ip6 interface` prints the same text either way, so no
text-based reader would have closed that gap.

The lab measures all three states by counting packets on the wire in the peer
namespace — none by default, three once asked for, none again after
suppressing. Two things had to be right before that measurement said anything:
the capture is opened **before** the commit, because the initial advertisements
go out as advertising starts; and it runs inside the namespace the far end of
the link lives in. Capturing from the wrong namespace is not a loud failure —
tcpdump exits, the file stays empty, and every count reads zero, which made
"the default sends none" pass because nothing could be counted on either side
of the setting.

### `show interface <name>`

```
  pg0
    state       up
    mtu         9000
    addresses   10.0.0.1/24
    linux       vppwan0
    vrf         0 (default)
    mac         02:fe:c1:ed:07:aa
    urpf        off
    cgnat       not attached
    counters
      rx bytes                     120
      punt                           2
```

A summary answers "is the link up". A fault report needs the counters: *up*
and *up and dropping four percent of what arrives* look identical in a table,
and the second is what the operator was calling about. The counters are
printed **uninterpreted**, because during a fault the operator will also look
at `vppctl`, and a number this VTY had summarised would be one they could not
compare.

**An exact name wins over the prefix filter.** `show interface pg0` on a box
that also has `pg0.100` matches both by prefix, so "exactly one match" never
fired for any interface with sub-interfaces — which is every interface an ISP
terminates subscribers on.

### Two things this cost, both worth keeping

**The VTY had a catch-all that sent unrecognised interface statements to FRR.**
`mtu` and `urpf` were intercepted by name; everything else fell through to
`candidate.routing`. So `description` and `shutdown` were staged as FRR
statements — and **FRR accepts both words inside an interface stanza**, so
nothing errored. The description reached FRR's configuration and never the
dataplane; `shutdown` never reached anything that forwards packets.

The lab did not catch it because the assertions read `show running-config`,
which includes FRR's half. They matched the copy that had gone to the wrong
place. **Three assertions were vacuous**, and two more passed because `local0`
is always administratively down, so the running configuration said `shutdown`
on every box before anybody typed it.

The assertions now read the dataplane: the tag from `sw_interface_dump`, the
state from the State column of `show interface`, and one that checks the
description was **not** handed to FRR.

**`flags: 0` segfaults `vat2`.** Administrative down is the absence of
`IF_STATUS_API_FLAG_ADMIN_UP`, and the natural encoding — an empty flag set,
written as `0` — crashes the client, which parses the field as an enum name and
cannot render the empty set. Down is therefore sent as
`IF_STATUS_API_FLAG_LINK_UP`: VPP reads only `ADMIN_UP` out of this message and
ignores the rest, so the value means exactly "admin down". It is written that
way because the obvious encoding crashes the client, not because it reads well,
and the code says so.

## `show running-config interface <name>` - one interface's block (#657)

```
prisma> show running-config interface ens16.3002
interface ens16.3002
 vlan 3002
 description PUBLICA
 ipv4 address 10.234.10.253/30
 mtu 1500
 cgnat outside
 exit
```

The block was always one pipe away (`show running-config | section
ens16.3002`), and an operator who has just been told `% Unknown command` for the
sentence they typed does not look for a pipe. `show configuration interface
<name>` is the same for the candidate, and `show run` is the same word it is
everywhere else. `?` and TAB offer both, and the name completes.

* **Read through the one chain the whole screen uses** (`Shell.config_lines`),
  so a secret is blanked here exactly where it is blanked in `show
  running-config`, and a statement the VTY could not check carries the same mark.
* **The name is matched whole.** `ens16` does not also print `ens16.3002`: the
  pipe filter matches a substring, which is right for a search and wrong for a
  name.
* **Two refusals, because they are two answers.** An interface the dataplane
  has and nothing is set on says `has no configuration block` (and the prose says nothing is set on it); a name that
  is neither on the dataplane nor in the configuration says `no such interface`. No name
  is refused with the form.
* `| section` stays, and still answers for everything that is not an interface.

## `show this`

The configuration of the hierarchy being edited, and nothing above it:

```
prisma# [edit nat / cgnat / pool residential] show this
pool residential
 prefix-inside 100.64.0.0/22
 prefix-outside 200.150.0.16/30
 block-size 512
 policy interleaved
 mode deterministic
 tcp-mss 1400
 exit
```

It shows the **candidate**. Somebody in the middle of an edit asking *"what is
here"* is asking about what they are building; answering with what is committed
would answer a question they did not ask.

It works in every level the VTY has — a pool, a user, an SNMP user and an FRR
block — which required letting `show` reach the sub-modes: each dispatches its
own lines, and without that the command was refused in the one place it exists
for.

Inside an FRR block it shows the block **and everything nested under it**, one
space per level:

```
prisma# [edit router bgp 65001] show this
router bgp 65001
 neighbor 10.0.0.2 remote-as 65002
 address-family ipv4 unicast
  neighbor 10.0.0.2 activate
```

### How it knows what is in the block

The routing half of the candidate is a flat list of verbatim FRR statements
with no record of which block each one belongs to, and it arrives in **two
different shapes**: read back from FRR it is indented, and typed at this VTY it
is not, because `feed()` strips leading whitespace before dispatch.

Walking it by indentation therefore worked on a configuration that had been
committed and re-read, and stopped at the first line of one being typed — which
is the only moment anybody runs `show this`. An operator who typed four
statements, ran it and saw only the header would reasonably conclude nothing
had been accepted
([#180](https://github.com/andrediashexa/hexarouting/issues/180)).

`config.block_paths()` reads each shape by the evidence it carries: an indented
line states its level outright, and a line at column 0 gets the rule
`do_config` itself applies — an opener starts a block, an `exit` leaves one,
anything else belongs to the block currently open. That is also the rule
`frr-reload.py` uses on the same list, which is why leaving a block now stages
its `exit` in the candidate: without it the next top-level statement was handed
to FRR *inside* the block just left.

Inside `router static` the routes come back in **that block's own words**:

```
prisma# [edit router static] show this
router static
 0.0.0.0/0 next-hop 10.0.0.2
```

FRR has no `router static` at all — these are top-level `ip route` statements —
so this is the same transform `save` writes into the configuration file, and
what `show this` says the block holds is what a `commit` will apply.

Inside an interface it shows what the **VTY** stages for that interface —
description, addresses, VLAN tags, VRF, MTU, uRPF and the rest — beside the FRR
statements typed in the same block. Those fields live in `Config`, not in the
routing list, and the same list is what `save` writes.

Inside a pool it prints the pool as it is typed under `cgnat` - `pool
residential` and its lines. In `cgnat` it prints that level's statements, and
in `nat` the whole block (#446). `show configuration` and `show running-config`
go through `Config.text()` and therefore carry the `nat` > `cgnat` block and
the `router static` block, which is also what `save` writes - so the screen
can be copied into a file and loaded back.

## The boundary between what was checked and what was carried

This VTY models part of FRR and forwards the rest. Both halves used to print
the same way, so a configuration display said nothing about which was which:

```
prisma# [edit] show configuration
...
! routing
router bgp 65000
neighbor 10.0.0.2 remote-as 65001
coalesce-time 1000
neighbor 10.0.0.2 soft-reconfiguration inbound
exit
```

The first of those three statements is in the command tree. The other two are
offered by `?` nowhere, and reach FRR unread. An operator reading that screen
had no way to separate what the box had checked from what it had merely
carried, and so read a guarantee into all of it.

The boundary **MUST** be visible
([#141](https://github.com/andrediashexa/hexarouting/issues/141)). The same
screen now reads:

```
! routing
router bgp 65000
neighbor 10.0.0.2 remote-as 65001
coalesce-time 1000  <- not checked
neighbor 10.0.0.2 soft-reconfiguration inbound  <- not checked
exit
! prismash: 2 statement(s) above are marked '<- not checked': this VTY has no
! prismash: grammar for them and handed them to FRR word for word
```

### What decides it: the command tree, and nothing beside it

`prismash.statement_checked()` walks the grammar in force for the block the
statement sits in - the **same** walk that decides what `?` offers there. There
is no list of modelled statements kept alongside the tree, and there
deliberately never will be: a second list has to be kept in step with the
grammar by hand, it goes stale, and a stale list marks a statement as checked
when nothing checked it. That is the defect class this repository calls
*confidently wrong*, and a marker that is confidently wrong is worse than no
marker at all.

Two consequences worth knowing:

* **The same statement is marked in one block and not in another.**
  `neighbor 10.0.0.2 soft-reconfiguration inbound` is in the address-family
  neighbour grammar and not in the plain one, so it is marked inside
  `router bgp` and not inside `address-family ipv4 unicast`. That is the tree
  answering, not a word list.
* **Teaching the tree a statement is the whole change.** Adding it to
  `BGP_BLOCK` stops it being marked, with nothing else edited. There is an
  assertion for exactly that, because it is the property the design rests on.

`config.block_paths()` says which block each line is in, the same function
`show this` uses, so the display and the marking cannot disagree about where a
statement sits.

### Where it is shown

| | |
|---|---|
| `show this` | **Yes**, and this is the one that matters most: it is what an operator runs *while they are still typing*. Being told at commit time that half of what they typed went through unread is being told after the fact. |
| `show configuration` | Yes. |
| `show running-config` | Yes - it shares `print_config()` with `show configuration`. |
| `show configuration compare` | No. It prints a **diff**, whose lines already carry a marker of their own and cannot be copied back as configuration; the question it answers is *what changed*, and the statements it names are marked in the two commands above. |

Only the routing half is marked. Everything above `! routing` is modelled by
construction: `Config.parse()` records a line it cannot hold in `unknown`, and
`commit` refuses to run while either the candidate or the running configuration
holds one. There is no passthrough there to mark, and a marker is a claim -
"this was checked" has to stay worth something.

Standing in a block this VTY has no grammar for at all, the header carries the
mark, because *nothing in here was read* is different news from *this one
statement was not*:

```
prisma# [edit vrf red] show this
vrf red  <- not checked
 ip route 10.9.0.0/16 10.0.0.9  <- not checked
! prismash: 2 statement(s) above are marked '<- not checked': this VTY has no
! prismash: grammar for them and handed them to FRR word for word
```

### How it is shown, and why it is sixteen characters

Two parts, because they answer two questions.

**Per line**, `  <- not checked`. Short on purpose: the console an operator
reaches this box on when the network is down is 80 columns, and the statements
most likely to be marked are the long ones -
`neighbor 2001:db8:aaaa:bbbb::1 soft-reconfiguration inbound` is 59 of those
columns before anything is appended. The marker this replaced was
`    <- not checked by this VTY`, which put that line at 89 columns and wrapped
it; a marker that wraps stops being read. An assertion holds every marked line
of a realistic configuration under 80 columns, and the commit refusal that
quotes these same lines is held to the same number, from the same constant -
see *The prose is wrapped by measurement* below.

**Once at the end**, a two-line note saying what the mark means and **how
many** there were. The count is the number an operator reviewing a change
before a maintenance window actually wants: *two of these went through unread*
is a different decision from *thirty did*.

The note is printed **only when something is marked**. Passing statements
through is the normal case for FRR configuration, and by the rule this
repository already applies to alarms
([#205](https://github.com/andrediashexa/hexarouting/issues/205),
[#208](https://github.com/andrediashexa/hexarouting/issues/208)) a line printed
under every configuration would be read once and skipped forever.

### `commit` says nothing; `commit check` names the number

A successful `commit` prints nothing about the boundary, and that is argued
from the same rule. Passthrough is the **normal** case here - a working FRR
edge has `no bgp ebgp-requires-policy` in it, and this VTY models no `no`
statement inside a block at all - so a warning on every commit would be an
alarm that is always on. Worse than being ignored on its own: the habit of
skipping the last lines of a commit takes the *"FRR accepted these statements
and did not keep them"* refusal with it, and that one is about a commit that
did not happen.

The **refusal** is the exception, and it is argued below under what `commit`
concludes from a statement's absence.

`commit check` is the opposite kind of moment. It is a question the operator
chose to ask, and its whole subject is how much was verified. It already said
*"routing statements are checked for structure only"*, a sentence that names no
number. Now it names one:

```
prisma# [edit] commit check
configuration check succeeds for CGNAT and the box's own configuration
  2 routing statement(s) have no grammar in this VTY and were not read at all
    'show configuration' marks them; they go to FRR exactly as typed
  routing statements are checked for structure only; FRR validates them at
  commit, and can still refuse one
```

### Presentation only, and why that is the dangerous half

`save` writes a file the box **reads back at boot**, and `commit` hands the
same statements to `frr-reload`. A marker that leaked into either becomes a
statement FRR does not understand; the load is refused whole, and the box comes
up with **no configuration at all**. That is how both boot defects behind
[#182](https://github.com/andrediashexa/hexarouting/issues/182) ended, and it
is worse than the problem the marker solves.

**Measured at a live FRR 10.7.1**, because this is the half that must not be
supposed:

```
probe# configure terminal
probe(config)# router bgp 65000
probe(config-router)# coalesce-time 2000  <- not checked
% Unknown command: coalesce-time 2000  <- not checked
```

and the same statement in a **file**, which is the shape the boot takes, is
refused by `vtysh` before any daemon sees it - `frr-reload.py --test` stops at:

```
ERROR: vtysh failed to process new configuration: vtysh (mark file) exited
with status 2: line 5: % Unknown command:  coalesce-time 1000  <- not checked
```

The same file with the marker removed gets past that stage. A file carrying
only the `! prismash:` note lines gets past it as well - `!` opens a comment in
FRR's parser too - but that is defence in depth and not the reason the parser
strips them: this file is read back by `prismash --load`, whose routing section
takes every line it is given as a statement.

The same session measured the two statements from the issue, and both answers
are worth having. `coalesce-time 1000` is accepted by FRR and kept verbatim,
so the example is real passthrough and not a typo. And
`neighbor 10.0.0.2 soft-reconfiguration inbound` typed directly inside
`router bgp` is accepted and **relocated** by FRR into
`address-family ipv4 unicast` on read-back - which is exactly why this VTY
marks it in the outer block: it has no grammar for the statement there, and
what FRR did with it is not something the box was in a position to say.

So the marking exists only in the display path, and that is asserted
separately: after a `show configuration`, a `show running-config`, a
`show this` and a `commit check`, `Config.text()` is byte for byte what it was,
the list handed to `frr-reload` is the statements as typed, and the file
`save_running()` writes carries neither the mark nor the note and parses back
to the same statements.

The other half of the same hazard is that an operator copies what is **on the
screen** into a file. `Config.parse()` therefore strips the marker from the end
of a line and skips any line starting with `! prismash:`, and both constants live
in `config.py` so the half that writes them and the half that removes them
cannot come to be spelled differently.

### How much of a working box is outside the boundary

Measured, not estimated. A provider edge was configured at a live FRR 10.7.1 -
prefix-list, route-map with `match` and `set`, an eBGP transit session with
policy, OSPF, a default route - and its `show running-config` read back and put
through the display. **Three statements of twenty-four** are marked:

```
hostname prisma-routing  <- not checked
service integrated-vtysh-config  <- not checked
...
 no bgp ebgp-requires-policy  <- not checked
```

That proportion is the point of the design being proportionate: a display where
everything is marked says as little as one where nothing is. The read-back is
kept as a fixture in `test/test_prismash_complete.py`, with each of the
twenty-one unmarked statements named one by one - a count passes just as well
when the wrong lines are the clean ones.

### What it immediately revealed

The first thing a visible boundary shows is how much is outside it. `no`
statements inside a block - `no bgp ebgp-requires-policy`, which nearly every
FRR BGP configuration carries - are modelled nowhere, so they mark. That is not
the marker being noisy; it is the marker being right, and it names the next
piece of grammar worth having.

## Which daemons run

`frrinit.sh` starts `zebra`, `mgmtd` and `staticd` unconditionally. Everything
else is a line in `/etc/frr/daemons`, and Debian ships `bgpd=no`, `ospfd=no`,
`ospf6d=no` and `isisd=no`.

So a box installed without changing that runs the dataplane, the VTY and static
routes, and **not one routing protocol** - while the VTY offers all four, `?`
lists them and `commit` accepts them
([#99](https://github.com/andrediashexa/hexarouting/issues/99)).

`appliance/install.sh` therefore enables them explicitly. Inheriting a
distribution default for something this product claims to support is how it
went unnoticed for as long as it did - and what hid it is that `lab/routing.sh`
starts those daemons **by hand**, so the lab proved a control plane the shipped
box did not have. `lab/install-iso.sh` now asserts them on the installed disk,
which is the only place the question means anything.

`ospf6d` was the fourth, and it was missing from that list for longer than the
other three
([#187](https://github.com/andrediashexa/hexarouting/issues/187)). `router
ospf6` was a word the VTY did not model and handed straight to FRR, so it
committed on a box where the daemon serving it was enabled nowhere. The
decision the issue asked for - take the statement out of the command tree, or
make it work - was settled by measuring rather than arguing: an OSPFv3
adjacency over a `linux_cp` pair reaches Full and its prefix reaches the VPP
FIB, over the same punt path OSPFv2 has always used. `lab/igp.sh` asserts it
there, and it no longer holds a daemon list of its own: it runs
`appliance/install.sh` into a fakeroot and starts what the installer enabled,
so the lab cannot go on proving a control plane the shipped box does not have.

`commit check` refuses a `router <protocol>` statement whose daemon is not
running:

```
error: router bgp 65001: bgpd is not running
    the statement would commit and reach nothing. Enable bgpd in
    /etc/frr/daemons and restart frr
```

That refusal exists because the silence is not otherwise guaranteed: `vtysh`
prints `bgpd is not running` while `frr-reload.py` still returns 0, which is
how a commit reports success for configuration that reached nothing.

The boot self-test reports which routing daemons are answering, as a warning
rather than a failure - a box deliberately running fewer daemons is a
legitimate deployment, and a box that cannot run BGP should say so before
somebody configures BGP on it.

### `show version` names them, because seven messages send the operator there

Seven of the VTY's own messages named `show version` as the way to find out
which daemons are running: the `commit` branch where nothing took, `show bgp`
with no answer, `show ospf` twice, `show isis` twice, and `configure` refusing a
box whose dataplane is still starting. `show version` printed three version
strings and said nothing about daemons, so every one of those hints ended at a
command that could not answer it
([#272](https://github.com/andrediashexa/hexarouting/issues/272)) - which costs
more than no hint at all, because a reader who finds no mention of `bgpd`
concludes `bgpd` is fine.

It now prints both halves:

```
Prisma Routing 0.67.0
  dataplane: vpp v26.06-release
  routing:   FRRouting 10.7.1 (prisma-routing).
  daemons:   running  mgmtd ospfd staticd watchfrr zebra
             stopped  bgpd isisd ospf6d
             a stopped daemon takes the configuration that needs it and reaches
             nothing; enable it in /etc/frr/daemons and restart frr
```

The **stopped** row **MUST** be printed, and it is the one the operator came
for. They arrived from a message that named a single daemon - "bgpd may not be
running" - so the answer has to name that daemon too. A list of what is up
answers "is bgpd running" only by an absence the reader has to notice, and a
reader scanning for a word that is not there is how the wrong conclusion gets
drawn.

The **running** row is whatever FRR reports, not only what this VTY can
configure: that half is a measurement, and narrowing a measurement to a list
loses whatever the list forgot. The stopped row can only be the other way
round, and the daemons it expects are read off the command tree rather than
kept by hand - which is exactly what #187 was, every list on the box missing
`ospf6d` while the grammar offered `router ospf6`. A daemon `ROUTER_DAEMON`
knows but the grammar does not offer, `ripd` among them, is **not** reported:
that map validates whatever reaches FRR, and "ripd stopped" on every box would
be true and useless.

An FRR that is not answering **MUST** be reported as such and **MUST NOT** be
reported as no daemons running:

```
  daemons:   FRR is not answering, so which daemons are running is not known
             this box's routing control plane is down rather than idle:
             'systemctl status frr' and its journal say why
```

Those are different faults and the next move differs: one is a control plane
that is down, the other is a box whose daemons were never enabled in
`/etc/frr/daemons`. Reporting the first as the second sends the operator to edit
a file on a box that would not have read it. `Frr.daemons()` returns `None` for
the first and a set for the second, and it is the **one** place that asks FRR -
the `commit check` refusal above reads the same call, so the two answers cannot
come to disagree.

Both rows are wrapped against `CONSOLE_COLUMNS` rather than printed whole. The
running row's length is not the VTY's to predict - a box with `ldpd`, `bfdd`,
`pathd` and the rest enabled runs well past the 80 columns of the serial
console these messages are read on
([#252](https://github.com/andrediashexa/hexarouting/issues/252)) - and
truncating it would drop the end, which is where the name somebody is looking
for is as likely to be as anywhere else. No daemon name is ever split, so each
one stays greppable.

## Two hierarchies the tools underneath do not have

CGNAT is configured in the `nat` > `cgnat` levels, and static routes inside
a `router static` block:

```
nat
 cgnat
  pool residential
   prefix-inside 100.64.0.0/22
   exit
  timeout udp 300
  exit
 exit

interface TenGigabitEthernet0/0/0
 cgnat inside
 exit

router static
 0.0.0.0/0 next-hop 200.150.0.1
 exit
```

Neither hierarchy exists in the tool that ends up holding the configuration.
VPP's plugin knows `cgnat`; FRR has no `router static` at all - its static
routes are top-level `ip route` statements, and a `router static` line handed to
`frr-reload` is refused mid-commit. So both are **this VTY's own grammar**,
translated at the one place typed configuration enters (`Shell.nat_rewrite`,
`hierarchy_rewrite`) and at the one place a file is read
(`config.denest_nat`, `config.ungroup_static`), so the screen and the file
cannot drift apart. The model underneath still holds the plugin's flat words
(`cgnat pool residential`), and so does the dataplane's own `show bpa config`,
which is why `Config.parse(..., dataplane=True)` reads that text without the
block.

**`nat` and `cgnat` are levels that are entered** (#446, the maintainer's
decision of 2026-09-24). `nat` enters `[edit nat]`, where `cgnat` is the only
statement; `cgnat` enters `[edit nat / cgnat]`, where the pools, logging,
identity, the timeouts and the session table are typed in their own words -
`pool residential`, `logging enable`, `no pool residential`. A pool is entered
from there and `exit` returns to it.

**An interface's side of the CGNAT is on the interface** (#465, the
maintainer's decision of 2026-09-26): `cgnat inside` or `cgnat outside` in its
block, `no cgnat` to take it out. The model is the one field it always was,
`Config.interfaces`, and only where it is written moved. `interface ens18
inside` under `cgnat` is still taken, with a note naming where it will be
shown, because runbooks and scripts type it. A file saved with it under
`cgnat` is still read, the next `save` writes it in the interface's block, and
`show bpa config` still reads back the plugin's flat
`cgnat interface <name> <side>`. `exit` and `up` leave one level, `top` and `end` all of
them, and `commit`, `show` and `rollback` mean the same at every level.
`cgnat` is a level of its own, rather than `nat` holding the pools directly,
so that other kinds of translation can sit beside it.

**The one-line form is gone**, typed and in a file, by the same decision:
`nat cgnat pool ...`, `nat cgnat interface ...` and the older bare
`cgnat ...` are refused, with what to type instead:

```
error: the one-line CGNAT form is gone
    enter 'nat', then 'cgnat', and type the rest there: 'pool <name>',
    'interface <name> inside', 'logging ...'
```

A saved file that still carries the form is refused whole at boot, which is
the #436 precedent: the upgrade page tells the operator to `save` after the
upgrade and before the reboot, and `save` writes what is running in the
block. `lab/upgrade.sh` asserts both halves - the old file refused by this
tree's grammar, and the file `save` leaves holding the block.

What the box **writes** is the block: `Config.text()` emits the pools, then the
attachments, then the globals, inside `nat` > `cgnat`, and the static routes as
a `router static` block, so `show running-config`, `show configuration` and the
file `save` writes all carry it. The round trip is asserted in
`test/test_prismash_config.py` and end to end in `lab/vty.sh`, which loads a
one-line file and watches it refused with nothing applied, loads the block
and watches the pool reach the dataplane and the route reach FRR, saves, and
loads what the box itself wrote.

Under `nat` there are two levels, `cgnat` and, since #572, `nat64`:

```
error: under 'nat' there is 'cgnat' and 'nat64'
    each enters its level; 'exit' leaves 'nat'
```

* **Inside a block nothing is rewritten.** A route-map clause or a description
  may legitimately begin with any word, and rewriting on the strength of a first
  token would edit somebody's policy. The rewrite runs only at the top level of
  configuration mode, plus inside `router static`, which is this VTY's own
  block.

The static routes of a VRF are **not** hoisted into the block: FRR writes them
inside the `vrf red` stanza, indented, and moving one out of it would move the
route to another table - a display transform that changes where packets go. So
`config.group_static()` hoists a route only where `config.block_paths()` says
nothing encloses it; the statement alone cannot answer this, which is why
`config.is_static_route()` deliberately does not try.

**A message that NAMES one MUST name the block too.** `router static` is the
global table, so a refusal that calls a VRF's route `router static /
10.9.0.0/16 next-hop 10.0.0.9` sends the operator to a table the route is not in - and
if they type it where the message said it was, they have put a route meant for
a VRF in the global table. Measured at FRR 10.7.1: a route typed into `vrf red`
is read back inside that block, indented, still spelled `ip route`. So a
refusal names it the way `show configuration` prints it:

```
error: FRR accepted 1 statement(s) of this commit and did not keep them
    vrf red / ip route 10.9.0.0/16 10.0.0.9  <- not checked
```

`config.as_hierarchy()` takes the block path for this reason and `config.block_of()`
finds it, because a refusal is handed a statement with its position already
stripped off - and position is the whole question for a static route
([#251](https://github.com/andrediashexa/hexarouting/issues/251)).

## Moving inside the hierarchy: `top` and `up`

`[edit router bgp 65000]` reads as JunOS to anybody who has ever met JunOS, and
in JunOS `top` and `up` mean what they look like. This VTY means the same thing
by them:

```
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residential
prisma# [edit nat / cgnat / pool residential] prefix-inside 100.64.0.0/10
prisma# [edit nat / cgnat / pool residential] top
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000] address-family ipv4 unicast
prisma# [edit ...r bgp 65000 / address-family ipv4 unicast] up
prisma# [edit router bgp 65000] top
prisma# [edit]
```

**Neither of them is `exit`.** The candidate survives, configuration mode
survives, and the operator lands where they said — which is the whole
difference between a navigation word and a way out. `exit` at the top of
configuration mode leaves the mode; `top` and `up` never do.

**A pool, an interface, an account, an SNMP user and an FRR block are one level
each**, and they do not nest: a sub-mode is entered from the top of
configuration mode, so a box is in one or the other and never in both.
`Shell.config_depth()` counts them the same way, which is what lets these be
one pair of words rather than four.

**`up` writes the block's own `exit` into the candidate**, exactly as typing
`exit` would. The routing section is a flat list and `block_paths()` decides
which block a statement belongs to by reading it forward, so a block that was
opened and never closed swallows whatever is typed next — the defect behind
[#180](https://github.com/andrediashexa/hexarouting/issues/180). `router
static` is the exception it already is everywhere else: FRR has no such block,
so there is nothing to close.

**Going up further than the tree goes is refused, not clamped**, and this is
the one place this VTY deliberately does not behave like JunOS:

```
prisma# [edit router bgp 65000] up 2
error: up 2: there are only 1 level(s) below the top here
    'top' goes all the way up in one word
```

Leaving more levels than were asked for puts the operator somewhere they did
not type, and the next statement lands there — the same class of surprise this
issue is about. `top` is one word away and says it exactly. `top` at the top,
by contrast, is **not** a refusal: it says "put me at the root", and a box
already there has done what was asked.

### Why they had to exist: the words a level owns

Before [#400](https://github.com/andrediashexa/hexarouting/issues/400) neither
word was a statement of this VTY, so both fell through to the passthrough that
hands a line to FRR verbatim. `top` typed at `[edit router bgp 65000]` became a
routing statement, `vtysh` refused the candidate at the next `commit`, and
**every commit after that failed the same way** — on a box whose routing was
fine. It was found on a production box, where an address had been typed twice
over because the commit in between had been refused and read as a no-op.

`ping`, `traceroute` and `mtr` were the same defect with a different word. They
are answered in operational mode, they were dispatched there and nowhere else,
so in configuration mode they went into the candidate as well.

All five now live in **one place** — `Shell.owns_word()`, called at the head of
`do_config`, `do_pool`, `do_user` and `do_snmp_user`. The alternative is four
copies of two branches, and the copy that gets forgotten is the one in the mode
somebody is standing in when they need it, which is exactly how this happened.
They are offered by `?` wherever they work, out of `Shell.level_words()`, and
`top` and `up` are left out at the top of configuration mode where the box
refuses them: a `?` that offers a word the next keystroke refuses teaches the
operator that the list is a guess.

### What a refused commit now says

FRR's own words are the first line and are unchanged — it says which statement
it could not parse and nothing here says it better. What it does not say is how
that statement got there, or how to get out:

```
prisma# [edit] commit
routing validation failed: line 4: % Unknown command: top
    these statements were handed to FRR unread, so a word that is not a
    statement is one of them:
      top
    'rollback 0' discards the candidate and leaves the running configuration
    alone; 'show configuration' marks every statement this VTY passed through
    unread
```

The named set is the one the boundary marker marks — `unread_statements()`
calls the same `block_paths()` and `statement_checked()` that `mark_routing()`
does, so a refusal cannot name a different set from the one `show
configuration` shows. It stops at five: a refusal that prints forty lines is
one nobody reads to the end of, and the screen that shows every one of them
already exists.

The way out is the half that was missing. On the box this was filed from,
`commit` had been refused three times before anybody thought of `rollback 0`.

### Where it is measured

`lab/vty.sh` drives a session on a running box that navigates with `top` and
`up`, sets an MTU inside an interface, opens `router static` after a `top`,
answers a probe, and then **commits**. The commit is the assertion: a candidate
carrying one of these words is one `vtysh` refuses, so a lab that only read the
candidate back would have passed before the fix as well. It also asserts the
two refusals, and that a word FRR cannot read still fails the commit with the
statement and `rollback 0` named.

That lab is how the fix was found to be incomplete. The first pass gave the
words to `do_config`, `do_pool`, `do_user` and `do_snmp_user` and missed a
fifth path: `hierarchy_rewrite()` reads the inside of `router static` before
`do_config` sees the line, and its pass-through list did not carry them - so
`top` worked at every level except that one, which is the copy-per-level
failure this issue is about, one layer further in. `test/test_prismash_units.py`
now has a box for it as well, because a defect a lab found and no unit box
holds is a defect that comes back the next time the list is edited.

### FRR is asked at the prompt, before a statement is staged

Until [#431](https://github.com/andrediashexa/hexarouting/issues/431) the
passthrough staged whatever reached it, and the first reader of a typed
routing statement was `frr-reload --test` at `commit`. `banana split` at
`[edit]` went into the candidate; so did `bananas` inside `router bgp` and
`netwrk 10.0.0.0/8` inside an address-family. The operator met each one at
`commit`, in FRR's words, lines away from where it was typed. The maintainer
filed it from a box.

Every line that reaches the passthrough is now handed to
`vtysh --dryrun -f <file>` first, where the file is the open block path
followed by the line. A statement FRR refuses is refused **where it is
typed**, and nothing is staged:

```
prisma# [edit router bgp 65000] netwrk 10.0.0.0/8
error: not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: netwrk 10.0.0.0/8
    '?' lists what this level takes
```

**Why FRR's grammar and not this VTY's.** This VTY models a part of each
FRR grammar on purpose (`statement_grammar()` says why), and a partial model
cannot answer "does this statement exist". Only the whole grammar can, and
`vtysh` carries the whole grammar compiled in.

**Measured on FRR 10.7.1, the pinned version, with no daemon running.** This
is the property the design rests on: a box whose `bgpd` is down still gets its
typo caught.

| typed | `vtysh --dryrun` |
|---|---|
| `banana split` | rc 2, `% Unknown command` |
| `neighbour-typo ...` inside `router bgp` | rc 2, `% Unknown command` |
| `bgp router-id 999.1.1.1` inside `router bgp` | rc 2, `% Unknown command`: a bad **value** gets the same words |
| `neighbor` inside `router bgp` | rc 4, `% Command incomplete` |
| `neighbor 192.0.2.1 remote-as 65001` | rc 0 |

A run takes about 18 ms. Because a bad value gets the same answer as a bad
word, the refusal quotes FRR instead of naming a word it guesses was wrong.

**A block FRR refuses is not entered.** The check runs before `frr_ctx`
grows, so the operator is not left inside a block the box has just refused,
where every next line would land.

**When FRR cannot be asked** (no `vtysh`, or no answer in 10 s), the statement
is staged, and the prompt says so: *staged WITHOUT being checked, because FRR
could not be asked*. Staging it silently would claim a check that did not
happen. Refusing it would make routing impossible to configure on a box whose
`vtysh` is missing, when `commit` still runs `frr-reload --test` as the net
under it.

**What this does not change.** The `<- not checked` marker still means what it
meant: this VTY's own tree did not read the statement. FRR's grammar did,
when it was typed. A statement loaded from a saved file was not checked at a
prompt, and FRR refuses a bad one there as it always has: the whole file, at
`commit`. The two doors give the same answer. Only the moment differs.

**The VTY-owned hierarchies had one gap of their own.** `cgnat interface`
with no name did not reach its branch, which wants a space after the word, so
it was staged as `nat cgnat interface`. The same was true of `cgnat pool`,
`cgnat timeout` and `cgnat logging foo`: #273 checked the first word after
`cgnat` and nothing after it. `cgnat_statement_short()` now walks the rest
against `CGNAT_CONFIG`, the same table `?` offers from.


## Static routes

```
prisma# [edit] router static
prisma# [edit router static] 0.0.0.0/0 next-hop 200.150.0.1
prisma# [edit router static] 192.168.0.0/24 next-hop 172.16.0.1 distance 200 tag 100 description link to POP-2
prisma# [edit router static] 2001:db8::/32 next-hop 2001:db8:0:1::1
prisma# [edit router static] exit
prisma# [edit] commit
```

**One statement, since
[#436](https://github.com/andrediashexa/hexarouting/issues/436)**:
`<prefix> next-hop <next-hop> [distance <1-255>] [tag <1-4294967295>]
[description <text>]`. The next hop is an address, an interface, `blackhole`,
`Null0` or `reject`. `distance` and `tag` MAY come in either order, and
`description` MUST be last because it takes the rest of the line. There is no
`ip route` or `ipv6 route` here: the family comes from the prefix, because a
prefix with a colon in it is IPv6 and nothing else, and asking for the family
as well is asking the operator for the chance to contradict themselves.

* **The spelling before it, `route <prefix> <next-hop>`, is refused**, at the
  prompt and in a saved file, and so is FRR's own `ip route` typed inside the
  block. The maintainer decided on 2026-09-24 not to carry a second spelling.
  The consequence is written down on purpose: a box whose saved file still has
  `route ...` refuses that file at boot. The way through costs one command:
  the upgrade restarts nothing, so the routes are still in FRR afterwards, and
  `save` writes what is running, in the new spelling. The wiki's upgrade page
  says to `save` before rebooting, and lab/upgrade.sh measures exactly that.
  The rollback revisions written before the upgrade are the part `save`
  cannot reach. A revision holding a static route in the old spelling is
  listed and loaded, and its `commit check` names that line and applies
  nothing. lab/upgrade.sh asserts that too, so the cost is measured.
* **A route is its prefix and next hop.** Typing the same pair again changes
  that route, it does not add a second one. `no <prefix> next-hop <next-hop>`
  removes it, whatever tag and distance it carries.
* **Tag and distance are FRR's.** Measured on FRR 10.7.1: they are taken in
  any order and always read back as `ip route <prefix> <hop> tag <n> <distance>`,
  which is the spelling this VTY stores and translates back.
* **The description is this box's.** FRR has no field for one: `ip route ...
  description x` is `% Unknown command`. It is kept in
  `/etc/prisma-routing/static-route-descriptions`, written by `commit`, and read
  back by `running_config()` for the routes FRR still has. A description whose
  route is gone is not shown. Changing only a description is a change of its
  own (`route_desc_changed`), so that commit is applied, and is not reported as
  one with nothing to do.

Staged in the candidate and applied by `frr-reload` like every other routing
statement, so it is committed and rolled back the same way - and a rollback
removes it from the **FIB**, which is the only place that matters.

`commit check` refuses a next hop that is on no connected network:

```
error: this next hop is on no connected network: 172.31.99.1
    router static / 10.55.0.0/16 next-hop 172.31.99.1
    the route would be accepted and never reach the forwarding table
```

Accepted, such a route sits in FRR and never reaches the FIB - the exact
failure `show route verbose` exists to find afterwards, and cheaper to say at
the prompt than to have somebody find during an outage.

The refusal names the statement the way `show configuration` prints it, which
is what the operator has on the screen. A top-level `ip route` is translated
back to `router static / <prefix> next-hop ...`, this VTY's own spelling, precisely because
searching the screen for `ip route` after reading the error found nothing. A
route inside a block this VTY has no grammar for keeps FRR's spelling, because
that is how the block is printed too.

### The question is asked of the table the route is in

A route inside a `vrf red` block forwards out of **that VRF's** table, so the
check resolves its next hop there and **MUST NOT** answer from the global one.
It used to answer from FIB table 0 for every static route in the candidate, and
that gave both wrong answers at once
([#255](https://github.com/andrediashexa/hexarouting/issues/255)). Measured at a
live VPP 26.06 with `172.31.99.0/24` connected only in table 10 and
`200.150.0.0/24` connected only in table 0:

| Typed inside `vrf red` | Before | After |
|---|---|---|
| `ip route 10.55.0.0/16 172.31.99.1` | refused | accepted |
| `ip route 10.55.0.0/16 200.150.0.2` | accepted | refused |

The second line is what the issue was filed for - a route that cannot forward,
committed in silence on evidence from a table it does not forward in. The first
costs more: a configuration that works, turned away at the prompt, which is the
harm [#208](https://github.com/andrediashexa/hexarouting/issues/208) was filed
for and the worst thing this VTY can do.

**Which table a VRF is, is FRR's answer and not this VTY's.** An interface's
`vrf` here is a number and an FRR block is a name, and only the box knows they
mean the same table - so the mapping is read from `show vrf`, where FRR reports
`vrf red id 3 table 10`. Measured that the number is the one the FIB is keyed
by: a kernel route in table 10 arrives in VPP as `ipv4-VRF:10`, because
`linux_nl` creates the FIB from the kernel's own table id.

**A VRF the box cannot place is SAID, not passed over.** FRR reports a VRF with
no Linux device as `inactive`, and there is no table to resolve anything
against:

```
note: 1 static route(s) in 'vrf green' were not checked for a reachable next hop
    FRR reports no routing table for it, so nothing on this box holds its
    routes yet
    first one: ip route 10.55.0.0/16 172.31.99.1
```

A note and **not** a refusal: the VRF may be about to exist, and refusing a
configuration this VTY merely cannot see is the same harm as above. But it is
printed, because a check that quietly does not run is one the operator believes
ran and passed. An FRR that could not be asked at all says so in those words
instead - *"no table for this VRF"* would send somebody to create one that is
already there.

**On FRR 10 a static route is configured through `mgmtd` and served by
`staticd`.** Without them `vtysh` answers `mgmtd is not running` to every
`ip route`, which is how one can be typed, accepted and never exist.
`frrinit.sh` starts both on an installed box; anything that starts FRR daemons
by hand has to start them too - `lab/routing.sh` did not, and that is what this
was found by.

## Components

| Piece | Role |
|-------|------|
| VPP | Dataplane: forwarding and CGNAT (`bpa` plugin) |
| FRR | Control plane: `bgpd`, `ospfd`, `ospf6d`, `isisd`, `zebra` |
| `linux_cp` + `linux_nl` | The glue between them |
| `prismash` | Prisma Routing's configuration shell |

```mermaid
flowchart TB
    subgraph L["Linux"]
        FRR["FRR daemons"]
        TAP["vppwan0 (TAP)"]
        FIB["kernel FIB"]
        FRR -->|installs routes| FIB
        FRR <-->|adjacency| TAP
    end
    subgraph V["VPP"]
        IF["host-interface / DPDK port"]
        VFIB["VPP FIB"]
        NL["linux_nl"]
    end
    TAP <-->|linux_cp mirror| IF
    FIB -->|netlink| NL --> VFIB
    IF -->|transit traffic| VFIB
```

FRR does not need to know VPP exists.

## Pitfall 1 - inherited MTU stalls OSPF

The TAP created by `linux_cp` comes up with the dataplane's MTU - VPP's 9000
until 0.152.1, the box's 1500 since
([#592](https://github.com/andrediashexa/hexarouting/issues/592)), and 9000
still on a box upgraded from before it. If the TAP and the link disagree,
OSPF forms a neighbour, reaches **`Exchange/DR` and stops there**: it
compares MTU in Database Description packets and gives up silently. No log
says "MTU mismatch"; the operator sees an adjacency that never completes.

With the MTU aligned, the adjacency reached **`Full` in 8 seconds**.

* MTU **MUST** be explicit configuration, never inherited.

**The box supplies a default itself.** The tuner writes `ethernet {
default-mtu 1500 }` into `startup.conf` (#592), or the card's own maximum when
that is lower - `default-mtu <the card's maximum>`
([#382](https://github.com/andrediashexa/hexarouting/issues/382)) - so the
dataplane interface *and* its `linux_cp` pair start at a value the card
accepts with nobody told to do anything; `docs/appliance.md` carries the
measurements. That is a **default, not an override**: `mtu <n>` below is
applied after VPP is up and wins. A box upgraded from before 0.152.1 keeps
VPP's 9000, and the upgrade wrote `mtu 9000` into its interfaces.

**OSPFv3 has the same stall, for the same reason.** RFC 5340 keeps the
Interface MTU field in the database description packet, so a `linux_cp` pair
at 9000 against a 1500 wire stops an OSPFv3 adjacency short of `Full` exactly
as it does an OSPFv2 one - measured on `lab/igp.sh`'s topology, and measured
again reaching `Full` within seconds of the two being made to agree. The
warning `commit check` prints therefore fires on an OSPFv3 interface as well,
and `ipv6 ospf6 mtu-ignore` and `ipv6 ospf6 passive` silence it the way the
`ip ospf` spellings do
([#187](https://github.com/andrediashexa/hexarouting/issues/187)).

It is the ONLY OSPFv2 finding that carries over. Everything else
`ospf_findings` reports is about a statement OSPFv3 does not have - `network
… area`, `passive-interface`, an interface inside an IPv4 CGNAT pool - so an
OSPFv3 stanza is met with silence rather than with a warning that cannot be
right. An alarm that is always on is one nobody reads.

### Configuring it

```
prisma# [edit] interface host-veth-vpp
prisma# [edit interface host-veth-vpp] mtu 1500
prisma# [edit interface host-veth-vpp] exit
prisma# [edit] commit
```

Accepted range 576-9216, refused by the parser rather than by the device, so
the operator is told at the point of typing instead of at commit time. `no mtu`
removes the statement and sets the interface back to the box's default (#560)
- 1500 since 0.152.1, or the card's lower maximum (#592). An interface a
commit creates with no `mtu` - a sub-interface, a loopback, a bundle - is set
to that default as well: VPP alone gives a sub-interface no MTU of its own and
forwards it at 9000 whatever its parent says (`show adj` read `mtu:9000` on
`pg0.100` with `pg0` at 1500), and `tcp-mss auto` on a VLAN then clamped
nothing.

**`mtu` is the L3 MTU.** It does not change the frame a DPDK card receives,
which VPP fixes from `ethernet { default-mtu }` when it configures the device:
raising a port above the box's default forwards larger packets out of it, and
the card still drops incoming frames above the default. That is why a box
upgraded from before 0.152.1 keeps VPP's 9000 as its default
(`docs/appliance.md`, "The box's default MTU").

**It is applied to both sides.** `linux_cp` pairs a VPP interface with a Linux
TAP, and only the VPP interface is on the packet path. Setting the TAP alone -
which is what FRR's own `mtu` would do - leaves the half that matters unchanged
and reproduces the mismatch this exists to prevent.

Two details that cost time to find:

* Over the CLI the command was `set interface mtu **packet** <n>`, not `set
  interface mtu <n>`: the second changes the hardware maximum frame size, which
  most drivers refuse - and refuse while `vppctl` still exits **0**, so the
  failure is invisible. The MTU now goes over the binary API instead
  (`sw_interface_set_mtu`), which removes that particular trap.
* The result is still **read back** rather than inferred from the reply. A
  retval of 0 says VPP accepted the message, not that the driver took the
  number, and those are different answers.

A third, found late: **the Linux half was never being set at all**
([#114](https://github.com/andrediashexa/hexarouting/issues/114)). The code
looked for a `host` field in `show lcp`. VPP prints

```
itf-pair: [0] host-veth-vpp tap4096 vppwan0 5 type tap
```

There is no such field. The parse found nothing and returned - which is also
what it correctly does on a box that has no TAP for that interface, so the
failure was invisible. Meanwhile `lcp-sync` is on by default and VPP mirrors
the MTU onto the TAP by itself, so the lab's assertion that the TAP had the
right MTU passed. It was measuring VPP, not this code.

It was settled by turning `lcp-sync` off and committing again. The TAP did not
move. Two rules come out of it, and they cost a release each to learn:

* **Parse what the box prints, captured, not what you remember it printing.**
  A positional parse breaks on the next VPP version silently, by finding
  nothing.
* **An assertion that cannot fail is not an assertion.** The lab now turns
  `lcp-sync` off before checking the TAP, so it can only pass if `prismash` did
  the work.

The running configuration reports the MTU of **every** interface the dataplane
has, not only the ones somebody typed. "Explicitly configured" is not a
property the dataplane can answer, and inventing that distinction would mean
the VTY remembering things between invocations - which it deliberately does
not. The consequence is the one that matters: a rollback can restore the
previous MTU, because the previous value was recorded rather than guessed.

## Pitfall 2 - IS-IS is not carried over IP

IS-IS runs OSI CLNS directly over the link layer, using L2 multicast
`01:80:C2:00:00:14/15`. Captures at three points located the loss precisely:

| Capture point | IS-IS hellos |
|---------------|--------------|
| Peer's interface, sending | present |
| VPP's physical interface | present |
| The TAP | **none** |

VPP's counter showed `osi-input: unknown osi protocol`. The frame arrives, is
recognised as OSI, and nobody is registered to receive IS-IS.

VPP 26.06's `linux_cp` already solves this; it is simply not enabled:

```
lcp osi-proto enable 0x83
```

`0x83` is the IS-IS NLPID.

* Deployments using IS-IS **MUST** enable OSI passthrough.
* Because **BGP and OSPF come up without it**, testing with only those two
  gives false confidence and IS-IS stays mute until someone needs it. IS-IS is
  therefore implemented last, deliberately: it is what validates the L2 punt.

## Pitfall 3 - CGNAT eating its own control plane

BGP sessions and OSPF/IS-IS adjacencies terminate on the box's **own**
addresses. `bpa-out2in` runs on the `ip4-unicast` arc, before `ip4-lookup` and
therefore before `ip4-local` decides a packet is local - so it sees the BGP
packet first. If a public pool contains a peering address, the session drops
intermittently with nothing obvious anywhere.

Two defences, both **REQUIRED**:

1. Pool creation **MUST** be refused when the public set contains an address
   configured on a local interface. The error names the address and the
   interface.
2. An address configured **after** the pool cannot be refused, so it **MUST**
   be reported at error level in `show logging` - operators read that, not the
   VPP process's stderr.

Pool addresses themselves are normally **not** interface addresses: they reach
the box by an upstream route, not local configuration.

## VTY

### The VTY is the front door

An operator logging into the appliance, over console or SSH, lands in `prismash`
rather than in a Unix shell. Root's login shell is `/usr/bin/prismash-login`,
a wrapper rather than `prismash` itself, and the reason is lockout: a `prismash`
that fails to start would otherwise leave nobody able to reach the box.

`start shell` opens a real shell as a child of the VTY; leaving it returns to
the VTY rather than logging out. It **is** in the command tree, so completion
and `?` offer it.

* The escape is **restricted** rather than hidden: administrators only. Hiding
  was never the boundary - the role check is
  ([#35](https://github.com/andrediashexa/hexarouting/issues/35)), and it is
  what makes that sentence true rather than a hope. A shell on this box is
  every capability at once. It was hidden until the argument turned around: a
  command an administrator cannot find is a command they ask for, which is how
  it came back into the tree
  ([#194](https://github.com/andrediashexa/hexarouting/issues/194)). A
  read-only or CGNAT account that types it is refused by name -
  `error: start shell: permission denied for a read-only account`.
* A shell **MUST** remain reachable **for an administrator**. Recovery,
  `tcpdump`, and reading a log the VTY does not expose all need one, and an
  appliance that makes them impossible gets a permanent hole opened by the
  first operator who needs one. For any other account it **MUST NOT** be
  (#442): see below.
* Booting with `prismash=off` skips the VTY entirely for an administrator, and
  **MUST** keep working even when `prismash` is broken - it is read from `/proc/cmdline` by the
  wrapper, so it does not depend on the VTY starting.

See [appliance.md](appliance.md) for the login table and the recovery paths.

### Ctrl-C stops a command, never the session

Reported from a box over ssh
([#441](https://github.com/andrediashexa/hexarouting/issues/441)): Ctrl-C at
the prompt was handled like Ctrl-D. `repl()` returned 0, `prismash-login`
exited 0, and the session closed. Ctrl-C during a command that did not catch
it (a `show` waiting on vtysh) was worse. prismash died of SIGINT with a
traceback, and `prismash-login` answers a non-zero exit by starting a login
shell, which for an account denied `start shell` is the one thing that was
meant to be out of reach
([#442](https://github.com/andrediashexa/hexarouting/issues/442)).

* **At the prompt**, Ctrl-C discards the line and asks again. Ctrl-D leaves.
* **During a command**, Ctrl-C stops the command and returns to the prompt.
* **During `commit`, `rollback` and `load`**, SIGINT is ignored until they
  return: `sigint_ignored()`. The terminal sends the signal to the whole
  foreground process group, which includes the frr-reload a commit runs. A
  Python handler would protect this process alone, because exec resets a
  caught signal to its default in the child. `SIG_IGN` is the one
  disposition exec keeps. So the key does nothing visible while a commit
  applies, and that is the trade: a commit half applied because somebody hit
  a key is worse than a slow one.

`test/test_prismash_ctrl_c.py` presses the key on a real pty, because only a
terminal turns it into SIGINT. The unit box for `sigint_ignored()` holds the
part a pty cannot see: that a child started during a commit survives it.

### Only an administrator is handed a shell by the login, either

`start shell` refuses an account that is not an administrator, and until
[#442](https://github.com/andrediashexa/hexarouting/issues/442) the login
wrapper did not. It handed a login shell to **every** account on three paths:
a non-interactive ssh command (`ssh <account>@<box> <command>`, which sshd
runs as the login shell's `-c`), `prismash=off` on the kernel command line,
and a VTY that exited with an error. Every account this VTY owns is in `vpp`,
`frr` and `frrvty`, because it could not read the dataplane or FRR otherwise.
So a shell was `vppctl` and `vtysh` with every capability the role withholds,
and the first path needed no crash at all.

`appliance/prismash-login` now asks one question on every path: root or
`prisma-admin`. Those keep everything they had: scp and rsync, the fallback
that keeps them from being locked out of a box whose VTY is broken, and
`prismash=off`. Any other account's ssh command is run by the **VTY** as one
`prismash -c`, where its role applies, so `ssh noc@box "show cgnat pool"`
works. A crash, a missing VTY or `prismash=off` ends that account's session
with a sentence saying why. `test/test_prismash_login.sh` holds both sides.

### How prismash reaches the dataplane

Through the **binary API**, not `vppctl`.

`vppctl` exits 0 even when the command it ran failed; the only evidence of a
refusal is the text it printed. A control plane built on that cannot tell
"pool created" from "pool rejected", so `commit` could report success while the
dataplane held none of the configuration.

The client is `src/prismash/vppapi.py`, driving `vat2`. Two alternatives were
rejected:

| Option | Why not |
|---|---|
| `vpp_papi`, the Python bindings | fd.io does not package them. Using them means vendoring the library out of the VPP source tree and keeping that copy in step with every VPP bump. |
| Keep parsing `vppctl` text | It is the defect being removed. Text patterns break at the first reworded message, and there is no return code to check. |

`vat2` ships inside the `vpp` package itself, so it is on every installed box
and every ISO, and it is versioned with VPP by construction. The cost is a
process per call rather than a persistent connection - irrelevant for
configuration, which happens at human speed and is all `prismash` does.

Six failure states are distinguished, beside `ok`, because they need different
actions:

| State | Means | What the operator does |
|---|---|---|
| `ok` | applied | nothing |
| `refused` | the dataplane said no, with a return code | fix the configuration |
| `not-running` | no reply at all | start the dataplane |
| `no-plugin` | VPP is up, the CGNAT API is not registered | fix the install |
| `no-client` | `vat2` is missing | install the `vpp` package |
| `bad-reply` | it answered something this client cannot read | a version mismatch; fix the install |
| `cannot-send` | the client could not encode it, and VPP never saw it | change what was asked for, not the dataplane |

Collapsing these into "it failed" is how an unplugged dataplane and a rejected
configuration become indistinguishable. A refusal **MUST** carry the name from
`vnet/error.h` and the sentence the plugin sent to VPP's log, and **MUST** name
what was refused - a return value alone is not actionable, and is not shown:

```
error: pool 'client-bad': the dataplane refused it: invalid value (bpa_pool_init: pool 'client-bad': block size 500 must be a power of two)
```

### What goes over the API, and what does not

| Operation | Path | Why |
|---|---|---|
| Create, replace, delete a pool | binary API | These are writes. A write reported as successful when it was refused is the defect being removed. |
| `commit check` | CLI | Validation has no API message of its own, and inventing one that creates-then-deletes would rebuild the outage risk that a name check once caused. It writes nothing either way. |
| Reachability, before any change | binary API | Asked **once**, before anything is touched. Discovering the dataplane is unreachable halfway through leaves the box in neither the old configuration nor the new one, and the operator with no way to know which pools made it. |

A refused write **MUST** fail the commit, **MUST** name the pool - a commit
carrying several pools has to say which one - and **MUST** leave the candidate
intact, or the operator loses the edit they were trying to correct.

An upgrade hazard worth stating: a box updated without the current
`install.sh` has no vat2 plugin, and every commit touching a pool will fail.
That is the correct behaviour - the alternative is falling back to text
parsing, which is the defect - and the message says exactly what is missing.

The client takes no plugin path. On an appliance there is none to give, because
`install.sh` puts the vat2 plugin where `vat2` already looks - and `lab/api.sh`
mirrors that layout rather than passing `-p`, so it proves the client in the
configuration a box actually runs.

### Design

The goal is one CLI in the style operators expect: `configure terminal`,
`show running-config`, `save`, covering routing **and** CGNAT. `write memory`
is not this VTY's word: it falls through to `vtysh` and saves FRR's
configuration, not the box's.

| Option | How | Cost |
|--------|-----|------|
| A. Wrap `vtysh` | Route `router bgp` to `vtysh`, `cgnat …` to VPP | Chosen |
| B. FRR-style daemon registered with `vtysh` | Link `libfrr`, translate to the binary API | Rejected |
| C. Own VTY from scratch | Full control | Reimplements what `libfrr` already does |

**Option B was rejected after checking.** `vtysh`'s daemon list is **compiled
in** (`vtysh_client[]`) with no plugin mechanism. Registering a new daemon
would mean maintaining a `vtysh` fork for the life of the product, reapplied on
every FRR release. Forwarding delivers the same unified
`show running-config` without that permanent cost.

### Configuration model: candidate, commit, rollback

Configuration follows the Juniper model. Statements typed in configuration
mode edit a **candidate**; the device is untouched until `commit`.

```mermaid
stateDiagram-v2
    [*] --> Operational
    Operational --> Candidate: configure
    Candidate --> Candidate: edit statements
    Candidate --> Candidate: show configuration compare
    Candidate --> Validated: commit check
    Validated --> Running: commit
    Candidate --> Running: commit
    Running --> Candidate: rollback N
    Running --> Reverted: commit confirmed expires
    Reverted --> Running
```

| Command | Effect |
|---------|--------|
| `configure` | Load the running configuration into a candidate |
| `show configuration compare` | Unified diff, running → candidate |
| `commit check` | Validate without applying |
| `commit` | Apply, and store a new revision |
| `commit comment "<text>"` | Same, with a note recorded against the revision |
| `commit confirmed <min>` | Apply, and roll back automatically unless confirmed - from the box, not from this session |
| `rollback <0-19>` | Load a committed revision into the candidate |
| `show rollback` | List revisions with timestamp and comment |
| `replace pattern <regex> with <replacement> [upto <n>] [\| compare]` | Substitute across the candidate, or across the level it is typed at (#585) |
| `rename <path> <name> to <new-name>` | Rename one thing and every reference to it, in the candidate (#585) |

Requirements:

* Edits **MUST NOT** reach the dataplane before `commit`.
* `commit` **MUST** validate before applying, and **MUST** restore the previous
  state if application fails halfway.
* `commit check` **MUST NOT** change anything on the device. An earlier
  version deleted and recreated the running pool to work around a
  name-collision check; it worked, and left a production pool one failed
  command away from disappearing during a read-only operation. `bpa pool …
  check` therefore performs no name check: in a candidate model, an existing
  name is a replacement, not a collision.
* `commit check` **MUST** validate against the device, not merely against
  syntax. The plugin exposes `bpa pool … check`, which runs every check the
  creation path runs - block size, prefix overlap, capacity, and collision
  with a local address - and creates nothing. Checking syntax alone would
  approve pools the device refuses, which is false confidence exactly where an
  operator is relying on the check.
* CGNAT **MUST** be applied before routing. A routing change can cost
  reachability, and doing it last keeps the half-configured window short.
* Pools are replaced whole rather than edited in place: the device takes a pool
  definition in a single command, and a partial edit would leave an invalid
  pool between the two halves of the change.
* `rollback 0` returns the candidate to the running configuration, discarding
  uncommitted edits - the same meaning JunOS gives it.

### `replace pattern` and `rename`: many lines as one edit (#585)

Junos's two words for the change that touches many lines - a /30 that
moves, a VLAN renumbered, a pool or a list renamed - which otherwise means
deleting and retyping every line that mentions it.

```
prisma# [edit] replace pattern "200\.150\.0\.16/30" with 200.150.0.20/30 | compare
--- candidate
+++ after replace
@@ -31,3 +31,3 @@
 ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
-ip prefix-list CGN-OUT seq 10 permit 200.150.0.16/30
+ip prefix-list CGN-OUT seq 10 permit 200.150.0.20/30
 !
1 substitution(s) in 1 statement(s)
it passes the checks; nothing staged ('| compare' is a dry run)
prisma# [edit] rename ip prefix-list CGN-IN to CGN-INSIDE
renamed in 4 place(s)
staged in the candidate; 'show configuration compare' reviews it
```

**Both work on the text, not on the model.** The candidate is what `show
configuration` prints - `Config.text()`, the file `save` writes - and the
edited text is read back by `Config.parse`, the door a saved file and
`rollback <n>` come in by (`src/prismash/cfgedit.py` computes the edit,
`Shell.stage_edit` checks and stages it). So one edit covers every statement
the box has, FRR's half included, and nothing keeps a second copy of what a
field means. The candidate is REPLACED, as `rollback <n>` replaces it, and
nothing reaches the box: `show configuration compare`, `commit check`,
`commit confirmed` and `rollback 0` work on the result as on typed lines.

**The result is checked as typed lines are, and staged whole or not at
all.** In order, the first refusal naming its line and why:

1. The file door holds every line - nothing refused, nothing dropped - and
   the result reads back as written. A replace that turns `pool cgnat` into
   `pool other` beside an existing `other` merges two pools in the model;
   the read-back refuses it instead of staging one pool.
2. Every statement the edit changed is replayed through the PROMPT's own
   handler at its level, on a copy of the session (`Shell.typed_refusal`).
   The file door alone is not the prompt's: it takes `block-size 7`, which a
   running box may hold (`config.DOORS_DIFFER`, #357), and it hands routing
   statements to FRR unread where the prompt asks FRR first (#431).
3. The commit check, `apply(check_only=True)`, on copies. A candidate already
   refused before the edit - a daemon not answering, a pool half typed - is
   refused by `commit` for that; the edit is refused only for an `error:`
   row the candidate before it did not get, read through the same edit, so
   a refusal naming a renamed pool is the same refusal under its new name.

A candidate that does not read back as itself - a static route FRR holds
with a hop the prompt would refuse - is not edited at all, naming the line:
the edit works on that text and staging it would lose the line in silence.

**Decisions the issue left open, taken the conservative way:**

* A pattern never crosses a statement. It is matched against each statement
  on its own, without its indentation, so `^` is the start of a statement; a
  match of an empty string and a replacement that puts a line break into a
  statement are refused. The regex is Python's, `\1` in the replacement.
* A level covers the statements inside it and never its own header:
  `replace` inside `pool A` cannot rename pool A. `replace` may change a
  header below the level - a pool's name at `nat / cgnat` - and then the
  checks above decide; a reference it leaves behind fails the commit check.
* `rename` takes, first: `nat cgnat pool`, `nat nat64 pool` (one namespace
  across both, as the dataplane's), `ip prefix-list` and `ipv6 prefix-list`
  (two namespaces, as FRR's), `route-map`, `router bgp <AS> peer-group`
  (per instance), and `interface` for what the configuration creates - a
  sub-interface keeping its parent, a loopback, a bundle, never a port, and
  not a parent whose sub-interfaces are named after it. Paths are relative
  to the level, as in Junos: `rename pool A to B` inside `nat / cgnat`,
  `rename peer-group PG to X` inside `router bgp`. Not yet: policy-options
  names (the compiler's PO- maps are derived from them), VRFs, users.
* What `rename` follows is read by position (`cfgedit.name_positions`): a
  pool's `prefix-list-inside`/`-outside`, `match ip|ipv6 ... prefix-list`,
  BGP's `neighbor ... prefix-list|route-map|peer-group|update-source`, every
  `neighbor <peer-group> ...` of the instance, OSPF's `area ... filter-list
  prefix`, `route-map` after any statement's keyword and `call`, a static
  route's interface, `passive-interface`, `interface ...` in BFD and FRR's
  stanza, a VRRP `track` and a bundle `member`. Descriptions are text and are
  not renamed. A routing statement holding the old name anywhere else is a
  reference the VTY cannot follow, and the rename is refused quoting it - a
  false refusal (an access-list called like the prefix-list, say) is the
  safe side of that line. The box's own half is written by this VTY, so it
  is read whole and never refuses.
* A name already taken is refused: any pool's for a pool, any neighbour or
  peer-group of the instance for a peer-group, and for an interface any the
  candidate names or the dataplane has.
* A pool renamed is REBUILT in the dataplane under its new name: the mapping
  is the same, and every session on it ends, as for any change that rebuilds
  a pool. The commit sees one pool removed and an identical one added, and
  the dataplane's own check refused every such pair - it validates the new
  pool against the pools it RUNS, the old one among them, and answered
  "public address ... is already in pool 'lab'" (measured in
  lab/replace-rename.sh), while the apply removes before it adds. The check
  now asks nothing of a pool that is a removed one in every line but its name
  (`cfgedit.renamed_pool`): the dataplane validated that definition when it
  built it, and runs it.

**The API** changes nothing: ConfigService.Edit feeds lines through the same
Shell, so both words work there as typed, and SetConfig already takes a whole
candidate. Neither is a statement of the configuration, so GetSchema does not
list them and docs/api-coverage.md marks them n/a.

Measured: `test/test_cfgedit.py` (every refusal above, the count, the dry
run, the level a pool's replace covers, `?`), and `lab/replace-rename.sh`
against a running VPP and FRR - a dry run, a replace inside a pool reaching
the dataplane's block size, a prefix-list, a peer-group, a route-map and a
pool renamed and committed and read back from FRR and the dataplane, and the
refusals - red with the feature off.

### `commit confirmed`, and where its deadline lives

`commit confirmed` exists for the change that cuts your own access. If the
operator cannot type `commit` again, the box returns on its own.

For two years it could not. The deadline was instance state on the `Shell`
object that made the commit, checked from that shell's own REPL loop - so
logging out, losing the SSH connection, closing the serial console or killing
the process took the deadline with it and left the configuration. The failure
the feature guards against is *"this change cut off the session I am typing
in"*, and in that scenario the session is exactly what does not survive: it
reverted in every case where it was not needed and in none of the cases where
it was. Worse, a change to SSH or to accounts becomes a `commit confirmed`
whether or not the operator asked, and the box said so in words describing a
guarantee it did not provide - so an operator who read them was *less* likely
to keep a second session open ([#212](https://github.com/andrediashexa/hexarouting/issues/212)).

The deadline now lives on the box:

| | |
|---|---|
| `/etc/prisma-routing/confirm-pending` | the configuration to go back to, and the absolute time it is due. Mode 0660, group `prisma-cgnat`: it holds a whole configuration, password hashes included |
| `prisma-routing-confirm.timer` | elapses every 15 seconds, and 60 seconds after boot |
| `prisma-routing-confirm.service` | `ConditionPathExists` on that file, so nothing is started while nothing is pending. `prismash --confirm-expired` is what it runs, as root |

**The file is the record of the confirmation, and it is removed the moment the
operator confirms** - not when the window ends. That is what lets the box tell
a confirmed change from an unconfirmed one across a reboot:

* Rebooted **after** confirming: there is no file, and nothing reverts. The
  change the operator confirmed stands.
* Rebooted **before** the deadline: the file is still there and so is its
  deadline, which is an absolute time and not an amount of uptime. A box that
  was off past its own deadline comes back and reverts at once, because nobody
  confirmed.

What the design deliberately cannot tell apart is a reboot that *is* the
operator coming back from a reboot in the middle of the maintenance. Both
revert. That is the safe direction: the operator can type one word to keep the
change, and cannot type anything at all to recover a box they cannot reach.

Polled rather than armed at the instant of the commit, because the account that
commits is not root - it holds a role, which is membership of `prisma-admin` or
`prisma-cgnat`. Arming a transient unit from an operator's session would mean
granting every such account the ability to make the box run units, which is a
far larger grant than the feature is worth; writing a file into a directory
its role group already owns is not a grant at all. The cost is that the error
on the deadline is one tick of that timer. Measured, not assumed: a transient
timer with these exact properties elapsed at 16.008, 16.096, 15.888 and 16.012
seconds, because the interval is counted from the last activation and the
oneshot's own start is inside it. So `commit confirmed 10` reverts between
10:00 and roughly 10:16 after the commit. The error being removed is infinite.

`ConditionPathExists` was measured the same way: with the path absent the
command ran zero times and systemd reported `ConditionResult=no`; with it
present, once. On the installed box the console carries no unit chatter at all
- the only thing this feature ever prints there is the revert itself.

The session that made the commit keeps a copy of the deadline, and it is
neither the promise nor a duplicate of it. It makes the revert punctual - it
fires at the deadline itself rather than at the next tick of the timer - and
it is the whole mechanism where there is no systemd to run that timer, which
is every lab container. Whichever fires first removes the file, so the other
finds nothing to do, and a session that armed a window checks the file before
acting on its own copy: a change confirmed from another session must not be
undone by the one that armed it.

A store that cannot be written is **not** papered over. The commit still
applies and the in-session timer is still set, and the box says that is all it
is worth:

```
warning: the revert could NOT be armed on the box
    /etc/prisma-routing: Permission denied
    it will run in 10 minute(s) IF THIS SESSION LASTS THAT LONG, and not
    otherwise
    which is not the case it exists for: keep a second session open, and use
    'rollback 1' there if this one stops answering
```

A weaker promise that is kept beats a strong one that is not.

`commit` and `save` remain two decisions, and inside an open window they can
disagree: the revert puts the *running* configuration back and does not rewrite
the file the next boot reads. Saving inside the window therefore says so, and
tells the operator to confirm first and save again.

Five failed attempts and the box stops trying: a unit that fires every fifteen
seconds must not print the same failure onto the console forever, because that
is the same as printing nothing. It moves the configuration to
`confirm-pending.failed`, says the box is holding a change nobody confirmed,
and points at `rollback 1`.

### The model refuses what it cannot hold

`Config.parse` used to drop, in silence, any line inside a `pool` block it did
not recognise. That looks like a small gap and was not one, because **the
candidate is built from the running configuration**:

```
configure          → candidate = parse(show bpa config)   ← the line is lost here
… unrelated edit …
commit             → the pool is replaced with the candidate ← and removed here
```

An operator who set something with `vppctl` and then committed **any**
unrelated change through the VTY had that setting silently reverted. It applied
to every per-pool setting the project had merged: the timeouts
([#12](https://github.com/andrediashexa/hexarouting/issues/12)), `max-blocks`
([#13](https://github.com/andrediashexa/hexarouting/issues/13)), the filtering
mode ([#15](https://github.com/andrediashexa/hexarouting/issues/15)) and the ALG
switches ([#14](https://github.com/andrediashexa/hexarouting/issues/14)). Each
of those has a lab that passes, because each lab drives `vppctl` directly.

Two rules now, and the first is the general one:

* **Nothing is dropped in silence.** A line the model cannot hold is recorded
  with its number and the reason. `commit` and `--load` **refuse**; reading the
  device's running configuration **warns**, because a VTY that cannot start
  against a slightly newer dataplane is worse than one that says what it does
  not understand.
* **Every per-pool setting the dataplane accepts, the model carries** - through
  `lines()` in the same order the device emits them, through
  `device_command()`, and through `api_args()`. The binary API gained the
  fields to carry them (`bpa.api` 0.2.0); before that they had no way to reach
  the dataplane at all.

The order in `lines()` is not cosmetic. It has to match `show bpa config`
exactly, or the running configuration and a candidate built from it differ on
every commit for no reason.

`lab/vty-pool.sh` sets each of them through the VTY and asks **the dataplane**
whether they arrived, then makes a setting with `vppctl`, commits an unrelated
change through the VTY, and asserts the setting survived. Asking `prismash`
whether `prismash` stored something proves nothing - that is exactly what the old
code did successfully.

### `prismash -c`: one command, or a script?

Both, and the word that settles it is `commit`.

`prismash -c "show cgnat pool"` is a question. It changes nothing, so there is
nothing for it to be half of, and it **MUST** keep working exactly as it does:
it is how `appliance/selftest` and `appliance/test_startup_conf.sh` ask a
booted box what it is holding.

A sequence of `-c` arguments ending in `commit` is a script. It describes a
configuration, and this product had already answered that question for the
other thing that describes one. `Shell.load()` refuses a saved file rather than
trimming it, and wrote down why: applied minus the line this VTY cannot hold,
the file on disk and the running configuration disagree, on a box nobody is
watching, and the difference is discovered later by somebody reading both.

**That argument carries, because the script is the file.** A batch is written
down in a deployment tool, a runbook or a shell script, and that text is what
somebody reads afterwards to find out what the box was asked for. Until
[#376](https://github.com/andrediashexa/hexarouting/issues/376) a batch
committed minus its refused statement left the script and the box disagreeing
in exactly that way, and said the word that means it did what it was asked:

```
error: invalid argument: block-size 16: expected 64-32768
commit complete
```

The pool was created, carrying the **default** block size. Nothing was silent:
the refusal is printed and the exit status is 1, so a script that tests the
status was never misled. A script that logs the output, or a person reading it
afterwards, was.

So the rule is on the **commit** and not on the batch, which is what keeps the
one-off question working:

* `commit` **MUST** refuse while a statement of this batch was refused, name
  those statements, and apply nothing. `commit check` is refused by it too:
  "configuration check succeeds" about a candidate the batch did not ask for is
  the same false sentence one step earlier.
* The batch **MUST** still run to its end, which is `load()`'s shape as well.
  `load()` does not stop at the first line it cannot hold; it reads the whole
  file and then names every one of them. A batch that stopped would report one
  refusal per run, so a twelve-statement batch would be fixed one refusal at a
  time. Nothing the rest of the batch runs can reach the box: the box changes
  at `commit`, and `commit` is refused.
* An **interactive** session **MUST NOT** be gated by it, and the line is drawn
  where `load()` draws it, on whether anybody is reading the refusal as it
  happens. A batch's argv was fixed before the first refusal existed, so the
  batch cannot be an answer to one. An operator who types `block-size 16`,
  reads the refusal and types `block-size 1024` has answered it, and refusing
  that commit would be the alarm that is always on which
  [#205](https://github.com/andrediashexa/hexarouting/issues/205) and
  [#208](https://github.com/andrediashexa/hexarouting/issues/208) are about.
* A refusal from `commit` itself is **NOT** counted. The candidate is then
  exactly what the batch asked for and the refusal is about applying it, which
  `commit` says better than this could: `lab/ipfix.sh` drives that pair on a
  real box, a `commit check` refused because nothing is configured to export
  to, and the `commit` behind it answering "candidate did not pass validation;
  nothing applied".

What it deliberately does not cover: `save` writes the **running**
configuration and not the candidate, so a refused statement has nothing to do
with it and it is left alone; and a batch that only asks questions is not
gated at all, because there is no `commit` in it to gate.

**How much of this repository it changes: two invocation sites.** Counted over
every way the tree names the VTY as a program, with each backslash
continuation joined first, there are 283 `prismash -c` invocation sites in 37
files; 200 of them pass more than one statement and 193 carry a `commit`.
Driving each batch's statements through an offline `Shell` finds a statement
refused before the `commit` in two of them: `lab/vty-ssh.sh` drives
`ssh port 99999`, which is the section asserting this VTY bounds the port
itself, and `lab/ha-failover.sh` drives `ha peer` under `nat` > `cgnat`, which is the
section demonstrating that this box has no HA to configure. Neither asserts on
what the `commit` behind it answered.

`test/test_prismash_batch.py` is the check. It asserts on what the box
**printed** and on what reached the **dataplane**, because the exit status
proves nothing
here: it was already 1 before any of this, which is why nothing caught it for
the life of the product.

### Rolling back routing, not just CGNAT

A rollback that restored CGNAT and left routing untouched would leave the box
in a state that never existed. Routing is therefore part of the same
configuration document, and rollback converges FRR onto the revision using
`frr-reload.py`, which computes the delta.

* Without `frr-reload.py`, a rollback could only add statements, never remove
  them - and a rollback that cannot remove is not a rollback. Its absence
  **MUST** be reported rather than silently degrading to a partial restore.

### The dataplane is the source of truth

Each `prismash -c …` is a new process, so in-memory state does not survive
between invocations - the first version wrote an empty configuration. The
plugin therefore emits its own configuration in VTY syntax
(`show bpa config`), which `prismash` reads.

This mirrors `vtysh`: the daemon knows its configuration, not the shell. A
useful side effect is that a public range merged from adjacent prefixes is
decomposed back into CIDR on output, so the saved configuration can be reread.

### The SSH daemon and the accounts, in the configuration

The last configuration on the box that `commit` and `rollback` did not cover.
It is now in the candidate like everything else:

```
ssh port 22
ssh listen-address 0.0.0.0 [::]
ssh permit-root-login prohibit-password
ssh password-authentication no
user noc
 role cgnat-operator
 ssh-key ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI... noc@laptop
 exit
```

`role` is what the account may change, and is what puts it in the groups that
decide it - see [Roles](#roles-what-each-account-may-change). An account
without one is read-only.

Accounts are **real POSIX accounts**, not a private database - an appliance that
invents its own accounts is one whose accounts nobody deprovisions when somebody
leaves. A user created here gets the VTY as its login shell, which is also how
the VTY knows which accounts are its own: the shell is the marker, so there is
no list to keep in step.

A password is the alternative to a key, and it is given as a **crypt hash**
(`openssl passwd -6`), never as plaintext. Plaintext in `/etc/shadow` does not
fail loudly; it produces an account whose password simply never matches.

#### The lockout, and the three things that stand between it and you

This is the one configuration that can strand the operator on the other side of
the country, so it has three guards rather than one.

1. **`commit check` refuses a change that leaves nobody able to log in.**
   Refused only when *this change* causes it: a box that already has nobody able
   to reach it over SSH - freshly installed, reached by console - must still be
   able to commit a CGNAT change. Console access is deliberately not counted as
   an escape; "you still have the console" is not an answer at 2am for a box in
   somebody else's datacentre.
2. **Any change under `ssh` or `user` is applied as `commit confirmed`,** whether
   or not the operator asked, and the VTY says so. The revert is armed on the
   box and not in the session that made the commit, so logging out, losing the
   session or rebooting does not cancel it - typing `commit` does. See
   "`commit confirmed`, and where its deadline lives" above.
3. **`sshd -t` validates the generated file before the daemon is reloaded,** and
   the previous file is put back if it refuses. A syntax error that stops sshd
   starting is the same lockout by another route. It fails **closed**: refusing
   a valid change costs an operator a retry, accepting an invalid one costs them
   the box. `/run/sshd` is created first, because `sshd -t` refuses to run at all
   without its privilege-separation directory and that would reject a perfectly
   good change for a reason that has nothing to do with it.

#### Secrets

Password hashes are in `prisma-routing.conf` and in every rollback revision -
they have to be, or a rollback could not restore a password. So:

* `/etc/prisma-routing` and its rollback store are `2770` and group-owned by
  `prisma-cgnat`, and the files under them are `0660` - set once by the
  installer, and deliberately not re-stated on every write. See *Roles*.
* `show running-config` prints `password <set, not shown>`. A hash on a screen
  shared during an incident is a hash that has left the building, and it is
  crackable offline at the attacker's leisure.
* The audit trail records that credentials changed, not what they changed to.

### SNMP: the CGNAT as the NMS sees it

Every ISP already has an NMS, and it is where somebody actually looks. A CGNAT
whose only observability is `vppctl` on the box is a CGNAT nobody watches until
a customer calls.

```
snmp enabled yes
snmp listen-address 10.0.0.1
snmp port 161
snmp enterprise-number 65535
snmp community <read-only community>
snmp-user nms
 auth sha <passphrase>
 priv aes <passphrase>
 exit
```

**Read-only, twice.** The generated `snmpd.conf` contains `rocommunity` and
`rouser` and never `rwcommunity`, and the agent itself answers every SET with
`not-writable`. Configuration belongs to the VTY, where it is validated,
committed and rollback-able; an SNMP SET that reconfigures a CGNAT is an outage
one typo away.

**No stale numbers.** If the dataplane is not answering, the agent serves
*nothing* rather than the values it last saw. A monitoring system that keeps
reporting yesterday's numbers through an outage hides it; one that reports a gap
shows it. The liveness check therefore runs on **every** poll, before the cache
is consulted - caching it too is the obvious saving and it is exactly the bug
the lab caught, with SNMP still reporting a subscriber after the dataplane had
been killed.

#### What is served, and the one thing that is not

From **RFC 4008**, `natDefTimeouts` (`.1.3.6.1.2.1.123.1.1`) - six objects that
map exactly onto this box's timeouts, so an existing NMS reads them with no
custom template. The rest of RFC 4008 is per-interface or per-binding: this box
tracks neither shape, and per-binding would mean walking the session table,
which no `show` here is allowed to do.

The numbers an operator actually watches - subscribers holding blocks, ports
used against ports held, subscribers at 90% of their block, port refusals,
packets dropped - have **no standard OID**. They live under the operator's own
**IANA Private Enterprise Number**, and there is no default and cannot be one:
an OID under somebody else's PEN is a lie about who the object belongs to, and
it collides the day that organisation uses the same subtree.

> **Until `snmp enterprise-number` is set, that half is dark.** Registration is
> free, takes days to weeks, and the request names the company rather than the
> software - so it is the maintainer's to make, not something this code can do.

| OID under `.1.3.6.1.4.1.<PEN>.1` | Meaning |
|---|---|
| `.1.0` | subscribers holding a block right now |
| `.2.0` | ports allocated across all of them |
| `.3.0` | ports in the blocks currently held |
| `.4.0` | subscribers at 90% of their blocks or more |
| `.5.0` | times a subscriber was refused a port |
| `.6.0` | packets the CGNAT did not pass |

Community strings and v3 passphrases are passwords on the wire, so they are
handled like the SSH credentials above: never printed by `show running-config`,
and in files readable only by root.

**Not covered:** the SNMPv3 handshake is exercised only as far as
configuration - that the user is granted read-only access and created in
net-snmp's store. A poll authenticated with v3 is not asserted end to end.
`IF-MIB` counters for the VPP interfaces are not served at all; the kernel does
not see those NICs, so `snmpd` has nothing to report about them.

### Commands for the question an operator arrives with

Most of the `show cgnat` sub-commands report aggregates - *"thread 0: 3
sessions, 2 active subscribers"*. That is enough to know the box is working and useless
for the question people actually arrive with, which is always about one
customer.

| Command | The question |
|---|---|
| `show cgnat subscriber <ip>` | "100.64.0.5 says nothing works" - public address, blocks, ports used and free, sessions, and whether it has been refused a port |
| `show cgnat translation <ip> <port>` | "who was behind this address and port" - the question a court order or an abuse report asks |
| `show cgnat top [n]` | which subscribers are closest to running out - the question that prevents the call instead of answering it |
| `show cgnat drops` | why packets did not get through |

Two properties are load-bearing.

**`translation` says where its answer comes from.** In deterministic mode the
answer is arithmetic and holds for any instant, past or present, as long as the
pool has not been resized. In dynamic mode it holds for **now only** - the block
belonged to somebody else yesterday, and only the RFC 8158 log says whom. The
command prints which of the two it is giving, because handing a court the second
as though it were the first is a wrong answer delivered with confidence.

**`drops` separates a drop from a success.** VPP registers every node counter as
an "error", so `show errors` lists *"packets translated"* beside *"no pool for
source address"* as though they were the same kind of thing. `bpa_errors.h`
tags each counter with whether it means a packet was lost, in the same list as
its description so the two cannot drift, and this command prints the drops under
their own heading first.

None of them walks the session table. `subscriber` and `top` read the
per-subscriber record - one entry per active subscriber rather than one per
session, which on a real box differ by three orders of magnitude - and
`translation` answers by arithmetic. A `show` that stalls forwarding is worse
than no `show`.

`lab/troubleshoot.sh` checks them against `ref/bpa_model.py` rather than against
the plugin: a test that asks the implementation what it should have said agrees
with any mistake in it.

### The banner, and where it must not appear

An interactive login opens with an ASCII wordmark above the version line. On a
serial console, mid-incident, with several boxes open in several terminals, an
operator wants to know which product they are looking at before reading
anything else.

Plain ASCII, 59 columns, six lines: a racked box is reached through a BMC whose
console is 80 columns of whatever font it decided on, box-drawing characters
render as noise there, and a banner that wraps is worse than none.

It **MUST NOT** appear when stdout is not a terminal. `prismash -c` and piped
commands are how every lab and every script drives this VTY, and a banner
prepended to their output breaks the parsing.

The version line stays: the banner identifies the product, the version
identifies the build, and an operator on the phone needs the second.

### Completion and help

Tab completes; `?` lists the valid options at the cursor with a description:

```
prisma> show cgnat ?
  alg          which ALGs the dataplane has on, per pool
  blocks       blocks allocated in bpa mode, and how many a forward pins
  drops        why packets did not get through
  forward      the port forwards the dataplane holds
  ha           whether this box and its peer map subscribers the same way
  history      dated configuration trail
  identity     how many identities this box holds, and when it read them
  logging      IPFIX export state
  memory       the CGNAT's memory: what it holds and what still fits
  pool         configured CGNAT pools; one by name adds what it translates
  session      active sessions per thread
  subscriber   everything about one subscriber
  top          subscribers closest to exhausting their blocks
  translation  who was behind a public address and port

prisma# [edit nat / cgnat / pool residential] prefix-inside ?
  <A.B.C.D/M>
```

The tree covers the CGNAT commands fully and the routing entry points. Past an
FRR command it **admits it does not know**, rather than presenting a copied
list of thousands of commands that would drift out of date with every FRR
release and start suggesting commands that no longer exist.

### Filtering a `show`

A `show` may be piped into one or more filters: `include`, `match`, `exclude`,
`section`, `count`, `first <n>`, `last <n>`.

```
show running-config | section interface
show running-config | include timeout | count
```

Three properties are deliberate.

**The filters run over the text the command already produced, after its
redactions.** That is what makes `show running-config | include password` safe:
what the filter sees is `<set, not shown>`, the same line the unfiltered command
would have printed, so no filter can reveal a value the command hides. The unit
test asserts this against the real `redact()` rather than a hand-written string.

**A pipe is a filter only after `show`.** Anywhere else a `|` is a character in
a regular expression or in a description - an AS-path list is full of them - and
treating it as a filter would cut a policy in half silently.

**An unknown filter is refused, not ignored**, and the refusal lists what this
box has. Ignoring it would answer the question the operator did not ask, with
nothing on the screen saying so.

The list is short on purpose. Every entry answers a question an operator asks on
this box, and the one thing it **MUST NOT** become is a shell: a pipe implemented
by handing the text to `grep` is a shell escape wearing a filter's clothes,
reachable by a read-only account, on a product that restricts the shell to
administrators on purpose. The argument is therefore a plain substring,
with a matched pair of surrounding quotes taken off because everybody types
them - and `section` knows one structure only: a line at column 0
and everything indented under it, which is the shape of this configuration.

### Limits of this version

* The error check on what is still read over `vppctl` is textual, because
  `vppctl` returns 0 even on failure. The configuration writes no longer are:
  they go over the binary API, which answers with a retval. What remains on the
  CLI socket is the `show`s and `bpa pool ... check`, which has no API message
  of its own.
* A box running CGNAT with no routing daemon is a legitimate deployment, so a
  missing or silent FRR **MUST NOT** block a CGNAT-only commit.
* `prismash` is written in Python. It is an interactive control-plane shell,
  outside any packet path; C would take three times the code for the same
  result.

### Roles: what each account may change

Two capabilities, mapped onto **system groups** rather than a database this
appliance keeps of its own. An appliance that invents its own accounts is an
appliance whose accounts nobody deprovisions when somebody leaves.

| Group | May change |
|---|---|
| `prisma-admin` | everything: routing, the box's own configuration, CGNAT |
| `prisma-cgnat` | CGNAT configuration only |
| neither | nothing - read-only |

`root` has both, because root can talk to the dataplane socket directly and
pretending otherwise would be theatre.

**`prisma-admin` is additive.** It grants the capability; it does not grant file
access. `/etc/prisma-routing` is group-owned by `prisma-cgnat`, so **an
administrator MUST also be a member of `prisma-cgnat`** - otherwise they can
apply a change and then fail to record its rollback revision.

**The modes have one owner, and it is `appliance/install.sh`**: `2770` on
`/etc/prisma-routing` and on its rollback store, `0660` on the files inside, group
`prisma-cgnat`. The VTY does not restate them. It used to `chmod 0700` on every
`save` and every `commit`, so the **first** one on the box - root, applying the
configuration at boot - closed the directory the operator's group had just been
given, and from then on every non-root `save` failed and every non-root
`commit` reported that no rollback revision could be recorded
([#188](https://github.com/andrediashexa/hexarouting/issues/188)). It cannot be
the other way round either: half of this is ownership, and a non-root operator
cannot `chgrp` a directory it does not own.

**setgid**, because the group alone is not enough. Without it a revision root
writes at boot is group `root`, and one operator's revision is unreadable to
the next - a rollback store only the account that wrote it can read is not one.
What the VTY still states is the half that must never slip: what it has to
create, it creates no wider than the group. These files carry the password hash
of every account on the box, so world-readable is an offline cracking target
handed to every login, and no group problem is worth fixing that way.

#### How a role is granted

Through the VTY, and only through the VTY:

```
configure
 user noc
  role administrator          # or: role cgnat-operator
  ssh-key ssh-ed25519 AAAA... noc@noc
  exit
 commit
```

`no role` takes it away again, and takes the memberships with it - a demotion
that leaves the group behind is not a demotion.

`commit` writes the memberships the role is **made of**:

| written for | groups |
|---|---|
| `role administrator` | `prisma-admin`, `prisma-cgnat` |
| `role cgnat-operator` | `prisma-cgnat` |
| `operator` (beside any role, or none) | `prisma-operator` |
| **every** account the VTY owns, role or none | `vpp`, `frr`, `frrvty` |

The last row is not a role and is not the operator's to choose. VPP creates its
sockets `srwxrwxr-x root:vpp`, `/etc/frr` is `drwxr-x--- frr:frr`, and the
daemons' `.vty` sockets are group `frrvty` - so an account outside those three
is refused by the **socket** on every command, the read-only ones included. A
read-only account that cannot open them has no reading to do either.

#### The system actions: `operator` (#563)

`system upgrade <version>`, `system reboot`, `system shutdown` and `system
dataplane restart` take the box down or move it to another release. They are
not a rank of the configuration, so no role grants them: until 0.149.26 only
root could, and since then root and the members of `prisma-operator` can.
`operator` in an account's user block puts it there:

```
configure
 user prisma-web
  role administrator
  operator
  exit
 commit
```

A CAPABILITY BESIDE THE ROLE, NOT A ROLE. An administrator is not an operator
by being one, and a read-only NOC account can be the one that reboots the box.
A group for the reason the roles are groups: the system's own deprovisioning
takes it away. `no operator` removes it. root is refused the statement: it
already holds the actions by being root.

HOW IT REACHES THE HOST. These four do root's work on the host (the installer,
`systemctl` on the dataplane), and a login's VTY runs as the account. So from
the management plane an operator's request goes through the host's doors (#448):
`systemctl reboot` / `poweroff` for the first two, and for upgrade and
dataplane restart the same detached run the API uses (#558) - a transient unit,
root's by being the door's, whose log the VTY follows until it ends. The door
reads the caller's membership of `prisma-operator` on the host at each request,
and refuses anyone else ("only root and prisma-operator's members may").
`appliance/install.sh` does not create the group yet - #563 shipped as a patch,
and the installer is medium-only - so the first commit that grants `operator`
creates it, through a door of exactly that shape. 0.150.0 moves it to the
installer.

THE UPGRADE CHECK IS EVERYBODY'S. `system upgrade` with no version changes
nothing - it says which release the box runs and which is the newest - so any
account may ask it. From the management plane it is read by the host's VTY
through a query door, because the container's network ends at the backplane:
measured on 0.149.25, the check failed there with "Temporary failure in name
resolution" for every account, root included, which is what the API's Upgrade
check met.

The API says it: `WhoAmI.can_operate`, and `UserConfig.operator` in GetConfig.

Only those five memberships are touched. An account put in `sudo`, or in a
monitoring group, keeps it: a demotion that silently took those away would be
the VTY deciding something nobody asked it to decide.

The role in `show running-config` is **read back from the group database**,
never remembered from the file - so removing a membership by hand shows up in
the running configuration, rather than the VTY going on reporting a rank the
box no longer grants.

`root` takes no role. Its rights come from being root, and `role` under
`user root` is refused rather than written.

**A commit MUST NOT remove the last administrator.** It is the SSH lockout
through the other door: a CGNAT operator cannot grant a role, so a box with no
reachable administrator can only be recovered from a root shell. Like the SSH
refusal, it fires only when *that change* is what causes it.

Until this existed, the VTY created every account in **no group at all**: the
role was in the configuration file and nowhere else, `capabilities()` came
back empty, and the account could not open the dataplane socket or run
`vtysh` ([#184](https://github.com/andrediashexa/hexarouting/issues/184)).
`lab/vty.sh` granted the memberships with `usermod`, so the roles lab proved a
box nobody received.

#### Where the check lives

At the point where the change is applied, in `Shell.apply()`, which `commit`,
`rollback` and `--load` all reach. The gates on `configure` and on the shell
escape are convenience. A check that only hides a command from the completion
tree is not an authorization check, and `lab/vty.sh` issues the commands
directly rather than through the tree for exactly that reason.

Authorization answers **before** validation. A CGNAT operator committing a
routing change is told they may not, not that FRR is unhealthy - which would
be both the wrong answer and one they were not entitled to.

#### What granting a role also grants

The configuration is one document. An account that may configure reads the
running configuration to build its candidate, and that document contains the
**password hashes** of every local account and the SNMP credentials. There is
no CGNAT-only view of it. Granting `prisma-cgnat` therefore grants sight of
those, and the directory is group-owned rather than world-readable for that
reason.

#### The boundary this does not draw

Every role needs to reach the dataplane, and reaching the **VPP CLI socket** is
total control of it: an account with that socket can run `bpa pool <name> del`
and disconnect every subscriber behind it. So the roles bound what the **VTY**
will do, not what a determined account can reach.

Closing it means moving every configuration change onto the binary API, after
which the socket can be root-only
([#76](https://github.com/andrediashexa/hexarouting/issues/76)). Where that
stands:

| operation | how it reaches the dataplane |
|---|---|
| pools, forwarding, limits, bypass | binary API |
| CGNAT attach or detach on an interface | binary API |
| MTU | binary API (`sw_interface_set_mtu`) |
| uRPF | binary API (`urpf_update`) |
| timeouts, block-holddown, session-table | binary API (`bpa_global_set`) |
| IPFIX export state and its collector | binary API (`bpa_logging_set`) |
| lending blocks between workers (`rebalance`) | binary API (`bpa_rebalance_set`) |
| the `check` path | **still the CLI socket**, and has no API message of its own ([#3](https://github.com/andrediashexa/hexarouting/issues/3)) |
| every `show` | the CLI socket, read-only, and intended to stay |

Two things had to be true before any of this mattered on a real box, and
neither was:

* **`api-segment { gid vpp }` group-owns `/dev/shm/vpe-api` and not
  `/dev/shm/global_vm`**, and a client maps both - so a non-root account got
  `svm_region_map: Permission denied` and the VTY reported a timeout it could
  not explain. A drop-in on `vpp.service` fixes the second segment after the
  dataplane starts. `lab/vty.sh` had been doing exactly that by hand since
  roles were built: the lab arranged an environment the product never
  produced.
* **The ISO did not carry the vat2 plugin at all**
  ([#119](https://github.com/andrediashexa/hexarouting/issues/119)), so the
  binary API was unreachable on an installed box no matter who was asking.

The boot self-test proves the property rather than the mode bits, and it does
it with **the accounts the box actually has**. It used to synthesise the
membership with `setpriv --groups vpp`, which answers "would an account in
group `vpp` work" - always yes - and never "is any account in group `vpp`",
which for the life of the product was no. So it now reports an account that
holds a role and not the memberships, names them, and says so as a failed
check. A box with no operator account yet says that instead, and does not fail
for it.

One thing measured while doing that, which is not about memberships and is not
fixed:

* **A root API client puts `/dev/shm/global_vm` back to `root:root`.**
  Measured in `lab/vty.sh`: the drop-in above fixes the segment after the
  dataplane starts, and the next `prismash` run as root undoes it - after which
  every non-root client crashes in `svm_region_map`. On an installed box
  `prisma-routing.service` applies the configuration as root at every boot.

#### What applying a routing change needs, beyond the role

A role says an account **may** change routing. Three paths decide whether it
**can**, and all three belong to FRR rather than to this product
([#186](https://github.com/andrediashexa/hexarouting/issues/186)):

| path | shipped as | what happens without it |
|---|---|---|
| `/var/log/frr` | `drwxr-x--- frr:frr`, by the frr package | `frr-reload --reload` opens `--logfile` there before it looks at `--stdout`, and dies in `FileHandler` |
| `/var/run/frr` | `0710 frr:frr`, by `frrcommon.sh` | `--rundir` is where the delta is staged for `vtysh -f`; the write is refused |
| `/etc/frr/frr.conf` | `0640 frr:frr`, by the frr package | `frr-reload` ends by asking `vtysh` to persist the result, and the open fails |

The first two are **scratch**, so the VTY hands `frr-reload` a private
directory of its own for both - nothing package-owned is touched, and nothing
has to survive an frr upgrade. `--stdout` replaces the log handler anyway, so
that log file was opened and never written to.

The third is not scratch: persisting FRR's configuration **is** writing that
file, so `appliance/install.sh` makes it `0660`. The **file** and not the
directory, measured both ways on FRR 10.7.1: with the file group-writable
`vtysh` rewrites it in place and it stays `frr:frr`, which works for the next
account too; with the *directory* group-writable instead, `vtysh` renames it
aside and creates a new one owned by whoever committed, after which the next
administrator cannot write it at all. The cost is stated where it is set: an
frr upgrade that reinstalls the conffile puts `0640` back, and non-root commits
fail - loudly - until the installer is re-run.

`commit check` never needed any of this: `--test` logs to stdout and stages
nothing. That is why the split was **check succeeds, commit fails** - the worst
one available, because it is found in the maintenance window, after the check
has already said yes.

`bpa_global_set` takes the whole set of global settings, and a **zero timeout
means "leave it alone"** - zero is not a valid timeout, so it needs no separate
flag. The two settings that *can* legitimately be zero carry an explicit flag
instead. The caller sends what the configuration says; what the configuration
does not mention is not the caller's to reset.

The session-table refusal survived the move, and had to: the tables are
allocated with the first pool, and a new size afterwards would describe a table
nobody is using. It now **explains itself**, which it did not at first:

```
error: cgnat session-table: the dataplane refused it: the change is refused while it is in use (session-table: tables already created; set this before configuring pools)
```

One row, 169 columns of it: the refusal goes through `err_dataplane`, which
wraps nothing and adds `say_version_split`'s paragraph under it only on a box
whose dataplane is a different build from the rest of it; the sentence is the
dataplane's own, handed through whole.

The first version returned the code and logged nothing. The client attaches the
last line of VPP's log to a refusal so the operator gets a sentence instead of
a number - and with nothing written, it attached an unrelated error about the
configuration trail. That is worse than no explanation: it sends the operator
to debug a file permission when the tables are simply already allocated.

Attaching CGNAT to an interface is **not yet attributable** in the audit
trail: the message carries no `audit_user`
([#124](https://github.com/andrediashexa/hexarouting/issues/124)). It was a
`vppctl` call before, so it was never attributable - moving it to the API made
the gap visible rather than creating it.

`bpa_logging_set` carries the IPFIX export state and its TCP collector, which
were the last configuration changes made with `vppctl`. It carries no
`audit_user` either, and for a different reason: the trail in `bpa_audit.c` is
per-pool and records nothing global at all, so `bpa_global_set` has no identity
on it and this message would be naming an operator on a line nobody writes.

Moving it fixed something that was not the socket. `self.dp.run()` returned a
status the caller discarded, and the dataplane **refuses** `bpa logging enable`
when no IPFIX exporter is configured - so an operator who turned the export on
read `commit complete` off a box that exports nothing. `vppctl` exits 0 either
way, which is the reason `vppapi.py` exists.

That refusal was permanent on a shipped box, because nothing in this product
ever configured VPP's exporter and no statement reached it
([#209](https://github.com/andrediashexa/hexarouting/issues/209)). The
statement now exists - `logging udp <collector> src <source>`, under `nat` > `cgnat` - and
it goes to VPP's **own** `set_ipfix_exporter`, not onto `bpa_logging_set`: the
exporter is core state shared with anything else that exports, and `libvnet`
exports no setter a plugin could call, so carrying it on the plugin's message
would mean copying the core handler into the plugin. It is still the binary
API. The plugin reads it back in `show bpa config`, which is where the CGNAT
running configuration is produced, and `commit check` refuses `logging enable`
without it before anything is applied. `docs/logging.md` has the measurements.

### What the acceptance criterion is, and what it is not

`lab/vty.sh` drives one commit that changes a pool, a pool setting, a bypass
list, an interface attachment, two global settings, the IPFIX collector, an MTU
and a uRPF mode - with `PRISMA_TRACE=1`, and asserts that every `[device]` line
in the trace is a `show` or a `check`. It asserts beside it that the commit was
not vacuous - a commit that changes nothing sends nothing and would satisfy the
rule without testing it - and that the export state and the exporter beside it
are both in force afterwards, read off the dataplane. The refusal itself is
asserted by `lab/ipfix.sh`, on a box with no exporter, which is where it
belongs now that a box can have one.

The other clause of the criterion is that what stays is **read-only**, and
`show cgnat subscriber|translation|top <argument>` is the one place an
operator's own text reaches the socket - with the read-only role holding it.
`Vpp.run()` passes `shlex.split(cmd)` as **argv**, so the argument stays an
argument. Measured rather than reasoned: with a pool named `trace-only` on the
box, `show cgnat subscriber 1.2.3.4; vppctl bpa pool trace-only del` and the
same with an embedded newline both leave the pool standing, and `lab/vty.sh`
asserts it. The same lab run against a `Vpp.run()` that hands the string to a
shell instead deletes the pool.

An assertion of this shape already existed in `lab/commit.sh`, and it did not
catch `bpa logging tcp`. It was about `commit check` alone: a check applies
nothing, so the writes a **commit** makes were never in a trace anybody looked
at. `lab/commit.sh` had also already learned the other half of this - list what
is *allowed* rather than what is forbidden, because an assertion that names the
forbidden commands stops testing the moment one of them changes shape - and
that lesson is why the gap was a missing scope rather than a missing rule.

This is an **authority** boundary and not an availability one
([#172](https://github.com/andrediashexa/hexarouting/issues/172)). Every change
above is still reachable over the binary API; moving a write there decides
**who may make it**, not what it costs when it is made. "The planes are
separated" is not a conclusion this supports.

## A pool's public prefix that nothing announces

```
warning: pool 'clientes': nothing here announces 200.150.0.16/28
    subscribers behind it would be translated to an address the internet cannot route back to
    announce it from another box, or originate it here with
    '200.150.0.16/28 next-hop blackhole' under 'router static', and 'network 200.150.0.16/28' under the BGP address family
```

Three rows under the verdict and none of them folded: this is `commit`'s
announce printer, which writes each row whole, so the two long ones run past
an 80-column console. They are quoted at the width the box prints them.

The check this product can make and nobody else can.

Configure a pool with `prefix-outside 200.150.0.16/28`. Configure BGP. Both correct.
Unless something advertises a prefix **covering** that /28, every subscriber
behind the pool is translated to an address the internet cannot route back to:
traffic leaves and nothing returns. The CGNAT is right, the routing is right,
and the service is dead - and nothing in the box connected the two halves,
because they are configured in different places by different people on
different days.

`pool_announce_findings()` answers it, over `bgp_originations()`.

### Why it is a warning and not a refusal

The issue that asked for this
([#145](https://github.com/andrediashexa/hexarouting/issues/145)) said "not a
refusal" and gave one reason: the prefix may be announced from another box.
That reason is correct and it is not the strongest one. Measured on FRR 10.7.1:

| configured | `show bgp ipv4 unicast` |
|---|---|
| `network 200.150.9.16/28`, no matching route in the RIB | `200.150.9.16/28` present, **no `*>`** |
| the same, plus `ip route 200.150.9.16/28 blackhole` | `*> 200.150.9.16/28` |

The statement is stored either way. So a `network` statement is **necessary
and not sufficient**: what this check can test is a proxy for the
announcement, not the announcement. A commit refused for the absence of that
proxy would block configurations that work, while still passing the box whose
`network` statement originates nothing - a refusal that is wrong in both
directions at once.

Two further ways to originate a covering prefix are not in the text at all,
both measured:

| configured | result |
|---|---|
| `aggregate-address 200.150.0.0/16 summary-only`, a more-specific in the table | `*> 200.150.0.0/16`, and the more-specific goes `s>` |
| the same aggregate, no more-specific | `No BGP prefixes displayed, 0 exist` |
| `network 200.150.9.16/28 route-map RM-DENY` | nothing originated |
| the same with a `permit` map | `*> 200.150.9.16/28` |

A refusal would therefore fire on an arbitrary subset of the mistake and be
silent on the rest. It is warned about instead, which is the shape
[#208](https://github.com/andrediashexa/hexarouting/issues/208) established:
refusing a whole commit over a BGP statement was itself the defect there. An
alarm that is always on is one nobody reads.

### What it can follow, and what blinds it

* **Containment, not equality.** A `network 200.150.0.0/24` covers a pool's
  `/28`, and a covering aggregate is the ordinary case rather than the odd
  one. `routes.covers_prefix()` answers "does this prefix contain the whole of
  that one", which is a different question from the address test beside it:
  `200.150.0.0/24` contains the *address* `200.150.0.16` and also all of
  `200.150.0.16/28`, but a shorter prefix can never be covered by a longer one,
  and an address test cannot tell those apart.
* **A redistributed static route counts, and is resolved.** Originating your
  own aggregate from a blackhole route is the ordinary way an ISP does it.
  Measured: `redistribute static` under `router bgp` with `ip route
  200.150.9.16/28 blackhole` present gives `*> 200.150.9.16/28 ... ?`, and
  removing the route empties the table. FRR's static routes are all in the
  configuration, so this is resolved against the candidate's own routes rather
  than treated as unfollowable - and `redistribute static` with a route that
  covers something else still warns. Only **top-level** static routes count: a
  route inside `vrf red` is in another table.
* **The stanza decides, not the word.** `redistribute static` under `router
  ospf` puts nothing into BGP - measured, with the covering route present and
  BGP configured throughout: `No BGP prefixes displayed, 0 exist`. The two
  statements are the same six characters, so the block context comes from
  `config.block_paths()`, which is the one thing here that reads both shapes
  `routing` arrives in: indented when FRR read it back, flat when it was typed
  at this VTY. Reading the word wherever it appeared treated the edge box that
  leaks BGP into its IGP as one it could not see through, and that box got no
  warning at all.
* **It stays quiet when it cannot see.** `redistribute connected`, anything
  through a route-map, and `aggregate-address` can advertise a prefix whose
  identity is not in the configuration, so a candidate carrying one produces no
  warning at all. **A warning that fires on a working box is worse than no
  warning**, because the next one - the real one - is ignored too.
* **A box with no `router bgp` is told nothing.** It announces nothing from
  here by definition, and is exactly the deployment whose prefix is carried by
  a router upstream.

The advice names the blackhole route as well as the `network` because of the
first measurement above: advice that does not work when followed is worse than
no advice.

The lab asserts the warning, the covering aggregate that silences it, the
redistributed static that silences it, the static that covers something else
and does not, the IGP redistribution that neither announces nor hides, and -
on the same output that carries the warning - that the check still succeeds.
The order matters: "the warning stays quiet" is trivially true on a box where
the warning never fires, so it is only meaningful beside the case that proves
it does.

## BGP neighbours

The VTY passed the whole `router bgp` stanza through and understood none of
it. No completion, no `?`, and a typo found when FRR refused it in the middle
of a commit. Modelling it is not about refusing more - most of BGP is still
passed through - it is about the operator being able to **discover what the
box takes, from the box, at the point they are typing**.

```
router bgp 65000
  bgp router-id 10.0.0.1
  neighbor 10.0.0.2 remote-as 65001
  neighbor 10.0.0.2 description transito-primario
  neighbor 10.0.0.2 password <secret>
  address-family ipv4 unicast
    neighbor 10.0.0.2 activate
    network 200.150.0.0/24
  exit-address-family
  exit
```

### Removing a neighbour: `no neighbor X`

`no neighbor X` at the `router bgp` level removes the neighbour and every
statement that names it - its address-family lines first, then the router
level's, `remote-as` and a peer-group membership last - each removed as it is
written. It is the same function the API's DeleteConfig uses (#562), so the
prompt and the API cannot remove a neighbour two ways.

Staged as the bare line, as it was until 0.149.23, FRR deleted the neighbour
and the commit then reported the neighbour's own statements as ones FRR "did
not keep"; with a family statement for it, frr-reload refused the file
("% Specify remote-as or peer-group commands first") and the commit rolled
back. lab/bgp-no-neighbor.sh removes an IPv4 and an IPv6 neighbour, with and
without families, a peer-group member, the group itself and a neighbour in a
VRF's router, each committed clean and read back from FRR.

A peer-group that a member still names is refused, naming the members: FRR
takes the members with the group, so removing it would take neighbours nobody
named. And a `no` removes the statement in the block it is typed in: the same
neighbour in `router bgp 65000` and in `router bgp 65000 vrf red` is two
neighbours, and before 0.149.23 a `no` typed in the VRF's router took the
first match anywhere - the default router's.

### Two grammars, because the same word means two things

`neighbor X route-map RM in` belongs to an address family and does nothing
outside one; `neighbor X remote-as` outside an address family is what creates
the session. So `router bgp` and `address-family` offer different sets, and
`remote-as` is deliberately **not** offered inside an address family.

### The words after an address

`neighbor <address> <statement>` could not be completed at all, and the reason
is structural rather than an omission: the tree walk stops at an argument, so
everything after the address fell through to the configuration tree, which has
no `remote-as` in it. The walk now starts from the block's own grammar, which
fixed the same gap inside `interface` - `ipv4 address` completed nothing
either.

### What completes from the box

* **neighbours**, by address, with the AS on the other end beside them. An ISP
  box carries several sessions and they are told apart by AS, not by the last
  octet.
* **peer groups**, by name, and labelled as groups. A group is completed in the
  same place as an address because the same statements apply to it, but it is
  not a session, and calling it "neighbour" sends an operator looking for a
  router at that name.
* **route-maps** and **prefix-lists**, read back from FRR rather than from a
  model kept here.
* **interfaces** for `update-source`.

### What it refuses

Structural only. Whether the neighbour *answers* is not in the configuration
and is not claimed.

* **A neighbour with no `remote-as`.** FRR refuses every other statement for a
  neighbour whose AS it has not been told - except in the unnumbered form,
  which it accepts and leaves Idle at AS 0 forever. Measured on 10.7.1; both
  are refused here, and the message says which of the two it is.
* **A peer group nobody declared.** `neighbor X peer-group PG` where `PG` was
  never created by `neighbor PG peer-group`.
* **A member whose group has no AS either.** A member inherits `remote-as` from
  its group, so a neighbour with no AS of its own is perfectly correct when the
  group has one - which is why this is not a two-line check.
* **`update-source` naming an interface this box does not have.** FRR accepts
  it, the session sources from nothing and never comes up, and the
  configuration reads correctly.
* **An unnumbered neighbour on an interface this box does not have.** The same
  fault through the other door. FRR accepts `neighbor nosuchif0 interface
  remote-as external`, lists the peer in `show bgp summary`, and never
  mentions the missing interface again.

### BGP unnumbered

```
neighbor vppwan0 interface remote-as external
neighbor vppwan0 interface peer-group UPLINKS
```

eBGP to a directly connected peer with no address on the link, which is the
ordinary way to build a fabric or a simple handoff without spending a /30 per
link. The neighbour is an **interface name**, `remote-as` is a later word on
the same line rather than a statement of its own, and `external` and
`internal` are values as legitimate as a number.

Read positionally, all of that was "a neighbour with no AS", so the statement
could not be typed - and because a refusal fails the candidate **whole**, a
CGNAT or interface change in the same commit was refused with it. That is the
worst shape a false positive can take, and it is what #208 was filed for.

The interface name is held to the rule #205 established for `passive-interface`:
it is an FRR statement, so the name must be a spelling FRR can act on. A
linux_cp pair answers to several names and only its Linux end is a netdev FRR
has; naming the dataplane's end is **warned about, not refused**, because that
name is the one `show interface` reports and the operator cannot get the other
one from anything this VTY prints. `frr_acts_on()` is shared with
`ospf_findings()` rather than copied, which is how two answers to one question
start to drift.

**The session did not come up until #213, and the reason was not here.**
Measured on `lab/routing.sh`'s pair with tcpdump on both ends: our Router
Advertisements crossed VPP and reached the wire, so the far end learned this
box and went to Active - and the far end's advertisements reached the wire and
never reached the TAP. FRR learns an unnumbered peer's address from that
advertisement and from nothing else, so bgpd sat at Idle with "remote AS 0".

It was **not** a multicast punt gap, which is what the issue was filed as.
IPv6 multicast reaches the TAP perfectly well: an OSPFv3 packet to `ff02::5`
arrives on a pair with no address on either end, measured. What VPP does with
an ICMPv6 packet is the difference. ICMPv6 is a protocol VPP handles itself,
so the advertisement went to `ip6-icmp-input` and from there to the node
registered for type 134 - `icmp6-router-advertisement`, which is declared with
exactly **one** next node, `ip6-drop`, and no configuration adds another. Its
three siblings do not do that: `icmp6-neighbor-advertisement` is declared with
`ip6-punt`, and `icmp6-router-solicitation` punts when this box is not
configured to answer, with an upstream comment saying "but maybe Linux is via
LCP". `ip6-punt` is where linux_cp is waiting - creating a pair installs an
IPv6 punt redirect for the phy that DVRs the packet out of the TAP - so
neighbour advertisements have always reached Linux and router advertisements
never did.

There is no knob for it, so the fix is a node: `src/plugins/bpa/bpa_ra.c`
registers ICMPv6 type 134 to a node of its own whose only next is `ip6-punt`,
after `ip6_ra_init` so the registration is not overwritten. `show errors`
counts what it punted. What is given up is VPP's own processing of a received
advertisement - the RS retransmit timer and the `ip6_ra_report` subscribers,
which belong to the DHCPv6-PD client and not to this product. On a box where
every dataplane port is paired into the kernel, the kernel is the IPv6 control
plane, exactly as it already is for ARP, which linux_cp punts with nodes of
its own.

Punting them hands a neighbour a lever it did not have while VPP was dropping
them. With the kernel's own default, the peer's advertisement put `default via
fe80::... proto ra` in the kernel's table, `linux_nl` synced it and the VPP FIB
forwarded `::/0` through the neighbour - measured. `appliance/etc/sysctl.conf`
carries `net.ipv6.conf.{all,default}.accept_ra = 0` for it, and the unnumbered
session is unaffected: zebra reads advertisements on a socket of its own rather
than through the kernel's autoconfiguration.

`lab/routing.sh` asserts the session reaches **Established** over a link-local
address neither box was told, that the kernel took no route from the
advertisements, and that none of it reached the VPP FIB - with nothing typed
that an operator would not type.

### Dynamic neighbours: a hub's listen range (#629)

```
router bgp 4200000001
  neighbor SPOKES peer-group
  neighbor SPOKES remote-as external
  neighbor SPOKES bfd
  bgp listen range 10.255.1.0/24 peer-group SPOKES
  bgp listen limit 10
  address-family ipv4 unicast
    neighbor SPOKES import OVERLAY-IN
    neighbor SPOKES export OVERLAY-OUT
    neighbor SPOKES maximum-prefix 100
  exit-address-family
  exit
```

A hub with a session per branch would need a `neighbor` per branch, typed
on the hub every time a branch is added. FRR's dynamic neighbours take the
other shape: `bgp listen range <prefix> peer-group <group>` accepts a session
opened **from** any address in the prefix, and the session is a member of
the group - its AS (`remote-as external` takes whatever AS the branch
says), its BFD, its timers and its policy are the group's. `bgp listen limit
<1-65535>` caps how many such sessions every range together may hold; FRR's
default is 100. The hub never initiates: each branch configures the hub as an
ordinary neighbour. Both statements are FRR's own words, typed inside `router
bgp`, completed by `?` and TAB (the group's name completes after
`peer-group`), and carried by `commit`, `rollback`, `save` and `--load` like
any BGP statement. Nothing in the VTY had them before; the peer groups,
`bfd`, `maximum-prefix` and the `policy-options` import and export they lean
on were already there and are used as they are.

**What `commit check` refuses**, each measured on FRR 10.7.1 before it was
written (`listen_range_findings()`):

| Typed | FRR 10.7.1 | Here |
|---|---|---|
| a range into a group nobody declared, or one with no `remote-as` | `% Specify remote-as or peer-group remote AS first`, in the middle of the commit; a `remote-as` taken off the group afterwards is accepted silently | refused, naming the group |
| `10.9.9.1/24` | accepted and kept as `10.9.9.0/24`, so the commit's read-back finds the typed line missing | refused: "FRR keeps it as 10.9.9.0/24, so write that" |
| a range overlapping another of the same router | `% Listen range overlaps with existing listen range` (the same prefix into a second group: `% Same listen range is attached to peer-group ...`) | refused, naming the other range |
| `bgp listen limit 0` or `65536` | `% Unknown command` | refused at the prompt by FRR's own grammar |

`no neighbor SPOKES` on a group a range names is refused at the prompt,
naming the range (FRR: `%Peer-group G2 is attached to 1 listen-range(s),
delete them first`); `rename` of the group renames it inside the range too.

**What the screens say.** A session the range accepted is marked in `show bgp
summary` the way FRR marks it, and counted against the limit:

```
  Neighbour          AS         State          Prefixes  Up
  *10.255.1.2        4200000011 Established    2         00:05:20
  *10.255.1.6        4200000012 Established    2         00:05:18
  192.0.2.254        64500      Established    2         00:05:25

  3 session(s), 3 established
  * accepted from a listen range: 2 of at most 10
```

The AS column is ten wide since this release: a private 4-byte ASN
(4200000000-4294967294, RFC 6996) is ten digits and pushed the row out of
its columns at eight. FRR's JSON marks such a session `"dynamicPeer": true`
and does not carry the limit, so the limit is read from the configuration.

**The API.** `GetConfig` area `bgp` reads them as `BgpConfig.listen_ranges`
(`prefix`, `peer_group`) and `listen_limit` (0: not stated); they are written
as lines through `Edit` at path `router bgp <asn>`. `ListBgpNeighbors` marks
an accepted session `dynamic`.

`lab/sdwan-hubs.sh` is the proof, on two hubs and two branches, one of them a
plain FRR; docs/sdwan.md section 5.1 is the design it runs, and the times it
measured.

### The password

`neighbor X password <secret>` is worse than an account's entry, which is a
hash: this is the secret itself, and it opens the session on the **other**
router too. It is redacted in `show running-config` **and** in `show this`
inside the block - the second path reads the routing lines straight out of the
candidate, so a password printed nowhere else was printed there.

Redaction is a display transform. The stored configuration and every rollback
revision keep the real value, or a rollback could not restore the session,
which is why those files are not world-readable.

### How it is tested

`lab/routing.sh` no longer writes this side's `bgpd.conf`. The session is
configured **through the VTY**, so everything downstream that depends on
`203.0.113.0/24` - the FIB wait, the route comparison, the pool announcement
checks - is evidence that the VTY configured a BGP session that works, on a box
where nothing else did. The prefix is asserted in the **VPP FIB**, not in FRR's
table: FRR holding a route is a different claim from the box forwarding on it.

## Origin validation (RPKI)

FRR speaks RTR. An ISP that validates origins elsewhere should not have an edge
box that accepts whatever it is told.

```
rpki
 rpki cache tcp 10.0.0.10 8282 preference 1
 exit
route-map RM-TRANSITO-IN deny 5
 match rpki invalid
exit
route-map RM-TRANSITO-IN permit 10
exit
```

### It is a module, and a module that is not loaded is not there

`bgpd --version` reports `--enable-rpki` whether or not the module is present.
It ships in a **separate package**, `frr-rpki-rtrlib`, from the same repository
and at the same version as `frr` itself - so it adds no new source and no
version skew. The appliance installs it, and `/etc/frr/daemons` carries
`-M rpki` in `bgpd_options`.

Without both, every RPKI command answers **`bgpd is not running`**, because
bgpd refuses to start when told to load a module it cannot find. That symptom
points at the wrong thing entirely, which is why the boot self-test checks for
the module by name.

### The transport keyword is not optional

`rpki cache tcp <host> <port> [source <A.B.C.D>] preference <1-255>`, or
`rpki cache ssh ...`. Leaving out `tcp` is a plain unknown command - on the live
box as well as in the file `frr-reload` validates. It was left out once here,
and the resulting failure read like an upstream limitation rather than a missing
word.

### The failure this prevents, and the one it creates

Rejecting RPKI-invalid routes is the point. The failure it **creates** is worse
and has to be handled: **a validator that is not connected eventually marks
everything `notfound`**. A policy that denies `invalid` keeps working; a policy
that treats `notfound` as suspicious degrades every route on the box, and cache
outages are ordinary.

So `commit` reports a route-map matching `rpki` with no cache configured:

```
warning: no RPKI cache is configured, so every route is notfound and this
    clause matches all of them
    match rpki notfound
```

Reported, not refused - an operator may be building the policy before the
cache, in that order, on purpose.

### What the box says when the cache goes away

Measured, and both halves matter.

`show rpki cache-connection` prints a header line, **`Connected to group 1`**,
which stays for as long as the cache is configured - seventy seconds after the
server was killed it still said Connected. The real state is the per-cache
**`(connected)`** marker, which disappears within a second. Everything in this
product reads the marker, never the header.

And the prefix table is **not** emptied when the cache goes. Validation keeps
running on what was already learned until `expire_interval` passes - 7200
seconds by default - and only then does everything become `notfound`. So
`show bgp summary` says:

```
  RPKI: 1 cache(s) configured, NONE connected
        validation is running on data the caches already sent, which expires;
        after that every route is notfound
```

rather than "nothing is validated", which would send an operator looking for an
outage that has not started yet. The boot self-test says the same.

### How it is tested

A cache is a service, so the lab runs one - `stayrtr` with a two-entry VRP set.
`203.0.113.0/24` really is originated by AS 65001 and the ROA says 65001:
**valid**. `198.51.100.0/24` really is originated by AS 65002 and the ROA says
64999, so a ROA covers it and the origin does not match: **invalid**.

The assertion is on the VPP FIB, and it is two-sided - the invalid route MUST
NOT be there **and** the valid one MUST still be. Dropping everything would
satisfy the first on its own. It is in `lab/bgp-policy.sh`, which is where every
assertion in this section lives: `lab/routing.sh` states outright that it builds
no RPKI module.

## The BGP commands an operator runs while something is wrong

Configuring BGP is half the job. The other half is what gets typed at 2am, and
until now it meant leaving `prismash` for `vtysh` on a box whose whole point is
that the operator does not have to.

### `show bgp summary`, against the table that forwards

```
  Neighbour          AS         State          Prefixes  Up
  10.0.0.2           65001      Established    2         00:01:55
  10.1.0.2           65001      Established    2         00:03:37

  2 session(s), 2 established
  all 3 BGP prefix(es) are in the forwarding table
```

FRR's own summary says a session is Established and carrying N prefixes. That
is a real answer to a different question: **the table that forwards is VPP's**,
a full table exercises the `linux_nl` path far harder than a lab does, and a
prefix FRR holds that VPP never got moves no packets. So the count of what
reached the forwarding table is on the same screen, where the operator is
already looking:

```
  3 of 412 BGP prefix(es) are NOT in the forwarding table
    203.0.113.0/24
    ...
    'show route verbose' compares the two tables in full
```

The count is taken once for the whole table rather than per session, and
deliberately: the FIB does not record which session a route arrived on, and
putting a per-neighbour number on the line would be putting a number there that
could not be defended.

Everything else under `show bgp` goes to FRR untouched. This VTY is not going to
re-implement `show bgp <prefix>`.

### Routes the box is not keeping

`show bgp neighbor X received-routes` answers from what the neighbour sent
**before** inbound policy - which the box only has if it was told to keep it.
Without `soft-reconfiguration inbound`, FRR prints an empty table, and "no
routes received" and "I am not keeping them" are different answers to be
looking at during an incident:

```
error: 10.0.0.2 does not keep what it received
    so this would print an empty table either way
    add 'neighbor 10.0.0.2 soft-reconfiguration inbound' under the address
    family; it costs memory
    'show bgp neighbor 10.0.0.2 routes' shows what survived inbound policy,
    which the box does have
```

`clear bgp X soft in` is refused for the same reason and says the same thing,
with the alternative that always works - resetting the session and taking the
routes again.

### `clear`

Operational, and it changes nothing on disk. `clear bgp <neighbour> [soft
[in|out]]`, admin-only, because a session reset is an outage on purpose.

### Graceful shutdown

`bgp graceful-shutdown` (RFC 8326) drains traffic before maintenance instead of
dropping it. It is tested by its **effect**, never by the configuration
containing the words:

* the neighbour receives the well-known community - asserted by the name FRR
  renders, `gracefulShutdown`, because the raw `65535:0` never appears in its
  output and asserting the number would be asserting a rendering nothing
  produces;
* the local preference of received routes drops to `0`, so this box stops
  preferring what it holds and traffic drains towards whoever else has a path;
* and undoing it takes both back off. A maintenance switch that cannot be
  switched back is not one.

### How the announce/withdraw pair is tested

Announce through the VTY, then assert the prefix is in the **neighbour's**
table *and* in the **VPP FIB**. Withdraw it and assert it leaves both. FRR
holding a route is a different claim from the box forwarding on it, and the two
have to be made separately.

## The IGP commands an operator runs while something is wrong

`show ip ospf neighbor` and `show isis neighbor` were handed to `vtysh`
untouched, and **FRR's table is not the table that forwards**. OSPF was not in
the `show` tree at all - `show ?` offered `bgp` and `isis`, and both IGP entries
ended the command
([#176](https://github.com/andrediashexa/hexarouting/issues/176)).

```
show ospf neighbor          show isis adjacency
show ospf interface         show isis interface
clear ospf process          clear isis adjacency [<system-id>]
clear ospf neighbor <id>
```

FRR's own spellings still work and still reach FRR: `show ip ospf neighbor` and
`show isis neighbor` land on the same screens, `show ospf database` is passed
through in FRR's words, and bare **`show ip ospf`** is still the process summary
an operator arriving from another vendor expects. The product's tree offers the
short forms, and `adjacency` rather than `neighbor` for IS-IS because that is
what the protocol calls them.

### An adjacency that will not leave Exchange

```
  Neighbour         Interface      State            Dead       Up
  10.0.0.2          vppwan0        Exchange/DR      38.328s    6.679s

  1 adjacency(ies), 0 full
  10.0.0.2 on vppwan0 is in Exchange, which is where the two ends compare MTU;
  this end advertises 9000
    an adjacency that stops here is the far end running a smaller one, and
    neither side logs a word about it
    'show ospf interface' has both of this box's MTUs; 'mtu <n>' sets them
    together, and 'ip ospf mtu-ignore' is the escape hatch
```

That is Pitfall 1 above, on the screen an operator is already looking at. OSPF
carries the interface MTU in its Database Description packets and the receiver
drops any claiming one larger than its own; `linux_cp` starts the TAP at 9000,
so what ospfd advertises is more often wrong than right. **FRR's own answer to
the same question contains no mention of MTU at all** - `lab/igp.sh` asserts
that, so the claim is measured rather than made.

`show ospf interface` carries both of this box's MTUs, in two columns:

```
  Interface      Area       State              Cost   Adjacent   OSPF MTU  Dataplane
  vppwan0        0.0.0.0    Backup             10     0 of 1     9000      1400  (host-veth-vpp)
```

The left one is what ospfd sees, which is the TAP's; the right one is the
dataplane's, with the name an operator can type at this VTY. When they disagree
the screen prints **the sentence `commit check` already prints, from the same
function** - two diagnoses of one fact that disagree are worse than one.

A `passive-interface` or `ip ospf mtu-ignore` silences it, and until now did
not: both name the interface the way FRR does - the Linux name - while the MTU
is the dataplane's and keyed by the dataplane's name, so neither ever matched.

### A circuit that is Up and Active with nobody on it

```
  no IS-IS adjacency
  circuit vppwan0 in area HEXA is Up and Active with no adjacency
  the dataplane is NOT punting IS-IS to the kernel (NLPID 0x83), so no hello
  ever reaches isisd
    34 frame(s) counted in osi-input as an unknown OSI protocol, which is the
    hellos arriving and being dropped
    committing an IS-IS instance through this VTY turns the punt on; a box
    configured through vtysh never had it
```

Pitfall 2, said out loud. The count is the evidence that separates "the punt is
off" from "the neighbour is switched off": the frames **arrived** and were
dropped for want of a registered receiver.

It is said the other way round too. When the punt is on and a circuit is still
silent the screen says so and sends the operator to the far end, because "the
punt is on" is what stops somebody chasing this box's best-known trap.

### The count that ties back to the dataplane

Every one of these screens ends with the number
[#148](https://github.com/andrediashexa/hexarouting/issues/148) put on `show bgp
summary`, in the same words:

```
  all 1 OSPF prefix(es) are in the forwarding table
  2 of 14 IS-IS prefix(es) are NOT in the forwarding table
    198.19.0.0/24
    'show route verbose' compares the two tables in full
```

Only the routes **zebra selected** are counted, and that is not a detail: an
IS-IS box learns its own connected link back from its neighbour, zebra keeps the
connected route, and the IS-IS copy is held and never installed. Counting it
would put a permanent fault on a box where nothing is wrong.

### The overload bit

`set-overload-bit` is IS-IS's maintenance drain, and the failure mode is leaving
it on. `show isis adjacency` reports it - **read from the LSP this box is
flooding**, not from the configuration that asked for it, because a drain
reported by the words that requested it is reported by a line that may not have
taken effect. `lab/igp.sh` asserts it in the **neighbour's** copy of this box's
LSP, and asserts that taking it off reaches the neighbour too.

### `clear`

`clear ospf process`, `clear ospf neighbor <id>` and `clear isis adjacency
[<system-id>]`, administrators only, the way `clear bgp` is. OSPF has no
per-session reset: tearing the process down takes every adjacency with it, which
is why the word is `process`.

Two more since 0.149.25 (#558, phase 5), added for the API and the prompt at
once: `clear interface counters [<interface>]` puts one interface's counters,
or every interface's, back to zero in the dataplane (administrators only), and
`clear cgnat subscriber <A.B.C.D>` ends every session of one subscriber on
every worker - a CGNAT operator may - leaving its port block to the path an
idle one takes: held down, then released with its natEvent 17, so the log says
what an expiry would. `OperationalService.Clear` runs each of these lines.

They are asserted in the lab **by what they do** - the IS-IS adjacency's flap
count going up, the OSPF adjacency's uptime going backwards - and never by what
they print. A `clear` that printed "cleared" and did nothing would satisfy any
assertion about its output, and it is the one command an operator runs
*because* they want something to happen.

### What is not claimed

* IPv4 only, like `show route` and `show bgp summary`: the FIB parser reads
  `show ip fib`. An IS-IS instance carrying IPv6 gets its adjacency state and
  its circuits here, and nothing about whether its v6 prefixes reached the v6
  FIB.
* The far end's MTU is not knowable from this box. What is advertised from this
  end is, and that is what the screen says.
* The RIB/FIB divergence is asserted in `test/test_prismash_igp.py` and not in
  the lab: producing one live means breaking `linux_nl`, and taking a route out
  of the FIB by hand does not hold - `linux_nl` puts it straight back. The lab
  asserts the other half, that a healthy box says so and does not cry wolf.

## AS-path and community lists

`bgp as-path access-list` and `bgp community-list` are what a route-map matches
on, and neither was modelled. Both complete now, and a route-map's `match
as-path`, `match community` and `match large-community` complete from the names
the box actually has.

### A regex that does not compile

FRR compiles an AS-path regex when the statement is **applied**, which is
mid-commit - the worst moment to find out. The VTY compiles it at the prompt:

```
error: the regular expression does not compile: missing ), unterminated
    subpattern at position 6
    bgp as-path access-list AS-BAD permit ^65001(
```

FRR uses POSIX extended regular expressions and Python's `re` is close but not
identical, so the VTY now holds an opinion about what FRR accepts. An opinion
that drifts refuses configurations that are fine, so ten cases go to **both**
in `lab/bgp-policy.sh` and they MUST agree - the same arrangement as the
prefix-range rule, for the same reason.

### A regex that compiles and matches the wrong thing

This is the common failure and it cannot be refused. `permit 65001` is legal,
compiles, and also matches `165001` and `650012`, because a missing `^` or `$`
turns an exact match into a substring one. FRR's `_` makes it worse in the
other direction: it means *any boundary* - start, end, or separator - not an
underscore character.

An operator reading their own regex back does not see this. A count against the
paths the box has actually received does:

```
note: AS-LOOSE '65002' matches 2 of 5 received AS path(s); e.g. '65001 65002'
```

Read from `show bgp ipv4 unicast json`, not from the human table: a long AS
path wraps onto the next line there, and a parser reading it by column loses
exactly the long paths a regex is most likely to get wrong.

When there are no paths yet, the VTY says so rather than reporting zero -
"matches 0" and "there was nothing to match against" are different answers, and
only one of them is about the regex.

### A name nothing defines

```
warning: no AS-path list called 'AS-CLIENTES' is defined; until one is, the
    clause matches nothing
    match as-path AS-CLIENTES
```

**Reported, not refused** - a change from what this did, and the argument is
the one `rpki_findings` already makes in its own docstring. Measured on FRR
10.7.1: the clause is accepted, stored, and **bound when the list arrives**,
with nothing retyped. So building a policy map-first and lists-second is a
correct order of work, and refusing it took every unrelated change in the same
commit down with it.

What is left is the true positive: a list name with a typo in it matches
nothing forever, and nothing else on the box ever mentions it. Both spellings
of a community list - `bgp community-list standard NAME` and `bgp
community-list NAME` - count as defining it. The legacy `ip community-list` and
`ip as-path access-list` spellings do **not**, and do not need to: FRR 10.7.1
answers both with "Unknown command", measured in `lab/bgp-policy.sh`.

### How it is tested

`lab/bgp-policy.sh` runs a **third autonomous system** one hop behind the peer,
so
the box receives paths with two different origins: `203.0.113.0/24` via
`65001`, and `198.51.100.0/24` via `65001 65002`.

A policy accepts only what `65002` originated. `198.51.100.0/24` MUST stay in
the VPP FIB and `203.0.113.0/24` MUST leave it - and the second half is the one
that matters, because a regex matching everything would keep both, and a test
that only looked at the route the policy was meant to select would pass on it.

## Route-maps

Route-maps are where an ISP's policy lives, and the VTY modelled none of it.
`match` and `set` now complete, from the box: prefix-lists, AS-path lists,
community lists, route-maps and neighbours are offered by name, read back from
FRR rather than from a model kept here.

The clause set modelled is the one an ISP edge uses:

| match | set |
|---|---|
| `ip address prefix-list` | `local-preference` |
| `ip next-hop prefix-list` | `metric` |
| `ipv6 address prefix-list` | `community` (with `additive`) |
| `as-path` | `large-community` |
| `community` | `next-hop` |
| `large-community` | `as-path prepend` / `exclude` |
| `metric` | `weight` |
| `peer` | `origin` |

### What is refused, and what is only said

The split is the point.

**A `deny` clause carrying `set` is refused.** The set never runs - the route is
denied - so the operator wrote something that reads like policy and is not.
That one is a mistake every time.

**A `permit` clause with no `match` is reported, not refused.** It permits every
route. That is a common, deliberate way to end a policy, and it is also exactly
what "I had not finished typing" looks like. The VTY cannot tell them apart, and
neither can anyone afterwards - which is why it must be said at `commit`:

```
warning: no 'match': this permits every route. If that is meant, it is the end
    of the policy; if not, the policy is unfinished
    route-map RM-TRANSITO-IN permit 20
```

**A clause an earlier catch-all makes unreachable is reported.** Sequence
numbers are the operator's and this MUST NOT renumber them, but a policy that
looks right and does nothing is worth a sentence.

"Earlier" means **earlier by `seq`**, which is the only order FRR has -
measured: `route-map ORD permit 20` typed first and `permit 10` second, and
FRR's own `show route-map` lists 10 before 20. Reading the written order
called the inserted clause unreachable, and inserting a low-seq clause in
front of a catch-all is what sequence numbers are *for*.

`on-match next`, `on-match goto` and the `continue` an operator types for the
second were parsed and then ignored, so one of them poisoned the verdict on
every later clause. A route-map containing one gets **no** reachability claim
at all: where the reading goes next depends on whether the clause matched,
which is not in the configuration. `continue` was also not a word the parser
knew, so it ended the clause - and a `deny` clause carrying a `set` after one
was not refused.

### What was not checked is marked

Most of a route-map still passes straight through to FRR, and so it is marked:

```
route-map RM-PASS permit 10
 match ip address prefix-list PL-MEUS-BLOCOS
 set tag 100  <- not checked
```

This started here, in a route-map, and now covers **every** block of the
routing half - the marking, where it is shown, why the mark is short, and why
it must never reach the saved file are all in
[The boundary between what was checked and what was carried](#the-boundary-between-what-was-checked-and-what-was-carried).

### How it is tested

On the tables, never on the text of the configuration. `lab/bgp-policy.sh` has
a
**second link to the same peer**, so both sessions carry `203.0.113.0/24` and
`set local-preference` has something to choose between:

* **local-preference changes which path the dataplane forwards on.** The
  assertion is on the VPP FIB's next hop, and on the fact that it *changed* -
  which path the tie-break picked first is read at runtime, and the policy
  prefers the other one, so the test is about the policy and not about FRR's
  tie-break.
* **`set as-path prepend` appears in the neighbour's received AS path**, read
  from the neighbour's table in JSON. `65000 65000 65000` on the session with
  the policy.
* **A match that matches nothing changes nothing.** The second session carries
  the same prefix with a policy whose `match` selects a prefix this box does not
  announce, and the neighbour still sees `65000`. Same prefix, same box, same
  moment: the policy is the only difference between the two AS paths. Without
  this half, a `set` that applied to everything would pass every test that only
  checked the routes it was supposed to affect.

## Routing policy: `policy-options` (#458, #535, #536, #537, #538)

One reference for the whole language, after its four phases: what a policy
says, where it is applied, what FRR is given for it, what it did and would
do, and what was measured. Each phase's issue - #458 for the language and
BGP neighbors, #535 for the rest of Junos's conditions and actions, #536
for the other attach points, #537 for leaking between VRFs, #538 for the
counters and the simulation - is named where its part is.

### The language

The maintainer chose Junos's shape (2026-09-25). Named prefix lists,
communities, large and extended communities and AS-path expressions, and
`policy-statement`s made of ordered `term`s, live under `policy-options`. A
policy is applied per BGP neighbor or peer group, inside the address family,
as `neighbor X import <policy>` or `export <policy>`, or into an IGP as
`export <policy>` inside `router ospf` or `router isis`. Each place takes one
policy or a chain, `[ A B ]`.

- **`from`** conditions: `prefix-list`, `route-filter <net>
  exact|orlonger|longer|upto /n`, `community`, `as-path`, `protocol`, `tag`,
  `metric`, and since #535 `neighbor <address>`, `family inet|inet6`,
  `origin igp|egp|incomplete`, `local-preference <n>`, `next-hop <address>`,
  `large-community <name>`, `extended-community <name>`,
  `validation-state valid|invalid|unknown`, `policy <name>` and since #537
  `source-vrf <vrf>|default`, at a `vrf-import` only. Conditions of
  the same kind are ORed; different kinds are ANDed.
- **`set`** actions: `local-preference <n>|+n|-n`, `community
  add|set|delete`, `large-community add|set|delete`, `extended-community
  add|set`, `as-path-prepend <asn>...`, `as-path-prepend last-as <1-10>`,
  `as-path remove-private`, `metric`, `med <n>|+n|-n|igp`, `weight`,
  `origin`, `tag`, `next-hop <address>|self|peer-address|discard` and
  `metric-type 1|2`.
- **`then`**: `accept` and `reject` end the evaluation. `next term`, or no
  `then`, applies the sets and goes on. `next policy` applies the sets and
  hands the route to the next policy of the chain.
- **The default, decided with the maintainer, is Junos's.** A route no term
  decided is accepted on a BGP neighbor and not exported into an IGP, unless
  the policy says otherwise with `default-action accept|reject`.

### Where a policy is applied

Every place, the statement typed, the route-map FRR holds, the daemon that
runs it - whose counters `show policy` reads - and what a route no term
decided gets:

| Typed | FRR holds | Run by | Default |
|---|---|---|---|
| `neighbor <peer> import <p>` | `neighbor <peer> route-map PO-<p>-IN in` | bgpd | accept |
| `neighbor <peer> export <p>` | `neighbor <peer> route-map PO-<p>-OUT out` | bgpd | accept |
| `export <p>` in `router ospf` | `redistribute <proto> route-map PO-<p>-OSPF-<PROTO>`, one per protocol | ospfd | reject |
| `export <p>` in `router isis` | `redistribute ipv4\|ipv6 <proto> level-1\|level-2 route-map PO-<p>-ISIS-<PROTO>` | isisd | reject |
| `neighbor <peer> default-originate policy <p>` | `... route-map PO-<p>-BGP-DEFAULT` | bgpd | reject |
| `network <prefix> policy <p>` | `... route-map PO-<p>-BGP-NETWORK` | bgpd | accept |
| `aggregate-address <prefix> policy <p> suppress-policy <s>` | `route-map PO-<p>-BGP-AGGREGATE`, `suppress-map PO-<s>-BGP-SUPPRESS` | bgpd | accept, reject |
| `neighbor <peer> advertise <p> exist\|non-exist <c>` | `advertise-map PO-<p>-BGP-ADVERTISE ... PO-<c>-BGP-CONDITION` | bgpd | reject, reject |
| `table-policy <p>` | `table-map PO-<p>-BGP-TABLE` | bgpd | accept |
| `vrf-import <vrf>\|default policy <p>` | `import vrf route-map PO-<p>-BGP-VRFIMPORT` | bgpd | reject |
| `default-information originate ... policy <p>` in OSPF | `... route-map PO-<p>-OSPF-DEFAULT` | ospfd | reject |
| `default-information originate ... policy <p>` in IS-IS | `... route-map PO-<p>-ISIS-DEFAULT` | isisd | reject |
| `fib-policy bgp\|ospf\|isis\|static <p>` | `ip protocol <proto> route-map PO-<p>-FIB-<PROTO>` | zebra | accept |

Each takes one policy or a chain, `[ A B ]`, and `test policy ... at <use>`
names each with the word after `at` (below). The four kinds are below in
turn.

#### On a BGP neighbor

The first use (#458), and the one the default was decided on: a route no
term decided is accepted, on an import and an export alike, which is
Junos's - FRR's route-map would deny it, and `bgp ebgp-requires-policy`
would then exchange nothing. `then next policy` and `from policy` work
everywhere, but the chain is most often a neighbor's: `neighbor <peer>
import [ A B ]`.

#### Exported into OSPF and IS-IS

`export <policy>` inside `router ospf` or `router isis` redistributes what the
policy accepts. It is staged as one `redistribute` per protocol the IGP can
take routes from (`policy.export_lines()`), each with a map compiled for that
protocol alone, `PO-<policy>-OSPF-STATIC` and so on. A map per source
protocol, because ospfd and isisd evaluate a redistribute route-map without
knowing where the route came from: which `redistribute` carries the map is
what says it. A term whose `from protocol` names another protocol is left out
of that map rather than compiled into a clause that would match the wrong
routes. Every protocol gets its `redistribute`, not only the ones the policy
names today, so a term added later applies without the export being typed
again. IS-IS takes both families and both levels, `ospf6` for IPv6.

**The default is Junos's, and it is not BGP's.** A route no term decided is
not exported into an IGP, so those maps end in `deny 65535`. What only a BGP
route has - `from community`, `from as-path`, and the `local-preference`,
`community`, `as-path-prepend` and `next-hop` sets - is refused at the
export (`policy.igp_findings()`). A map that ignored the condition would
export exactly what the term was written to hold back.

#### Where BGP originates and installs, and the IGPs' defaults (#536)

A policy is also applied where BGP originates, aggregates, advertises on a
condition and installs, where OSPF and IS-IS originate their default, and on
what zebra installs from each protocol. Each statement is typed in the VTY's
words and stored as the FRR statement it stands for, naming a map the
compiler emits; `policy_uses()` reads every one back off FRR's running
configuration, so a box that is read back compiles the same maps again.

| Typed | Where | FRR holds | Default |
|---|---|---|---|
| `neighbor <peer> default-originate policy <p>` | BGP | `default-originate route-map PO-<p>-BGP-DEFAULT` | reject |
| `network <prefix> policy <p>` | BGP | `network <prefix> route-map PO-<p>-BGP-NETWORK` | accept |
| `aggregate-address <prefix> [summary-only] [policy <p>] [suppress-policy <s>]` | BGP | `route-map PO-<p>-BGP-AGGREGATE`, `suppress-map PO-<s>-BGP-SUPPRESS` | accept, reject |
| `neighbor <peer> advertise <p> exist\|non-exist <c>` | BGP | `advertise-map PO-<p>-BGP-ADVERTISE exist-map\|non-exist-map PO-<c>-BGP-CONDITION` | reject, reject |
| `table-policy <p>` | BGP | `table-map PO-<p>-BGP-TABLE` | accept |
| `fib-policy bgp\|ospf\|isis\|static <p>` | top level | `ip protocol <proto> route-map PO-<p>-FIB-<PROTO>`, and `ipv6 protocol` (`ospf6` for OSPF) | accept |
| `default-information originate [always] [metric <n>] [metric-type 1\|2] policy <p>` | OSPF | `... route-map PO-<p>-OSPF-DEFAULT` | reject |
| `default-information originate ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] policy <p>` | IS-IS | `... route-map PO-<p>-ISIS-DEFAULT` | reject |

Each takes one policy or a chain, and `no` in front removes it. The default
column is what a route no term decided gets (`policy.ATTACHES`,
`policy.use_default()`): the attach point with no policy where it has one -
a network or an aggregate is announced, a route is installed - and nothing
where the policy names the routes something waits for: the default route is
not sent, nothing is suppressed, nothing is advertised on the condition.

What a use cannot do is refused where the policy is applied
(`policy.use_findings()`):
- a FIB policy and an IGP's default take nothing only BGP has, as an IGP
  export does;
- a FIB policy sets nothing but `src`: zebra's maps take `set src` and no
  other set;
- a table policy sets `metric` and `next-hop` only, which is what FRR applies
  on `table-map`;
- a suppress-policy and the two policies of an `advertise` only match: a set
  there changes nothing;
- `set src <address>` is new, and for a FIB policy only. A term that sets an
  IPv4 source is a term about IPv4 routes, as if it said `from family inet`
  (`policy.term_families()`): zebra cannot give an IPv6 route an IPv4 source.
  `test policy` says so for a prefix of the other family;
- `from protocol` is refused on an IGP's default, whose daemon chooses the
  routes it looks at;
- `summary-only` beside a `suppress-policy` is refused: FRR 10.7.1 refuses
  the pair, "can't be used at the same time".

**What FRR 10.7.1 does not have, measured with `vtysh` before this was
written:** `aggregate-address ... attribute-map` (the aggregate's attributes
are its `route-map`), `distribute-list route-map ... in` in OSPF and IS-IS,
and `table-map` in OSPF. So the policy on what an IGP installs is its FIB
policy, `fib-policy ospf|isis`, applied by zebra, and not a filter inside the
IGP: ospfd and isisd keep the route, and it is not installed.
`ip protocol connected` is refused too, so a FIB policy is per BGP, OSPF,
IS-IS or static. Static routes already took `tag`; `from tag` matches it.

**bgpd warns about a map the same commit defines.** frr-reload hands bgpd a
neighbor's `default-originate route-map` and `advertise-map` before the
route-maps of the same text, and bgpd prints "The route-map ... does not
exist." The maps were in FRR's running configuration straight after, and the
default route and the conditional advertisement followed them, so the commit
drops that warning for a `PO-` map it defined (`compiled_map_warning()`), and
still prints it for any other.

#### Between VRFs (#537)

A VRF imports the BGP routes of another VRF, or of the default table,
through a policy. It is typed inside a BGP address family, `address-family
ipv4|ipv6 unicast` under `router bgp <asn> vrf <vrf>` - or under `router bgp
<asn>`, which is the default table importing a VRF:

| Typed | FRR holds | Default |
|---|---|---|
| `vrf-import <vrf>\|default policy <p>` | `import vrf <vrf>\|default` and `import vrf route-map PO-<p>-BGP-VRFIMPORT` | reject |
| `vrf-import <vrf>\|default` | `import vrf <vrf>\|default` | everything |

**One policy per address family.** FRR 10.7.1 holds one `import vrf
route-map` per address family and applies it to every VRF the family
imports, so the policy is the family's, not the import's: a second policy in
the same family is refused, and so is an import without a policy in a family
that has one - it would go through the policy all the same, which the
statement would not say. `no vrf-import <vrf>` drops the import, and the
policy with the last import of the family; an import the family does not
have is refused, "nothing removed", rather than staged as a `no` FRR would
keep nothing of and the commit would report as dropped. The VRF a route came from is the
new condition `from source-vrf <vrf>|default` (FRR's `match source-vrf`),
ORed with itself like `from neighbor`, and refused anywhere but a
`vrf-import`. A route no term decided is not imported - Junos's vrf-import
default - so the policy says what leaks.

At a leak a policy sets `local-preference`, `community`, `large-community`,
`med`, `metric`, `origin` and `weight`. It does not set `next-hop`, which is
the exporting VRF's and is what carries the traffic there, nor
`extended-community`, the route targets FRR's leak is made of. `from
neighbor` is refused: a leaked route comes from a VRF.

**No RD or route target to configure.** FRR's `import vrf` derives both
for the leak itself (`Imported from 10.30.0.1:2:203.0.113.0/24`, the
exporting VRF's router ID and an index), and nothing else on the box uses
L3VPN. Exposing them would be an L3VPN feature with one use.

**Measured with `vtysh -C -f`** in the product's FRR image
(`prisma-frr:0.148.9`, FRR 10.7.1) before the grammar was written: `import
vrf <name>`, `import vrf default` inside a VRF, `import vrf <name>` in the
default instance, `import vrf route-map`, all in IPv4 and IPv6 unicast, and
`match source-vrf` - each returned 0.

**Refused, at the prompt and at commit.** No route leaks into or out of a
VRF of the box's own: `prisma-bp` (the containers' backplane, #447) and every
name under `prisma-`. That is `leak_error()`, at the prompt, for `vrf-import`
and for FRR's own `import vrf` typed by hand; and `leak_findings()` at
commit, for a file that reached it another way, refused when the change
brings it. A VRF importing itself is refused too.

**The Linux VRF is `vrf <name> table <id>`.** FRR's BGP in a VRF needs a
Linux VRF device of that name, on the table number of the VPP table -
linux-nl syncs kernel table N into VPP table N. When phase C shipped the VTY
made none, and `lab/policy-c.sh` made `red` and `svc` by hand; since #540 it
commits `vrf red table 10` and `vrf svc table 30` and the box makes them and
puts the LCP host interfaces in them ("A VRF's Linux device").

**A connected route leaked reaches VPP through prisma-routing-leaks
(#541).** FRR leaks a route whose next hop is the other VRF itself - a
connected or a `redistribute connected` route - into the kernel as `dev
<vrf>`, the VRF device. linux-nl has no VPP interface for a VRF device and
copies nothing for it: until 0.148.14 VPP's table never got the route, and
the echo reply to the customer's connected address was dropped in the
importing table. A leaked route with a next hop, which is every BGP route
learned from a neighbour, reaches VPP the usual way.

`appliance/prisma-routing-leaks`, a host daemon
(`prisma-routing-leaks.service`), does in VPP what the kernel does with
such a route: for each `dev <vrf>` route in a tenant VRF's table or the main
table, a route in the matching VPP table whose path is a lookup in the other
VRF's table -

    ip route add 10.10.0.0/24 table 30 via ip4-lookup-in-table 10

and VPP resolves the rest in table 10 as for a packet that arrived there.
It is not a step of the commit, because the route exists only once bgpd has
leaked it, which is after the commit and again whenever an address, a
neighbour or the dataplane comes and goes. It reads the kernel's tables on
every route or link change netlink reports and every 5 seconds, and makes
VPP agree: a route the kernel lost is removed, one VPP lost (a dataplane
restart) is put back at the next tick. It removes only routes it added -
they are listed in `/run/prisma-routing/leaks` - and leaves `prisma-*` VRFs
alone. Each change is one journal line in VRF names:

    prisma-routing-leaks: 10.10.0.0/24 in svc, through red (VPP table 30, a lookup in table 10): installed

Not copied: an ECMP route with one path through a VRF among real ones (a
lookup is not one path among others), IPv6 link-local and multicast
prefixes, and the kernel's own routes. `lab/policy-c.sh` measures it: a
ping from svc and from the upstream to red's connected subnet, 100% loss
without the daemon and 0% with it; an import withdrawn removes the route
from that table only; a route deleted from VPP by hand is back within a
tick; after the boot's `--load` it is back with the VRFs.

### What FRR is given

**Compiled, not interpreted.** `src/prismash/policy.py` is a pure compiler
from the flat model lines to FRR:
- one route-map per use, `PO-<policy>-IN|OUT` or `PO-<policy>-OSPF|ISIS-<FROM>`,
  with clause seq term x 10, and the use's default as a last clause at 65535;
- a term that matches prefixes of both families is split into one clause per
  family, because FRR ANDs `match ip` with `match ipv6` in a single clause;
- the prefix conditions of a term are one generated prefix-list per family.
  `from family` keeps only that family's list, or with no prefix condition
  matches every prefix of it (`0.0.0.0/0 le 32`, `::/0 le 128`);
- FRR takes one `match peer`, `match origin`, `match local-preference`,
  `match ... next-hop` and `match rpki` per clause, so a term ORing several
  of them is one clause per combination. More than 10 would run into the next
  term's numbers, and the commit refuses it;
- a chain is one map, named for its policies, `PO-A+B-IN`. Policy k's clauses
  start at k x 1000. `then next policy` is `on-match goto` the next policy's
  first clause, or the use's default at 65535 for the last one. A
  `default-action` is a clause at the end of its policy's block, 65534 when
  the policy is alone;
- `from policy X` is `call PO-X-SUB-IN` (or `-OUT`, or the IGP's), a map of X
  alone with its own default. The semantics are FRR's, measured in the lab:
  X's reject rejects the route, X's accept goes on into the calling term. A
  term calls one policy, and a policy that reaches itself is refused;
- `from policy X` on a `then reject` term (#542) rejects exactly the routes
  X accepts - and the term's other conditions match - and lets the rest go
  on to the next term. **0.148.9 to 0.148.12 compiled it wrong**: the term
  was a deny clause, FRR runs `call` only on a permit clause, so X was never
  asked and the term rejected every route its other conditions matched.
  It is now a permit clause carrying `call PO-X-NOT-IN` and `on-match next`,
  no sets: X inverted, its clauses numbered as its own, an accept term a
  deny clause, a reject term a permit clause that ends the map, its
  `default-action` and the use's default reversed, and a term that decides
  nothing kept as it was, sets and `on-match` included. What X's sets did
  stays on a route X rejects, which goes on with them;
- what `call` does, measured on FRR 10.7.1 before #542 chose the above: in
  a matched permit clause the clause's sets run first and then the called
  map, which sees them (a community the clause adds is one the called map
  can match, and a value both set is the called map's); the called map's
  deny denies the route and nothing after it runs, `on-match next` included;
  its permit goes on to the clause's `on-match`; a called map no clause of
  matches denies; a deny clause calls nothing. So a call has one terminal
  branch, its deny, and a map called inverted can hold a `from policy` only
  on an accept term - its own call inverted in turn, the inner policy's
  accept being the outer one's. A reject term whose policy has a reject,
  next term or next policy term with `from policy` would need a call whose
  deny goes on, and is refused at commit, naming that term;
- the compiler's names are built from the operator's, and a name may hold
  `-`: a policy literally named `X-SUB` or `X-NOT` compiles its own map to
  the name of X's called or inverted map, a term `1-Ta` of `X` its list to
  the name of term `a` of `X-T1` (`PO-X-T1-Ta-4`), a community `Tx-C` that
  a `set community delete` names its list to the name of policy `C` term
  `x`'s. FRR holds one object per name, so the two would be merged or one
  would replace the other, and the routing would be wrong with nothing said.
  The commit refuses it (#543), naming both and the FRR name:
  `policy-statement <p>: <one> and <other> compile to the same FRR <kind>
  <name>; FRR keeps one object per name, so rename one of them`. Each owner is
  found by compiling it as the commit does, so only a configuration whose
  names actually meet is refused, and every other compiles as before;
- `next-hop discard` is `set ip next-hop 192.0.2.1` and `set ipv6 next-hop
  global 100::1`, with `ip route 192.0.2.1/32 blackhole tag 4294967294` and
  its IPv6 twin emitted beside the maps. FRR 10.7.1 refuses `set ip next-hop
  blackhole` outright, so the discard is an address that resolves to a
  blackhole. The tag is how the box knows those two routes are the
  compiler's. On a single-hop eBGP neighbor FRR will not resolve that next
  hop recursively - measured, the route stayed in zebra as `192.0.2.1
  inactive` and its traffic followed the next less specific route - unless
  the neighbor has `disable-connected-check`, so the commit refuses an import
  that reaches a discard on such a neighbor without it, and names the
  statement;
- `next-hop self` and `peer-address` are both FRR's `set ip next-hop
  peer-address`, which means this box outbound and the neighbor inbound.
  `self` is refused on an import and `peer-address` on an export, at the
  neighbor;
- `as-path remove-private` is `set as-path exclude as-path-access-list
  PO-PRIVATE-AS`, a list of RFC 6996's private ranges. FRR applies it to each
  ASN, wherever it stands: a peer's own private AS goes with the rest;
- `extended-community add` is FRR's plain `set extcommunity rt|soo`, which
  merges into what the route carries. FRR takes no `additive` there: vtysh's
  check passed the word as one more value, bgpd refused the line, and the
  clause ran with no set at all. `set` clears first, with `set extcommunity
  none`. FRR has no list delete for extended communities, so neither has
  this;
- `metric-type` is emitted only into OSPF; elsewhere it is refused where the
  policy is applied. `validation-state unknown` is FRR's `notfound`, and the
  commit warns when no RPKI cache is configured, because then every route is
  notfound.

Its output for a policy using every one of these was fed to `vtysh -C -f` in
the product's FRR image (`prisma-frr:0.148.6`, FRR 10.7.1). It returned 0, and
the same file with one bad line appended returned 2, naming it. What
compiled before #535 compiles byte for byte as before:
`test/policy-golden-0.148.6.txt` is 0.148.6's output for the suite's
fixtures, and `test/test_prismash_policy.py` compares against it.

**The source lives beside the configuration.** FRR hands back only the
compiled text, so `running_config()` strips every `PO-` object, and the two
tagged discard routes, from FRR's running configuration and reads the policy
from `/etc/prisma-routing/policy-options`.
That file is written by rename after FRR took the compiled text. `frr_lines()`
is the one place the compiled text and the routing are joined, and a reload,
a check and a commit check all go through it. The `PO-` namespace is the
compiler's, so a route-map or list typed by hand with that name is refused at
the prompt.

### What it did, and what it would do (#538)

FRR keeps no record of which clause decided a route. What it keeps is how
many routes each clause matched, per daemon, and the routes themselves
after the policy. So the box answers the two questions an operator has of a
policy - what did it do, and what would it do - from those, and says which
answer is FRR's and which is the box's own simulation.

**`show policy`** lists each policy-statement, its terms, and where the
running routing applies it (`policy_applications()`, read off the compiled
route-maps FRR holds). In configuration mode it reads the candidate. It says
`default-action`, and where a chain is applied, under each of its policies.

**`show policy <name>`** adds the policy in full, as it is typed, and its
**hits**: at each place it is applied, how many routes each term matched.
They are FRR's route-map counters (`show route-map json`), read in the
daemon that runs that use - bgpd, ospfd, isisd or zebra, the table above -
and mapped back from clause to term by the compiler's own numbering
(`policy.clause_owner()`): a term at position n of policy k in a chain is
k x 1000 + n x 10, its split clauses are summed, a policy's `default-action`
and the use's default are rows of their own. A map a `from policy` term
calls is a section of its own, named for the use, and the inverted map a
reject term calls (#542) one more, `called inverted`: its rows are the
called policy's terms, so the accept term's hits there are the routes the
reject term rejected. The reject term's own row counts every route its
other conditions matched, the ones the call then let go on included -
measured, `invoked` moves when the clause matches, before its call decides.
Measured on FRR 10.7.1
before this was written: a clause's `invoked` counts the routes it
**matched**, not the ones it was asked about - five static routes
redistributed through four clauses left the first at 1. A route evaluated
again - a soft reset, an update - counts again, so a hit is a match, not a
route. One route-map serves every place it is applied, and they share its
counts: two neighbors importing the same policy are one count. A daemon that
reports no such map is said - `no counter` - rather than shown as 0, and so
is a term that compiled to no clause at a use (a protocol it does not
name), `-`.

```
prisma> show policy UP
policy-statement UP
  terms: 3
  term cust
   from prefix-list CUST
   from community CUSTC
   set local-preference 200
   set community add MINE
   then accept
   exit
  term black
   from community BLACK
   then reject
   exit
  term bogon
   from route-filter 10.0.0.0/8 orlonger
   then reject
   exit
  applied: neighbor 10.0.0.2 import [ UP TAIL ]
  hits, the routes each term matched, by FRR's counters:
    neighbor 10.0.0.2 import
      bgpd, route-map PO-UP+TAIL-IN
              1  UP term cust
              1  UP term black
              1  UP term bogon
              1  TAIL term t
              1  no term decided: the use's default, accept
  a hit is a clause that matched a route, each time the daemon ran the map: a
  route evaluated again - a soft reset, a change - counts again. One route-map
  serves every place it is applied, and they share its counts.
```

**`test policy <policy> <prefix>`** walks a route to that prefix through the
terms (`policy.evaluate()`), from the prefix alone: a prefix list matches
exactly, as FRR's `permit <network>` does, and a route-filter as its kind
says. A condition the prefix cannot answer - community, AS path, protocol,
tag, metric and every phase A condition but the family - is reported as
deciding only if the route carries it, and the walk goes on, so both
outcomes are on the screen. When no term decides, every use's default is
said, because this form is asked before any use. `from family` is answered
from the prefix, and the walk ends at `then next policy`.

**`test policy <policy> route <prefix> [<attribute> <value>]... [at <use>]`**
simulates the map the policy - one, or a chain, `A+B` - compiles to at a
use, with a route described: `neighbor`, `community`, `large-community`,
`extended-community`, `as-path`, `origin`, `local-preference`, `med`,
`tag`, `next-hop`, `validation-state`, `source-vrf` and `weight`, lists
comma-separated (`community 65001:10,65001:20`, `as-path 65001,64512`). A
list not given is none; a value not given is not known. `at` takes
`import` (the default), `export`, `default-originate`, `network`,
`aggregate`, `suppress`, `advertise`, `condition`, `table`, `vrf-import`,
`ospf-default`, `isis-default`, `ospf <protocol>`, `isis <protocol>` and
`fib <protocol>`. `policy.simulate()` walks the clauses as FRR runs them -
every phase A to C condition and action, a chain's next policy, a policy's
`default-action`, `from policy` as FRR's `call` (on an accept, next term
or next policy term its reject rejects; on a reject term what it accepts is
rejected and what it rejects goes on, with its sets - #542; the term's own
sets before the call, as FRR runs them), `from
protocol` answered by the use, the use's own default - and prints the term
that decided, the route after its sets, the sets that change nothing at
that use, and what the box refuses about the policy there.

**What cannot be simulated is said, not guessed.** A condition on what the
route does not say makes its term `unknown`: the walk goes on as if it did
not match, and the answer says it assumed so. RPKI is the one that cannot
be described away: with no cache in sync FRR's `match rpki` matches **no**
state - measured with bgpd's RPKI module loaded and no cache, a `match rpki
notfound` clause matched nothing - and FRR's JSON then carries no state for
the path, so a route read off the box has the state `none`, which no
`from validation-state` matches, as in FRR.

```
prisma> test policy UP+TAIL route 203.0.113.0/24 neighbor 10.0.0.2 community 65001:10 as-path 65001
at import: UP+TAIL
  bgpd, route-map PO-UP+TAIL-IN
  the route: as described: a list not given is none, a value not given is not
  known
    prefix 203.0.113.0/24
    neighbor 10.0.0.2
    community 65001:10
    large-community (none)
    extended-community (none)
    as-path 65001
  UP term cust: match
      then accept
result: accept, by UP term cust
  the route after the sets:
    prefix 203.0.113.0/24
    neighbor 10.0.0.2
    community 65001:10 65000:538
    large-community (none)
    extended-community (none)
    as-path 65001
    local-preference 200
```

**`test policy <policy> rib <prefix> [vrf <name>] [neighbor <address>] [at
<use>]`** simulates the same with the route the box holds
(`Shell.rib_route()`): zebra's route of the use's protocol for an IGP export
and a FIB policy, BGP's best path for the rest, the path from `neighbor` at
an import, and going to `neighbor` at an export. At a `vrf-import`, `vrf`
is the VRF the route comes from. **What FRR shows is after the policy**,
and that is said where it matters: a path in the BGP table carries its
import's sets, and `received-routes` - kept only with
`soft-reconfiguration inbound` - has the path as it came but no
communities, while its `detail` form shows the attributes after the import
again (all three measured on FRR 10.7.1). So at an import, an attribute the
applied import may set is taken from `received-routes` where that has it;
communities the import only adds are the table's less those, taken as not
carried before; and the rest is not known. A route the import rejected is
read from `received-routes`, or, without soft reconfiguration, not at all,
which the refusal says.

**`show policy route <prefix> [vrf <name>]`** answers which policy decided a
route the box holds: each place the running routing applies a policy that
the route passed, the term that decided there - simulated, from the route
as `rib` reads it, and said so - and beside it what FRR shows of the
outcome: the path from the neighbor in the BGP table (accepted) or only in
`received-routes` (rejected), what was advertised to a neighbor, whether
zebra holds it from BGP after the table policy, whether zebra installed it,
whether ospfd originates it as an external LSA, whether BGP originates a
`network`, the VRF a leaked path came from. Where the simulation and FRR
differ, the line says so, and when the simulation assumed something, that
FRR's is what happened. A default origination, a conditional advertisement
and a suppression are not about one route, and are said as such; their
counters say what they matched.

```
prisma> show policy route 203.0.113.0/24
route 203.0.113.0/24
  neighbor 10.0.0.2 import: UP+TAIL
    simulated: accept, by UP term cust
    FRR: the path from 10.0.0.2 is in the BGP table: accepted
  table-policy: TBL
    simulated: accept, by no term: the default of the use
    FRR: zebra holds it from BGP
  fib-policy bgp: FIB
    simulated: accept, by term c
    FRR: zebra installed it
  ospf export, from bgp: OEXP
    simulated: accept, by term c
    FRR: ospfd originates it, as external
  neighbor 10.2.0.2 export: DN
    simulated: accept, by term mine
    FRR: advertised to 10.2.0.2
```

A path the neighbor sent that carries this box's own AS is dropped by BGP's
loop check before any policy sees it, and `received-routes` still holds it -
measured, the upstream sent the box's own `network` back. That is said as
BGP's, not as the policy's reject.

**The API** (#532) answers the same, from the same code
(`Shell.policies_data()`, `policy_counters_data()`, `test_policy_data()`):
`ListPolicies`, `GetPolicyCounters` and `TestPolicy` in
`OperationalService`, described in `docs/api.md`.

### Measured

**Measured in `lab/policy.sh`**, on two sessions to one peer with a third AS
behind it:
- `then reject` removed the other AS's prefix from that session;
- the default kept everything else;
- `set local-preference 200` made the second link best, and the VPP FIB
  forwarded through it alone;
- the export's `as-path-prepend 65000 65000` and `community add` reached the
  peer, beside the other session's plain `65000`.

MODE=off, which commits without the `import`/`export` lines, turns 6 checks
red.

**Measured in `lab/policy-a.sh`** (#535), on the same topology, with the peer
marking what it sends and a `stayrtr` cache on the box:
- RTBH: a /32 carrying 65535:666 took the next hop 192.0.2.1, the VPP FIB
  holds the /32 itself as a drop, and five pings sent to it through the box
  never left it - with a default route pointing back out, so a /32 that had
  not become a drop would have been forwarded. Without
  `disable-connected-check` on the session the commit refused, naming it;
- `validation-state invalid` rejected the prefix its ROA gives to another
  AS, and the valid one stayed;
- each new `from` selected its route, and each `set` was read back in the
  box's BGP table or the neighbor's: large communities added and deleted,
  extended communities added and set, origin, MED +10, weight, `last-as`,
  `remove-private`, `peer-address` over a third-party next hop, `local-
  preference +50` on one neighbor only;
- the chain: the first policy set a local preference and passed the route
  on, and the second decided on it; the second policy's `default-action
  reject` removed what neither took;
- `from policy`: the subroutine's accept went on into the term, its reject
  removed the route;
- `from policy` on a reject term (#542, in lab/policy-d.sh): of the routes
  that reached UP's term gate, bgpd removed the one GATE accepts and kept
  the others - 198.51.100.0/24 went on to TAIL, 100.64.30.0/24 to the
  chain's default with the MED 31 GATE set on it - `test policy` and `show
  policy route` saying the same; against 0.148.12's compiler the same lab
  lost 198.51.100.0/24, 100.64.10.0/24 and 100.64.30.0/24 there;
- `metric-type 1` in the box's own external LSA;
- `next-hop self` on an import and `metric-type` on a BGP export were refused
  at the neighbor.

MODE=off, which commits the same policies without the `import`/`export`
lines, turns 27 checks red. `from family inet6` is measured in the unit suite
only: the lab's sessions are IPv4.

Measured in `lab/policy-igp.sh`: a policy accepting one of two static routes,
from protocol static, with `set metric 77`, put that route in the OSPF
neighbour's table at cost 77 and not the other. With FRR's plain
`redistribute static` instead, both arrived at the default metric (the off
run).

**Measured in `lab/policy-b.sh`**, one link to an upstream with BGP, OSPF and
IS-IS over it. Each daemon was asked whether it held what it was given
(#539), and each held it. Then:
- the default route reached the upstream while 10.9.0.0/16 was in the box's
  table, and was withdrawn about four seconds after the upstream withdrew it;
- the `network`'s policy put MED 44 and its community on the upstream's copy;
- the aggregate carried its policy's community, the more specific route the
  suppress-policy accepted was held back, and the other was sent;
- `advertise ... non-exist` held 10.50.0.0/24 back while 10.9.0.0/16 was
  there and sent it once it was gone, with `bgp conditional-advertisement
  timer 5` on the box;
- the table policy kept one BGP route out of zebra and VPP while BGP still
  held it, and zebra had the other at metric 77;
- `fib-policy static` kept a static route out of VPP, and put `src 10.0.0.1`
  on another's kernel route; `fib-policy ospf` and `fib-policy isis` kept a
  route out of VPP that ospfd and isisd still had;
- a static route tagged 60 was matched by `from tag 60` and exported into
  OSPF with metric 66;
- OSPF's `default-information originate policy` (no `always`) originated a
  default while the tagged route was there, on a box with no default route,
  and flushed it when the route was removed. ospfd evaluates the policy
  against the routes it redistributes, and the tagged route was also
  exported into OSPF; a condition on a route ospfd does not redistribute was
  not measured;
- IS-IS's `default-information originate ... always policy` is applied to the
  default route itself: accepted with `set metric 50`, the upstream had it at
  60 (50 and the link's 10); rejected, it was withdrawn.

MODE=off, which commits the same policies without the attach statements,
turns 34 checks red. What phase A compiled compiles byte for byte as before:
`test/policy-golden-0.148.9.txt` is 0.148.9's output for phase A's fixture.

**Measured in `lab/policy-c.sh`**, three tables - the default one to an
upstream, `red` with a customer's router, `svc` with a shared-services
router - each a VPP table and a Linux VRF of the same number. `red` imports
`svc` and the default table through one policy, LEAK; `svc` and the default
table import `red` without one. bgpd was asked whether it held each
statement (#539), and held it. Then:
- the service, 203.0.113.0/24, was in red's BGP `Imported from` svc, with
  the policy's local preference 200 and community, in zebra's red table, in
  the kernel's, and in VPP's table 10 forwarding out of svc's interface;
- svc's second prefix, 192.0.2.0/24, which no term takes, was in none of
  them;
- the default table's default route was in red's BGP, zebra and VPP's table
  10 forwarding out of the upstream's interface, and the upstream's other
  prefix stayed out;
- a ping from the customer's LAN reached the service and came back, and
  another followed the leaked default to the upstream; one to the rejected
  prefix did not;
- `no vrf-import default` took the default route out of red's BGP, zebra and
  VPP's table 10, and the service stayed;
- `show policy` says `applied: vrf-import`, and `test policy` says the
  default of a leak.

MODE=off, which commits the same policies without the `vrf-import`
statements, turns 25 of its 41 checks red. What phase B compiled compiles
byte for byte as before: `test/policy-golden-0.148.10.txt` is 0.148.10's
output for phase B's fixture, and 0.148.9's and 0.148.6's files are
compared as well.
IPv6's import is held by bgpd and not measured in a forwarding plane: the
lab's tables are IPv4.

**Measured in `lab/policy-d.sh`** (#538), the box between an upstream that
marks what it sends and a downstream, with the policies on a neighbor's
import as a chain, an export, the table policy, a FIB policy, an export
into OSPF and a `network`. FRR's daemons are the oracle:
- every term of every policy there counted the routes it took, in the
  daemon that runs it - bgpd for the chain's terms, its default, the
  export's four terms, the table policy and the network; zebra for the FIB
  policy; ospfd for the export into OSPF, from BGP and from static;
- a route the upstream sent later moved its term's counter;
- `test policy ... route`, with each route as the upstream sends it, decided
  as bgpd did: the term, and the local preference bgpd holds (200 by UP's
  term, 150 by TAIL's in the chain), and the rejections;
- `test policy ... rib` read the import's path back to before its sets, and
  decided it by the same term; a rejected route from soft
  reconfiguration's copy; the export by DN's term, with the AS path the
  downstream received behind the box's AS; the table policy's metric, which
  zebra holds; the OSPF export's metric, which ospfd originates;
- `show policy route` named the deciding term at each place, beside bgpd's,
  zebra's and ospfd's outcome, and never disagreed with them.

MODE=off, which commits the same policies without attaching any, turns
35 of its 46 checks red. The which-decided answer for IS-IS's export, a
default origination, a conditional advertisement and a suppression is not
per route, and is not asserted.

## A route-map referenced and not defined

```
error: no route-map called 'RM-IN' is defined, and FRR denies everything this
    statement governs until one is; define it, or write 'route-map RM-IN
    permit 10' to let everything through
    neighbor 10.0.0.2 route-map RM-IN in
```

That is what the box prints, not a reflowing of it. Four rows, the widest 77
columns, inside the 79 a serial console leaves usable: the reason first because
it is the verdict, and the statement last on a row of its own so an operator can
grep `show configuration` for it and type it back. The width section at the end
of this page is where that shape comes from.

Until #319 this paragraph said the opposite - that `err()` wraps nothing and the
box prints one line of 221 columns, with a pointer to the width section for why
it had been left alone. The commit that made the change above rewrote that
section and left this sentence describing what it had just stopped doing.

**REFUSED.** The commit does not happen and the statement never reaches FRR
([#145](https://github.com/andrediashexa/hexarouting/issues/145)).

FRR takes the statement. It prints `The route-map 'RM-IN' does not exist.`,
stores it, exits 0 - and then denies everything the statement governs. The
session comes up, carries no routes, and nothing on the box says why.

### What FRR actually does, measured

Two speakers over a veth pair on FRR 10.7.1, the peer offering
`203.0.113.0/24` and `198.51.100.0/24`, asserted on the receiving side's
table:

| configured | what the receiving side holds |
|---|---|
| no route-map at all | both prefixes |
| `neighbor 10.9.0.2 route-map RM-MISSING in` | **zero**, session Established |
| `route-map RM-MISSING permit 10` added | both, with nothing retyped |
| `neighbor 10.9.0.1 route-map OUT-MISSING out` | the other end holds zero |
| `redistribute kernel route-map RM-NOPE` | originates nothing |
| the same with the map defined | `*u 203.0.113.0/24` |
| `network 203.0.113.0/24 route-map RM-NONE` | originates nothing |
| the same with the map defined | `*u 203.0.113.0/24` |

Those three shapes - `neighbor ... route-map ... in|out`, `redistribute ...
route-map`, `network ... route-map` - are what `ROUTE_MAP_FATAL` names, and
they are the only ones refused.

### Why this is refused when an undefined community list is not

`undefined_policy_lists()` reports a `match community CM-X` against a list
nothing defines and does **not** refuse it, because FRR binds the list when it
arrives and building a policy in two commits therefore works
([#208](https://github.com/andrediashexa/hexarouting/issues/208)). An
undefined route-map is not that case: for the whole window between the two
commits the session carries nothing, and there is no order of typing in which
that is what the operator meant.

The second reason is local to this box. FRR's warning goes to the vtysh
session; this VTY hands whole configurations to `frr-reload.py`, and
`Frr._summarise()` runs only when the reload **fails**. FRR exits 0 over an
undefined route-map, so nothing on this box ever looks at that output, and the
warning is not merely easy to miss - it is never read. (`_summarise()` keeps
lines carrying `Exiting:`, `ERROR`, `% `, `Failed` or `Exception:`, and falls
back to everything the daemon said when the only match is the
`% Configuration failed.` footer, which a reason-less footer had made it print
twice.)

### Refused only when this change is what causes it

The same guard the SSH lockout checks use, and here it is what keeps a box
bootable: `--load` runs this check at boot and refuses the file **whole** if
it fails, so a box whose saved configuration already carries the reference
would come up with nothing on it at all. That is a worse outcome than the
fault being refused, and it is the same trap the stale `tap<n>` stanza in
`Shell.load()` exists for. A box already in that state is warned and can be
worked on; a commit that introduces the reference is refused.

### What is reported and not refused

* **`call RM-MISSING`.** Measured, same pair: a `permit` clause carrying a
  call to a map nothing defines still advertises the prefix. FRR skips a call
  it cannot resolve and the clause continues, so the statement is dead rather
  than deadly.
* **Every other place a map can be named** - `table-map`,
  `default-originate route-map`, `advertise-map` and the rest of the
  conditional-advertisement family, `ip protocol X route-map Y`. What each
  costs there was not measured, and a refusal built on what somebody believes
  FRR does is how #208 was filed.
* **A route-map defined that nothing uses.** Dead configuration is untidy, not
  dangerous - and it is also exactly what an operator building a policy
  map-first has on the box between two commits.

`bgp route-map delay-timer 10` names no route-map, and neither does a
`description` an operator writes a sentence in. Read as references, the first
would refuse a commit over a timer and the second over a comment.

## A policy that withdraws the prefix carrying this session

```
error: 203.0.115.0/24: no neighbour would be sent it after this change, and it covers 203.0.115.9 - the address this session arrived on
    the outbound policy denies it to every neighbour that has one, so nothing would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

Both long rows are printed whole - `err` wraps nothing, and the advice is
written to be read once - so on a console they run past 80 columns. The
screen is quoted as the box prints it, not folded to fit this page.

The SSH lockout check refuses a configuration nobody could log in with
([#35](https://github.com/andrediashexa/hexarouting/issues/35)). This is the
same failure one layer down: an operator on the other side of the country
applies an outbound policy that stops advertising the prefix their own session
runs over, the session drops mid-commit, and if the commit was not confirmed
the rollback timer is the only way back.

**Gated, not refused**, which is the shape
[#23](https://github.com/andrediashexa/hexarouting/issues/23) established for
a change that re-maps subscribers. Withdrawing a prefix on purpose is an
ordinary thing to do - a maintenance drain, a customer leaving - and the box
cannot tell that apart from the mistake. So it asks for the commit by name:

```
commit cutoff
```

and applies it **as `commit confirmed 10` whether or not that was asked for**,
the way a change to SSH or to accounts already is. The word acknowledges the
consequence; it does not provide a way back, and the rollback timer has to be
armed before the session it protects goes away.

### Where the address comes from

`SSH_CONNECTION`, which sshd sets for the session's own process as
`<client> <client port> <server> <server port>`. The **server** half is the
one that matters: reachability of the client's address is the client network's
business, and reachability of the address the session terminates on is what
this box advertises and what an outbound policy can take away.

On a serial console there is no such variable, and the check cannot be made.
That is said rather than skipped - a check that quietly does not run is one the
operator believes ran and passed:

```
note: this change alters what this box advertises
    the prefix carrying this session was not checked
    this session did not arrive over SSH, so there is no address to check it
    against. A serial console cannot be cut off by a withdrawal; a session
    reaching this box through another one can
```

The note is printed only when the change moves something in
`advertisement_fingerprint()` - what this box originates, and the outbound
policy of every neighbour. On every commit it would be an alarm nobody reads.

### What it can follow, and what silences it

Measured on FRR 10.7.1 with two speakers, this box originating
`203.0.113.0/24` and `198.18.0.0/24`, asserted on the **peer's** table:

| configured | what the peer holds |
|---|---|
| no policy | both |
| `route-map OUT permit 10` matching a list holding only `198.18.0.0/24` | `198.18.0.0/24` only |
| `route-map OUT deny 5` matching a list holding `203.0.113.0/24` | the same |
| `neighbor prefix-list PL-OUT out`, `deny 203.0.113.0/24` then a permit | the same |
| the policy removed | both again |

So the **implicit deny at the end of a route-map** withdraws a prefix as
surely as a deny clause naming it, and that is the case an operator does not
see by reading their own policy back. `route_map_verdict()` and
`prefix_list_verdict()` follow both, and refuse to answer for anything else:

* a `match` on a community, an AS-path, a metric - decided by the route's
  attributes and not by its prefix;
* a clause carrying `call`, `on-match` or `continue` - flow this does not
  follow;
* a `distribute-list` or a `filter-list` on the neighbour;
* an origination `bgp_originations()` is blind to - an `aggregate-address`, a
  `network` through a route-map, a `redistribute connected`.

Any one of those on any neighbour that could carry the prefix and **the whole
finding is withdrawn**. The gate fires only when every neighbour that has a
policy denies it and no neighbour is unreadable, because a gate that fires on
a working configuration is one the operator learns to type past - and then
types past on the day it was right.

It is silent, too, on a box that does not originate a covering prefix today:
that is the ordinary CGNAT behind an edge router, whose announcement is not in
this box's configuration at all.

**A neighbour that is configured and has never come up counts as a carrier.**
This reads the configuration, not the session table. The limit is real and it
was found by the lab rather than reasoned about: a third neighbour sitting
Idle in a peer group was enough to silence the finding on a box whose two live
sessions had both been denied the prefix. The alternative is worse - a gate
that depends on whether a session happens to be established at that instant is
a gate that fires or does not fire for the same change, and nobody trusts it.
An operator draining a prefix everywhere applies the policy everywhere,
peer groups included, which is what the lab now does.


## An eBGP neighbour with no maximum-prefix

```
warning: this eBGP session has no 'maximum-prefix': a peer that leaks a full
    table fills this box and nothing here stops it. 'neighbor 10.0.0.2
    maximum-prefix 10000' tears the session down instead of the box
    neighbor 10.0.0.2 remote-as 65001
```

A peer that leaks a full table into a box sized for a few thousand routes takes
it down, and BGP stops nothing by default: FRR accepts every prefix the
neighbour sends until memory runs out. `maximum-prefix` is the only statement
that tears the session down instead, and a box that does not carry one has no
defence written anywhere.

**A warning and never a refusal.** A route server, a customer whose table is
known small and a lab peer all run without a limit on purpose. Refusing them
would be the shape #208 named, and the operator who learns to work around one
check works around the next.

### It speaks once

The subtraction `route_map_reference_findings` already uses, for a different
reason. There the reason is that `--load` runs the same check at boot and
refusing the file whole would leave the box with nothing on it. Here the reason
is volume: a box with three deliberately unlimited upstreams would otherwise
carry three warnings on every commit it ever takes, and an alarm that is always
on is one nobody reads. So the warning is printed for the neighbours **this
change** brings into that state, and a commit that touches something else is
silent about sessions that were already running without a limit.

### What it will not decide

Every one of these is a configuration somebody has, and a warning printed over
a configuration this check misread is the same harm as a refusal, only quieter.

| Written | Said |
|---|---|
| `neighbor X remote-as <other AS>`, no limit | warned |
| `neighbor X remote-as external`, no limit | warned |
| `neighbor X interface remote-as external` | warned - the unnumbered form, read by keyword, because reading it positionally is what #208 refused a working commit over |
| `neighbor X remote-as <this stanza's AS>` | nothing: iBGP |
| `neighbor X remote-as internal` | nothing: iBGP |
| `neighbor X remote-as auto` | nothing: the AS it resolves to is not in the text |
| a neighbour with no `remote-as` anywhere | nothing: `bgp_errors` already refuses that session, and a second sentence about a limit on a session that will never open is noise on top of a refusal |
| `neighbor X maximum-prefix 10000` | nothing |
| the limit inside `address-family ipv4 unicast` | nothing: FRR takes it in both places and so does this |
| `neighbor UPSTREAM maximum-prefix 500000` on the group | nothing, for every member of it - the group is where an operator with six upstreams puts the limit exactly once |
| `neighbor X maximum-prefix-out 100` | warned: that statement limits what this box **sends**, so the word is matched whole |

**iBGP is out of scope by decision.** The peer on the other end is a box the
same operator runs, its table is the table this AS already decided to hold, and
a limit there fires on the network growing rather than on a leak.

**The local AS is the stanza's, not the file's.** `router bgp 65001 vrf blue`
carries its own, so the same neighbour AS is eBGP in one stanza and iBGP in
another; reading one AS for the whole file gets one of them wrong.

### One assertion that is defended twice, recorded as such

`neighbor` is an OSPF word as well as a BGP one - `neighbor 10.0.0.2
poll-interval 60` under `router ospf` - and the walk tracks the stanza for that
reason. Taking the `router bgp` guard **out** of the walk leaves the assertion
about it **green**, because `poll-interval` is neither a `remote-as` nor a
`peer-group` and the undecidable case is skipped anyway. The property is true
and worth stating; the guard that would make it true on its own is not what
pins it. Written down rather than passed over, because a mutation that produces
no red is the trap this project keeps rediscovering.

## Prefix-lists

```
prisma# [edit] ip ?
  prefix-list  a named list of prefixes, for matching in policy
prisma# [edit] ip prefix-list <TAB>
  PL-BOGONS    ip prefix-list
  PL-CLIENTES  ip prefix-list
  <prefix-list>
```

**The statements themselves are still passed through to FRR**, and that is a
decision rather than an omission. FRR stores them, the running configuration is
read back from FRR, and `rollback` already restores them - so a model here
would be a second copy of something that already works, and a second thing to
keep in step.

What was missing is the operator being able to find out what to type without
leaving for `vtysh`, which is the whole point of this VTY. Names complete from
**the same source `show running-config` answers from**, so completion cannot
offer a name the box does not have.

### What FRR already checks, measured rather than assumed

The plan for this work asserted that FRR does not validate `ge` and `le`. **It
does.** On FRR 10.7.1:

| Written | What FRR does |
|---|---|
| `permit 10.0.0.0/8 ge 24 le 16` | refused: `Make sure that mask length <= ge <= le` |
| `permit 10.0.0.0/8 le 33` | refused by the parser |
| `permit 2001:db8::/32 le 129` | refused by the parser |
| `permit 10.0.0.0/8 ge 8` | **accepted and stored** |

So half the checks planned here would have duplicated a refusal the dataplane
already makes, with this VTY's wording instead of FRR's - which is worse for
anybody searching the error text.

What FRR does not catch is `ge` equal to the prefix length: `10.0.0.0/8 ge 8`
is a no-op, either a typo for a longer `ge` or a line that could be deleted.
That is worth reporting and **not** worth refusing: it is valid, and refusing
what the dataplane accepts teaches operators to work around the VTY.

### One behaviour worth knowing before writing policy

In `vtysh`, **one bad statement discards the whole transaction**. A batch of
three prefix-lists where the second is invalid stores none of them, including
the valid third:

```
% Configuration failed.
commit failed ... reason: 'Invalid prefix range for 10.0.0.0/8: ...'
```

This VTY hands FRR a whole routing section through `frr-reload.py` rather than
through `vtysh -c`. **Measured since:** the same all-or-nothing applies, and it
costs more than the transaction. The refusal arrives through `mgmtd`, which
keeps the rejected entry in its candidate datastore and fails the *next*
configuration commit with the same message - naming a prefix-list that is in no
running configuration, on no disk, and in nothing the VTY sent. That is why the
VTY refuses a bad `ge`/`le` itself, before FRR sees it.

### A prefix-list as a CGNAT pool's side (#589)

A pool under `nat` > `cgnat` can take either side from an `ip prefix-list`:
`prefix-list-inside <list>` and `prefix-list-outside <list>`, one form per
side. It is the routing half's own list - one namespace, so an operator keeps
one kind - and three things are this VTY's on top of FRR's statement:

```
prisma# [edit] ip prefix-list CGN-IN seq 5 deny 100.64.1.0/24 description "management range"
prisma# [edit] ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
prisma# [edit] ip prefix-list CGN-IN insert seq 10 before seq 5
prisma# [edit] ip prefix-list CGN-IN resequence
```

* **An entry's `description "<text>"`.** FRR 10.7 has `ip prefix-list L
  description` for a whole list and nothing for an entry, so the text comes off
  the line before FRR is asked, and is kept in
  `/etc/prisma-routing/prefix-list-descriptions` by the entry's family, list
  and seq - the arrangement a static route's description has (#436). An entry
  typed with a description and no seq is given the seq FRR would give it.
* **`insert seq <n> before|after seq <m>`**, Junos's move: only entry `n`
  is renumbered, to a free seq between its new neighbours; with no room the
  whole list is renumbered by 10 in its new order, and the VTY says so.
* **`resequence`** renumbers the list by 10. Descriptions move with their
  entries in both.

**How a pool reads a list differs from how FRR does**, and it has to. FRR
matches a ROUTE: `permit 203.0.113.128/28` matches the /28 route and nothing
longer, so read that way the issue's own example - a /28 less one /32 - would
be a pool with no address in it. A pool reads the list as ADDRESSES: an entry
with neither `ge` nor `le` covers its whole prefix; with either, an address
counts as a /32 and the entry covers its prefix when 32 is in the window
(`le 32`, or `ge` alone, which runs to 32); an entry whose window leaves /32
out can match no address, and the commit refuses a pool using that list,
naming the entry. Decided with the operator on 2026-10-05. Where BGP or a
route-map uses the same list, FRR's route rule holds as before - only
`Config.resolve_pool_lists()` reads it as addresses.

First match wins in seq order. An inside source whose first match is a
`permit` is translated; a `deny` leaves untranslated, with its own address;
no match is not this pool's (another pool's, or the "no pool" drop). The
public addresses are the outside list's permits less its denies.

**What the dataplane is given** is the resolution, never the list: the pool's
inside and outside are the effective sets, CIDR-decomposed exactly as
`format_bpa_range_as_prefixes()` prints a merged range back, so a
deterministic mapping is computed over the permitted addresses alone and the
readback matches what was sent line for line. The inside denies go on a set of
their own - `bpa_pool_lists_set`, API 0.20.0 - which `bpa-in2out` consults
only for a source no pool claims; they are NOT in the inside, because a
bypass source inside a pool's inside holds a subscriber index of the formula,
and a deny must not. The outside's excluded addresses, the two names, and the
untranslated set are in `show bpa config` (read back as the pool's
statements and facts), in the dated trail, and in `show cgnat pool <name>`.

**A list change re-applies the pools using it.** The candidate's lists are
resolved at every check and apply (`_apply`), so a pool whose effective set
moved is in `pool_replace` like a typed prefix change - a deterministic pool
re-maps, and `commit remap` is asked for. `show configuration compare` renders
each list pool with what it resolves to under it, as `! <pool> translates
...` lines, because a list edit changes no line of the pool itself.

## A policy whose daemon is not running

`ip prefix-list`, `route-map`, `bgp as-path access-list` and the community
lists have **no `router` line**, so the daemon check keyed on one never looked
at them.

Measured on FRR 10.7.1 with only `staticd` running:

```
vtysh -c "configure terminal" -c "ip prefix-list A seq 10 permit 10.0.0.0/8"
  → no error
vtysh -c "show running-config" | grep prefix-list
  → nothing
```

Accepted and discarded, silently, depending on a daemon nobody was asked
about. With `mgmtd` and `zebra` up, the same statement is stored.

**A `router bgp` stanza that goes nowhere is noticed** - no session comes up.
**A prefix-list that goes nowhere is invisible** until traffic that should have
been filtered is not, or traffic that should have passed is dropped, and by
then nobody connects it to a commit that reported success days earlier.

`commit` now refuses, names the daemon and names the file to edit - because
the fix is `/etc/frr/daemons`, and a message that does not say so sends
somebody to read their own configuration for an error that is not in it.

The lab has both halves: the refusal with the daemon stopped, and an ordinary
policy commit that still works with it running. A check that refuses in both
cases is not a check, and one that refuses too much is worked around - and is
then wrong on the day it was right.

This is the same shape as
[#99](https://github.com/andrediashexa/hexarouting/issues/99), where `bgpd`,
`ospfd` and `isisd` shipped disabled and routing configuration for daemons
that were not running committed cleanly. That fix reported the daemons on an
installed box; this is the half that was left.

## What FRR keeps, and what `commit` can conclude from its absence

`commit` reads FRR's own running configuration back afterwards and refuses when
a statement this commit introduced is not in it. That is
[#197](https://github.com/andrediashexa/hexarouting/issues/197): `frr-reload`
exits 0 having dropped a statement, and without this the box says **commit
complete** over it. Every diagnosis an operator makes afterwards starts from
that sentence.

The check could not be written for a long time, and the reason was a measured
false positive rather than a missing idea: FRR leaves some statements out of
its own read-back, so refusing on "typed but not read back" would refuse
correct configurations. **The rule everybody assumed was behind that is
wrong**, and finding out is what made the check possible.

Measured on FRR 10.7.1, one statement at a time, each undone before the next:

| typed | read back |
|---|---|
| `timers throttle spf 0 50 5000` | **omitted** |
| `ip ospf hello-interval 10` | **omitted** |
| `ip ospf retransmit-interval 5` | **omitted** |
| `ip ospf dead-interval 40` | comes back |
| `ip ospf cost 10` | comes back |

Every one of those is the FRR default. So omission is per **statement**, not
per value: there is no table of FRR defaults to chase across versions and no
comparison to get right. There is a short list of statements FRR drops, and
`lab/frr-readback.sh` is what produces it and keeps it honest - an FRR upgrade
that changes one of these answers fails there rather than silently changing
what this VTY refuses.

Two further shapes came out of the same measurement, and neither had been
named:

* **Rewritten.** `passive-interface vppwan0` comes back as `ip ospf passive`,
  in the *interface* stanza rather than the router one, and `continue 20` comes
  back as `on-match goto 20`. Both were already known here from somewhere else
  - the first to `ospf_findings`
  ([#205](https://github.com/andrediashexa/hexarouting/issues/205)), the second
  to `route_map_findings`
  ([#208](https://github.com/andrediashexa/hexarouting/issues/208)) - which is
  the evidence that this list is discoverable rather than open-ended. When a
  rewritten statement's rewrite is missing too, the refusal names what FRR
  would have written: an operator told "`passive-interface` is missing" will
  grep for it and find nothing.
* **Negated.** `bgp default ipv4-unicast` is the default, so turning it **on**
  writes nothing and turning it **off** writes the `no` line. A read-back
  looking only for positives calls the first a dropped statement.

The comparison is against FRR's **running configuration**, not against
`frr-reload --test`'s idea of what is outstanding. That distinction is the
whole reason this is possible now: `--test` reports a default-valued statement
under *Lines To Add* for ever, so a check built on it calls every commit
carrying one a failure. FRR's running configuration does not lie that way - it
simply does not contain the statement, which is a question that can be asked.

The list is short on purpose, and anything added to it **MUST** come with a
probe in `lab/frr-readback.sh`. A list that grows by guesswork turns this check
back off one entry at a time.

`lab/igp.sh` carries the other half, which is the one that would hurt an
operator: a commit of statements FRR does not store still says **commit
complete**, on a box where OSPF is running perfectly - with two assertions
beside it proving FRR really did omit and really did rewrite, so that
"complete" is not simply what this box says to everything.

### What the policy compiled to is judged by what the daemon runs

The check above reads FRR's **configuration**, and for the lines the policy
compiler writes that is the wrong question
([#539](https://github.com/andrediashexa/hexarouting/issues/539)). Measured on
FRR 10.7.1 with the line #535's lab found, `set extcommunity rt 65000:100
additive` (`lab/commit-readback.sh`):

| asked | answer |
|---|---|
| `vtysh -C`, the syntax check the commit check uses | accepted |
| applied to bgpd | `% [BGP] Argument form is unsupported or malformed.` |
| `show running-config`, and bgpd's own `show running-config bgpd` | the line, word for word |
| bgpd's `show route-map` | the clause, with **no set clause at all** |

So a read-back of the configuration passes the very line bgpd refused, and the
clause runs without it - a term that was to add a community accepts the route
with nothing added. Before this, that commit said **commit complete**.

`commit` now reads `show route-map json` once, when the route-maps the policy
compiled to changed, and judges each new clause by the daemon that runs its
map - bgpd for a neighbor's import or export, ospfd or isisd for an export
into the IGP, zebra for a FIB policy. Every daemon holds every route-map, and
zebra holding a clause with no BGP set is not bgpd refusing it. A clause
whose daemon runs fewer `match` or `set` rules than were sent is a refused
line: **counted, then named**, because FRR words its rules its own way and a
line absent by text alone could be a rewrite, while no rewrite leaves fewer
rules behind. A commit whose compiled route-maps did not change does not ask.

**It is rolled back**, unlike the operator's own dropped statement above, and
the difference is what the line is. A dropped statement of the operator's is
one of theirs, named, to retype; a refused line of a compiled clause leaves a
clause that still runs - without its `set`, or matching more than the term
said - which is the policy doing something nobody wrote, on live routes:

```
error: FRR refused 1 line(s) the routing policy compiled to
    in policy-statement P term ec:
      route-map PO-P-IN permit 10: set extcommunity rt 65000:100 additive
    vtysh accepted these lines and the daemons that run the routing policy
    are not running them, so it would decide without them
error: commit failed; rolling back to the previous state
```

### The operator's own route-maps and lists, the same way

A route-map typed in the routing half has the same blind spot, and the same
answer ([#544](https://github.com/andrediashexa/hexarouting/issues/544)): the
line bgpd refuses stays in FRR's configuration word for word, so the check of
the operator's statements above passes it. Each route-map clause the commit
changes is judged by what the daemons that run it hold, read from the same
single `show route-map json`:

| the map is applied by | it runs in |
|---|---|
| a `router bgp` block - a neighbor, `redistribute`, `network`, `table-map`, `default-originate`, the `-map` options | bgpd |
| `router ospf`, `router ospf6`, `router isis`, `router rip`, `router ripng` | that daemon |
| `ip protocol`, `ip import-table`, `ip nht` (and their IPv6 forms) | zebra |
| a `call` from another map | wherever its caller runs |

A line is refused only when **none** of the daemons that run its map holds
it. One map shared by a BGP neighbor and an OSPF redistribution carries BGP's
sets, which ospfd has no command for and holds none of; that is FRR running
the map as written, and measured so in `lab/commit-readback.sh` (ospfd runs
the shared map with its `set metric` only, and the commit completes). A map
nothing applies is in no daemon's hands and is not judged.

**It is rolled back, like the compiler's.** #197 left the operator's dropped
statement applied and named, because it is one statement to retype; a
route-map line is not one statement on its own - the clause it was part of
still runs, without the `set` or matching more than was written, on live
routes. That is the same harm whoever typed the clause, so the same answer:

```
error: FRR refused 1 line(s) of your route-maps and lists
      route-map OP permit 10: set extcommunity rt 65000:100 additive
    vtysh accepted these lines and the daemons that run the routing policy
    are not running them, so it would decide without them
error: commit failed; rolling back to the previous state
```

**The lists a clause matches on** - prefix-lists, community, large and
extended community lists, as-path lists - are not in `show route-map`. What
was measured on FRR 10.7.1 is that a refused list entry never gets this far:

| entry | caught by |
|---|---|
| an impossible prefix range (`10.0.0.0/8 le 7`) | the VTY, before FRR is asked |
| an as-path regexp that does not compile | the VTY, before FRR is asked |
| a community, large or extended community that is not one (`70000:100`, `65000:1` as a large community, `rt ... additive`) | FRR's reload, which fails - `% Malformed community-list value` - and the commit rolls back |

A list entry FRR does refuse is **absent** from its configuration, unlike a
route-map line, so the commit reads the lists back from the configuration it
already reads for the check above - no extra question to FRR - and
**counts** each changed list's entries: a list holding fewer than were sent
lost one, named and rolled back like a route-map line. Counting is also why
#197's word-for-word check no longer judges list entries: FRR keeps `ip
prefix-list HB permit 10.0.0.1/8` as `10.0.0.0/8`, and that check called the
list "did not keep them" over a list FRR holds whole.

**What it costs.** The route-map read is one `show route-map json` (about
25 ms in the lab, beside a commit of about 1.4 s), asked only when a
route-map clause, compiled or typed, changed. The list read is the
configuration read the commit was already making.

### The refusal says whether this VTY had ever read the statement

The refusal names statements, so it is a configuration display in miniature,
and it carries the same `<- not checked` mark
([#227](https://github.com/andrediashexa/hexarouting/issues/227)):

```
prisma# [edit] commit
error: FRR accepted 1 statement(s) of this commit and did not keep them
    coalesce-time 2000  <- not checked
    a statement marked '<- not checked' has no grammar in this VTY: it went to
    FRR word for word, so this box never read it either
    this commit is NOT in effect as written, and nothing was rolled back: the
    rest of it is applied. 'rollback 1' puts the box back
    the configuration this box holds and the one FRR is running are not the
    same; 'show configuration' is this box's, 'start shell' then 'vtysh -c
    "show running-config"' is FRR's
```

Without the mark, that refusal and the refusal over `bgp router-id 10.0.0.1`
are the same five lines, although the box walked the second through its own
grammar and forwarded the first word for word.

**It is one question, not two.** The objection to putting the mark here is
that the refusal answers *FRR did not keep this* and the mark answers *had
this VTY read it*, and a message that answers two questions stops being read.
But this refusal names no cause at all - the branch beside it names one, *a
daemon that is not running* - and whether the box read the statement is the
only part of the cause the box holds. A marked statement went to FRR verbatim,
so `% Unknown command` is live and the statement itself is where to look
first; an unmarked one is built from keywords this VTY offers, so the cause is
on FRR's side. Different first moves.

**The alarm-always-on rule does not reach here, and that was measured rather
than weighed.** By the rule of
[#205](https://github.com/andrediashexa/hexarouting/issues/205) and
[#208](https://github.com/andrediashexa/hexarouting/issues/208), a marker that
fires on a line every box has is one operators learn to skip - and three of the
twenty-four statements of the provider read-back above are marked, one of them
`no bgp ebgp-requires-policy`. That same read-back, committed against an FRR
holding it, prints `commit complete` and nothing else. All sixteen statements
it introduces **can** produce this refusal and three of them are unread, but
only once FRR has really dropped them, which is already a failed commit. A
mark inside a message a working box never prints cannot become an alarm that
is always on. That is what separates the refusal from `commit` itself.

**The mark, not the count.** `unchecked_note()` gives the display a count
because the display shows every statement; the refusal stops at five, so a
count there names statements the reader cannot see and sends them to
`show configuration` to find out which - the round trip the mark saves. The
one line under the statements says what the mark means and no number, and it
is printed only when one of the five printed statements carries it.

**Not the branch beside it.** The *"reached FRR and changed nothing"* message
is deliberately left unmarked. There nothing took at all, the cause is
measured to be a daemon rather than the statements, and a mark on the
statements would read as the cause - which is the one place the objection
above would really happen.

`unchecked_in()` is produced **by** `mark_routing()` rather than beside it, so
a statement named as unread by a refusal and printed clean by
`show configuration` is not a state this can reach. A statement whose words
appear in two blocks counts as read when any occurrence was read, because
`neighbor <ip> soft-reconfiguration inbound` is modelled inside the address
family and not in the block above it.

### The prose is wrapped by measurement; the statements are not wrapped at all

The console an operator reaches this box on when routing is down is 80
columns, which is the same argument that cut the marker to sixteen characters
above. It was never applied to the message the marker now appears in. Measured
on the merged tree, in columns:

| | Plain | With a VRF | Marked | `... and N more` |
|---|---|---|---|---|
| `error: FRR accepted N statement(s) ...` | 71 | 71 | 71 | 71 |
| the statement | 26 | 59 | 38 | 37 |
| `a statement marked ... it went` | | 75 | 75 | |
| `to FRR word for word ...` | | 58 | 58 | |
| `... and N more` | | | | 18 |
| `this commit is NOT in effect ...` | **82** | **82** | **82** | **82** |
| `of it is applied. 'rollback 1' ...` | 52 | 52 | 52 | 52 |
| `the configuration this box holds ...` | **178** | **178** | **178** | **178** |

The branch beside it, over statements FRR took and stored none of, was worse:
its error line measured **116**, its first hint **82** and its second **105**.

The 82-column line is the evidence for the rule rather than just another line
over budget: it is a line somebody wrapped **by hand**, at what they took for
80 columns, and it was over. Hand wrapping cannot be reviewed and cannot be
re-measured after somebody edits the sentence.

So the refusal is split in two, and the two halves are treated differently
([#252](https://github.com/andrediashexa/hexarouting/issues/252)):

* A message's **own prose MUST** be wrapped by `prismash.console_prose()` to
  `config.CONSOLE_COLUMNS`, and **MUST NOT** be wrapped by hand. It is
  asserted, over every shape both refusals have.
* A **statement the refusal quotes MUST** be printed whole: not wrapped, not
  truncated, past the margin if it has to be.

The second half is the trade the issue left open, and it is decided by what an
operator does with that line. They do two things with it, and both want the
bytes whole and contiguous: they grep for it in `show configuration`, or they
type it back in at the prompt.

| | Greppable | Typeable | Costs |
|---|---|---|---|
| Wrapped at the margin | no | yes | the newline is a real newline in the scrollback and in anything the session is piped through, and it lands inside a token as often as not |
| Truncated | only from the start | no | loses an end, and which end mattered cannot be known here |
| Continuation indent | no | yes | the same newline, plus columns, plus statement lines that look like configuration and are not |
| Printed whole | **yes** | **yes** | the shape of the message on that one line |

Truncation is the one that looks cheapest and is not. `<- not checked` sits at
the **end** of the line, so a cut takes the marker off first: a truncating
refusal prints `... route-server-client  <- not` and says nothing about the
mark it just removed. And #251 put the block at the **front** of the statement
precisely because a VRF route has no top-level spelling to go and look for, so
neither end of the line is the disposable one.

What the box owes the operator instead is that a statement which **can** fit
does fit. The refusal adds the four-space indent and nothing else beside the
mark, so the budget is 79 less four less sixteen: **59 columns** of statement,
which holds `neighbor 2001:db8:aaaa:bbbb::1 soft-reconfiguration inbound` at
59 and does not hold
`neighbor 2001:db8:aaaa:bbbb:cccc:dddd:eeee:ffff route-server-client` at 67.
That arithmetic is asserted against the same two constants the code uses, so a
third thing appearing on the line fails, and widening the mark moves both
sides of it together.

`config.CONSOLE_COLUMNS` is one number in one place for the same reason
`UNCHECKED_MARK` is: the display's width assertion and the refusal's now spend
the same budget, and two literals is how a 178-column line came to be printed
while the display's assertion stayed green for two releases.

#### The rest of what `commit` and `commit check` print

[#252](https://github.com/andrediashexa/hexarouting/issues/252) fixed the two
read-back branches and stopped there, listing four more lines it had measured
on the way. Driving the two commands instead of reading the source found
**thirty**, from 81 to 231 columns, and the widest of them was on nobody's
list — a warning printed every time a QinQ sub-interface is created. That gap is
the point: the four were what happened to be driven while fixing something else,
and a line nobody drives is a line nobody measures.

| Where | Columns |
|---|---|
| the QinQ sub-interface warning | 231 |
| the session that did not arrive over SSH | 189 |
| the advice for a daemon FRR starts itself | 186 |
| "nobody able to configure the box" | 135 |
| "this commit can cut off the session you are using" | 133 |
| a configuration line and its reason on one row | 133 |
| the UDP-export advice | 127 |
| "no rollback revision could be recorded" | 118 |
| what `commit check` says it verified | 107 |
| twenty-one more, between 81 and 104 | |

Three shapes account for all of them, and each has one answer:

| Shape | What was done |
|---|---|
| prose printed with `print()` | wrapped by `console_prose`, which is the rule above |
| an `err()` headline over budget | the verdict stays on the headline and the rest moves below it, because `err` prints one line and wraps nothing |
| a quoted statement, path or configuration line sharing a row with prose | the quoted half gets a row of its own, whole |

The third is the one that changes what an operator reads, and it is the rule
above applied where it had not been. `error: <route>: <next hop> is on no
connected network` put a statement and a sentence under one budget, so neither
could be guaranteed; split, the next hop names the fault on the headline and the
route sits on its own row, greppable in `show configuration`:

```
error: this next hop is on no connected network: 172.31.99.1
    router static / 10.55.0.0/16 next-hop 172.31.99.1
    the route would be accepted and never reach the forwarding table
```

**A quoted line still runs past the margin when it has to**, and that is the
rule and not a gap in it. A real SHA-512 crypt hash makes
`line 3: password <hash>` 119 columns; it is printed whole, because it is the
row the operator goes and edits. What the box no longer does is put prose on
that row as well — which is what made it 133.

One shape was deliberately **not** changed there: `err(f"{stmt}: {why}")`,
which the BGP, IS-IS, OSPF, route-map and AS-path checks all use. None of them
measured over the budget on any fixture #271 drove, and restructuring eight
messages on no measurement is the wording change #252 refused to mix into a
width fix. It was recorded as a limit rather than left implicit: a long enough
statement makes any of them exceed the console. That limit is closed below.

#### `rollback`, `save`, `--load`, and the row that carries both halves at once

[#276](https://github.com/andrediashexa/hexarouting/issues/276) drove the paths
#271 left: the two checks named above, and the `line <n>: <text>    (<why>)`
row that `Shell.revert_confirm` and `Shell.load` print - the one #271 split in
`do_commit` and left in its two copies, because they belong to `rollback` and
to `--load` rather than to `commit`.

`save` is driven with them, because the issue names it and because one of its
rows was wrapped **by hand** at what somebody took for 80 columns and is 87 -
the defect #252 is named for, standing in a command #252 did not drive.

The input is what an ISP types, which is what #271's fixtures did not have:
an IPv6 neighbour, a route-map named for the policy it carries, an IPv6
prefix-list, a crypt hash pasted without its leading `$`, and the box's own
`/etc/prisma-routing/` paths. Measured that way, **every one of the checks is
over**, and so is every copy of the row:

| Where | Columns |
|---|---|
| `neighbor <v6> route-map RM-TRANSIT-V6-IN in`, route-map not defined | 264 |
| the configuration line and its reason on one row, on a pasted hash | 222 |
| an IPv6 neighbour with no `remote-as` | 217 |
| an IPv6 prefix-list whose range does not hold | 201 |
| an AS-path regex that does not compile | 174 |
| a peer group nobody declared | 153 |
| a `deny` clause carrying `set` | 141 |
| the reason for an undefined community list, as a warning | 135 |
| `passive-interface` naming an interface the box has not got | 131 |
| "commit confirmed 10: nobody confirmed it within ..." | 113 |
| an IS-IS circuit whose instance nothing declares | 104 |
| `save` reporting a file it could not write | 120 |
| thirteen more, between 80 and 103 | |

The two at the bottom of that range are the argument for measuring rather than
reading: `error: the configuration to roll back to has lines this VTY does not
understand:` and `the configuration it was to go back to is in <path>.failed`
are **80 columns**, one over, and both look like they fit.

Six rows measured **inside** the budget on the same run and were left alone,
which is the same discipline #271 applied to the eight checks: a message that
does not measure over is a message this issue has no business rewording.

The answers are the three from the table above, and the third one - a row that
carries a quoted line **and** prose - is now the common case rather than the
exception. `err(f"{stmt}: {why}")` becomes `Shell.say_finding()`, which puts
the reason first, because it is the verdict and it is what `err` can only give
one row to, and the statement last, on a row of its own:

```
error: no route-map called 'RM-IN' is defined, and FRR denies everything this
    statement governs until one is; define it, or write 'route-map RM-IN
    permit 10' to let everything through
    neighbor 10.0.0.2 route-map RM-IN in
```

A **path** is quoted for the same reason a statement is, and `--load` is given
its path by whoever ran it, so no wording can bound that row:

```
error: refusing to load this file, these lines are not understood:
    /etc/prisma-routing/prisma-routing.conf
    line 2: password 6$Xq7kPz2r$4Pv3cJ9sQm2WdT1hRfLb8XkY...
        (password: expected a crypt hash such as $y$... or $6$... (openssl
        passwd -6), not a plaintext password)
```

That is read at **boot**, on a box refusing its own saved configuration, which
is the worst moment to be handed a broken row.

**A wrapped sentence breaks a needle that straddles the break**, and one lab
assertion did: `lab/bgp-policy.sh` searched for `until one is, the clause
matches nothing`, which the wrap now splits. `lab/verdict.sh` gained
`expect_said`, which is `expect_in` over the haystack with whitespace
collapsed - the shell half of `unwrapped()` in `test/test_prismash_bgp.py`, added
by #271 for exactly this. A needle that must stay on **one** row still uses
`expect_in`: that is a different question and it keeps its own answer.


## FRR version

Debian 12 ships FRR 8.4.4, already old. Production **SHOULD** pin a version
from FRR's own repository (`deb.frrouting.org`), as `build/Dockerfile.dev`
does. A control-plane version **MUST NOT** float with whatever the distribution
happens to carry.

## State

- [x] `linux_cp` + `linux_nl` in the lab (`lab/lcp.sh`)
- [x] BGP, OSPF and IS-IS over the TAP, all three routes in the VPP FIB
      (`lab/routing.sh`)
- [x] Pool validated against local addresses, both directions
- [x] `prismash` with completion and contextual help
- [x] Candidate/commit/rollback covering CGNAT and routing
- [x] MTU as an explicit interface parameter in the VTY, on both sides of the pair
- [x] Migrate configuration writes to the binary API
