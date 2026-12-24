# show commands

What each `show` in `prismash` answers, how to filter the output and how to read the screens that matter most in an investigation. For those who operate the box and need to know which command answers the question they have in hand.

`show` commands work in operational **and** configuration modes, at any level.

## `show cgnat`

The first four answer an operator's question instead of reporting a counter. They all take the answer from the **dataplane**, and they are all answered here: an operator who had to go down to the dataplane's command line to diagnose would be an operator for whom this VTY is decoration.

| Command | Argument | Answers |
|---------|----------|---------|
| `show cgnat subscriber` | `<inside-address>` | everything about a subscriber |
| `show cgnat translation` | `<public-address> <port> [at <time>]` | who was behind a public address and port; with `at`, at a past instant |
| `show cgnat top` | `[<n>]`  | subscribers closest to exhausting their blocks |
| `show cgnat drops` |          | why packets did not get through |
| `show cgnat pool` | `[<pool>]` | configured pools, each one's capacity and the distribution of how much subscribers use of their own block; with the name, one pool only, plus what it translates and to what, and which prefix-list each side came from |
| `show cgnat session` |          | active sessions per thread |
| `show cgnat memory` |          | CGNAT memory: how much the heap has, how much is in use, how many more sessions fit and the value given |
| `show cgnat blocks` |          | blocks allocated in `mode bpa`, and how many a port forward pins |
| `show cgnat logging` |          | state of block event export: UDP, TCP and syslog |
| `show cgnat identity` |          | how many subscriber identities the box has and when it read them — never an identity itself |
| `show cgnat history` |          | dated configuration trail |
| `show cgnat history verify` |          | checks the trail's hash chain and names the first entry that does not match |
| `show cgnat alg` |          | which ALGs the dataplane has on, per pool |
| `show cgnat forward` | `[<pool>]` | the port forwards the dataplane has |
| `show cgnat ha` | `[peer <file>]` | whether this box and the peer map subscribers the same way; without `peer`, compares against the copy of the peer's configuration stored on the box |

`show cgnat translation` is the command that answers a court order: given a public IP, a port and an instant, who the subscriber was.

`at <time>` asks for the answer at a past instant, written as `show log`'s `since` (`2026-10-05T14:00`, or `2h` back from now). It only applies where the answer is the formula — a deterministic pool, outside the reserve —, because the formula holds for any instant; for a BPA block or a reserve block the box refuses `at` and says where the past is: the block log gives the inside address, and `show pppoe history address <a> at <time>` the session. On a box with PPPoE, the answer carries below it the PPPoE session that held that inside address, now or at the instant asked.

`show cgnat` answers for the whole dataplane, NAT44 and NAT64 together. For the NAT64-only questions there are `show nat64 pool`, `show nat64 subscriber <IPv6-address>` and `show nat64 translation <public-address> <port>`: each refuses what is not NAT64 and says which `show cgnat` answers it.

`show cgnat history` is the other side of that in deterministic mode — which configuration was in effect on that date, and who put it there. `show cgnat history verify` is what proves that this trail was not altered afterwards: it is the check to run before handing over an answer, and before wiping a box's disk.

### `show cgnat alg` and `show cgnat forward`: what the dataplane has, not what the file says

Both answer a different question from the one `show configuration` answers. The file says what was requested; these say what the box is doing, and the two drift apart silently.

```
prisma> show cgnat alg
provider-a
  ftp    on   FTP PORT/EPRT and the 227/229 replies
  rtsp   off  RTSP Transport client_port, and the media pair it needs
  pptp   on   PPTP control channel and its GRE data channel
  esp    on   IPsec ESP passthrough, bound to the peer gateway
  sip    on   SIP over UDP: Via, Contact, SDP, and the RTP pair it needs
```

These are the product's **five** ALGs, one per line, with the description the box prints in English. It is the screen for "this customer's FTP transfers hang": it says whether the ALG is on **in the dataplane**, which is not the same question as whether it is in the file.

```
prisma> show cgnat forward
pool provider-a
  tcp 200.150.0.17:8080 -> 100.64.0.5:80
```

And this is the first thing to establish when someone calls saying the port forward does not work: whether the box has the forward. It accepts a pool name to filter: `show cgnat forward provider-a`.

## `show route` — the table that forwards

| Command | Shows |
|---------|-------|
| `show route` | the VPP forwarding table: what this box actually does with a packet |
| `show route verbose` | the VPP FIB and the FRR RIB side by side, **marking where they disagree** |
| `show route <prefix>` | the same, for one destination |

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected

  2 entries carrying traffic
```


:::warning
`show ip route` answers from the **FRR** table, not the one that forwards. On a box that is dropping traffic, the route shows up present and correct there.

When traffic does not pass and the route looks right, `show route verbose` is the command: it compares the two tables and says which prefix is in one and not in the other.

:::

The longer `show` commands have their own page:

| Page | What it covers |
|------|----------------|
| [show interface: the dataplane's interfaces](/s/wiki/doc/show-interface-the-dataplanes-interfaces-bv2Q4byh0N) | the ports, counters, MTU, VRFs and the role of each interface |
| [show hardware and show version: the cards and the versions](/s/wiki/doc/show-hardware-and-show-version-the-cards-and-the-versions-n70eYTDJRD) | the cards, what the kernel recognises, the versions and the daemons that are up |
| [The other show commands](/s/wiki/doc/the-other-show-commands-YB5CK9t6oP) | the rest of the operational-mode `show` commands |
| [show log: what happened on the box](/s/wiki/doc/show-log-what-happened-on-the-box-zpcJagMlJX) | the event log, its kinds and how to filter |

## `show this` — what is in the hierarchy I am in

Inside a configuration block, it shows what that block has and nothing above it:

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

It shows the **candidate**, not the configuration in effect: whoever is in the middle of an edit is asking about what they are building.

Note that `policy` and `mode` appear without you having typed them. It is not the screen adding anything: they are the three fields every pool has by construction — `block-size`, `policy` and `mode` —, and a pool without them does not exist. If the screen omitted them when they are at their default value, it would stop saying what the pool is doing while the pool keeps doing it. It is the same reason `no policy` is refused.

Inside a pool, the block comes out the way it is typed there: `pool residential` and the fields. Under `cgnat`, `show this` shows what the level has; under `nat`, the whole block; under `system` and the levels below it, what that level has. `show configuration` and `show running-config`, which show the whole box, carry CGNAT as the `nat` > `cgnat` block — pools and global settings, in the order they are typed —, the CGNAT side of each interface (`cgnat inside` or `cgnat outside`) inside the interface's own block, and static routes in a `router static` block. It is also how `save` writes it, so copying the screen to a file and loading it back works.

The prompt names where you are, including which pool or which interface — `[edit interface enp2s0]` — so that the next statement does not land in the wrong block.

## What the box checked, and what it merely passed on

`prismash` knows part of the routing statements and passes the rest to routing without reading it. The two used to look the same on screen. Not anymore:

```
prisma# [edit] show configuration
...
! routing
router bgp 65000
neighbor 10.0.0.2 remote-as 65001
coalesce-time 1000  <- not checked
neighbor 10.0.0.2 soft-reconfiguration inbound  <- not checked
exit
! prismash: 2 statement(s) above are marked '<- not checked': this VTY has no
! prismash: grammar for them and handed them to FRR word for word
```

The `<- not checked` mark means: **this box has no grammar for this line and handed it to routing exactly as typed.** It does not mean the line is wrong - a lot of correct FRR configuration goes through here. It means that what checked it was routing, at `commit`, and not `prismash`, at the prompt.

What decides the mark is the same list `?` offers in that block. That is why the **same** statement can come out marked in one place and not in another: `soft-reconfiguration inbound` is known inside `address-family` and is not known directly inside `router bgp`.

The marking appears in `show configuration`, `show running-config` and `show this`. The most useful is the one in `show this`, because it is the one that appears **while you are still typing**, and not afterwards.

In a block the box does not model at all, the mark comes right in the header - the news there is that nothing in that block was read:

```
prisma# [edit vrf red] show this
vrf red  <- not checked
 ip route 10.9.0.0/16 10.0.0.9  <- not checked
```

The mark is **screen only**. It does not go into the file `save` writes, does not go to routing at `commit` and does not appear in the rollback revisions: the file the box reads at boot needs to be a file routing accepts. Copying the marked screen to a file and loading it back works - the box strips the mark and the final line when reading.

The final line only appears when something is marked. A warning that always appears is a warning no one reads.

## `show bgp summary`, `show ospf` and `show isis` — the adjacency, and what of it made it to forwarding

There are five commands — `show bgp summary`, `show ospf neighbor`, `show ospf interface`, `show isis adjacency` and `show isis interface` — and what they add to what routing already answers is the **last line**: how many prefixes from that protocol are in the table that actually forwards. A route that routing has and the dataplane never received is invisible in any command that answers from routing, and the two halves look healthy when looked at separately.

`show bgp summary` has one line per session — neighbor, AS, state, prefixes received and how long it has been up —, then the count of established sessions and then the same last line about the table that forwards. The rest of `show bgp` is passed to routing unchanged.

```
prisma> show ospf neighbor
  Neighbour         Interface      State            Dead       Up
  10.0.0.2          vppwan0        Full/DR          38         00:12:41

  1 adjacency(ies), 1 full
  all 3 OSPF prefix(es) are in the forwarding table
```

When some did not make it, the line says **how many** and names up to five:

```
  2 of 7 OSPF prefix(es) are NOT in the forwarding table
    10.20.0.0/24
    10.20.1.0/24
    'show route verbose' compares the two tables in full
```

### The adjacency that stops at Exchange

`show ospf neighbor` is where the box says something routing does not: an adjacency that does not leave `Exchange` is almost always MTU. OSPF carries the interface MTU inside the database description packets, and the receiver discards those that announce an MTU larger than its own **without logging anything, on either side**. It is the failure that costs an afternoon instead of a minute.

The box has no way of knowing the other side's MTU, but it knows what **it** is announcing - and that is the number to compare. On this box what announces is the system-side interface, which starts at the MTU of the dataplane interface — 1500 since 0.152.1, 9000 on a box installed before —, so check both sides before anything else.

### `show ospf interface` and `show isis interface`

What each protocol believes about each interface, next to what the dataplane has. In IS-IS this screen answers a specific question: a circuit `Up` with **zero** neighbors, and why.

```
prisma> show isis interface
  Interface      Area       Circuit   State      Level   Metric   Neighbours
  vppwan0        CORE       0x1       Up         L2      10       0
```

Zero neighbors on a circuit that is `Up` is the symptom of IS-IS not being delivered to the system: IS-IS frames do not ride on IP, they ride directly on the link, and they need to be delivered explicitly. Without that the box boots, commits clean, the IS-IS process comes up, the configuration reads back correctly **and the adjacency never forms**. The screen says so instead of leaving the operator with a counter.

`show isis adjacency` is the same reading per neighbor, with the same last line about the table that forwards.

## Filtering the output with `|`

Any `show` accepts filters after a vertical bar, and they can be chained:

```
show running-config | section interface
show running-config | include timeout | count
show log | exclude vty | last 20
```

| Filter | What it does |
|--------|--------------|
| `include <text>` | keeps the lines that contain the text |
| `match <text>` | the same as `include`, for those who type it that way |
| `exclude <text>` | discards the lines that contain the text |
| `section <text>` | keeps the block the matched line opens, up to the next line that starts at column 0 |
| `count` | how many lines, instead of the lines |
| `first <n>` | the first n lines |
| `last <n>` | the last n lines |
| `no-more` | everything at once, without stopping at `--More--` |

The argument may have spaces: `include mode deterministic` searches for those two words together. A pair of quotes **around the whole argument** is removed before the search — `section "interface Gi"` searches for `interface Gi` —, because that is how a pipe is written in any shell and no one would type it differently. A quote in the middle of the text remains a character to search for.

A filter the box does not know is **refused**, with the list of what exists — not ignored. Ignoring it would answer the question no one asked, with nothing on screen saying that is what happened. `first` and `last` without a number, or with something that is not a number, are also refused (`needs a number, not 'x'`).

## Output larger than the screen: `--More--`

In an interactive session, a `show` whose output exceeds the screen height stops at `--More--`, with the line `--More-- (space: next page, enter: next line, q: stop)`. Paging is automatic: there is no `| more` filter to request it, and typing it is refused like any filter the box does not know.

| Key | What it does |
|-----|--------------|
| space (or any other key) | the next screen |
| Enter | the next line |
| `q` or Ctrl-C | stops here; the rest is not shown and the session continues |

`| no-more` turns paging off for one command: `show running-config | no-more`. Filters still apply and paging applies to what is left of them, so `show running-config | include interface` only stops if the filtered result does not fit.

**Does not page**: `prismash -c`, `ssh <account>@<box> "<command>"` and any output that does not go to a terminal. A script never sits waiting for a key.

The pager is the VTY's own, and not the system's `more` or `less`. Both have a shortcut to open a shell (`!command`), and handing the output to one of them would give a shell to a read-only account, which is precisely what the box does not give.

`section` serves the shape of this configuration: a block is a line at column 0 plus everything indented under it. It is how you ask for the configuration of one interface, or one pool, without reading the whole box.


:::info
**The filter runs over the text the command has already produced, after the redactions.** That is what makes `show running-config | include password` safe: what the filter sees is `<set, not shown>`, the same line you would see with no filter at all. No filter reaches the value behind it.

The vertical bar is only a filter after a `show`. In a configuration statement it is a regular expression or description character — an AS-path list is full of them — and treating it as a filter would silently cut a policy short.

:::

## What to look at first

| Symptom | Command |
|---------|---------|
| "subscriber has no internet" | `show cgnat subscriber <inside-ip>` |
| "packets disappearing" | `show cgnat drops` |
| "the route is there and traffic does not pass" | `show route verbose` |
| "whose was this IP:port?" | `show cgnat translation <ip> <port>` |
| "is the pool going to fill up?" | `show cgnat top` |
| "is the collector receiving?" | `show cgnat logging` |
| "what changed here?" | `show cgnat history` |
| "what am I about to apply?" | `show configuration compare` |
| "did this port go down or did someone shut it down?" | `show interface terse` |
| "what is this port for?" | `show interface description` |
| "the dataplane has no interface at all" | `show hardware` |
| "is the link full?" | `show interface utilization <name>` |
| "how much light is arriving? CRC errors?" | `show interface <name> transceiver` |
| "did the BFD session go down?" | `show bfd peers` |
| "what happened on this box?" | `show log` |

## How to read the answer of `show cgnat translation`

This is the command that answers a court order, and its answer **says how much it is worth as evidence**. They are not the same thing:

```mermaid
flowchart TD
    T["show cgnat translation<br/>&lt;public-ip&gt; &lt;port&gt;"] --> Q{"The answer carries…"}
    Q -->|"FORMULA<br/>past or present"| A["Deterministic.<br/>The calculation is stable, so it holds<br/>for a past instant —<br/>together with show cgnat history."]
    Q -->|"BPA or DETERMINISTIC RESERVE<br/>NOW ONLY"| B["BPA, or a reserve block.<br/>Describes NOW.<br/>The past is in the IPFIX<br/>records that went to the collector."]
```

An answer for a BPA or reserve block **never** states `FORMULA`. That refusal is deliberate: treating an on-demand allocation as if it were stable arithmetic would be presenting as evidence something that does not support the claim.

## What each answer carries

| Command | In the answer you find |
|---------|------------------------|
| `show cgnat subscriber <ip>` | the public address, the port range and `sessions N` |
| `show cgnat subscriber` for an IP outside the pools | `not inside any configured pool` — it is an answer, not an error |
| `show cgnat translation` | the subscriber, plus `FORMULA`/`past or present`, or `BPA` (or `DETERMINISTIC RESERVE`)/`NOW ONLY` |
| `show cgnat top` | the most loaded subscribers, with the ports they hold (e.g. `3/512`) |
| `show cgnat drops` | a *packets that did not get through* section with the reason, for example `no pool for source address` |


:::info
`**show cgnat drops**` **does not mix success with failure.** Translated packets appear under their own header, outside the drops section. VPP counts both as if they were the same; during an incident they are not.

:::

# See also

* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX) — these commands applied to a real problem
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — what answers for the past
