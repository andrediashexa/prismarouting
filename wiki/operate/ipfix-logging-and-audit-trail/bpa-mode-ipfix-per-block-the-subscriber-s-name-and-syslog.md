# BPA mode: IPFIX per block, the subscriber's name and syslog

The BPA mode's per-block IPFIX, how to name the subscriber in the record, and what to do if your collector only speaks syslog. This page is part of [IPFIX logging and audit trail](/s/wiki/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g).

# BPA mode: per-block IPFIX

One record per **block allocation** (RFC 8158) — not per flow. It is the difference between a few records per subscriber per day and one per connection.

Three transports, which can be on at the same time:

| Transport | Where it goes out | When to use |
|-----------|-------------------|-------------|
| IPFIX over UDP | through the box's log container, from a socket on the `src` address; through the dataplane itself when the exporter is in a VRF, when the container cannot use that address or when it is not running | telemetry. Loses records under congestion, without warning |
| IPFIX over TCP | through the box's Linux (the log container; the dataplane itself if the container is not running), with spill to disk if the collector goes down | **legal retention**. Carries the subscriber identity, like syslog; UDP does not |
| syslog (RFC 5424 over TCP) | through Linux, with the same spill | the collector that only reads syslog, which is most of them |


:::warning
**A BPA pool with no export at all is a pool that cannot answer a court order.** In BPA mode the exported record is the only evidence of who held a public port. `commit check` and `commit` warn, naming the pool, when a BPA pool — or deterministic with `reserve` — is going to sit on a box where nothing exports: neither UDP on with a collector, nor a TCP collector, nor syslog. It is a warning and not a refusal, because a pool set up before the collector exists is a correct configuration; but do not leave it carrying subscribers like that.

:::

## Configuring

UDP export needs to know **where** to go before it is turned on. It is two commands, in this order:

```
configure
 nat
  cgnat
   logging udp <collector> src <source> [port <n>]   UDP destination
   logging enable                                  turns on UDP export
   exit
  exit
 commit
```

`src` is the source address of the IPFIX packets and **is not optional**: without it the box refuses. Use an address the collector recognizes as being this box — normally the management one. Without `port`, 4739 applies, the port registered by RFC 7011.

The other commands, all under `nat` > `cgnat`:

| Command | What it does |
|---------|--------------|
| `logging tcp <collector> [port <n>]` | export over TCP |
| `logging tcp disable` | turns off the TCP transport |
| `logging syslog <collector> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]` | exports the same events as syslog lines (RFC 5424) |
| `logging syslog disable` | turns off the syslog transport |
| `logging udp disable` | clears the UDP destination |
| `logging disable` | turns off UDP export |

The UDP destination comes back in `show running-config`, survives `save`, `rollback` and boot — and is reapplied in the right order, the destination before the state.

### If you turn on export without saying where

`commit check` refuses before applying anything:

```
error: cgnat logging enable: UDP export has no collector
    nothing would leave this box; add 'logging udp <collector> src <source>'
    beside it under 'nat' / 'cgnat', or export over TCP with 'logging tcp
    <collector>'
    the dataplane refuses the statement, and it would refuse it half way
    through this commit
```

`logging tcp` does **not** satisfy this requirement: the two transports are independent paths, and `logging enable` turns on the UDP one.

The refusal applies when it is **this change** that creates the problem. On a box that is already in that state — export on and the destination cleared underneath it — the same sentence comes out as `warning:` and the commit goes through, because otherwise the only configuration the box could not apply would be precisely the one that fixes it.


:::warning
**In versions up to 0.63.0, UDP export did not work on any installed appliance.** There was no VTY command to say which collector to send to, so the dataplane refused `logging enable` — and, up to 0.63.0, `commit` answered `commit complete` over that refusal. An operation that believed it was keeping legal retention records was keeping nothing.

If you run BPA mode (called `dynamic` until 0.151.0) and turned on UDP export on an earlier version, treat it as a retention gap for that period: the records from that interval do not exist. TCP export was never affected.

:::

### Checking that it is actually exporting

```
show cgnat logging       export state and where it goes
```

An `exporter` line with an address is proof that a destination exists; `exporter none` means nothing goes out over UDP, **even with the state** `**enabled**` — clearing the destination does not turn off export, it just leaves it with nowhere to go.

The same screen has one part for the TCP transport and another for syslog. Each says the collector and whether it is `connected`, `connecting` or `disconnected`, how much has been sent and how much is pending, and the `spill` line: bytes on disk, how many have already gone back to the collector and how many were discarded. A transport that is off shows as `disabled`.

Above the two, a line says who carries the TCP streams: `TCP streams carried by the log container`, the box's log container, or `TCP streams carried by the dataplane` when it is not running. In the UDP part, the `sender` line says the same for IPFIX over UDP and, when it is the dataplane, why. And each transport's `file` line says how many bytes the spill file holds now, its ceiling and how much the ceiling has already refused; the `ceiling` line under it says where the ceiling came from — the log volume, what is kept back and how many transports share it, or the fixed 256 MB — and how many days of collector outage it holds at 200 thousand subscribers.

The boot self-test also checks this, and compares two different things: what the box was told to do and what the dataplane actually has. If the configuration asks for export and the dataplane does not have it, the boot fails and says which of the two halves did not take — because a refused configuration is indistinguishable from one that is working when you only look at the file.

```
show cgnat logging       export state
show cgnat blocks        currently allocated blocks (and how many are pinned)
```

The blocks in use now; the records already exported are on the collector.

### Watching the records live

`show cgnat logging` shows counters. To see the actual records the box is exporting, one per line, as they happen:

```
monitor cgnat logging
```

```
monitor cgnat logging   Ctrl-C to stop
  each block event as the dataplane exports it, at the time its record carries.
  Whether an event reached a collector is not known one by one: the '--' lines
  say what each stream sent.
21:26:05 BOOT      this dataplane has been up since 2026-10-02 21:26:01
21:26:10 ALLOC     100.64.0.5      > 200.150.0.16    1024-17407  pool din
21:26:10 EXHAUSTED 100.64.0.12     no free block in pool din
21:26:12 RELEASE   100.64.0.5      > 200.150.0.16    1024-17407  pool din
21:26:15 -- ipfix-udp 10.0.0.2:4739  by the dataplane:  +7 sent
21:26:15 -- +30 exhaustion repeats held back
```

Each line is a block event: `ALLOC` (the subscriber received the block), `RELEASE` (returned it), `EXHAUSTED` (asked and there was no free block; one per subscriber every 10 seconds, not one per refused packet), with the subscriber IP, the public IP, the port range and the pool by name. The time is the same one that goes in the record. When the box knows the subscriber's identity (PPPoE or DHCP login), it appears right below.

The `--` lines come out every 10 seconds, only when something changed, and say per transport how much was sent, how much is waiting and how much was lost. The screen does not know whether **one** specific record reached the collector — export counts per transport, not per record — and says so in the header.

Filters, which can be combined:

```
monitor cgnat logging subscriber 100.64.0.5      only this subscriber
monitor cgnat logging public 200.150.0.16:2000   only whoever uses this public port
monitor cgnat logging event release              only one event type
monitor cgnat logging pool din                   only this pool
monitor cgnat logging seconds 60                 stops on its own after 60 s
monitor cgnat logging raw                        the wire form
```

With `raw`, each event comes out as the IPFIX record field by field (323 time, 230 event type, 8 subscriber, 225 public IP, 361/362 ports, 283 pool, 371 identity) and, if syslog is configured, the RFC 5424 line exactly as the collector receives it.

The monitor only reads: it does not stop, delay or take anything from the export. If it falls behind (a slow terminal, for example), it says how many lines it did not show.

## A block pinned by a port forward is also an event

A [Port forwarding](/s/wiki-en/doc/port-forwarding-uB5xjjtTNS) in a BPA pool pins the subscriber's block for as long as the forward exists. Pinning generates an **allocation** and unpinning generates a **release**, like any other block: in BPA mode the log is the only record of who held a block, and a block held without a record is a mapping no one can attribute afterwards.

A second forward inside a block that is already pinned does **not** generate another record — the event belongs to the block, not to the forward. Two allocations of the same block without a release between them is exactly the gap that makes a future query answer wrong.

## Why TCP exists

With UDP, the question *"did the collector receive it?"* has no answer — and the question that really matters is **"what happens when the collector goes down?"**. With UDP, the answer is silence: legal retention records disappear with nothing to indicate it.

That is exactly the case the product verifies: take the collector down and check what happens to the records.

# Naming the subscriber in the record

A court order names a person. The record names a private address at an instant. Joining the two used to require a second system and a manual step, done under pressure by whoever is on call — which is exactly the condition under which the wrong answer gets sent.

The box now carries the identity in the record itself:

```
nat
 cgnat
  identity file /etc/prisma-routing/subscribers.map
  identity none
  exit
 exit
```

The file is one subscriber per line, written by your provisioning system:

```
# comments and blank lines are ignored
100.64.0.5   joao.silva@isp
100.64.0.6   pppoe-4471
```

**Or directly from your DHCP lease file**, if you run IPoE and already have the answer:

```
nat
 cgnat
  identity dhcp-leases /var/lib/dhcp/dhcpd.leases
  exit
 exit
```

The grammar is that of ISC dhcpd. The identity is the `client-hostname` when the lease has one, and the `hardware ethernet` address when it does not — the first is what support recognizes, the second is what always exists. A lease with neither does not become an entry, and that address stays `unknown` instead of getting something made up.

**Only** `**active**` **leases count.** The file keeps every lease the server has ever written, and a `free` one still carries the name of the last client — naming a subscriber from one of those is giving a court order the wrong answer with the look of a right one. A renewed address appears several times and **the last one wins**, which is the opposite of the static map's rule; that is why there are two commands and not one that guesses from the start of the file.

**The file is read whole or refused whole.** A line that is neither a comment nor `<address> <identity>` is refused stating which line, and the table in effect does not change — a provisioning run that wrote one crooked line may have written another, and a table silently missing a subscriber is precisely the failure this exists to prevent. A repeated address is also refused: two identities for one address are two answers to the question the judge asks, and choosing one would be the box deciding which subscriber to name. A name longer than 31 characters is taken in part, and `show cgnat identity` counts how many were truncated: the subscriber exists, and a partial name is better than no record.

**Or from the accounting your BNG already sends**, if authentication is PPPoE and the answer already exists in a RADIUS:

```
nat
 cgnat
  identity radius secret <shared secret> [port <n>]
  identity radius disable
  exit
 exit
```

Without `port`, the box listens on 1813, the RADIUS accounting port. `identity radius disable` closes the listener.

Here the box is not the RADIUS server: it authenticates no one and does not answer Access-Request. It is a second destination for accounting, reading only one thing from it — which subscriber is at which address. A `Start` or an `Interim` that carries an address and a name says who is there, a `Stop` removes the name, and an `Interim` without an address changes nothing, because guessing which address it was about is exactly how a subscriber ends up named in someone else's record.

**The secret is mandatory and checked on every packet**, and a packet that does not match is discarded without reply. Without this check, anyone who reaches the port could name any subscriber at any address, and the compliance log would start taking dictation. The two refusals are counted separately — a bad authenticator is someone else's box (or this one's secret is wrong), a malformed packet is someone's broken client:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
radius accounting: listening on port 1813
  packets    2 received, 1 applied, 1 answered
  refused    1 bad authenticator, 0 malformed
```

**The secret does not come back on any screen.** `show configuration` prints `secret <set, not shown>`, and the saved file keeps the real value — the box needs to bring up its own listener after a reboot. It is the same treatment the SNMP community already has.

**The identity is taken at the instant of allocation**, not at the time the record goes out. Between one and the other the lease may have changed owner, and a record naming whoever has the address afterwards is a well-formed record, kept, and wrong.

**And the release repeats the name the allocation stated.** The block keeps the name it was announced with, and the release record reads that name back, even if the table changed in the meantime - a lease that changed owner, a RADIUS `Stop`, a rewritten map. That way either of the two records answers a court order on its own, and what it says about last month is what was true last month. When there is no stored name - a subscriber the table never had -, the release consults the table in effect at that instant.

**An address the box does not know becomes** `**unknown**`**, and the record goes out anyway.** A missing record is worse than an incomplete one, and the collector needs to distinguish "the box does not know" from "the box did not say".

**It is personal data, and nothing prints an entry.** `show cgnat identity` says how many entries exist and when the file was read - and, on a box without a table, that every record will say `unknown`:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
```

No other screen on this box carries identity. Its presence in the log is the reason the log is protected.

**On the two transports that carry it:** in syslog it goes as `subscriberId` inside the structured data; in IPFIX over TCP it goes as element **371** `**userName**`. The block record's template id went from 256 to 258 because of this — IPFIX does not allow one id to mean two sets of fields, and a collector with 256 cached would read the first bytes of the identity as a pool id. If your collector keeps templates, it will simply wait for the new one, which the box resends every minute.

The **UDP** exporter did not change: it keeps the seven RFC 8158 fields and no identity.

**IPv6-only subscriber, from a** [**NAT64 pool**](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV)**:** what names it is the `Delegated-IPv6-Prefix` (RFC 4818 attribute 123), the prefix the BNG delegated. The record carries the name of the delegation that **covers** the subscriber's prefix: a /56 delegated to each customer of a pool cut into /56s, or a /48 that covers all of a company's /56s. A delegation longer than the subscriber — a /60 inside a /56 — covers only part of it, and the record says `unknown`. A new delegation replaces any other it overlaps: the delegated prefix now belongs to that customer, and the old entry is a `Stop` that did not arrive.

**When the box itself is the BNG** (PPPoE), it records who held each inside address itself: the session history, `show pppoe history`, written at the start and the end of each session, whether or not RADIUS answers, hash-chained like the configuration trail and kept on the same log volume. The inside address and the instant of a block record lead to the subscriber with `show pppoe history address <address> at <time>`; see [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I).

**Accounting is read every second, with or without export on.** Before, it was only read after the first IPFIX template went out — up to one template interval after `logging enable` —, and every block allocated in the meantime went out `unknown` even though the BNG had already said who it was.

# When your collector only speaks syslog

Most ISP collectors read syslog and nothing else. The same events go out as **RFC 5424** lines, without changing what is recorded: one record per allocation and per release, never per flow.

```
nat
 cgnat
  logging syslog 10.0.0.9 enterprise 44444
  exit
 exit
```

An allocation line arrives like this:

```
<134>1 2026-09-18T02:40:59.123Z cgnat-sp-01 prisma-cgnat - BLOCK-ALLOC
[cgnat@44444 natEvent="16" subscriber="100.64.0.5" public="200.150.0.16"
portStart="1024" portEnd="1027" pool="0" subscriberId="joao.silva@isp"]
100.64.0.5 -> 200.150.0.16 ports 1024-1027 pool 0
```

(broken here into three lines to fit the page; it arrives as a single line.)

The field that comes after `prisma-cgnat -` says what the line is, and it is what you filter on:

| Name | Event |
|------|-------|
| `BLOCK-ALLOC` | block allocated (`natEvent` 16) |
| `BLOCK-RELEASE` | block released (`natEvent` 17); the sentence at the end says `released` in place of the arrow |
| `PORTS-EXHAUSTED` | ports exhausted (`natEvent` 12) |
| `BOOT-MARKER` | the restart marker, with the instant this incarnation of the dataplane started |

`subscriberId` always comes: with the name from the identity table, or `unknown` when the box does not know who was at the address.

**The time is the same as the IPFIX record's, with the same millisecond precision, in UTC.** That is what lets you put the two side by side: a log whose clock cannot be compared with the other corroborates nothing — and corroborating is the reason a second transport exists.

**The enterprise number is yours, and there is no default.** RFC 5424 reserves a structured data name without an `@enterprise` suffix for names registered with IANA, and this product does not have one. Making one up would put, in every operator's log, a name that tomorrow means something else to whoever registers it. So the box **refuses** the command without `enterprise <n>` — at the prompt, where it can be fixed, and not in a year of lines the collector interpreted wrongly.

The transport is TCP, with octet-counting framing (RFC 6587): the length and a space before each line. The default port is 601. The same applies as for IPFIX over TCP — if the collector goes down, the bytes go to a spill file on the box itself and come back on reconnection, in order. Each transport has its own file.

Both can be on at the same time: the ISP's collector reading syslog and another reading IPFIX. `logging syslog disable` turns off only syslog.

| You typed | The box says |
|-----------|--------------|
| `logging syslog 10.0.0.9` | `an enterprise number is required`, with the reason |
| `... enterprise 9 sideways 2` | `not an option of this statement`, listing those that are |
| `... enterprise 9 port 70000` | `port is 0-65535` |
| `... enterprise 9 facility 24` | `facility is 0-23` |

# See also

* [IPFIX logging and audit trail](/s/wiki/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — the page that brings this subject together
