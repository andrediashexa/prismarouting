# Prisma Routing - Architecture

## TL;DR

CGNAT that maps each subscriber to a **contiguous port block** on a public
address. In **deterministic** mode that mapping is a formula, so it needs no
allocation log and no shared state — which is also what lets both traffic
directions shard across workers without a lock. In **dynamic** mode blocks are
allocated on demand and every allocation is logged, trading log volume for
IPv4 savings.

Protocols that carry a transport address in their payload get an
**application-level gateway**, switchable per pool, which rewrites the payload
and never guesses: anything it does not fully parse is passed through and
counted.

A subscriber who needs to be reached from outside gets a **static port
forward**: one inbound port pinned to one of its sockets, on its own public
address and inside its own block, reserved so the allocator can never hand it
to anything else.

**uRPF**, off by default, refuses a source that does not route back the way it
came — the difference between a log that is answerable and one that is
confidently wrong.

**Bypass lists** let named sources and destinations through untranslated,
taking no port and creating no session.

**Utilisation observability** shows the pool filling as a distribution, and
raises one alarm per subscriber that crosses a threshold — ahead of the
exhaustion event, which only reports that a customer has already lost traffic.

**Per-subscriber bounds** cap how many sessions one subscriber may hold and how
fast it may open them, so an infected host is bounded and its neighbours are
not — and so the operator has a counter to point at.

**MSS clamping**, also off by default, lowers the handshake so that segments
fit the narrowest link on the path, which removes the "some sites do not load"
ticket that broken PMTUD produces.

The Python model in `ref/` is the specification; the C implementation is
checked against it on every build.

> The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**,
> **SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **MAY**, and **OPTIONAL** in
> this document are to be interpreted as described in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | A VPP plugin translating RFC 6598 subscriber addresses to public addresses using per-subscriber port blocks. |
| **Why** | To make CGNAT auditable without per-flow logging, and to keep the return path free of shared lookup state. |
| **Who** | Written for ISP operators; the algorithm is auditable by whoever answers a court order. |
| **When** | Translation happens in the dataplane per packet; block assignment happens once per subscriber (deterministic) or per session burst (dynamic). |
| **Where** | On the `ip4-unicast` feature arc, after shallow virtual reassembly and before `ip4-lookup`. |
| **How** | Address sets are indexed densely; a reciprocal multiply replaces integer division on the datapath. |
| **How much** | 512-port block ⇒ 126 subscribers per public IP. 200k subscribers ⇒ a `/21` in deterministic mode. |

## Design decisions

| # | Decision | Choice | Rationale |
|---|----------|--------|-----------|
| D1 | Dataplane base | In-tree-style VPP plugin | Inherits FIB, ARP/ND, fragmentation, ICMP, tracing, API and BGP via `linux_cp` |
| D2 | Mapping modes | Deterministic **and** dynamic (BPA), per pool | Deterministic gives zero logging; dynamic saves IPv4 |
| D3 | Default mapping policy | `interleaved` | Smaller blast radius when a public IP is blacklisted |
| D4 | Worker sharding | VPP handoff, keyed on subscriber index | Guarantees both directions land on the same worker |
| D5 | Pool addressing | Sets of non-contiguous prefixes | Real provider IPv4 is fragmented; a single aligned prefix would rule out most deployments |
| D6 | Control plane | FRR over `linux_cp`/`linux_nl` | Both plugins ship with VPP 26.06; FRR needs no modification |
| D7 | Configuration | Single VTY (`prismash`) | Operators expect `configure terminal` and `write memory` covering routing and CGNAT together |

## The mapping

A pool defines two **address sets** and a block size. Each set is a list of
possibly non-contiguous prefixes presented as a dense index space `[0, count)`.

```mermaid
flowchart LR
    A["Subscriber<br/>100.64.0.5"] --> B["dense index<br/>sub_idx = 5"]
    B --> C{"policy"}
    C -->|interleaved| D["pub_idx = sub_idx mod n_pub<br/>blk_idx = sub_idx div n_pub"]
    C -->|blocked| E["pub_idx = sub_idx div blocks_per_ip<br/>blk_idx = sub_idx mod blocks_per_ip"]
    D --> F["public address + port range"]
    E --> F
```

Requirements:

* Prefixes within a set **MUST NOT** overlap. Overlap breaks the
  address↔index bijection, and a broken bijection means one subscriber is
  logged as another — a compliance failure, not merely a bug. Overlapping
  prefixes **MUST** be rejected at configuration time.
* Adjacent prefixes **SHOULD** be merged, which shortens the datapath search.
* `block_size` **MUST** be a power of two.
* Pool capacity **MUST NOT** exceed 2^28 subscribers, which bounds the
  reciprocal multiplication below 2^61 and keeps it inside `u64`.

### Why `interleaved` is the default

With `interleaved`, consecutive subscribers land on **different** public
addresses. If one public address is blacklisted, the damage spreads thinly
instead of taking down an entire neighbourhood behind one OLT.

### Division on the datapath

`outside.count` is arbitrary once pools accept fragmented prefixes, so the
split cannot rely on shifts alone. A reciprocal multiply is precomputed per
pool; when the divisor happens to be a power of two, a shift is used instead.
`ref/check_magic.py` proves the reciprocal exact for 1074 arbitrary divisors
up to 266 million, with the worst intermediate product at 61 bits.

## Sharding

Session state and the per-subscriber port bitmap are per-worker and lock-free.
That is only safe if **both directions of a subscriber reach the same worker**,
and NIC RSS gives no such guarantee: outbound hashes on the private address,
inbound on the public one.

```mermaid
sequenceDiagram
    participant N as NIC (RSS)
    participant H as bpa-*-handoff
    participant W as Owning worker
    N->>H: packet (any worker)
    Note over H: in2out — index from source address<br/>out2in — index from (public address, port)
    H->>W: enqueue to bpa_owner_worker(index)
    Note over W: session table and port bitmap<br/>are worker-local, no lock
```

* Both handoff nodes **MUST** compute the same owner for a given subscriber.
* The worker count **MAY** be any value; the same reciprocal used for the pool
  split removes the power-of-two requirement.
* With no workers configured, the CLI **MUST** install the translation node
  directly on the arc — a handoff would be a frame-queue round trip for
  nothing.

The out2in direction resolves the owner by arithmetic alone. This is why the
deterministic mapping matters beyond logging: without it the return path could
not find its owner without consulting a structure shared across workers, and
the lock this design avoids would come back through the side door.

## Dynamic mode (BPA, bulk port allocation)

Blocks are allocated on first flow and returned after a hold-down period.

Block allocation would be shared state across workers. Instead the block space
is **partitioned**: worker `w` allocates only blocks where
`block_idx mod n_workers == w`. Because a worker only ever hands a subscriber a
block from its own slice, the two handoff formulas agree — and in deterministic
mode `block_idx == sub_idx`, so one line of code serves both modes.

* Hold-down **MUST** be non-zero in production. Without it a subscriber who
  pauses for a second churns a release and an allocation, and **each of those
  is a log record**. Hold-down is the primary lever on log volume.
* Oversubscription is measured **per worker**, not globally. One slice **MAY**
  exhaust while another still has free blocks.
* A block carrying a [static port forward](#static-port-forwarding) is
  **pinned**: no hold-down releases it and no other subscriber is given it,
  for as long as the forward exists. `show bpa blocks` counts pinned blocks
  apart from blocks in use, because an operator reading a pool that looks full
  needs to know how much of it no hold-down will ever give back.

### The capacity such a pool can promise

`capacity = outside.count × blocks_mapped` counts blocks, and with workers
those blocks are in slices a subscriber cannot cross. A subscriber's slice is
fixed by `bpa_owner_worker()`, which is arithmetic on the offset of its own
address within the inside set - not a counter - so nothing balances the two,
and a subscriber can be refused with blocks standing free next door
([#210](https://github.com/andrediashexa/hexarouting/issues/210)).

`bpa_pool_guaranteed()` in `src/plugins/bpa/bpa_pool.h` is the number an
operator sizes against: the largest *n* for which **every** set of *n*
subscribers is served. A worker refuses only when more inside addresses map to
it than it has blocks, so that is the smallest slice among the workers that can
be crowded, and the whole usable set when none of them can be - a pool of 12
blocks in front of 8 inside addresses serves all 8 at any worker count, and
`capacity / n_workers` would understate it by half. It is one holder with three
readers: `show bpa pool` prints it below the ceiling, `bpa_pool_details`
reports it beside `capacity`, and `test/test_bpa_pool.c` asserts it against a
simulation of the slices rather than against the formula written twice.

* Reporting it is **not** a fix for the refusal, and does not pretend to be.
  Of the two that are - assign a subscriber to the worker holding a free
  block, or let a worker borrow from its neighbour's slice - the **second was
  chosen**, and it is `rebalance enable`, off by default. See *Lending a
  block* below; with it off, the floor is the number to size against.
* Re-partitioning is not a third option. Measured over 2800 combinations of
  blocks, inside addresses and worker count, **no** split of the blocks among
  the workers guarantees more than the even split already does: with a
  subscriber's worker fixed by arithmetic, the adversary crowds whichever
  slice is thinnest.
* The loss is **zero** when inside addresses are handed out contiguously from
  the bottom of the range, which is a DHCP pool filling upward, because
  `sub_idx mod n_workers` then cycles perfectly. It is severe only for small
  pools on many workers - which is dynamic mode's own deployment, since
  dynamic mode is chosen to save IPv4.

### Lending a block

The block moves, and the subscriber does not. `bpa_handoff.c` needs the owner
of a packet computable **from the packet alone**, by arithmetic and with no
shared table - that property is why the reverse path works at all - so moving
the subscriber is not available.

**Where the move happens is what makes it cheap.** `bpa_expire_process`
already takes `vlib_worker_thread_barrier_sync()` once a second to reap idle
blocks, and under that barrier every worker's slice is quiescent by
construction: no new lock, no atomic on the packet path, and
`bpa_dyn_acquire()` untouched, which is what keeps the fast path at the
clocks `lab/throughput.sh` measures. What it costs is **latency**: a
subscriber whose slice is empty is refused until the next tick and served
after it. Against being refused for ever while blocks sit free, that is the
trade.

**What decides.** `bpa_rebalance.c`: counters in, moves out. A lender keeps
what its own refusals need, a borrower asks only for what it cannot serve
itself, the fullest lends to the neediest, ties go to the lower index, and
the plan stops at eight moves a tick because every move is a write into two
slices while the world is stopped.

**The lender's side.** A lent block is a **third state**, `BPA_LENT` in
`owner[]`: not free, and not held by any subscriber this slice knows. Both of
the other two answers lose the block - free, and this slice hands it to a
subscriber the borrower is already translating; held, and the reap releases
it and the release record names a sentinel as a subscriber. It is out of the
free list and out of `by_sub`, so every candidate search passes over it
without being told to, and `n_lent` keeps `free = n_local - n_alloc - n_lent`
exact. `show bpa blocks` says so when there is any:

```
  thread 0: 2/5 blocks in use, ...
             1 lent to another thread, so 1 of this slice is neither in use nor free here
```

**The return path is where the loan has to be written down.** A reply steers
by arithmetic: `bpa_reverse_sub()` turns (public address, port) into the
block's own index, and a dynamic block is owned by the worker that index is
congruent to - which is exactly why a subscriber may only be given a block
congruent to itself. A lent block breaks that on purpose, so the reply for it
would arrive at the **lender**, whose session table was never going to hold
it.

So `bpa_main`'s loan book - `(pool, block) -> the worker holding it now` - is
read on the handoff, which is the last place a packet can still be sent
somewhere else. It is written only under the barrier, by the rebalance.

**A box that has never exhausted a slice pays one load and a comparison
against zero**, not a hash lookup: `n_lent_total` is tested before anything
else, and it is zero on every box with no loans. A pool being replaced gives
up its entries with it, because the next pool created takes the same index and
its blocks start at zero too.

### What it costs, and why it ships off

The mechanism works: a subscriber refused with blocks free next door is
served **one tick later**, from a block another worker lent -
`lab/dynamic.sh` drives exactly that and asserts it.

It is **off on a box nobody has told**, and that is a measurement rather than
caution. Every setting that lends eagerly enough to serve that subscriber
also lends a block the lender's own next subscriber wants:

| what the lab's three-block pool did | allocations | refusals |
|---|---|---|
| with the mechanism off | 3 | 1 |
| lending a block that is free right now | 2 | 2 |
| lending only above a recent high-water mark | 2 | 2 |

A loan returned on the next tick avoids that and buys nothing: the block is
available for one second, and a DNS client retries in about a second while a
TCP SYN is retransmitted at 1 s and 3 s. Measured - the box lent a block at
09:48:51 and took it home at 09:48:52, with the retry still coming.

So the block is kept for five ticks once lent (`BPA_LOAN_GRACE_TICKS`), a
refused subscriber stays demand for five ticks after its last refused packet
(`BPA_DEMAND_WINDOW`, below), and the whole thing waits behind
`rebalance enable` under the VTY's `nat` > `cgnat`. Which side of that trade
an operator wants is a decision about their traffic, and the numbers above
are what it should be taken on.

**Turning it on is configuration** (#633). Until 0.156.8 it was the dataplane
command `bpa rebalance enable` and nothing else: no line in the running
configuration, none in the saved file, so a dataplane restart or a reboot
turned it off and nothing said so. It is a statement now:

```
prisma# [edit nat / cgnat] rebalance enable
prisma# [edit nat / cgnat] commit
```

It reaches the plugin as `bpa_rebalance_set` and comes back from
`show bpa config` as `cgnat rebalance enable`, which is what puts it in
`show running-config`, in the file `save` writes and in every rollback
revision. `system dataplane restart` restarts `prisma-routing.service` with
the dataplane, and that unit is `prismash --load` of the saved file - the
same path the boot takes - so the setting comes back with every other one;
`lab/dynamic.sh` restarts VPP, reads it off first (the control) and on again
after the load. `rebalance disable`, or a rollback to a revision without the
line, turns it off: off is the default, and a default is left unsaid, so
`config.globals_defaulted()` sends the `disable` a missing line means. Blocks
already lent stay where they are once it is off - the tick that would return
them is the one the switch stops. `show cgnat blocks` opens with the state,
over the pools:

```
rebalance off: a worker serves its subscribers from its own slice only
```

and `rebalance on, and idle: ...` on a box with one worker, where the tick
returns before it reads a counter. **The default stays off** until #632's
even-load measurement says otherwise.

**Under subscribers that retry on their own schedule** (#475's bench,
`sh tools/lab.sh bench3vm uneven off|on`, measured 2026-10-20). The 0.155.0
ISO upgraded to the published 0.155.15, 3 workers, the bench's pool (120
blocks, 40 a slice). 160 subscribers, deliberately uneven: 80 on worker 0's
slice, 56 on worker 1's, 24 on worker 2's. Each has sessions on a schedule
fixed by a seed alone (online 30-90 s, offline 15-60 s, 600 s in all, so the
three slices are asked for about 54, 37 and 16 blocks at once); a refused
attempt is a 4 s connect (three SYNs) and then a 1 s backoff doubling to 32 s,
jittered, until the session's window closes. A window is *never served* if
no attempt in it got through:

| Seed, rebalance | windows served | never served: worker 0 / 1 / 2 | worker 2's windows refused first | `show bpa blocks` allocations / refusals | blocks lent |
|---|---|---|---|---|---|
| 210, off | 961, 964 of 1044 | 82 / 1 / 0, 80 / 0 / 0 | 0, 0 | 970 / 3810, 967 / 3848 | - |
| 210, on | 1027, 1032 | 16 / 1 / 0, 12 / 0 / 0 | 5, 5 (served after a median 18-19 s) | 1031 / 2200, 1039 / 2235 | 21, 21, all in the first 10 s |
| 210, on 180 s in | 1022, 1022 | 21 / 1 / 0, 21 / 1 / 0 | 1, 0 | 1028 / 1727, 1029 / 1568 | 106, 211, through to the end |
| 475, off | 951 of 1022 | 70 / 1 / 0 | 0 | 958 / 3713 | - |
| 475, on | 986 | 36 / 0 / 0 | 4 | 989 / 2696 | 20, all in the first 10 s |

That table is the rebalance **before #611**. With real retries the lab's result turns round: on, worker 0's slice went
unserved in 12-36 windows instead of 70-82, the box made 3-7% more
allocations and refused 27-59% fewer packets, and the lender paid four or
five of its 155-158 windows refused at first and served after a median of
18-20 s, none unserved. (The host was shared with other agents' labs, load 2.3-7.1;
the off and on runs alternated, and each pair agrees to within five
windows.)

**And the demand the tick read was not the delta its comment promised**
([#611](https://github.com/andrediashexa/hexarouting/issues/611)).
`n_exhausted - n_exhausted_seen` was advanced only by what was lent, so a
refusal no loan answered stayed demand for ever, and it was counted per
refused **packet** (a SYN and its retransmits are three). Three things
followed, each in the runs above: a lender refused once - here because it
had just lent 21 of its 40 blocks while its own subscribers were still
arriving - read `demand > free` from then on and never lent again (every
loan of the on runs was in their first ten seconds; the log read
`demand 1835/300` nine minutes later); `n_exhausted_seen` did not move while
the switch was off, so `bpa rebalance enable` on a running box started from
every refusal since boot (`demand 1048/242` on the first tick); and a
borrower with standing demand gave a loan back after five idle ticks and
borrowed it again at once - 192 of the 211 loans of one run went home
unused, 127 of them lent again within ten seconds. So the gain above was
real, but it was the arrival's one-off grab, or a lend-and-return loop,
rather than a steady rebalance. The log line also printed workers 0 and 1
only, and on this bench the lender is worker 2.

**What the demand is now** (`bpa_demand.h`): the **distinct subscribers** a
slice refused in the last five ticks that still hold no block. The worker
notes the subscriber on the refusal branch of `bpa_dyn_acquire()` - a
128-slot open-addressed table inside the slice, at most 64 entries (a tick
cannot lend more than 8 moves of 8 blocks anyway), 16 probes at most, 776
bytes per worker per dynamic pool - and the tick, under the barrier it
already holds, drops every entry that now holds a block or is older than
the window and rebuilds the table. An extension refusal ages out instead,
since that subscriber held a block all along. While the switch is off the
tick empties the table every second, so enabling it starts from the last
second rather than from boot. The borrower's demand is less the loans it
already holds free (a refused subscriber that has not retried yet is
answered by the block waiting for it), and an idle loan does not go home
while its slice still wants one - which ends five ticks after the last
refusal at most. The log line prints every worker.

**What it costs on the packet path.** A served packet runs no new
instruction: the note is inside the `PREDICT_FALSE` branch that already
counted `n_exhausted`, and the table sits at the end of `bpa_dyn_t` so no
field the fast path reads moved (beyond the eight bytes `n_exhausted_seen`
took). A refused packet, measured with `make bench-dyn BENCH_BEFORE=origin/master`
(the whole `bpa_dyn_acquire()` on a full slice, median of 51 batches of
65536, eight alternated runs on the shared build host): 15.1 ns before and
15.3 ns after for one subscriber retrying or 48 cycling, and 15.1 against
17.7 ns with the table full, every packet probing its 16 slots and
counted as overflow - the worst a refusal can pay.

**Measured again on the same bench** (2026-10-20/21, the 0.155.0 ISO
upgraded to an artifact built from the fix, plugin `e7589f1d`, same
schedule, seeds and retries; off and on alternated, host load 2.2-3.9):

| Seed, rebalance | windows served | never served: worker 0 / 1 / 2 | worker 2's windows refused first | `show bpa blocks` allocations / refusals | blocks lent |
|---|---|---|---|---|---|
| 210, off | 964, 967 of 1044 | 79 / 1 / 0, 75 / 2 / 0 | 0, 0 | 972 / 3826, 974 / 3791 | - |
| 210, on | 1036, 1039 | 2 / 4 / 2, 2 / 1 / 2 | 13, 11 (served after a median 6 s) | 1044 / 758, 1046 / 724 | 100, 101, every minute of the run |
| 210, on 180 s in | 1021 | 21 / 1 / 1 | 3 | 1031 / 1515 | 78, every minute from the third |
| 475, off | 955 of 1022 | 66 / 1 / 0 | 0 | 957 / 3761 | - |
| 475, on | 1015 | 2 / 3 / 2 | 14 (median 9 s) | 1027 / 754 | 104, every minute |

Against the table above: on from the start, the crowded slice went unserved
in **2 windows of 506-525** instead of 12-36 (and 66-79 off); all three
slices together in 5-8 windows instead of 12-36 (67-80 off); the box made
7% more allocations than off and refused 80% fewer packets (27-59% fewer
before). The loans no longer stop after ten seconds: 100-104 in a run, in
every minute, the demand peaking at 21-23 subscribers on worker 0 instead of
growing to 1835. Turned on 180 s in, the first tick read `demand 6/0/0`
rather than `1048/242`, and the 21 unserved windows on worker 0 are the
three minutes it was off (21 in the old runs too, which then got no better).
Of the loans that went home, 4-10 a run were lent again within ten seconds
(127 of 192 before), each on a refusal that arrived after the slice's window
had emptied.

**What the lenders pay**, and it is more than before because they now lend
all the way through: worker 2's subscribers were refused at first in 11-14
of 155-158 windows (5 before, 0 off), served after a median of 6-9 s, and
1-2 of those windows went unserved; worker 1, which both lends and borrows,
1-4 unserved of 361 against 1-2 off. Five to eight windows unserved in all
against 67-80 off.

**Whether it becomes the default** is the maintainer's decision, not this
bench's. What the bench says: on this uneven load the fixed rebalance turns
a slice that leaves 13-15% of its subscribers' sessions unserved into one
that leaves 0.4%, for 7-9% of the lender's sessions refused at first
(served after a median 6-9 s) and about 1% unserved.
**On an even load it buys nothing, and costs a little**
([#632](https://github.com/andrediashexa/hexarouting/issues/632), measured
2026-12-01). The same bench, the 0.156.0 ISO upgraded to the published
0.156.7, the same schedule and retries, `BENCH_EVEN=1` with the same number
of subscribers on every slice, at two loads: 54/53/53 (each slice asked for
about 34 of its 40 blocks at once, so it runs out only at a peak) and
80/80/80 (about 50 of 40, so all three run out together). Off and on
alternated, host load 2.3-4.5:

| Set, seed, rebalance | windows served | never served: worker 0 / 1 / 2 | `show bpa blocks` allocations / refusals | blocks lent (went home unused) |
|---|---|---|---|---|
| 54/53/53, 210, off | 1049 of 1050 | 0 / 1 / 0 | 1054 / 711 | - |
| 54/53/53, 210, on | 1046 | 0 / 1 / 3 | 1062 / 649 | 55 (0) |
| 54/53/53, 475, off | 1025 of 1027 | 1 / 0 / 1 | 1035 / 869 | - |
| 54/53/53, 475, on | 1021 | 3 / 2 / 1 | 1036 / 781 | 57 (16) |
| 80/80/80, 210, off | 1329 of 1564 | 82 / 73 / 80 | 1344 / 9740 | - |
| 80/80/80, 210, on | 1320 | 77 / 112 / 55 | 1339 / 9921 | 12 (0) |
| 80/80/80, 475, off | 1322 of 1542 | 69 / 72 / 79 | 1333 / 9934 | - |
| 80/80/80, 475, on | 1286 | 77 / 106 / 73 | 1310 / 9863 | 17 (1) |

Near full, it lent 55-57 blocks a run to answer peaks and refused 9-10%
fewer packets, but left 4-6 windows unserved against 1-2 off: a block lent
at one slice's peak is missing at the lender's next one. With every slice
short, there is nothing spare to lend - 12-17 loans in ten minutes - and
what it lends only moves the shortage: worker 1 went unserved in 106-112
windows on against 72-73 off, worker 2 the better for it, and the box as a
whole 9-36 windows (0.7-2.7%) worse. So **on is never better on an even
load and sometimes slightly worse**, against 66-79 unserved windows turned
into 2 on the uneven one. It stays off by default: it is for a box whose
`show cgnat blocks` shows one worker refusing beside another with blocks
free, which is the case it was built for.

### Dynamic mode under real traffic (#475)

Every lab above drives BPA with VPP's packet generator. `lab/bench3vm.sh`
([#475](https://github.com/andrediashexa/hexarouting/issues/475)) puts the
**released ISO** between hosts that open real connections, on this build
machine: three qemu/KVM guests on two bridges that exist only inside the lab's
container, with no address and no uplink, so no test packet leaves the host.
Run it with `sh tools/lab.sh bench3vm`; `TESTING.md` says how it is kept and
what its `off` run does.

**The conditions**, measured on 2026-10-11 and 12:

| | |
|---|---|
| Box | `prisma-routing-0.153.0.iso` (sha256 `57d0b3a2...`, checked against the published one), installed unattended in 149 s, booted from disk, configured through `prismash`. 4 vCPU (3 workers), 6 GB, virtio-net with vhost, 3 queues per data card, MTU 1500 |
| Pool | `prefix-outside 203.0.113.0/29` (8 addresses), `block-size 4096`, ports 1024-65535: 15 blocks an address, 120 in all, 40 in each worker's slice. `mode bpa`, `policy interleaved`, `block-holddown 5`, `timeout udp 20` (below the RFC floor on purpose, so a round of churn takes seconds), syslog to the internet guest |
| Subscribers | Debian 12, 2 vCPU, 1 GB: 240 addresses in `100.64.0.0/22`, each holding one TCP connection to the internet guest and sending one UDP datagram from the same address; leaving is a reset |
| Internet | Debian 12, 2 vCPU, 1 GB: a server that writes down the public address and port each connection **arrived from**, a syslog collector, iperf3 |
| Host | Xeon E5-2680 v4, 16 threads, **shared** with other agents' labs (load 4.7 before a run, up to 11.8 during it) |

**BPA across real NICs.** Four runs, identical in every count that is not
a throughput:

| What | Measured |
|---|---|
| The pool filling | 120 of 240 subscribers got through, 120 were refused at their SYN and never reached the internet; every slice 40/40, `480 refusals` (four SYNs each) |
| What the internet saw | 600 connections (960 with 12 rounds of churn), every one from a pool address; each subscriber's TCP and UDP from the same public address |
| The records | 300 `BLOCK-ALLOC` and 239 `BLOCK-RELEASE` lines (480 and 419); for **every** connection the internet logged, "who held this address and port at that instant", asked of the records alone, names exactly the subscriber the internet heard from; every allocation was used by its subscriber |
| The box's own reading | `show bpa subscriber` agrees with the internet for every subscriber holding a block at the end (61) |
| The transport | 660 syslog lines written and 660 received (1020 and 1020), none pending, none dropped |
| Blocks back | after a reset and the 20 s UDP timeout plus the 5 s hold-down, every departing subscriber's block was released and reused: 239 releases for 239 departures |

The `off` run makes the pool `mode deterministic` and nothing else: the
connections still cross, and five checks go red - the pool never fills on
demand, no block comes back, no record arrives, no connection can be traced
from the records, and there is no allocation to have been used.

**How evenly a dynamic pool spreads subscribers over its addresses**
(asked on 2026-09-30). Holders per public address, `203.0.113.0` to `.7`,
read from `show bpa subscriber` for all 240 subscribers. A churn round is half
the holders leaving at random and 30 idle subscribers arriving:

| When | Holders | Per address | max/min | the most even possible |
|---|---|---|---|---|
| fresh pool, 60 joined | 60 | 8 8 8 8 7 7 7 7 | 1.14 | 1.14 |
| full | 120 | 15 each | 1.00 | 1.00 |
| after round 1 | 90 | 10 10 10 10 12 13 13 12 | 1.30 | 1.09 |
| after round 6 | 61 | 6 9 7 7 7 10 8 7 | 1.67 | 1.14 |
| after round 12 | 61 | 7 7 5 7 10 9 7 9 | 2.00 | 1.14 |

Round 6 measured 1.67, 1.14, 2.2 and 2.0 in four runs (0.153.0, before #603):
the fresh spread is the formula's, and after churn it drifts. The reason is the free list: each
worker's free blocks are a **stack** (`vec_add1` on release, `vec_pop` on
allocation in `bpa_dyn.c`), so an arrival takes the block the last leaver
gave back, on whatever address that was, and nothing pulls the counts back
together. `lab/bench3vm_model.py` replays the same churn over a model of the
slices and the stack: a mean max/min of **2.25** after 6 rounds and **2.19**
after 12 (500 runs), against **1.14** if each worker took a free block from
the address with the fewest holders. That is the number #475 asked for
before proposing the change.

**The least-loaded choice
([#603](https://github.com/andrediashexa/hexarouting/issues/603)).** Since
0.153.5 an arriving subscriber on a dynamic `policy interleaved` pool takes a
free block of its worker's slice on the public address with the **fewest
subscribers in the whole pool**, the lowest address on a tie, and on that
address the block that has been free longest. `ref/bpa_model.py`
(`DynamicSlices`) is the rule; `test/test_bpa_dyn.c` replays five churned
pools generated from it (`ref/gen_dyn_vectors.py`, 5259 operations) and gets
every block the model gives, under the new rule and under the stack it
replaced; `test/test_dyn_spread.py` holds the rule to the bench's churn over
300 seeds. `policy blocked` (which fills one address first by design) and a
deterministic pool's reserve keep the stack.

| Rule, bench's pool, 300 seeds of its churn | mean max/min after round 6 | runs from round 6 on above 1.14 |
|---|---|---|
| stack (before #603) | 1.60 | most; some reach 2 or more |
| each worker evens out its **own** share | 1.44 | - |
| a per-worker copy of the pool's loads, refreshed once a tick | 1.16 (1.5 at worst) | - |
| **the pool's loads, exact** (what the box does) | **1.143** | **none** |

The two middle rows are why the count is pool-wide and exact: three workers
each keeping their own share even still stack their surpluses on the same
addresses, and three workers reading the same stale minimum all put their
next subscriber there.

**How it is kept, and what it costs.** Each public address has one counter
per worker, written only by that worker's slice, so the pool-wide count is a
row sum and an allocation takes no lock. Each slice keeps its free blocks in
a doubly linked list per address (a named block - a pin, a pair, a stride, a
loan - leaves in constant time) and a tournament over the addresses whose
entries are (load as last read, address) in one 64-bit word, so the root is
the rule. A load another slice **lowers** (the reap, a pin, an unpin: all on
the main thread under the barrier) is announced with one bit per address per
worker, read back before the next choice; a load another worker **raises**
needs no message, because an entry that is too low can only make an address
win wrongly, and the winner is re-read and corrected until it reads true.
Memory per worker per pool: 28 bytes a public address and 8 a block of the
slice - 544 bytes on the bench's /29, about 4.4 MB on a /16 of 4096-port
blocks at three workers - plus, per pool, 4 bytes per address per worker for
the counts.

What it costs, measured with `make bench-dyn BENCH_BEFORE=origin/master`
(`test/bench_bpa_dyn.c`: three workers' slices held half full and churned in
batches, the workers taking turns so every allocation pays for draining what
the others released; the allocator's own work, without the subscriber hash;
one thread, so no cross-core contention; Xeon E5-2680 v4, shared, median of
200 batches):

| Public addresses | Stack: allocate / release | Least-loaded: allocate / release |
|---|---|---|
| 8 (the bench's /29) | 3.8 ns / 4.9 ns | 93-135 ns / 61-83 ns |
| 256 | 2.2 ns / 3.0 ns | 132-170 ns / 73-92 ns |
| 1024 | 3.3 ns / 4.4 ns | 156 ns / 76 ns |
| 4096 | 7.2 ns / 9.7 ns | 200-204 ns / 93 ns |
| 65536 | 8.9 ns / 17.2 ns | 392-402 ns / 266-275 ns |

So two orders of magnitude over the stack, and still **2.5 to 10 million
allocations a second per worker**: an allocation is once per subscriber
arrival after its hold-down, not per packet or per session, and each one is
already a log record. Bounded: a choice replays at most log2 of the address
count matches per address it re-reads, and re-reads only what other slices
moved since it last chose. The ranges are two runs on the shared host. The
first version - keys in a separate array, every other worker told about every
arrival with a locked instruction - measured 140-774 ns an allocation; the
table is after both were removed.

**On the bench**, `BENCH_UPGRADE=<artifact>` installs the released medium and
upgrades it to an artifact built from the tree, and `lab/bench3vm_check.py`
now asserts the spread instead of printing it: fresh, full, and every churn
round from the sixth within one subscriber per address of the most even
spread possible. Measured on 2026-10-12, twelve rounds each, the released
0.153.0 medium in both:

| Run | after rounds 1-12 (max/min) | verdict |
|---|---|---|
| upgraded to this change (`BENCH_UPGRADE`) | 1.091, 1.111, 1.125, 1.0, then **1.143 at every round from 5 to 12** - each the most even possible | `LAB PASSED` |
| as released (the stack) | 1.444, 1.375, 1.429, 1.5, 1.5, 1.5, 1.5, 1.5, 1.333, 1.143, 1.8, 1.667 | 6 rounds red |
| `off`, upgraded (the pool deterministic) | - | the five BPA checks red, as before |

The upgraded box's per-address counts after round 12 were 8 8 8 8 8 7 7 7;
the released box's were 6 7 8 7 8 8 7 10.

**Throughput, as a sanity number and not a NIC benchmark.** Virtio through
vhost on a shared build machine; what limits it is the host's packet copying
and whoever else is running, as #475's Proxmox rounds found.
[#28](https://github.com/andrediashexa/hexarouting/issues/28) is the real
measurement. Eight subscribers, 20 s each:

| Traffic | Through the box | Into the inside card | Lost |
|---|---|---|---|
| TCP, 1500-byte frames, 8 streams | 4.77, 3.70, 4.05, 5.19 Gbit/s | 413, 321, 351, 449 k packets/s | 19-24 k `dpdk tx failure` on the outside card, matching the senders' 22-26 k retransmits |
| UDP, 64-byte payloads, 8 streams | | 139, 160, 115, 109 k packets/s | 15-31% of datagrams; 23-170 k of them are the outside card's `dpdk tx failure` |

**The handoff share per worker** (cf.
[#487](https://github.com/andrediashexa/hexarouting/issues/487)), from
`show errors` with the counters cleared before each run:

| Traffic | Handed to another worker |
|---|---|
| TCP | 17 of 8.3 M, 19 of 6.4 M, 17 of 7.0 M, 19 of 9.0 M - every worker under 0.001% |
| UDP, one way | 52%, 49%, 59%, 52% of all packets; per worker from 0% to 79% |

#487 places each RX queue on the thread of its TX twin, and the host's tap
steers a flow to the queue the guest last transmitted it on - so a flow the
owner **answers** (TCP's ACKs) comes back to the owner, and #487's figure
holds. A flow with no return traffic is steered by the host's hash, which
knows nothing of owners, and about half of it crosses workers - with the
handoff's queue overflowing at that rate (`packets dropped by congestion`,
2150 in one run). That is [#29](https://github.com/andrediashexa/hexarouting/issues/29)'s
subject on a real NIC too: RSS by a hash the box does not choose.

### A card that delivers to the owner

On a ConnectX-3 the box does choose it
([#29](https://github.com/andrediashexa/hexarouting/issues/29)). The owner is
`sub_idx % n_workers`, and with 2, 4, 8 or 16 workers that is the low bits of
an address in both directions: the subscriber's own on the way out, and the
**public** address on the way in, because an interleaved pool numbers a block
`blk * addresses + pub_idx`. A Toeplitz key with one bit set, in the right
place, leaves exactly those bits in the low end of the hash, whatever the
ports. `bpa_rsskey.h` has the arithmetic, `bpa_rss.c` gives each port its key
and each queue to its worker, and `vppctl show bpa rss` says, for each card,
that it is aligned or why it is not.

| DL360 Gen9, 8 workers, 8 queues | Driver's key | Aligned |
|---|---|---|
| Packets handed to another worker | 87% | 0 of 2,927 million |
| Most 64-byte packets with 2 workers and 2 queues, two runs | 5.5 and 5.7 Mpps | 6.2 and 6.0 Mpps |

It is asked for by `bpa { rss-align on }` in startup.conf, which the tuner
writes when every card DPDK drives is a ConnectX-3: that is the only card it
was measured on. It needs all of these, and a card that lacks one keeps the
driver's key:

* as many queues on the card as workers, and a power of two of them;
* subscribers and the Internet on different ports, since a port has one key;
* pool ranges that start on the same boundary and, for the Internet's port
  alone, `interleaved` pools with a multiple of the workers in public
  addresses;
* a card DPDK drives directly: a bundle's (LACP) members are not reached.

**The handoff nodes stay on the path and MUST stay.** They are what makes the
translation correct; the key only leaves them nothing to do. A borrowed block
still takes them. IPv6 uses key bits no IPv4 packet reaches, and those are not
zero: with zeros, a whole provider's IPv6 would arrive on one queue.

**The index space is the part that is not symmetric.** A block's name in a
worker's slice is arithmetic - `block_idx = local × n_workers + worker` - so
every index in a slice is congruent to that worker's id, and a borrowed block
is congruent to the **lender's**. The borrower therefore cannot hold it as an
ordinary local block, and the pool-wide index is the only name the two
workers can both use. That is also why the return path needs a lent-block set
read on the `out2in` **miss**: the reply arrives at the lender's worker by the
same arithmetic, and something has to say who is holding the block now.

## Extended blocks

A subscriber that fills its block is dropped, and `natEvent 12` says so. That is
correct and terrible: one customer's internet stops while the box is healthy and
the neighbours are unaffected.

With `max-blocks` above 1, a subscriber whose blocks are all full is given
another. The cap matters as much as the extension: without one, an infected host
consumes the pool every other subscriber needs, and the operator has traded a
customer complaint for an outage.

Every extension **MUST** be logged as `natEvent 16`, and its release as
`natEvent 17`. An extension is not derivable from anything — not from the
formula, not from the first block — so a block the log does not record cannot be
attributed to anyone, which is the entire reason blocks are logged.

### Where the spare block comes from, in each mode

Dynamic pools have spare blocks by construction: `bpa_dyn_acquire()` draws from
a free list, so handing out a second block is the same operation as the first.

Deterministic pools have none, unless they are given one.
`bpa_forward()` assigns **every** mapped block to some subscriber, so a block
handed out as an extension is a block the formula gives to somebody else, and
giving it away breaks their mapping with no error anywhere — the exact failure
the deterministic proof exists to prevent.

`reserve` is the answer, and it is the subject of the next section. Without
one, a deterministic pool still drops the packet, which is what every
configuration written before `reserve` existed means and what it keeps meaning
after an upgrade.

```mermaid
flowchart TD
    A["subscriber's blocks all full"] --> B{"mode?"}
    B -->|dynamic| C{"blocks held &lt; max-blocks?"}
    B -->|deterministic| R{"reserve configured?"}
    R -->|no| D["drop, natEvent 12<br/>no spare block exists"]
    R -->|yes| C
    C -->|yes| E{"free block in the pool<br/>or in the reserve?"}
    C -->|no| F["drop: the cap is the cap"]
    E -->|yes| G["extend, log natEvent 16"]
    E -->|no| H["drop, natEvent 12"]
```

### The deterministic reserve: `reserve`

`reserve <n>` holds **n blocks of every public address** out of the formula.
What is left is what the mapping may use:

```
blocks_per_ip  = ports per address / block-size      what an address HOLDS
blocks_mapped  = blocks_per_ip - reserve             what the FORMULA may use
capacity       = outside.count × blocks_mapped
reserve_count  = outside.count × reserve
```

The reserve is counted **per public address** and not as a pool-wide total, for
three reasons that all point the same way. The allocator **prefers** the
subscriber's own public address for its reserve block (RFC 4787 REQ-2, paired
address pooling), so a total that did not divide evenly would leave some
addresses with no reserve at all and the preference could never be honoured for
the subscribers on them.

A preference and not a rule. The reserve is sharded by index, so the blocks on
a subscriber's own address are not all in its worker's slice and the ones that
are may be held by somebody else; refusing the extension rather than taking a
block elsewhere would turn a property about layout into a customer losing
traffic. The same preference, and the same reason for it being one, applies to a
dynamic pool's extensions - see [the public address is not a
choice](#the-public-address-is-not-a-choice). This paragraph said "has to
land" until
[#226](https://github.com/andrediashexa/hexarouting/issues/226) was read
against the code, which states the opposite in as many words where the choice
is made. The reverse direction
tests one comparison — is this block above the mapped ones — and an uneven total
would make that test depend on which address the packet arrived on. And
`blocks_per_ip` is uniform across the pool, which is the property the whole
formula rests on.

**Enabling or resizing a reserve is a capacity change**, with everything
[pool-resize.md](pool-resize.md) says about one: the pool is rebuilt, every
session on it ends, and `commit` refuses it until it is asked for by name with
`commit remap`. How much it moves depends on the policy, and the two answers are
not close — measured in `ref/validate.py` and again in `test/test_bpa_pool.c`,
on a pair of definitions that differ only in the reserve:

| policy | what a reserve of 1 does |
|---|---|
| `interleaved` | the divisor is `outside.count`, which a reserve does not touch, so **no retained subscriber moves**. The pool is truncated: the subscribers above the new capacity lose their block, and there are `outside.count × reserve` of them |
| `blocked` | the divisor **is** `blocks_mapped`, so it re-divides: 750 of 882 subscribers moved in the model's own fragmented pool, plus the 7 the truncation dropped |

The reserve blocks live in **an index space of their own**, `[0, reserve_count)`,
and not at the end of the subscriber index. Under the blocked policy a block
index above `blocks_mapped` is another subscriber's block — `bpa_join()`
multiplies by `blocks_mapped`, so *(address 0, block `blocks_mapped`)* and
*(address 1, block 0)* are the same number — and giving the reserve its own
index is what keeps the two apart under either policy.

That index is also what the **return path** resolves a reserve port to.
`bpa_reverse_sub()` refuses a reserve port on purpose: the arithmetic there
would name whichever subscriber the formula produces, which under the blocked
policy is a real and different customer, and that customer would receive
somebody else's traffic. So a reserve port is resolved through the allocator,
exactly as a dynamic block is — and the handoff steers on the reserve index,
because worker `w` hands out only the indices congruent to `w`, which is the
same partition that puts a subscriber on `sub_idx % n_workers`.

Consequences worth stating, because each one is a limit somebody will otherwise
discover:

* **A reserve too small for the worker count is a warning, not a refusal.** With
  four workers and a reserve of two, two workers hold none and their
  subscribers can never be given a second block. Refusing at configuration time
  would stop a pool accepted on a single-threaded box from coming up after the
  same box is given workers, which is every subscriber on it losing traffic to
  enforce a property about extensions — the same argument `block-stride` makes.
* **The subscriber's own address is a preference, not a guarantee.** The
  allocator takes a reserve block on the subscriber's own public address when
  its worker's slice has one free, and falls back otherwise. Refusing instead
  would turn a property about layout into a customer losing traffic.
* **`block-stride` does not apply to the reserve.** A stride steps along the
  *mapped* blocks of an address, and a reserve index is a different space; a
  stride applied there would name somebody else's reserve block or none at all.
* **A reserve on a dynamic pool is refused.** That pool's extension already
  comes off the free list, so a reserve would take blocks out of the very list
  it is drawn from.
* **Every reserve block is its own `natEvent 16`**, and its release its own
  `natEvent 17`, exactly like a dynamic one. This is the one thing a
  deterministic pool logs per subscriber, and it has to be: the reserve block is
  the only block in that mode the formula does **not** produce, so the
  configuration trail cannot answer for it.
* **Running out of reserve is counted apart** from a subscriber reaching
  `max-blocks`. They need different operator actions — a larger reserve against
  one, a larger cap against the other — and one counter for both would say
  neither. `show bpa blocks` prints the reserve pools with their own heading.

### Where the extra blocks land: `block-stride`

An extension used to be whatever came off the free list next, which is a
function of what the pool had already handed out rather than of the pool's
definition. `block-stride` names the distance instead: the nth block a
subscriber holds starts

```
port_lo(first) + n × stride × block-size
```

**on the same public address**. A stride of one puts a subscriber's blocks side
by side, which is one range for an investigation to read rather than several; a
larger one spreads it across the address's port range, which is what makes a
subscriber harder to profile by watching a single range. Neither is obviously
right, so it is a setting, and **zero - the historical behaviour - is the
default**.

It is deliberately **not part of the mapping**. `bpa_forward()` does not read
it, so changing it moves nobody and it is an in-place setting rather than a
capacity change ([pool-resize.md](pool-resize.md)). `ref/validate.py` and
`test/test_bpa_pool.c` assert exactly that, across every pool and stride in the
vectors, because the day somebody threads the stride into the mapping is the day
a layout preference starts disconnecting a subscriber base.

Every block still produces its **own** `natEvent 16` wherever the stride puts
it. Contiguity therefore does not make the log smaller - it makes the ranges in
it adjacent, which is a different and smaller claim than the one the feature was
first asked for under.

**A stride applies to a dynamic pool, and is refused on any other.** A stride
steps along the *mapped* blocks of the subscriber's public address. A
deterministic pool's extension never makes that walk: it comes out of the
reserve, an index space of its own with a placement rule of its own - the
bullets under the reserve, above: a free reserve block on the subscriber's own
address first, and otherwise whatever its worker's slice of the reserve has
free - so the setting is never read there, at any worker count and on any box.
That is a fact about the pool rather than about the machine, which is what
puts it with the refusals rather than with the sharding warning below; it is
the mirror of the reserve on a dynamic pool, refused in that same list of
bullets, and for the same reason. Accepted and inert, it left `show bpa pool`
printing a layout the allocator was not producing, and a pool moved from
dynamic to deterministic saying nothing about what it had just lost.

Refused at `commit`, wherever the candidate came from - typed at the prompt,
built by a `-c` batch, or loaded by `rollback`, which loads a revision and
applies nothing, so it is the commit after it that refuses - and dropped at
boot. A file saved before the refusal existed can carry the pair, on a box that
ran on that file yesterday, and `prismash --load` takes the stride off that pool
rather than refusing the file: the pool never read it, so the file minus the
line is the configuration the box was running, and a refusal would have been a
box coming up with no pools on it, read by nobody, to enforce a property about
a setting that was already inert. The boot says which statement it left out,
and the next `save` writes the file without it. On a box that booted through
that drop the pool is running without the stride, so a revision that still
carries the pair differs from the box by one in-place statement, and what the
commit after a `rollback` refuses is a stride added to a pool that stays put.

**A stride is a preference, never a refusal.** The block it names may be held by
another subscriber, or the stride may step off the end of the subscriber's own
public address; the allocator then falls back to the free list and counts it.
`show bpa blocks` prints both numbers, because a stride that is configured and
never honoured looks from outside exactly like no stride at all.

**A stride the sharding cannot honour still leaves the pool paired.** Where no
stride is configured, or where the one that is cannot be placed, the allocator
still looks for a free block on the subscriber's **own public address** before
falling back - which is paired address pooling and is the RFC 6888 REQ-2
default, not a layout. The two are separate questions and the arithmetic says
so: a stride has to honour the one number the operator typed, so
`stride × unit` must be a multiple of the worker count, while pairing may take
**any** multiple of `unit` and needs only the smallest one that lands in the
slice - `n_workers / gcd(unit, n_workers)`, which always exists. A pool where
no stride is reachable is therefore still paired, and
[#55](https://github.com/andrediashexa/hexarouting/issues/55)'s table of
unreachable strides is not a table of unpaired pools.

**Worker sharding bounds which strides exist.** Blocks are partitioned by
`block_idx % n_workers` and a subscriber may only draw from its own worker's
slice, so the nth block under a stride is reachable only when
`n × stride × unit` is a multiple of the worker count - `unit` being the
distance in block indices between two blocks of one public address, which the
policy decides: `outside.count` under interleaved, one under blocked. Since
that is a multiple relation, `n = 1` settles it for every n, and the failure is
total rather than partial. The box **warns** at pool creation and names the
nearest stride that works. It does not refuse: the worker count is a startup
setting, and a refusal would leave a pool that came up yesterday failing to come
up after a restart - every subscriber on it losing traffic, for a preference
about layout.

### The range of ports one subscriber can reach

`block-size` and `max-blocks` together already **are** a per-pool range, and
this is how one pool serves a smart meter and a heavy household at once:
`block-size 64` with `max-blocks 8` starts every subscriber at 64 ports and
grows only the ones that fill them, one block at a time, as far as 512. The
meter never asks for its second block. `show bpa pool` prints that range in
ports, because ports are the unit an operator sells in and nothing said so.

**The bottom of the range can be raised** (#462): `initial-allocation <ports>`
on a dynamic pool gives a new subscriber that many ports at its first packet -
`block-size 256`, `max-blocks 10`, `initial-allocation 512` starts every
subscriber at 512 and grows it by 256 to 2560. The blocks after the first are
taken by `bpa_take_initial()` in `bpa_in2out.c`, after the first session makes
the subscriber's record, through `bpa_dyn_acquire_extra()`: the same stride,
paired-address preference, hold-down and natEvent 16 as an extension, and no
second way to hand out a block. It is read only at a subscriber's FIRST block;
one that returns inside the hold-down gets its old block back and grows by
steps. Not in deterministic mode, where the first block is the formula's and
anything more would spend the reserve on subscribers that never filled a block.

The price of a small block is **log volume**, not datapath cost: a household
that reaches eight blocks produces eight `natEvent 16` records where one large
block produces one. The datapath cost of holding many blocks was measured and is
not the reason to avoid them - see `ref/bpa_model.py`'s planning section, which
keeps the arithmetic so the next person measures rather than argues.

### Releasing them

An extension is owned by the subscriber like any other block, but it does not
live in the allocator's `by_sub` map, which names the first one. It is tracked
in a separate list so that going idle marks **all** of a subscriber's blocks,
not just the first.

Missing that is a leak with no symptom until it matters: the extension stays
owned forever, is never reaped, and shows up only as a pool that slowly stops
having free blocks.

### One subscriber record per pool, not per index

A subscriber's port bitmaps live in a per-worker table keyed by
`bpa_sub_key (pool_index, sub_idx)`. **Both halves**, because `sub_idx` is an
index within one pool's inside set and is therefore unique per pool and not
globally.

Keyed on `sub_idx` alone — which is how it was until v0.6.0 — subscriber 5 of
pool A and subscriber 5 of pool B hashed to the same record and shared one set
of bitmaps and one list of blocks. `bpa_session_create()` then allocated from
whichever block had a free port, which could be the other pool's. Measured:

```
BPA in2out 100.64.0.5:40000 -> 200.150.0.17:1536 proto tcp (new session)
BPA in2out 10.0.0.5:40000 -> 200.150.0.17:1537 proto tcp (new session)
```

The first line is pool A doing its job. The second is a subscriber of pool B on
pool A's public address.

The address is the visible half. The serious half is the log: a `natEvent 16`
naming pool A's block for a subscriber of pool B is the record an operator
hands to a court, and nothing about it looks wrong.

Every user of the key had to change together — session create and free, the
extended-block helpers, and the port hold-down queue, which stores a subscriber
to give a port back to **later** and would otherwise have returned it to the
wrong bitmap.

It went unseen because every lab configured exactly one pool, where the key is
unique by accident. `lab/two-pools.sh` is the one that does not.

## The forwarding ceiling of a worker ([#660](https://github.com/andrediashexa/hexarouting/issues/660))

`show system load` says how busy each worker is, and its headroom line is a
**floor**: at one packet a call a packet costs 1,000 to 5,000 clocks, under
load a few hundred, so packets a second over the busy ratio understates what a
worker carries ([#659](https://github.com/andrediashexa/hexarouting/issues/659)).
The number to divide by is measured once, here, and is a reference and not a
promise.

**How it was measured.** `lab/ceiling.sh`: the packet generator in place of the
card, unthrottled, so every worker runs flat out at 256 packets a call; 64
subscribers with a session already open (the path almost every packet takes);
each direction at 64, 512 and 1500 byte frames; `show runtime` read over 5 s a
cell. With more than one worker the subscribers are spread over them and the
packets are injected on a worker other than the one that owns the subscriber
five times in six, so the handoff is in the figure. Nothing was dropped by the
handoff's queues and no reply lacked a session, in any cell.

**On what.** Intel Xeon E5-2680 v4 at 2.40 GHz, a 16-vCPU guest (8 cores a
socket, one thread each as the guest sees them) of a shared build host that
was carrying about three other loads. The production box's CPU is different and
its VM has four physical cores with their hyperthread siblings, so a card on it
carries **less** than this and never more.

| workers | direction | 64 B | 512 B | 1500 B |
|---:|---|---:|---:|---:|
| 1 | in2out | 2,782 | 1,462 | 972 |
| 1 | out2in | 2,492 | 1,276 | 967 |
| 4 | in2out | 1,423 | 1,074 | 769 |
| 4 | out2in | 1,392 | 1,106 | 853 |
| 7 | in2out | 1,550 | 1,100 | 808 |
| 7 | out2in | 1,513 | 1,161 | 864 |

Thousands of packets a second **a worker**, graph only. The same runs in
clocks a packet through the whole graph, for one worker and for seven:

| | 64 B | 512 B | 1500 B |
|---|---:|---:|---:|
| 1 worker, in2out | 734 | 1,074 | 1,301 |
| 7 workers, in2out | 903 | 942 | 1,014 |
| 1 worker, out2in | 842 | 1,272 | 1,317 |
| 7 workers, out2in | 919 | 923 | 978 |

**What it says.**

* **The graph does not limit a 10G box.** Ten gigabits of the first production
  box's downstream (frames of about 1,170 bytes) is about 1.1 million packets a
  second; one worker carries 970 thousand at 1500 B alone and seven carry five
  to six million. What limits such a box is the card, the hypervisor, the
  siblings of a hyperthread and the NUMA node, none of which is in this figure.
* **The floor was 12 to 30 times low.** The first production box's headroom line
  read about 77 thousand packets a second a worker on 2026-12-17, at vectors of
  1.4; the same worker, flat out, is 800 thousand to 1.5 million.
* **The handoff costs a worker a share of its rate, not its ceiling.** At 64
  bytes one worker alone does 2.8 million and a worker among seven does 1.55
  million: the rest is the handoff plus seven workers sharing a guest's CPUs,
  and this lab cannot tell the two apart. It is the figure to plan with, because
  it is the one that has both.

**Measured inside the first production VM (0.160.2,
[#674](https://github.com/andrediashexa/hexarouting/issues/674)).** The same
packet generator, run in the VM's own dataplane (E5-2440, 8 vCPUs on 4 physical
cores and their siblings, a host with a load average of 16 and other VMs
floating over every thread), counting what the CGNAT node processed: a worker
carries **130 to 190 kpps at 1500 B**, 340 to 490 at 512 B and 400 to 650 at 64
B, with the handoff queues dropping in every cell. That is 4 to 6 times below
the table above; the generator shares the worker's core, so the real ceiling is
somewhat higher, but not by that factor. Letting the VM use all twelve threads
of its NUMA node raised the small-frame figures 40 to 60%. The total at 1500 B
is about 1 Mpps, five times what the box carried in production. `show system
load` prints both figures ([#697](https://github.com/andrediashexa/hexarouting/issues/697)).

**What it does not say.** Anything about the card, the PCIe link, DPDK's ring,
interrupts, or the cores a VM is given: that is what the affinity plan
([#674](https://github.com/andrediashexa/hexarouting/issues/674)) and a run on
the production VM's own shape are for.

## Traffic counted by set of prefixes ([#701](https://github.com/andrediashexa/hexarouting/issues/701))

**What it is for.** prisma-web draws "what share of the traffic is each content". The box counts, for each named set of prefixes the client pushed, the bytes and packets whose REMOTE address is in the set, by direction, with `other` for the rest so the shares add to 100%.

**Where it counts.** On the interfaces the CGNAT runs on, before the CGNAT rewrites an address, so the address read is a public one in both directions: an outside interface counts the packet's **source** (`in`, the download), an inside interface its **destination** (`out`, the upload). IPv6 is forwarded, not translated, and sits on the same two nodes on the `ip6-unicast` arc. Traffic between two interfaces with no CGNAT role is not counted, and an IPv6 packet the NAT64 translates is counted before the translation, as the IPv6 packet it is. Bytes are layer 3: the IP header and what follows.

```mermaid
flowchart LR
    C["prisma-web"] -->|"SetPrefixSets"| A["prismash: check, write a file"]
    A -->|"bpa_pfxset_load"| L["parse + build aside<br/>(no barrier)"]
    L -->|"swap under the barrier"| T["table + counters"]
    P["packet on a CGNAT interface"] --> N["bpa-pfxset-in / -out<br/>one lookup, one counter add"]
    T --> N
    N --> G["bpa-in2out / bpa-out2in"]
```

**The sets are kept (#713).** What `SetPrefixSets` accepts is also written, whole, to `/etc/prisma-routing/api/prefix-sets.json` (mode 600), and a clear deletes it. The API server looks every ten seconds: a kept document and a dataplane with no table means the dataplane restarted, and the sets are loaded again with an event. A table that is already there is never replaced, so a newer push from the client stands.

**The lookup** (`bpa_pfxset.h`, no VPP in it, unit-tested against a brute-force reference). IPv4: a 2^16 root indexed by the top 16 bits, and 256-entry tables for the third and fourth byte that exist only where a prefix longer than /16 does. Prefixes go in shortest first and each is expanded over the slots it covers, so "the longest prefix wins" is a property of the insertion order and a lookup is one to three dependent loads with no hash. IPv6: one open-addressing hash of (masked address, length), probed from the longest length present to the shortest. VPP's own `ip4_mtrie_16_t` was not used: it draws its plies from the one pool the FIB shares, cannot be built aside and swapped, and VPP 26.06 has no IPv6 one.

**Measured** (development machine, 50,000 random prefixes, random addresses): build 35 ms, **15.6 ns** an IPv4 lookup, **57 ns** an IPv6 lookup of an address in no set with three lengths present, 28.6 MB for the IPv4 table in the worst case (random /24s over 27,000 distinct /16s; a real catalogue clusters). The cost on the forwarding ceiling, on the bench and on the production VM's shape, is published below once measured with `lab/ceiling.sh`.

**One owner of the swap.** A table is parsed and built whole outside any barrier (the message is declared thread-safe so the API dispatcher does not take one for it); the table pointer, the names and the counters are replaced inside one worker barrier, together with the nodes going on or off the interfaces' arcs. A worker therefore never reads half of one table and half of another's counter vector, and a file with a bad line changes nothing: it is refused whole and names the line.

**Nothing for an empty list.** The two nodes are on an interface's arcs only while a table is loaded; with none, a packet does not meet this code at all.

**Duplicates.** The same prefix in two sets stays with the one pushed first, and the build counts the other; refusing the push would make a catalogue in which one range is in two sets unloadable.

**What it does not keep.** The sets are in the dataplane's memory: a restart loses them and `loaded_at` reads 0 until they are pushed again. Nothing per subscriber, no flow record: Marco Civil art. 14 forbids a connection provider from keeping application access records, and counters per set are not one.

## Memory

| Structure | Sizing | Notes |
|---|---|---|
| Port bitmaps | three of `block_size` bits per block held: TCP, UDP and the rest ([#752](https://github.com/andrediashexa/hexarouting/issues/752)) | 192 bytes at 512 ports; ~38 MB for 200k |
| Sessions | A pool per worker, and two bihash tables per worker | **About 300 bytes a session** all told, measured at two million sessions; all of it in the main heap ([#460](https://github.com/andrediashexa/hexarouting/issues/460)) |
| Block ownership (dynamic) | 21 bytes per block per worker slice | owner, idle-since, pinned flag, free-list slot and its position in that list, one array each |
| Block identity (dynamic, and only with an identity table loaded) | 40 bytes per **held** block, plus its hash entry, on the worker holding it | the name the block's allocation record carried, so its release record can carry the same one ([#397](https://github.com/andrediashexa/hexarouting/issues/397)) |

**Per HELD block, and nothing at all without an identity table.** A pool is
configured for its capacity and holds what its subscribers have asked for, so
this is sized by subscribers rather than by the pool; and the unknown marker is
never stored, so a box that has loaded no identity map — which is most of them
— pays nothing. At 200k subscribers holding one block each it is about 8 MB
across the box, against the ~13 MB of port bitmaps those same subscribers
already cost.

It is paid so that a release record names who held the block rather than who
holds the private address when it goes back: the two are different subscribers
whenever the identity table changed in between, and a collector reading only
the release line would otherwise attribute the block to the wrong person. The
alternative was to pair allocation and release by address, ports and time at
the collector, which is work this box can do once and every collector would
otherwise have to do for ever.

**SESSIONS DECIDE THE MEMORY, AND ALL OF IT IS THE MAIN HEAP** (#460). Measured
in a lab, one worker, a dynamic pool with blocks of 512:

| Load | main heap used | VPP resident |
|---|---|---|
| idle | 242.8 MB | 382 MB |
| 200,000 subscribers, one session each | 335.9 MB | 561 MB |
| 499 subscribers, 199,600 sessions | 277.2 MB | 497 MB |
| 4,001 subscribers, 2,000,000 sessions | 848.2 MB | 1,190 MB |

A subscriber costs well under a kilobyte; a session about 180 bytes when few
and about 300 at two million, where the pool and the hash grow in steps. VPP's
`bihash_16_8.h` sets `BIHASH_USE_HEAP 1`, and `bihash_template.c` then ignores
the memory size it is given: `bpa session-table ... memory <MB>` sizes nothing,
and the tables, the session pool and the subscriber records all live in the
main heap.

**A NAT64 SESSION COSTS ABOUT A THIRD MORE** (#485). Measured by
`lab/nat64-scale.sh` on 2026-10-04, one thread, a deterministic pool with
blocks of 512, NAT44 as the control in the same run on the same 2 GB heap,
each flow one UDP packet replayed from a pcap; three runs, heap figures equal
to 0.1 MB between them except where two are given:

| Load | NAT44 main heap | NAT64 main heap | NAT44 resident | NAT64 resident |
|---|---|---|---|---|
| idle | 237.6 MB | 237.6 MB | 365 MB | 365 MB |
| 401 subscribers x 499 ports = 200,099 sessions | 272.3 MB | 277.8 MB | 425 MB | 433 MB |
| 4,001 subscribers x 500 ports = 2,000,500 sessions | 747.9 MB | 914.7 / 912.6 MB | 1,033 MB | 1,299 MB |

So about 173 bytes a NAT44 session and 201 a NAT64 one at two hundred
thousand, and 255 against 338 at two million. What the difference is: the
inside key is the 24-byte bihash (the subscriber's whole IPv6 address) rather
than the 16-byte one, and the IPv6 host is kept beside the session in a
per-thread vector indexed like the session pool, 16 bytes a slot, which grows
in steps with the pool. The outside key, the session record and the
subscriber's block are the NAT44 ones.

The translation node on established sessions, at 2,000,500 flows, in clocks
per packet as VPP's runtime counts them, three runs: `bpa-in2out` 596, 646
and 723; `bpa-nat64-in2out` 921, 938 and 1,000 - between 1.3 and 1.6 times,
the runs' own spread being about a fifth for NAT44. Not a throughput: `lab/throughput.sh`'s header says
why a generator on this machine is not a NIC.

**A heap that fills used to abort the dataplane**: with 512 MB and two million
sessions offered, VPP was gone within ten seconds, in `_vec_realloc_internal`
from `bpa_session_bind`. `bpa_session_room()` now asks for the pool's next
growth before it happens, without aborting, and a session that would not fit
is refused and counted as `no memory for a new session`.

**The session table has its room before the first packet**
([#776](https://github.com/andrediashexa/hexarouting/issues/776)). A table
that is full moves to a block half as large again, and the worker copies it in
the middle of a packet: on a DL360 Gen9 climbing to 6 million sessions, 1.67%
of 2.5 Mpps was lost in the queues of the workers that had stopped. So the
first CGNAT pool reserves an eighth of the heap for the session records,
shared by the workers that own subscribers: 12 million sessions in 8 GB. A
worker that gets more than its room still moves, and `vppctl bpa
session-table` counts it.

**A table that does not grow still asks the heap**, every 4,096 new sessions.
The hashes, the subscriber records and the routes take from the same heap, and
the hashes double almost at once, so it asks for half the table's worth. That
is what it costs on a box with one worker: 1 GB holds 1,298,432 sessions, and
held 1,574,800 when only a move asked. With four workers, each asking for its
own table, 2,287,804 against 2,305,926. A
guard that asked only when the table moved would never ask again once the room
is reserved, and `lab/heap-full.sh` shows the abort that follows. The heap's
free space itself is not read: that walks every chunk, measured at 86 ms with
two million sessions.

**The statistics segment is the other memory that aborts**, and it is sized by
interfaces, not by sessions. Every interface VPP holds puts 17 counters in it,
kept once per thread, and running out is `os_panic` on the next interface. VPP's
32 MB default was measured holding 7,800 sub-interfaces single-threaded, 5,100
with two workers and 3,300 with seven
([#597](https://github.com/andrediashexa/hexarouting/issues/597),
`lab/statseg-scale.sh`). The tuner sizes it at 3 × (2,448 + 200 × threads)
bytes an interface for what the configuration makes the box hold, and the
measurement, the formula and the ceiling are in
[appliance.md](appliance.md), "The statistics segment". A CGNAT attaches to a
handful of interfaces and never meets it; a BNG, with an interface per
session, does ([bng.md](bng.md) 2.1).

## TCP and ICMP handling

Two gaps that produce subscriber complaints rather than ugly graphs:

**TCP state.** Marking a session established on any ACK and ignoring RST and
FIN makes a closed connection hold its port for the established timeout — two
hours. On a 512-port block that exhausts a subscriber quickly, and reaches
support as "the Internet stopped" with nothing obvious in the dataplane. The
implementation **MUST** release on RST and **MUST** leave the long timeout on
FIN.

**Half-open sessions.** A session that sent SYN and never established gets its
own lifetime, twenty seconds by default against the transitory timeout's four
minutes. A host scanning the internet produces one of these per probe; held for
the transitory timeout they exhaust the subscriber's own block, and the
complaint reaches support as "the internet stopped" from a dataplane that looks
healthy. The implementation **MUST** keep the two states apart.

**Port hold-down.** A released port **SHOULD NOT** be handed out again
immediately: a delayed segment from the connection that just ended can land on
the new one, which the subscriber sees as a connection reset nobody can
reproduce. Four seconds by default, and zero disables it entirely.

The obvious implementation — a release timestamp per port — costs 32x the
memory: the bitmap is 64 bytes for a 512-port block and timestamps would be
2 KB, some 400 MB across 200k subscribers, to solve something that lasts
seconds. Instead the released port goes on a per-worker queue whose cost is
proportional to session **churn**, which is what the hold-down window is
actually about. The queue is bounded, and on overflow ports are released early
and **counted**: withholding ports until the drain catches up would exhaust the
block, which is a worse failure than the collision being avoided.

**Timeouts are per pool.** The pool is the unit an operator sells, so it is the
unit of policy; a provider serving business and residential customers from one
box needs different lifetimes. Zero in any field means inherit the global, and
the running configuration emits only the overrides — emitting inherited values
would turn every global change into a diff against every pool.

**ICMP errors.** ICMP errors carry the original packet embedded, and it is the
embedded packet that identifies the session. Without translating it, PMTUD's
*fragmentation needed* never reaches the subscriber: the TCP connection hangs
and the symptom is "some sites do not load". Traceroute stops working too.

The ICMP checksum covers the whole embedded packet, so every change inside it —
**including the embedded IP header's own checksum** — **MUST** be reflected in
it. Translating with a wrong checksum is worse than not translating: the
subscriber's stack discards the packet, PMTUD stays broken, and the counter
claims success.

**The tunnels are the hard half, and they are the half that needs it most.** An
ESP or GRE packet carries no MSS to clamp, so the ICMP error is not one signal
among several — it is the *only* one. A CGNAT that drops it gives the
subscriber a tunnel that authenticates, carries small packets, and hangs on the
first large transfer, with nothing anywhere saying why.

Neither is keyed the way TCP and UDP are, and they are keyed differently from
each other:

| | what identifies the flow | where the error's key comes from |
|---|---|---|
| TCP, UDP | (public address, public port) | the embedded L4 header |
| ICMP echo | (public address, echo identifier) | four bytes into the embedded ICMP header |
| **ESP** | (public address, peer address) | the embedded **IP header alone** |
| **GRE (PPTP)** | (public address, the *server's* Call ID, server address) | the embedded IP header plus the Call ID at offset 6 |

ESP is the easy one, and that is the opposite of how it looks: it has no
identifier this box may key on, which is what makes its binding global — and
being global is what makes it reachable from an error that landed on whatever
worker the internet happened to send it to.

GRE is the one that looks easy and is not. An **outbound** GRE packet carries
the Call ID the *server* assigned, and no per-worker table is keyed on it: the
outbound table is keyed on the subscriber's private address, the inbound one on
the Call ID this box handed out. So a second shared binding is written when the
call establishes, on (public address, server's Call ID, server address). Unlike
ESP's key it is unambiguous — a server hands out one Call ID per call from its
own table (RFC 2637 §2.1), so two subscribers sharing a public address and
talking to the same server have different ones.

Nothing inside an embedded GRE header is rewritten. The Call ID in there is the
server's, which this box never translated; the one it did translate is the
subscriber's own, and that one does not appear in an outbound packet at all.

Both shared bindings live in the same table, and the reason it is shared has
nothing to do with either protocol in particular: it is that the arithmetic
which steers every other reply to the worker holding the subscriber cannot run
on these packets. ESP has no port; GRE's Call ID is not drawn from the
subscriber's port block, so it cannot be turned back into an owner.

## Hairpinning

Two subscribers behind the same CGNAT reaching each other through a public
address (RFC 4787 REQ-9).

Without it the packet is translated correctly on the way out and then routed to
an address this box itself owns, with nothing to send it back in. The symptom is
specific and hard to attribute: a camera that answers from the street and not
from next door, a self-hosted service that works for everyone except the
neighbours, a game that hosts a match for everyone but the players on the same
ISP.

```mermaid
sequenceDiagram
    participant A as A (100.64.0.5)
    participant N as Prisma Routing
    participant B as B (100.64.0.6)
    A->>N: 100.64.0.5:40000 → 200.150.0.18:1536
    Note over N: in2out: source → 200.150.0.17:1536
    Note over N: destination is ours → look up B's mapping
    N->>B: 200.150.0.17:1536 → 100.64.0.6:5060
    Note over B: A appears external, as REQ-9 requires
```

Both translations happen in one pass through `in2out`: the source on the way
out, and then the destination straight back in. The source is already A's
**public** address by then, which is what REQ-9 requires — B **MUST** see A as
external. Presenting A's private address would leak the inside topology and
break B's reply path, because B would answer to an address it cannot route to.

A packet aimed at one of our public addresses with **no** session on that port
is **dropped**, not forwarded. Forwarding it would put a packet addressed to
our own public range back on the wire, and it is counted separately from a
successful hairpin so the two are distinguishable.

## Full cone, and the other option

**This box is a full-cone NAT out of the box.** That is three properties
together, and all three are present:

| Property | RFC 4787 | Where it comes from |
|---|---|---|
| Endpoint-independent **mapping** — one internal socket keeps one external port whoever it talks to | REQ-1 | the `in2out` key is `(private address, private port, protocol)` and carries no remote |
| Endpoint-independent **filtering** — any host may reach an open mapping | REQ-8 | the default mode below; the `out2in` key carries no remote either |
| **Hairpinning** — one subscriber reaching another through its public address | REQ-9 | its own section above |

None of that is a claim to be taken on trust. `lab/nat-behaviour.sh` asserts
each of them on packets, and asserts the third by delivering a packet from a
host the subscriber has never spoken to and reading the subscriber's own
address and port off the wire. Running it as
`sh tools/lab.sh nat-behaviour address-dependent` selects the restricted cone
instead, and those assertions **MUST** fail there — an assertion that passes
under both modes is not testing filtering.

## Filtering: who may reply

A mapping accepts inbound packets under one of two rules (RFC 4787 REQ-8), set
per pool with `bpa filter <pool> <mode>`:

| Mode | Who may reach an open mapping | Cost |
|---|---|---|
| `endpoint-independent` (default) | anyone | unsolicited traffic reaches the subscriber |
| `address-dependent` | only the remote the subscriber contacted | some peer-to-peer applications stop working |

The default is what this implementation has always done, and not by intent
expressed anywhere: the `out2in` key is `(public ip, public port, protocol)`
and carries no remote address, so any host may reach an open mapping. Which of
the two an operator wants is their trade, not ours.

The check is **not** in the key, deliberately. Putting the remote address in
the lookup key would give one subscriber a different external port per
destination — endpoint-*dependent* mapping — and break exactly the peer-to-peer
applications this product exists to keep working. Filtering and mapping are
separate decisions and only the first changes here.

The session remembers **one** remote address, refreshed on every outbound
packet. A source port reused toward two remotes will therefore only accept
replies from the more recent one. That is an approximation, stated because a
reader deserves to know where it stops: tracking the set would mean per-remote
state on a datapath whose whole point is not having any, and the drops are
counted so an operator can see whether it ever bites.

Changing the mode **MUST NOT** drop sessions — `bpa filter` changes it in
place, because the point of offering the choice is that an operator can make it
on a box carrying traffic.

## What can change without rebuilding the pool

A pool has two kinds of setting, and the difference is not cosmetic.

**The mapping** — the inside and outside prefixes, the block size, the port
range, the policy and the mode. Change any of these and every session on the
pool is invalid at that instant: the arithmetic that produced its public
address and port no longer produces the same answer. So the pool is deleted and
built again, and its sessions go with it. `bpa_pool_del()` frees them
explicitly; left behind, they would outlive the definition that produced them,
and since VPP reuses the pool index a pool created afterwards would inherit
sessions carrying the **old** arithmetic — a subscriber still translated onto a
public port the new mapping assigns to somebody else.

**Everything else** — the filtering mode, the ALG switches, `max-blocks`, the
per-pool timeouts, the MSS clamp, the per-subscriber bounds, the static
forwards and the bypass lists. None of these change what a port means, so none
of them needs the pool rebuilt, and rebuilding it to apply one would disconnect
every subscriber on it.

That distinction lives in one place: `bpa_pool_settings_set()` takes exactly
the settings that are safe to change in place, under a single worker barrier,
and the VTY sends them as one message. What is absent from that function is
absent on purpose.

### Why it matters more than it sounds

The settings in the second list are the ones an operator changes **during an
incident**: an ALG that is mangling a customer's transfer, a clamp turned on
because some sites do not load, a cap on a subscriber that is scanning. Every
one of those is a change made with somebody on the phone, and a change that
disconnects the pool to take effect is a change nobody can afford to make.

Sessions already open keep what was done to them. Turning an ALG off does not
close the mappings it opened, and shortening a timeout does not expire anything
early: the change applies to what happens next, which is what an operator
asking for it means.

`lab/in-place.sh` measures both directions on a pool carrying traffic — five
settings changed in one commit with every session kept, and then a block-size
change with the sessions dropped and the pool rebuilt. The second half is what
makes the first mean anything: without it, "kept every session" would also pass
on a box that never drops a session for any reason.

## Traffic that is not translated

Some destinations have to see the real source address: the operator's own
management network, an internal server, a CDN cache that accounts by client
address, a government portal that refuses shared addresses. And some sources
must not be translated at all — a customer with their own public address on the
same access VLAN as everybody else.

Without a way to say so, the only way to exempt traffic is to keep it out of
the pool entirely, which is not always possible.

```
nat
 cgnat
  pool residential
   bypass destination 10.0.0.0/8
   bypass source 100.64.1.0/24
   exit
  exit
 exit
```

### It allocates nothing

A bypassed packet takes **no port, creates no session and writes no log
record**. That is the whole requirement: a bypass implemented after the
allocation would look identical on the wire and consume a port per flow for
traffic the operator asked not to translate.

`lab/bypass.sh` asserts both halves — the source on the **captured** packet and
the session count before and after — because the first half alone passes on a
bypass that allocates first.

### Where the check runs, and what it costs

After the session lookup has missed and the pool is known. Bypassed traffic has
no session, so a packet that matched one cannot be bypassed, and putting the
check earlier would mean a pool lookup on every packet — paid by traffic that
is not bypassed, which is nearly all of it.

The cost is stated rather than hidden: **a bypassed flow reaches that point on
every packet** and pays the pool lookup each time, because there is nothing
cached for it. That is the price of allocating nothing, and it is the trade the
feature exists to make.

The lists themselves are `bpa_addr_set_t`, the same structure the pool's own
prefixes use: inline in the pool, so a lookup is a binary search over a small
array and never an allocation. Adjacent prefixes merge exactly as they do for
the pool's own ranges, so the search sees one range where an operator typed
four.

### Replaced entire, not edited

`bpa bypass <pool> <destination|source> <prefix> …` sets a list; `none` empties
it. Not one prefix at a time, because merging means the stored set no longer
remembers which prefixes were typed, and *remove one of them* from a merged
range has no honest answer. Setting the list entire has one, and it is what a
candidate configuration produces anyway.

The change is applied in place, so exempting a destination does not disconnect
the pool.

### The one hole, and why it is small

The check runs where the CGNAT decides to translate, which is the path for TCP,
UDP and ICMP. Plain GRE has no per-flow identifier and is never translated
anyway; enhanced GRE for PPTP is handled — a subscriber whose PPTP server sits
on a bypassed destination has a control channel that was never translated, so
the data channel is bypassed rather than dropped as a call that went missing.

## Changing a pool that is carrying traffic

A subscriber's public address and port block are a **function of the pool
definition**, so changing the definition changes the function: adding one
public prefix moves every subscriber at that instant and ends every session on
the pool. Nothing is corrupted and past answers stay resolvable — the
configuration trail records which definition was in force — but every customer
is disconnected at once, and the box reports nothing unusual because nothing
unusual happened.

`commit` refuses such a change until it is asked for by name, and says in
numbers what it would do:

```
error: this change re-maps subscribers that already have mappings
    248 of 256 subscribers change public address or port block; 0 hold live
    state right now
    100.64.64.8 moves from 203.0.113.0:1536-2047 to 203.0.113.0:2048-3071
    100.64.64.9 moves from 203.0.113.1:1536-2047 to 203.0.113.1:2048-3071
    every session on this pool ends when it is applied. Past answers stay
    resolvable - the configuration trail records which definition was in force
    - but the subscribers do not.
    if that is what you mean, type: commit remap
```

Each row after the first is one sentence of the dataplane's, folded to the
console between words the way every other paragraph the VTY prints is. The
counts, addresses and port ranges on them are what the operator compares
against what they expected, and the fold never lands inside one: an address
with its port range is a single token and moves whole to the next row, so it
can still be grepped for. Before the fold these rows were printed as they
came, 178 columns on one row at the widest, and the terminal broke them
wherever its width happened to fall.

The count comes from the **dataplane**, which holds both definitions and runs
the same arithmetic it would run afterwards — not from a second implementation
of the mapping in the VTY. A **rollback of a re-mapping change is itself one**
and needs the same acknowledgement; otherwise `rollback` would be the way round
it.

The whole procedure — what moves, what does not, and the migration that costs
no outage at all — is [pool-resize.md](pool-resize.md).

## Two tenants, one private range

A provider does not choose what private addresses its customers' CPE hands
out. Two tenants on one box will use `100.64.0.0/22`, and before a pool could
name a VRF there was nothing to say which of them a packet belonged to:
`bpa_pool_by_inside()` returned the **first** pool that claimed the address, so
one tenant was translated by the other's pool and the second pool translated
nothing.

```
nat
 cgnat
  pool tenant-a
   prefix-inside 100.64.0.0/22
   prefix-outside 200.150.0.16/30
   vrf 1
   exit
  pool tenant-b
   prefix-inside 100.64.0.0/22
   prefix-outside 200.150.0.32/30
   vrf 2
   exit
  exit
 exit
```

Absent, a pool serves every VRF — which is what every configuration written
before this existed means, and is a different answer from VRF 0.

### The session key had to change, and why that was not free

`bpa_key()` built `(private address, private port, protocol)` and left the
second word of the 16-byte key at zero. The comment there said it was reserved
for a VRF id. It was — and the PPTP ALG had already spent it on the remote
address, which is what separates two servers that chose the same Call ID.

So the two are **packed**, not chosen between: the remote in the low half of
the second word, the FIB index in the high half.

The key also split in two, because the private side and the public side never
identified the same thing and only looked alike while the second word was
unused:

| | Key | Needs the VRF |
|---|---|---|
| `bpa_key_in` | private address, private port, protocol, **VRF** | yes — two tenants may use one address |
| `bpa_key_out` | public address, public port, protocol | no — a public address belongs to exactly one pool |

The qualifier is the **packet's** VRF, not the pool's. It has to be: the
session lookup happens before the pool is known, so the key must be buildable
from the packet alone. `vlib_buffer_get_ip4_fib_index()` is one vector element
on a buffer the node already holds, and it is read on the same path that was
already going to look the pool up.

### Which way the reply goes

A session carries the VRF its subscriber's traffic arrived in, and the reply is
forwarded in it. Without that the reply is looked up in the FIB of the
interface it arrived on — the outside one — and on a box where inside and
outside are different VRFs it is dropped for having no route, which reads as
the CGNAT failing to translate rather than a lookup in the wrong table.

`outside-vrf` names the VRF translated traffic leaves by, when it differs from
the subscriber's. It is stored on the session rather than read from the pool
per packet: the answer cannot change for the life of a session.

### Overlapping selectors are refused, not resolved

Two pools claiming one inside address is not something the datapath can
resolve, so it is refused when the pool is created — naming the pool it
collides with. A **VRF is what makes an overlap legitimate**, so the refusal
applies only when both pools could answer for the same packet: when at least
one serves every VRF, or both name the same one.

Public addresses are compared regardless of VRF. The return path finds a pool
by public address and has no VRF to separate two answers, so two pools sharing
one is refused outright.

That is also
[#73](https://github.com/andrediashexa/hexarouting/issues/73): before this,
a second pool claiming a served range was accepted, appeared in `show`, and
translated nothing.

## Seeing a pool fill, before it has filled

RFC 8158 `natEvent 12` reports port exhaustion — which is to say it reports the
moment a customer **started losing traffic**. By the time it fires, the support
call is already in the queue.

Two things are needed instead, and they answer different questions.

### The histogram, because a mean hides the answer

`show bpa pool` reports the distribution of block utilisation:

```
utilisation  2 subscriber(s) holding a block
   75-89%  1
      100%  1
alarm at     75% of a subscriber's block
```

With 200k subscribers a pool reads as half empty while a thousand customers sit
at their limit, and an average says nothing about either. What an operator
needs is the **shape**: how many subscribers are near the end of their block,
and whether that number is moving.

It is walked in the show command, over the per-subscriber port bitmaps the
allocator maintains anyway. Nothing is counted per packet and the session table
is never touched.

`show bpa pool` also prints a `free` line - blocks, and the ports in them, that
no subscriber holds - from the counter the SNMP agent serves as
`prPoolBlocksFree` and `prPoolPortsFree` (#661). In a dynamic pool the number
that runs out first is the one in a worker's own slice, which the MIB serves as
`prWorkerBlocksFree` ([snmp-mib.md](snmp-mib.md)).

`show bpa top` remains the other half of the answer — the histogram says *how
many*, and `show bpa top` says *which*.

### The alarm, once per crossing

```
nat
 cgnat
  pool residential
   utilisation-alarm 75
   exit
  exit
 exit
```

Off by default. When a subscriber's blocks reach the threshold, one line is
logged naming the subscriber, how full it is and what it is ahead of. Then
nothing more, however much further it fills.

That last part is the design, not an optimisation. A line per allocation past
the threshold is a log nobody can keep and an alarm nobody reads — and the
subscriber that trips it is, by definition, the one allocating fastest.
Ten points of hysteresis clear the flag, so a subscriber sitting exactly on the
threshold does not produce a line every time a port is freed and taken again.

**Evaluated where a port is taken, and nowhere else.** Utilisation only rises
there; it falls on the release path, and the flag is cleared on the next
allocation rather than by touching that path at all. The cost is that a
subscriber which empties and never allocates again keeps its flag — a bit of
state and no wrong answer, because the alarm is about a subscriber filling up
and one that has stopped asking is not filling up.

`lab/utilisation.sh` asserts both halves: the alarm fires once and only once,
and the histogram **moves when a second subscriber fills** — which is what
catches a counter that is only ever read for one of them.

## Timeouts, and the floors the RFCs set

Shortening a timeout is the first thing anybody reaches for when a pool fills,
and it works: ports recycle faster and more subscribers fit on one public
address. What it also does is cut connections that are **idle rather than
finished** — an SSH session left open over lunch, a database pool, a sensor
that speaks once an hour — and those come back weeks later as *"it disconnects
at random"*, which nobody attributes to a number changed in another month.

| Timeout | Floor | Reference | What goes wrong below it |
|---|---|---|---|
| `udp` | 120 s | RFC 4787 REQ-5 | a mapping closing while an application still believes it is there |
| `icmp` | 60 s | RFC 5508 REQ-2 | an echo reply arriving after its mapping closed — reads as packet loss on every path test |
| `tcp-transitory` | 240 s | RFC 5382 REQ-5 | a half-closed connection dropped before its peer finishes closing it |
| `tcp-established` | 7440 s | RFC 5382 REQ-5 | an idle but live connection cut |

These are **SHOULD**s, and this box treats them as such: a value below a floor
is **accepted**. An operator may have a reason, and one that refuses is less
useful than the box they are replacing. What it will not do is accept one
silently.

The warning names the RFC, the floor and what breaks, and it goes to **both**
the operator who set it and the log — because the person who shortens a timeout
when a pool fills and the person diagnosing the random disconnections six weeks
later are not the same person. It fires **once per change**, never per packet
or per session.

`show bpa timeouts` marks every value under its floor, globally and per pool
with the overrides resolved, so the state is visible to somebody who did not
know to ask. And a value **at** the floor says nothing at all: a warning that
always fires is one an operator learns to skip.

The floors, their references and their consequences are one list in
`bpa_pool.h`, so the command that sets a timeout, the warning it prints and
`show bpa timeouts` cannot disagree about what the floor is or why it exists.

## Per-subscriber bounds

One infected host opens thousands of sessions and exhausts **its own** block.
The neighbours sharing its public address are unaffected, which is the whole
point of allocating a block per subscriber — and it is also why the operator
has nothing to point at when that customer calls. The CGNAT gets blamed for an
infection on the far side of the access network.

Two bounds, per pool, **zero meaning unlimited** so a configuration written
before they existed refuses nothing that worked yesterday. That holds whichever
way the new version reached the box: the upgrade artifact published beside the
medium, which runs `appliance/install.sh` over a running box and does not touch
the configuration at all, or the reinstall that a change of platform still
forces, after which the same file is typed back and loaded again.

```
nat
 cgnat
  pool residential
   max-sessions 512
   max-session-rate 50
   exit
  exit
 exit
```

| Bound | What it stops |
|---|---|
| `max-sessions` | one subscriber holding more mappings than it was sold |
| `max-session-rate` | a scan, which stays under any concurrent cap while consuming the block as fast as the timers release it |

### Where the check runs

In `bpa_session_create()`, immediately after the subscriber record is resolved
and **before a port is taken**. That costs nothing on the fast path: a packet
that matches an existing session never reaches this function, and the record
holding `n_sessions` was already looked up to allocate from.

### The rate is a token bucket

Not a one-second window. A window lets a scanner spend two windows' worth of
budget across the boundary, which is exactly the burst the bound exists to
stop. The bucket holds one second's worth, so the allowed burst is a number the
operator agreed to rather than an artefact of when the clock ticked. It is
refilled by elapsed time when the subscriber asks, so a quiet subscriber costs
nothing to keep.

### Three refusals, three answers

`show bpa subscriber <address>` — the command an operator reaches for with one
customer's address and the question *is it the box or is it them*:

```
  sessions 4   refusals: ports 0, session cap 6, rate cap 0
  session-cap refusals: the cap is doing its job, or it is too low for this customer
```

The second line appears only when that counter is not zero; there is one like
it for each of the three.

| Counter | Means | What to do |
|---|---|---|
| ports | the subscriber's block is full | sell it more ports, or raise `max-blocks` |
| session cap | it is at the configured cap | the cap is working, or is too low for this customer |
| rate cap | it is opening sessions faster than allowed | usually an infection, not a customer |

One counter for all three would answer none of them. The datapath counts them
apart too, so `show errors` distinguishes a bounded subscriber from an
exhausted block.

### What the bounds do not refuse

A mapping opened by an **ALG** on behalf of a control connection — an FTP data
connection, an announced media port, a PPTP call — is never refused by either
bound. An announced port that does not work is the failure an ALG exists to
prevent, and a subscriber cannot reach thousands of them without first opening
thousands of control connections, which the bounds *do* see. They still count
toward the concurrent total, because they occupy a port like anything else:
exempt from being refused, not from being counted.

A cap also never closes a session that already exists. It bounds what may be
created; tearing down mappings that predate it would make setting a cap an
outage of its own.

## MSS clamping

A subscriber on a PPPoE access network has 1492 bytes of usable MTU, less once
a tunnel is in the way. Nothing tells the far end that. The remote announces an
MSS derived from **its** link, sends full-sized segments, and they are dropped
where the path narrows. Path MTU discovery exists to fix exactly this and is
routinely broken by somebody filtering ICMP along the way.

What the subscriber reports is that **some sites do not load** — not slowly,
they hang. It looks nothing like an MTU problem to anyone taking the call, and
it is one of the longest tickets an ISP has.

Clamping the MSS option of the handshake removes the category:

```
nat
 cgnat
  pool residential
   tcp-mss 1400
   exit
  exit
 exit
```

or `tcp-mss auto`, and off by default — a clamp rewrites somebody else's
handshake, so an operator asks for it.

### Both directions, and why

The MSS option announces what the **sender is willing to receive**. So the two
directions clamp different things, and only doing one leaves half the path
unprotected:

| Clamped | Limits | Which link it protects |
|---|---|---|
| the subscriber's `SYN` | what the internet sends **to** the subscriber | the inbound path |
| the server's `SYN/ACK` | what the subscriber sends **out** | the outbound path |

A `SYN` arriving from the internet rather than a `SYN/ACK` is an inbound
connection to a [static port forward](#static-port-forwarding), and wants
clamping for the same reason.

### What `auto` resolves to

The **smallest** IPv4 MTU among the interfaces this CGNAT runs on, less 40 for
an IP and a TCP header.

The smallest, not the egress one, because the node that clamps runs **before**
the forwarding lookup: which interface the packet will leave by is not yet
known there. A segment governed by a clamped MSS crosses both an inside and an
outside interface of this box anyway, so the minimum is the honest answer — and
the error it can make is the safe one. A clamp smaller than necessary costs
some throughput; a clamp larger than necessary protects nothing.

It is updated when an interface joins or leaves the CGNAT, and reconciled once
a second by the process node that already walks the session table, because an
MTU can change under a running box and a clamp derived from a stale one is a
clamp that quietly does nothing.

**Updated, not recomputed**, and the difference is a defect this product
shipped. Attaching an interface used to recompute the minimum by walking every
interface on the box and asking the feature arc four times per interface
whether the CGNAT was on it, so attaching N interfaces cost N walks: 4.3 ms per
call on a box holding 5,000 interfaces, 8.3 ms at 10,000, 83 seconds to attach
ten thousand, against 42 µs for `policer input` on the same arc
([#287](https://github.com/andrediashexa/hexarouting/issues/287), measured
while answering [#170](https://github.com/andrediashexa/hexarouting/issues/170)
and written up in [bng.md](bng.md) section 3.4). The minimum is now carried
across changes instead: an attach compares one MTU against it, which is all a
new interface can do to a minimum. Only the departure of the last interface
holding the smallest MTU on the box has to look at anything else, and what it
looks at is the plugin's own array of per-interface MTUs rather than VPP's
interface pool. The once-a-second pass is over the CGNAT interfaces alone,
which is also where an interface deleted underneath the plugin is noticed. `show bpa pool` prints the **resolved** number beside the
word — `tcp-mss      auto -> 1460` — for the same reason.

**The walk came back once, through NAT64, and was taken out again.**
[#485](https://github.com/andrediashexa/hexarouting/issues/485) gave every
inside interface its IPv6 half by walking the box on every inside attach and
detach, NAT64 pool or not;
[#597](https://github.com/andrediashexa/hexarouting/issues/597) does it for
the one interface being changed, and walks the box only when the first NAT64
pool arrives or the last one goes. `lab/attach-scale.sh`, single-threaded,
500 attaches at each size:

| Box holds | Attach before #597 | After | Detach before | After |
|---|---|---|---|---|
| 1,000 interfaces | 1,145 µs | 887 µs | 1,143 µs | 877 µs |
| 10,000 | 3,883 µs | 1,119 µs | 3,497 µs | 1,034 µs |
| 50,000 | 15,068 µs | 1,348 µs | 12,865 µs | 1,038 µs |

All 50,000 attached one after another in 654 s before and 69 s after. About
0.9 ms of what remains is not the attach at all but the `fsync` of the
configuration trail entry each attach writes: with the trail on a tmpfs the
same lab measured 28 µs an attach at 1,000 interfaces and 39 µs at 10,000.
`test/test_attach_cost.py` now reads every function the attach calls for a
walk of VPP's interface pool, rather than the one walk #287 knew about.

### What it deliberately does not do

* **It never raises.** An MSS already below the clamp is left alone; raising it
  would announce a segment size the sender never agreed to receive, which is
  not clamping.
* **It never inserts an option.** A `SYN` with no MSS option means the sender
  accepts the 536-byte default, which is already smaller than any clamp worth
  setting. There is nothing to fix.
* **It touches only the handshake.** An `ACK` carrying an MSS-shaped option is
  left alone; rewriting mid-connection changes bytes the peer already has a
  checksum for.
* **Below `536` and above `9000` are refused.** 536 is the MSS every IPv4 host
  must accept (RFC 1122 §4.2.2.6); below it the clamp is legal and useless, and
  a typo such as `tcp-mss 14` would quietly break every connection through the
  box.

Turning the clamp on with `bpa tcp-mss` changes it **in place** and keeps every
session, and so does a commit: `prismash` compares only the mapping half of a
pool's text (`Pool.lines(in_place=False)`), so a clamp change leaves as
`bpa_pool_settings_set` and the pool is not rebuilt
([#69](https://github.com/andrediashexa/hexarouting/issues/69), asserted on a
pool carrying traffic by `lab/in-place.sh`).

The TCP checksum is updated incrementally against the two bytes that changed.
It has to be exact: a wrong checksum fails **silently** — the peer drops the
segment and the connection hangs exactly as it did before clamping, while a
counter here says the problem was fixed. `lab/mss.sh` therefore reads every
value off a **captured packet** and asserts both checksums on the same bytes,
never off the trace.

## Spoofed sources, and what the record can promise

Every other correctness property here exists to make the log answerable. This
one protects it from being confidently **wrong**.

A packet arriving on an inside interface with a source address the sender does
not own is translated like any other, allocated a port out of that address's
block, and — in deterministic mode — attributed to that subscriber by
arithmetic for as long as anyone cares to ask. The record is indistinguishable
from a true one, because nothing in the system knows the difference.

**Unicast RPF** is the check: the source address **MUST** route back the way the
packet came. It is VPP's own feature, not reimplemented here, enabled per
interface and **off by default**:

```
interface ens19
 urpf strict
 exit
```

| Mode | Accepts | Use |
|---|---|---|
| `strict` | the source's route points out the interface the packet arrived on | the inside interface of a CGNAT |
| `loose` | the source has a route anywhere | asymmetric topologies, where strict would drop traffic that is being forwarded correctly |
| absent (default) | anything | |

Off by default deliberately: turning it on in a topology where return paths are
asymmetric drops traffic that was working a moment earlier, and it does so
silently — there is no symptom except that some things stop. That decision
belongs to whoever knows the topology.

It runs **before** `bpa-in2out` on the `ip4-unicast` arc, so a refused packet
never reaches the translator: no port is taken from the block it was aimed at,
and no session exists to be attributed to anyone. Its drops are counted by
`ip4-rx-urpf-strict`, which is a different counter from
`bpa-in2out: no pool for source address` — one is an attack or a
misconfiguration, the other is an address this box does not translate.

### Where it stops, and why that matters

**A subscriber spoofing its neighbour is not caught.** In the ordinary
topology every subscriber of a pool is reachable out the same inside
interface, so the FIB answers "yes, that way" for the victim's address exactly
as it does for the attacker's. Strict uRPF passes it, and the mapping is
attributed to the neighbour.

That is the boundary of what a **route** check can see, and it is not a gap
that a better uRPF closes. Catching it needs the address bound to the
subscriber it was issued to — RADIUS or DHCP correlation
([#21](https://github.com/andrediashexa/hexarouting/issues/21)) — or the access
network refusing the spoof before the packet reaches this box, which is where
it is cheapest to do.

What uRPF does catch is everything from outside the subscriber space injected
on an inside link, and traffic from one access link claiming addresses that
belong to another. On a box with more than one inside interface that is most
of it.

`lab/urpf.sh` measures the harm first, with nothing enabled, and then the
protection. The limit above is **asserted** rather than described: the lab
sends a neighbour's address on the right interface and requires it to be
translated, so the boundary is a test that would fail if someone ever claimed
otherwise.

## Static port forwarding

A subscriber behind CGNAT cannot be reached from outside, and some of them need
to be: a camera, a small server, a game console the customer set up themselves.
The operator's answer used to be "buy a public address", which is a lost sale
precisely when the provider has none — which is why the CGNAT is there.

A **forward** pins one inbound port to one subscriber's socket:

```
bpa forward <pool> <tcp|udp> <public-port> to <private-ip> <private-port>
```

and in a candidate configuration, inside the pool block:

```
nat
 cgnat
  pool residential
   forward tcp 6200 to 100.64.0.5 80
   exit
  exit
 exit
```

### The public address is not a choice

The operator states the public **port** and never the public **address**: the
address is the subscriber's own, the one `bpa_forward()` assigns it.

Two reasons, and both are properties the rest of the box already guarantees:

* **Paired address pooling** (RFC 4787 REQ-2). A subscriber that received
  traffic on one address and sent from another is not paired, and applications
  that check where a reply came from would see two different peers.

  Said exactly: this box has that property unconditionally in **deterministic**
  mode, where the formula gives it, and as a **preference** in dynamic mode,
  where the allocator looks for a free block on the subscriber's own public
  address before it takes one from the free stack. A preference and not a
  rule - refusing the extension rather than taking a block elsewhere would
  turn a property about layout into a customer losing traffic - so the honest
  statement is a rate and not a guarantee, and `show bpa blocks` prints the
  pool's own:

  ```
  RFC 4787 REQ-2 paired: 412 of 419 extension(s) on the holder's own address
  ```

  Measured over three arrival patterns, 1 to 256 public addresses and 1 to 8
  workers: **100%, 99.6% and 99.2%** of extensions paired at the worst cell of
  each pattern, asserted by `test/test_bpa_dyn.c`. Until
  [#226](https://github.com/andrediashexa/hexarouting/issues/226) the same
  three read **0.0%, 0.0% and 0.2%** - an extension was whatever came off the
  free stack, and under `policy interleaved` the next block index is the next
  public address, so a subscriber that filled its block normally ended up
  sending from two addresses at once, more often the larger the pool.

  Since [#603](https://github.com/andrediashexa/hexarouting/issues/603) a
  dynamic `policy interleaved` pool keeps each slice's free blocks **by public
  address** (for the least-loaded choice below), so "a free block on the
  subscriber's own address" is a list head rather than a bounded walk, and the
  same grid reads **100%** in every cell. The walk is still what a `policy
  blocked` pool uses.
* **The reverse arithmetic**. `bpa_reverse()` recovers the subscriber from
  `(public address, port)` without a lookup, and that is what makes the return
  path shard cleanly and the deterministic mode auditable. A forward on some
  other address would be a mapping the formula cannot produce, and every
  reader of the trail would compute the wrong answer for exactly those ports.

So the public port **MUST** fall inside the block that the pool assigns to that
subscriber, and a forward is refused when it does not — naming the subscriber
whose block it would have taken:

```
public port 2048 belongs to 100.64.0.9's block, not to 100.64.0.5's.
100.64.0.5 holds 200.150.0.17:1536-2047
```

The operator finds the block with `show bpa subscriber <address>`.

### One port per public address, not per pool

A pool has as many public addresses as the operator gave it, and it hands the
**same port offset to one subscriber per address**. So a forward is keyed on
the public **socket**, `(address, protocol, port)`, and not on the port
alone:

```
203.0.113.16:1100 -> 10.0.0.4:8080
203.0.113.17:1100 -> 10.0.0.5:80
```

Those are two sockets, and the pool's own arithmetic had already given them to
two different customers. Keyed on the port alone, the first forward sold made
that offset unsellable to the other **N-1** subscribers who share it, and the
next customer was refused by a message naming one they had never heard of. The
address costs neither path anything: on the way in it is the address the
packet was addressed to, which the node has already used to find the block, and
on the way out it is the subscriber's own.

The **agreement check on the return path stays**. A forward is trusted only
when its subscriber is the one the reverse arithmetic resolved independently
from `(address, port)`; the two can disagree only if the pool was redefined
under a forward that survived it, and translating on the older of two answers
is how a customer receives another customer's traffic.

Two forwards on the **same** public socket are still refused, naming the
subscriber socket that holds it, and so are two public ports pointing at one
subscriber socket - that second one is endpoint-independent mapping (RFC 4787
REQ-1), which the rest of the box guarantees.

Removal is where this is visible to an operator. The public address is derived
and never typed, so a public port used to **be** the name of a forward and now
names up to one per address:

```
bpa forward <pool> <tcp|udp> <public-port> [to <private-ip> <private-port>] del
```

Naming the subscriber names the forward exactly, because the address follows
from the arithmetic. The port on its own is accepted while it is unambiguous
and refused when it is not, naming the subscribers it could have meant -
removing the first match would take an inbound port from a customer nobody
mentioned. The VTY sends the private address with every removal, so a commit
is never the ambiguous case.

### On a dynamic pool, the block is what gets pinned

A dynamic pool hands blocks out on the first flow and takes them back after the
hold-down, so a port pinned inside one would follow its block to the next
subscriber: the forward would keep working and start reaching a **different
customer**, which is worse than not working, because nothing looks broken.

The forward is not the unit to pin; the **block** is. Configuring a forward on
a dynamic pool pins the block that carries it, and a pinned block is never
handed to anybody else and never reaped, however long its subscriber has been
idle.

Which block? The one the pool's arithmetic gives that subscriber — the same
block a deterministic pool would have given it, `block_idx == sub_idx`. Nothing
about the forward's shape changes between the modes, and that is the point:

* `bpa_reverse_sub()` still recovers the block from `(public address, port)`,
  so the return path still shards with no shared table.
* The handoff still lands both directions of the subscriber on one worker,
  because `block_idx == sub_idx` takes the same remainder. An operator-chosen
  block would have made most `(address, port)` pairs unpinnable for a given
  subscriber on a box with workers, for a reason no operator can be expected
  to hear.
* `bpa_session_static_open()` still finds the block by asking `bpa_forward()`.

A dynamic pool is oversubscribed on purpose, so a subscriber whose index is
beyond the pool's block count has no block to pin, and the forward is refused
saying so in the pool's own numbers.

### The pin is derived, never stored

There is no pin table. The subscriber's index comes from its address, the
block index **is** that index, and the worker comes from the index too — so
the set of pinned blocks is a function of the forwards, and of nothing else.

That is also the whole of "the pin survives a restart". A box that reboots
replays its configuration; the replay creates the pool with the forwards it
carries; and creating a forward is what pins. Nothing else is persisted, so
nothing else can come back disagreeing with the configuration — the same
reason `p->statics` has one ordering and no second index.

### A block somebody else is holding is refused

Pinning a block that another subscriber currently holds would end that
customer's live sessions so a different one can have an inbound port. That is
not a trade the box makes on its own, so it is refused at `commit check`,
naming them:

```
public port 1030 is in block 203.0.113.17:1024-1087, which 10.0.0.21 is
holding now. Pinning it would end that subscriber's sessions to give this one
an inbound port; the block is free again once they go idle
```

The check reads running state, so it is asked only where there is a pool index
to ask it of. A candidate **pool definition** needs no such check: committing
one frees the old pool's blocks with the pool, so at the instant it is applied
nobody holds anything.

A pin can also land on a subscriber that is already translating out of a
different block, because the allocator gave it whichever was free. The pinned
block becomes its primary and the old one becomes an extension, keeping its
sessions and leaving by the hold-down like any other. Without that the
subscriber's own outbound traffic would leave from a block that does not
contain the operator's forward.

### Reservation, and why it is not a check

A forwarded port is marked **used in the subscriber's bitmap when the block is
created**, before anything is allocated from it. The allocator is therefore
never told the port exists, and there is no path — port preservation, an ALG's
media pair, an ordinary new flow — by which it can be handed out. The
alternative was a test on each allocation path, which is three places to
remember instead of one.

A block has a bitmap for TCP, one for UDP and one for everything else that takes
a number from it (ICMP identifiers, PPTP's Call IDs), since
[#752](https://github.com/andrediashexa/hexarouting/issues/752): a block of 512
ports is 512 of each, and a port forwarded for TCP is withheld from TCP only.
Two sessions on one public port are the same subscriber's, because the block is,
and `out2in` tells them apart by the protocol it has always carried. The block
is still allocated, lent and logged as one, so a record names one subscriber for
an address, a port and a time whatever the protocol. "In use" on the screens,
the alarm and SNMP is the FULLEST protocol's count, never the sum: it is what
says whether the next session is refused.

For the same reason a forwarded session does **not** release its port when it
expires. The port belongs to the configuration, not to the session, and giving
it back would let the next flow take it while the customer is between two
connections.

Adding a forward to a pool that is already carrying traffic takes the port from
whatever holds it: one session, dropped at the moment an operator configures a
forward for that customer. The alternative — accepting the forward and waiting
for the port to fall free — is a forward that is configured, reported by
`show`, and silently does nothing.

### Both directions

The forward table is consulted on a session **miss**, in both directions:

* **Inbound** because that is what a forward is for: with no session, an
  unsolicited packet on a forwarded port opens the mapping instead of being
  dropped.
* **Outbound** because the subscriber may speak first from the forwarded
  socket. Without that, its own traffic would be given an ordinary dynamic
  port and the customer would be reachable on one port while sending from
  another — which is also what endpoint-independent mapping forbids.

A forwarded mapping is exempt from `address-dependent` filtering. That mode
asks "did this subscriber contact you first", and for a configured forward the
answer is no by design; left in the filter, a forwarded port would work for
whoever the subscriber last replied to and silently for nobody else.

### What it costs the datapath

Nothing measurable on a pool with no forwards: one `vec_len` test, on the
session-creation path only. On a pool that has them, one binary search over a
vector sorted by public port — also only when the session lookup missed. The
forwards of one block are a contiguous run in that ordering, which is what lets
the same search serve the inbound lookup, the outbound lookup and the bitmap
reservation from one vector instead of three indexes.

### In the record

Every add and every removal is written to the configuration trail with the
complete pool definition, forwards included. A forward is the one part of a
pool that the formula **cannot** reproduce: everything else in deterministic
mode can be recomputed from the pool definition, and a forwarded port cannot.
A trail that omitted them would answer a court order confidently and wrongly
for exactly those ports. See [logging.md](logging.md).

Pinning and unpinning a block are logged as `natEvent` 16 and 17 like every
other block event, because in dynamic mode the log is the only record of who
held a block. Turning the export on also re-announces every block that is
pinned at that moment, because a configuration is applied pools first and
export afterwards — so without it a rebooted box would hold every one of its
pinned blocks with no record at all. See [logging.md](logging.md).

`lab/forward.sh` asserts the behaviour on packets, and
`sh tools/lab.sh forward off` runs the same lab with no forward configured,
where twenty-six of its checks **MUST** fail. Its dynamic-pool section leaves the
subscriber idle for **six times the hold-down**, with two unpinned blocks as
the control: if those are still held, the hold-down never ran and the section
would have been asserting something the hold-down gives it anyway.

## Application-level gateways

A protocol that puts an address or a port **inside its payload** breaks behind
any NAT unless the NAT rewrites the payload too. The failures do not look like
NAT failures to the subscriber, which is why they become long support calls.

Each ALG **MUST** be switchable per pool, and each **MUST** count what it
rewrote, so that "the ALG is off" and "the ALG saw nothing" are
distinguishable from the outside. A malformed or unexpected payload **MUST**
leave the packet untouched and increment a counter: an ALG that rewrites what
it misparsed corrupts traffic that would otherwise merely fail to connect,
which is a worse outcome than the one it exists to prevent.

| ALG | Default | State |
|---|---|---|
| FTP (RFC 959 `PORT`/`227`, RFC 2428 `EPRT`/`229`) | on | built |
| RTSP (RFC 2326 `Transport:`) | on | built |
| PPTP/GRE (RFC 2637) | on | built |
| IPsec ESP passthrough (RFC 4303) | on | built |
| SIP over UDP (RFC 3261, RFC 4566) | on | built |
| SIP over TCP | — | **deliberately not built**, see below |

One registry drives all of them: adding an ALG is one line in
`foreach_bpa_alg`, and the CLI, the running configuration and `show bpa alg`
follow from it.

```
bpa pool <name> ... [alg <ftp|rtsp|pptp|esp|sip> on|off]
bpa alg <pool> <ftp|rtsp|pptp|esp|sip> <on|off>   # in place, keeps sessions
show bpa alg
```

The pool stores two masks: what is enabled, and which of those the operator has
actually stated an opinion about. A pool built from a zeroed structure — by the
CLI or by the binary API — therefore gets the documented defaults without every
creation path restating them, and an ALG that ships **off** stays expressible
rather than becoming a special case.

The reasoning behind that list — including which conventional ALGs are
deliberately not built at all — is recorded on
[issue #14](https://github.com/andrediashexa/hexarouting/issues/14).

### FTP

`bpa alg <pool> ftp <on|off>`, on by default, changeable on a box carrying
traffic.

Active FTP does not work through a NAT without it. The client tells the server
"connect back to me at this address and port", in ASCII, and the address is a
private one. The control connection stays perfectly healthy while the data
connection is attempted against something nobody can route to: the subscriber
sees a directory listing that hangs forever, and nothing in the CGNAT looks
wrong. Passive FTP survives without an ALG; active FTP is still how a lot of
industrial and legacy equipment moves files.

```mermaid
sequenceDiagram
    participant C as client 100.64.0.5
    participant N as Prisma Routing
    participant S as server
    C->>N: PORT 100,64,0,5,1,1
    Note over N: allocate 200.150.0.17:1537 from the subscriber's own block
    Note over N: install the session that will accept the data connection
    N->>S: PORT 200,150,0,17,6,1
    Note over N: the payload grew by 2 bytes
    C->>N: next command, seq 1021
    N->>S: same command, seq 1023
    S->>N: SYN to 200.150.0.17:1537
    N->>C: SYN to 100.64.0.5:257
    S->>N: ack 1031
    N->>C: ack 1029
```

**Only the `in2out` direction is ever rewritten.** Only there does the payload
carry an address that belongs to the inside. A `227` arriving from a server on
the internet announces *that server's* address, which the subscriber can
already reach; rewriting it would break a session that works. The direction
therefore decides which keyword is looked for: a segment towards port 21 is a
client's, so `PORT` and `EPRT`; a segment from port 21 is that subscriber's own
FTP server replying, so `227` and `229`.

**The announced address MUST match the session's own private address.** A
client announcing somebody else's address is either behind a second NAT — where
rewriting would point the data connection at the wrong host on our inside — or
is attempting an FTP bounce. Both leave the packet exactly as it arrived.

**The data connection is expected, not guessed.** Rewriting the payload
installs a session for `(public address, allocated port)` so that the inbound
connection is accepted, using a port from the subscriber's **own block** — so
the mapping stays derivable and nobody else's block is touched. The session is
created half-open, so an announcement the server never answers expires on the
half-open timer (twenty seconds by default) and costs exactly what a scan probe
costs. Its remembered remote stays empty, and address-dependent filtering skips
the check when it is: the subscriber asked to be connected *to*, so the
connection is solicited even though nothing outbound preceded it, and the
filtering mode **MUST NOT** silently defeat the ALG.

#### Sequence numbers are the part that bites

Rewriting an ASCII address changes the **length** of the payload. Every byte
the subscriber sends after that point therefore sits at a different offset in
the stream than the subscriber believes, and every acknowledgement the server
returns is in the lengthened numbering.

The implementation **MUST** shift the sequence number of every later segment in
the subscriber's direction, and **MUST** shift the acknowledgement of every
segment coming back. Without it the control connection stalls a few commands
after the rewrite — long enough after the `PORT` that the failure does not look
like FTP, and does not look like NAT either.

The session remembers where the last rewrite happened and the drift on each
side of it, so a retransmission of data sent *before* the rewrite still gets the
offset that was in force when it was first sent. Only the two most recent
offsets are kept; a retransmission older than the last-but-one rewrite would get
the wrong one, which on a control connection whose rewrites are seconds apart is
data the sender has already given up on. TCP **SACK** blocks are **not**
adjusted — stated because a reader deserves to know where this stops rather
than assume it was handled.

The correction survives the switch: `bpa alg <pool> ftp off` stops new rewrites
but the datapath keeps renumbering sessions it already lengthened, because
otherwise turning the knob off would break exactly the connections the operator
was trying to stop interfering with.

That state costs **twenty-four bytes on every session**, FTP or not: `adj[]` in
`bpa_session_t` is one `bpa_seq_adj_t` per direction, and each is three
four-byte fields. A side table keyed on the session index
would have avoided it and would have needed its own lifecycle hanging off
`bpa_session_free()`; this project has already learned that a second thing to
keep in step is a second thing to get wrong.

#### What it refuses to do

* It rewrites **at most the first line** of a segment. FTP is strictly
  request/response, so a command is a segment, and searching further into a
  payload is how an ALG ends up rewriting a byte sequence that happened to
  appear inside a file name. A keyword found on a **later** line leaves the
  packet untouched and increments the counter, so the case is visible rather
  than silent.
* It demands the exact grammar and a **CRLF** terminator. RFC 959 defines the
  control connection as Telnet NVT, where a line ends in CRLF; accepting a bare
  LF would mean guessing about a payload that is already not what the protocol
  says it should be.
* `EPRT` with address family 2 (IPv6) is left alone and counted. A v4 CGNAT has
  nothing to put there.
* A segment split across buffers is left alone.

#### Checksums, and why the lab reads the packet

Both checksums are recomputed from scratch on a rewritten segment rather than
updated incrementally. The payload changed length, so an incremental update
would have to fold in every moved byte, and the ICMP work already proved what a
wrong checksum costs here: the receiver drops the packet in silence while every
counter reports success. One short command is not worth the risk of getting
that arithmetic wrong.

`lab/ftp-alg.sh` therefore asserts on the **captured packet** — both checksums,
the IP total length against the bytes actually on the wire, the rewritten
payload byte for byte, the shifted sequence and acknowledgement numbers, and the
data connection arriving at the subscriber. `sh tools/lab.sh ftp-alg off` runs
the same lab with the ALG switched off and **MUST** fail; thirteen of its
assertions drop, which is what makes the other run mean something.

### RTSP (RFC 2326)

**On by default.** [#43](https://github.com/andrediashexa/hexarouting/issues/43)

The `Transport:` header of a `SETUP` names the ports the client wants its media
on. Behind the CGNAT those are private ports: the server sends RTP to the
subscriber's public address on a port that belongs to nobody, the control
connection reports success, and the video never arrives. This is the IP camera
or streaming box that works on the LAN and shows a black frame from outside —
a support call that is never attributed to the CGNAT.

```mermaid
sequenceDiagram
    participant C as client 100.64.0.5
    participant N as Prisma Routing
    participant S as server (internet)
    C->>N: SETUP ... client_port=6970-6971
    Note over N: reserve 10514-10515 in the subscriber's block<br/>open two UDP mappings, RTP even
    N->>S: SETUP ... client_port=10514-10515
    S->>N: 200 OK ... client_port=10514-10515;server_port=9000-9001
    Note over N: restore the client's own pair<br/>server_port is the server's, untouched
    N->>C: 200 OK ... client_port=6970-6971;server_port=9000-9001
    S->>N: RTP to 200.150.0.17:10514
    N->>C: RTP to 100.64.0.5:6970
```

What it does:

| | |
|---|---|
| Matches | TCP with port **554** on the server side, in either direction |
| Rewrites | `client_port` in the `SETUP` request, and the echo of it in the `200` reply |
| Reserves | two **consecutive** public ports with the **RTP port even** |
| Opens | two UDP mappings, so the announced media is accepted when it arrives |
| Corrects | TCP sequence and acknowledgement numbers, because the rewrite changes the payload length |

Constraints worth stating, because each one is a decision:

* The allocated ports **MUST** be consecutive with the RTP port even
  (RFC 3550 §11). Clients that assume the convention — and much camera
  firmware does — fail when it is broken, and they fail as "no video".
* The pair **MUST** come from a block on the **same public address** as the
  control connection. The header carries only ports; the peer takes the address
  from the connection it is answering, so a pair taken from another block of
  the same subscriber would be announced and never reachable.
* Only port **554** is matched. Cameras are also found on 8554 and other ad-hoc
  ports, and those are deliberately not matched: the only thing that says "this
  stream is RTSP" without guessing is the well-known port. An operator who
  needs another one needs a knob, not a heuristic.
* `server_port` is **NOT** rewritten. It names the server's own ports, which
  are on the public side and already reachable. See the note below on the
  direction this ALG can and cannot help.
* A folded `Transport:` header, a single `client_port` with no range, a range
  that is not two consecutive ports, a message whose header block does not end
  in this segment — every one of them leaves the packet untouched and
  increments its own counter.

**Which direction this helps.** The subscriber has to be the RTSP *client*.
That covers the common deployments: a viewer or streaming box behind the CGNAT,
and a camera that publishes to a cloud recorder, because a publishing camera is
still the party that opens the connection and still sends `client_port`. It
does **NOT** make a camera behind the CGNAT reachable from the internet: that
connection is inbound and unsolicited, so it is dropped before any RTSP is
seen. Reaching an inbound camera needs a port forward
([#3.1](roadmap.md), static port forwarding), not an ALG.

### Sequence numbers, and why the failure arrives late

Rewriting `client_port=6970-6971` as `client_port=10514-10515` makes the
payload two bytes longer. Every byte the client sends afterwards is therefore
two further along the stream than the client believes, and every acknowledgement
coming back counts two bytes the client never sent.

Uncorrected, this does not fail at the rewrite. The control connection carries
on for a message or two and then stalls, and what reaches support is "the
camera stops after a few seconds", with nothing pointing at the header that was
edited.

Each session therefore carries a correction per direction, holding the offset,
the previous offset, and the sequence number of the segment that was rewritten:

* A segment **after** that point is moved by the new offset.
* The rewritten segment itself, and any **retransmission** of it, is moved by
  the previous one. A single running total gets that case wrong by exactly the
  length of the rewrite, and a retransmitted `SETUP` is not a rare event on a
  camera with a poor uplink.
* A retransmitted `SETUP` is also rewritten to the **same** public pair it got
  the first time. Refusing it would put the subscriber's private ports on the
  wire, and the server believes the last thing it read.

Only the most recent correction is remembered. A stream rewritten twice and
then retransmitting from before the *first* rewrite is still wrong; the
alternative is a per-session list of correction points on a datapath whose
whole point is not having any, and RTSP is request/response with a small
window, so the exposure is one message.

### Announced ports that are never used

A `SETUP` opens two mappings before anything has used them. If the media never
arrives — the client gave up, the server refused, the `SETUP` was retried with
different ports — those two ports would otherwise sit out the full UDP timeout.
A camera reconnecting in a loop turns that into exhaustion of its own
subscriber's block, which reaches support as "the internet stopped" with a
healthy dataplane.

An unused expectation therefore expires on `alg-expect` (60 s by default,
per-pool or global, `bpa timeouts alg-expect <s>`). The first packet in either
direction puts the mapping back on the protocol's own lifetime.

### Counters

`show errors` names them per node, and `show bpa pool` prints whether the ALG
is on — both are needed, because a zero counter means nothing on its own.

| Node | Counter | Meaning |
|---|---|---|
| `bpa-in2out` | RTSP Transport headers rewritten | a `SETUP` was rewritten |
| `bpa-in2out` | RTSP Transport not understood | the header exists and was refused |
| `bpa-in2out` | RTSP message spans segments | the header block does not end here |
| `bpa-in2out` | RTSP rewrite would not fit | the longer payload exceeds the buffer |
| `bpa-in2out` | RTSP media port pair unavailable | no even-aligned free pair in the block |
| `bpa-out2in` | RTSP Transport replies rewritten | a `200` reply was restored |
| `bpa-out2in` | RTSP reply not understood | the echoed ports match no mapping |
| `bpa-out2in` | RTSP reply spans segments | as above, inbound |
| `bpa-out2in` | RTSP reply rewrite would not fit | as above, inbound |

These nine reason strings are kept under **35 characters**, because `show
errors` truncates there and a counter whose name cannot be read whole is a
counter no script can match. It is a local rule, not a codebase-wide one: a
third of the counters in `bpa_errors.h` are longer, the longest at 78.

Evidence: `lab/rtsp.sh`, which asserts on the captured packet — the rewritten
pair, its parity, both checksums, the IP length, the delivered media, and the
sequence numbers of the segments that follow. `BPA_RTSP_OFF=1 sh tools/lab.sh
rtsp` runs it against a pool with the ALG disabled, where 11 of its 18
assertions fail. The parser's refusals are unit-tested without VPP in
`test/test_bpa_rtsp.c`, and the port-pair allocator in `test/test_bpa_ports.c`.

### SIP

`bpa alg <pool> sip <on|off>`, on by default, **UDP port 5060 only**.

Two failures, and an ISP pays for both. The phone registers a `Contact` nobody
can route to, so every inbound call rings nowhere — "I can call out but nobody
can call me". Or the call connects and there is no audio, because the SDP
announced a private address and a port on it. The second is the most expensive
support call an ISP takes, because it does not look like a network fault to
anybody: the signalling worked.

#### One rule, and everything follows from it

The parser locates spans; it decides nothing. A span is rewritten **only when
the literal IPv4 address in it is the address the session belongs to**. That
single rule settles three things that otherwise need special cases:

* **A response the subscriber sends carries the caller's `Via`.** Rewriting it
  would send the caller's own responses into this box. The address does not
  match, so it is not touched — and no request/response flag was needed to work
  that out.
* **A CPE that already knows its public address**, from STUN or from a previous
  `rport`, puts the public address in `Via`, `Contact` and SDP. None of it
  matches the private address, nothing is rewritten, and the two NAT traversals
  do not fight. This is the failure operators know as "the ALG broke my phone",
  and it is designed out rather than documented.
* **A message that does not come apart cleanly is refused whole**, counted, and
  passed through untouched. Half a rewritten SIP message is the one outcome
  worse than none.

#### What is rewritten

| | Outbound | Inbound |
|---|---|---|
| topmost `Via` sent-by | → public address**:**public port | restored on a **response** whose `Via` names this session's public address and port |
| `Contact` URI host | → public address**:**public port | — |
| SDP `c=IN IP4` | → public address | — |
| SDP `m=` port | → a reserved **RTP/RTCP pair**, RTP even | — |
| `Content-Length` | recomputed when the body changed length | — |

The port is always written, even where the header carried none. A `Via` naming
the public address without a port names 5060 on it, and this box maps no such
thing. The cost is that a UA which wrote no port gets one back; RFC 3261 §17.1.3
matches responses on the `branch` parameter, which is untouched, and every
in-kernel SIP ALG makes the same trade.

`Content-Length` is not optional. It is a third length over the same bytes,
invisible to IP and to UDP: a body that grew by two bytes under a header that
did not is a `400 Bad Request` from a proxy, or silence from a phone.

#### What is deliberately not rewritten

| | Why |
|---|---|
| `From`, `To` | Identities, not places. They are covered by the digest a registrar computes and are what a dialog is matched by. Nobody sends a packet to a `From` header. |
| `Call-ID` | Often contains the host part. An opaque identifier both ends compare byte for byte. |
| `Route`, `Record-Route` | Proxy addresses. Never the subscriber's. |
| Request-URI | Outbound it names the callee. Inbound it names this box's public address, because that is what the published `Contact` said; most user agents route on the dialog instead. Written down as not done. |
| SDP `o=` | RFC 4566 §5.2 makes it part of the session *identifier*; some stacks compare it across re-INVITEs. Rewriting it can turn a re-INVITE into a new session. It is not a destination. |
| `a=rtcp:` | Would put RTCP somewhere other than port+1. Reading it without being able to reserve that exact port is worse than not reading it. |
| `received=`, `rport=` | The far end stating what it actually saw — true, and how a CPE discovers it is behind NAT. Rewriting them replaces a fact with a lie. |
| `Contact` in a response | The remote's. In a `200` to a `REGISTER` it is the registrar echoing the binding it really holds, which is the public one. |

#### The media expectation

An SDP offer announces where the far end is to send RTP. Rewriting the address
and the port and opening no mapping delivers signalling and no audio, which is
the failure the ALG was deployed to remove. So each `m=` line whose governing
`c=` names the subscriber reserves a **consecutive pair** — RTP on the even
port, RTCP above it (RFC 3550 §11) — through the same `bpa_alg_reserve_pair`
the RTSP `SETUP` uses, and each pair lives on `alg-expect` until something uses
it.

Up to four media streams per body. Each costs a pair out of a 512-port block,
so that number is also the bound on what one offer can take from a subscriber;
an offer with more is refused rather than half-mapped. A stream offered at port
`0` is one being *refused* (RFC 3264 §6) and is not mapped, and neither is a
`port/count` range or a multicast `c=` with a TTL.

#### Where it must not fire, and what a hostile payload can do

Port 5060 is scanned continuously, so the inbound path is reachable by anyone.
Every read is bounded, and two bounds are structural rather than incidental:

* **A UDP datagram carries its own length as well as the IP header's**, and the
  two disagreeing is a truncated or crafted packet. Both are checked before a
  payload byte is read.
* **`Content-Length` must equal the body that actually arrived.** Otherwise the
  body this box would walk is not the body the endpoints will read.

Port pairs are reserved on the **outbound** path only, so nothing an attacker
sends can consume a subscriber's ports; the subscriber's own phone can, bounded
by its block and by `alg-expect`.

#### Why UDP only

SIP over TCP is legal and is what a message larger than the path MTU falls back
to (RFC 3261 §18.1.1). It is not handled, and the reason is not effort:

* A TCP SIP message is a **stream**. A parser that sees one segment cannot see
  the end of a message, and an INVITE with SDP and a few `Route` headers is
  regularly larger than one segment — so the honest TCP answer is reassembly,
  which is a different piece of work with a different memory story. RTSP gets
  away with one segment because its requests are small; SIP would refuse the
  very messages it exists for.
* SIP over TLS (`sips:`, 5061) cannot be touched by anything, and a UA
  configured for TCP is usually one configured for TLS.

A TCP connection to port 5060 is therefore never inspected. It is translated
like any other connection, which is what happens today — and because the ALG is
UDP-only it carries none of TCP's sequence-correction apparatus: what a UDP
payload rewrite invalidates is the IP total length, the UDP length and the UDP
checksum, and that is the whole list.

#### Counters

| Node | Counter | Meaning |
|---|---|---|
| `bpa-in2out` | SIP messages rewritten | a message left with this box's addresses in it |
| `bpa-in2out` | SIP message not understood, left untouched | refused whole and passed through |
| `bpa-in2out` | SIP datagram spans buffers | the message is not in one buffer |
| `bpa-in2out` | SIP rewrite would not fit | the longer message exceeds the buffer |
| `bpa-in2out` | SIP media port pair unavailable | no even-aligned free pair in the block |
| `bpa-out2in` | SIP responses rewritten | a response `Via` was restored |
| `bpa-out2in` | SIP response not understood, left untouched | as above, inbound |
| `bpa-out2in` | SIP response spans buffers | as above, inbound |
| `bpa-out2in` | SIP response rewrite would not fit | as above, inbound |

Evidence: `lab/sip.sh`, which asserts on the captured packet — every rewritten
field, every field that must *not* have moved (byte for byte, against the
payload as it was injected), the IP and UDP lengths, the UDP checksum,
`Content-Length` against the body that arrived, and the media actually reaching
the phone on the announced ports. `sh tools/lab.sh sip off` runs it against a
pool with the ALG disabled, where exactly 7 of its 18 assertions fail — the
header names which. It also runs under `LAB_WORKERS=1`. The parser's refusals
and the multi-edit arithmetic are unit-tested without VPP in
`test/test_bpa_sip.c`.

### PPTP, and the Call ID problem

PPTP splits itself in two: a TCP control connection on port 1723, and the
payload in GRE packets. GRE has no ports. What tells one tunnel from another is
a 16-bit **Call ID** that each end picks for itself and announces over the
control connection.

That is exactly what a CGNAT cannot allow. Windows and most routers pick Call
IDs from the bottom of the range, so two subscribers behind one public address
both choosing `1` is not a corner case - it is the normal case. Without an ALG
the inbound GRE for the two tunnels is indistinguishable, and in fact worse:
the Call ID falls outside every port block, so the arithmetic pre-check rejects
it and **no** PPTP tunnel works at all, collision or not.

So the Call ID is rewritten the way a source port is rewritten, and allocated
**from the same port block**. That is not tidiness. It means the inbound
arithmetic pre-check, the worker handoff and the RFC 8158 log all handle a PPTP
call without knowing that PPTP exists.

```mermaid
sequenceDiagram
    participant S as Subscriber 100.64.0.5
    participant B as Prisma Routing
    participant P as PPTP server
    S->>B: TCP 1723, Outgoing-Call-Request, Call ID 1
    Note over B: allocate 3585 from the subscriber's block
    B->>P: Outgoing-Call-Request, Call ID 3585
    P->>B: Outgoing-Call-Reply, Call ID 36865, Peer's Call ID 3585
    Note over B: learn 36865; now both directions are keyed
    B->>S: Outgoing-Call-Reply, Peer's Call ID 1
    S->>B: GRE, Call ID 36865
    B->>P: GRE, Call ID 36865 (unchanged: it is the server's)
    P->>B: GRE, Call ID 3585
    B->>S: GRE, Call ID 1
```

The rewrite never changes a length, so no TCP sequence number has to be
adjusted - which removes the hardest part of writing an ALG, and the part most
implementations get wrong.

### Two keys that are not each other's mirror

Inbound is ordinary. The packet carries the Call ID this box handed out, so
`(public address, Call ID)` finds the call, and the ordinary session key
already builds that.

Outbound is not. The packet carries the Call ID the **server** assigned, which
this box did not choose and cannot make unique: a subscriber with two PPTP
tunnels up - an ordinary home worker - can perfectly well meet two servers that
both picked the same value. So the outbound key carries the remote address in
the second key word.

That word was reserved for a VRF id, and GRE spends it. When VRF lands
([#26](https://github.com/andrediashexa/hexarouting/issues/26)) this key needs
a wider hash or a packed encoding. It is written down here rather than
discovered then.

A third key exists purely for the ALG, found by the subscriber's *own* Call ID,
so that a retransmitted call request maps to the Call ID already allocated
instead of burning a second one.

### Where it stops, deliberately

* **Plain GRE (RFC 2784) is not translated.** It has no per-flow identifier at
  all, so several subscribers behind one address cannot be told apart. It is
  dropped under its own counter, not under "truncated packet": the two are
  different problems and pointing at the wrong one costs an afternoon.
* **Incoming calls are not handled.** `Incoming-Call-Request` only appears when
  the subscriber is acting as a dial-in concentrator, which nothing behind a
  CGNAT can be - the call would have to reach it first, and there is no mapping
  until it does.
* **A control message split across TCP segments is counted, not parsed.**
  Reassembling would mean holding subscriber payload in the dataplane, and
  every PPTP implementation in use sends one small message per segment.
* **Fragmented GRE is dropped.** Shallow virtual reassembly recovers TCP and
  UDP ports from the first fragment; it does not parse GRE, and reading the
  fields it left behind would look up a key built from another protocol's data.
* **`Call-Disconnect-Notify` is read against the RFC.** RFC 2637 says its Call
  ID is the one the *server* assigned; deployed servers put the subscriber's
  there, and Linux's `nf_nat_pptp` has treated it as a peer Call ID for twenty
  years. Following the text would break against the servers that exist.

## IPsec ESP passthrough

ESP is in the ALG registry and is not an ALG. The other four exist because a
protocol writes an address or a port into a payload; ESP writes nothing this
box could correct, and the one field that looks like a port **MUST NOT** be
touched — RFC 4303 §3.3.2 puts the SPI inside the integrity check, so a
rewritten SPI arrives with an ICV that no longer verifies and the subscriber's
own stack discards the packet in silence. That is the stale-checksum failure
this project has already paid for once, except that this one is not repairable:
the key belongs to the subscriber.

So the addresses are translated and nothing else is. The only thing to invent
is the answer to *which subscriber does an inbound ESP packet belong to*, and
the answer is the **peer**:

```
inbound   (our public address, the peer's address)      -> subscriber
outbound  (private address, the peer's address, VRF)    -> session
```

Both directions know both halves without learning anything, so the first
inbound packet of an SA is delivered rather than lost. A subscriber holds as
many tunnels as it has peers, and each costs a session but **no port** — there
is nowhere in an ESP packet to put one.

### The one shared table

Every other mapping in this plugin is per worker, which is safe because both
directions of a subscriber are steered to the same worker: outbound by the
source address, inbound by the arithmetic that turns (public address, port)
back into a subscriber index. An inbound ESP packet has no port, so that second
step cannot run, and no rule computable from the packet alone puts the two
directions of a tunnel on one worker.

The alternative — steering ESP by the peer address — would put the session on a
worker that does not hold the subscriber's port block, and in dynamic mode that
worker cannot learn the subscriber's public address at all. So the binding table
is global (`bpa_main_t.shared`, which also holds the PPTP Call-ID binding). A
`clib_bihash` is multi-writer, so the price is a bucket lock paid by ESP packets
and by PPTP call setup and teardown — not by PPTP data — and the table has no
lifetime of its own:
entries are written by the outbound datapath and removed by
`bpa_session_free()`, which runs under the worker barrier.

### Where it stops, deliberately

* **Two subscribers sharing one public address whose tunnels go to the same
  peer gateway cannot be separated.** Every field of both flows is identical on
  the wire. The first to send keeps the binding; the second is refused under
  `ESP peer is another subscriber's` and is not bound. Delivering its inbound
  packets to its neighbour would be a guess, and the guess puts one customer's
  ciphertext into another customer's IPsec stack. This is the case NAT-T (RFC
  3948) exists for — and a CPE that does NAT-T never reaches this code, because
  it sends UDP 4500, which is an ordinary UDP session.
* **A binding's liveness comes from the outbound direction only.** An inbound
  ESP packet does not refresh `last_heard`, because the session may belong to
  another worker and a cross-worker write is the one thing this datapath does
  not do. A tunnel carrying anything at all sends in both directions; one that
  is idle for the tunnel timeout is rebuilt by the next outbound packet.
* **The tunnel timeout is shared with GRE.** Both are portless tunnels judged
  live by the same kind of signal — PPP sends LCP echoes, IPsec sends DPD — so
  half an hour of silence means the same thing for both. A second knob nobody
  would set differently is a second thing to keep in step.
* **Fragmented ESP is translated**, unlike fragmented GRE: nothing below the IP
  header is read, so there is no first-fragment field to recover.

Evidence: `lab/esp.sh`, which reads the SPI, the sequence number, the
ciphertext and the IP checksum off the captured packet — the SPI assertion is
that it did **not** change. `sh tools/lab.sh esp off` runs the same lab with
passthrough disabled, where 25 of its 31 assertions drop.

## Fragments

A non-first fragment carries no L4 header and therefore no port to match a
session. Without handling, it is dropped, and large DNS, VPN and gaming break
**intermittently** — the hardest symptom to diagnose.

VPP's shallow virtual reassembly caches the first fragment's ports and attaches
them to the following ones.

* The BPA nodes **MUST** declare `runs_after` on `ip4-sv-reassembly-feature`.
  Otherwise they may run first and read buffer fields that do not yet exist.
  This is checked in two places, because neither can see what the other sees
  ([#239](https://github.com/andrediashexa/hexarouting/issues/239)):

  | Check | What it reads | What it catches |
  |---|---|---|
  | `test/test_feature_order.py` (`make test`) | the four `VNET_FEATURE_INIT` blocks in the source | a declaration deleted, and a **new** feature node added without one |
  | `lab/frag.sh` | `show interface features`, the arc VPP actually computed | the order being wrong on the box, whatever the source declares |

  The source check is not the weaker one here, and that was measured. With all
  four declarations deleted VPP 26.06 still computes
  `ip4-sv-reassembly-feature` ahead of `bpa-in2out`: its sort falls back to
  registration order when nothing constrains the pair, and registration order
  agrees today. Every dataplane assertion in `lab/frag.sh` stays green. So
  what the declaration buys is not today's order but the guarantee that a VPP
  upgrade, a link order change or another plugin's constraints cannot take it
  away, and only the source records whether that guarantee is still being
  asked for.
* The reassembly stores ports in **network byte order**. Read as host order,
  12345 (`0x3039`) becomes 14640 (`0x3930`), the node misses the session and
  opens another — **burning one port per fragment**. A subscriber that
  fragments heavily exhausts its block on its own.

That second one was found only because the test checked the *port* of the
translated fragment, not merely that a packet came out translated. It did come
out: with the right address and the wrong session.

## Packet capture of one subscriber (#706)

An operator troubleshooting a customer needs that customer's packets for seconds
to minutes, and the dataplane's own `pcap trace` cannot give them. Measured on
the first production box on 2026-12-18: on a VLAN sub-interface it captured
nothing, and on the parent interface it filled 150,000 packets in 0.2 s at 390
kpps, every packet twice (before and after the translation). The filter has to
be in the dataplane, and per subscriber.

```mermaid
flowchart LR
    A["API / VTY<br/>capture.Manager"] -->|"bpa_capture_start"| P
    subgraph P["bpa plugin, while a capture runs"]
        U["bpa-capture-up<br/>ip4-unicast, before the CGNAT<br/>source = subscriber"] --> R[("ring per worker<br/>first 96 bytes")]
        D["bpa-capture-down<br/>ip4-output, after the CGNAT<br/>destination = subscriber"] --> R
    end
    A -->|"bpa_capture_read, every 250 ms"| R
    A --> F[("pcap + table per port<br/>kept 15 minutes")]
```

* **Where.** On each inside interface of the CGNAT: the upload on the
  `ip4-unicast` arc before `bpa-in2out`, the download on the `ip4-output` arc
  after the CGNAT has rewritten the destination. That is what a tcpdump on the
  subscriber's own machine sees. On the output arc the buffer starts at the
  link header the rewrite wrote - Ethernet, or Ethernet with a VLAN tag on the
  production box's sub-interfaces - so the IP header is found by the ethertype
  (`bpa_cap_ip_offset`), never by the first byte.
* **What is kept.** The first `snaplen` bytes of each packet, 96 by default and
  256 at most: headers and the first bytes of the payload. The rest is the
  subscriber's content and is not kept.
* **The bounds are the dataplane's own.** A packet cap shared by every worker
  through one counter, a deadline, and a ring per worker that drops and counts
  when full, so the datapath never waits. A process node turns the capture off
  at the deadline even if the control plane has died.
* **The bounds the control plane adds.** One capture at a time on the box (the
  console and the API each hold a manager, and the dataplane is asked whether
  one runs), refused when the busiest worker is above 70% busy and stopped if it
  reaches it, an ended capture kept 15 minutes, every start, stop and delete in
  the log with who asked. Administrators only.
* **The drain.** The rings are one writer and one reader: the control plane
  reads them every 250 ms with a thread-safe message (`bpa_capture_read`), so
  no barrier stops the workers for a read.
* **Nothing when idle.** The nodes are on an interface's arcs only while a
  capture runs.
* **Where it stops, deliberately.** IPv4 only: the CGNAT's subscribers are IPv4
  inside addresses and IPv6 is forwarded, not translated. A PPPoE midchain
  interface starts at the IP header and is read as such; it has not been
  measured on a box. A request by public address and port, and by customer name,
  is not in this issue: the first needs the translation table, the second the
  identity table, since the inside address is dynamic.

## Project state

- [x] BPA reference model (`ref/bpa_model.py`, `ref/validate.py`)
- [x] C mapping core, checked against the model (`make test`)
- [x] Per-subscriber port allocator
- [x] Plugin loads in VPP 26.06 with pool CLI
- [x] Pools of non-contiguous prefixes
- [x] `in2out` / `out2in` nodes, verified by packet injection
- [x] Per-worker session table with configurable timeouts
- [x] Worker handoff, verified with two workers
- [x] Routing: BGP, OSPF and IS-IS reaching the VPP FIB
- [x] Pool validated against local addresses
- [x] Dynamic block allocator with hold-down and per-worker partitioning
- [x] Fragment handling via shallow virtual reassembly
- [x] TCP state and ICMP error translation
- [x] Per-pool timeouts, half-open TCP state and port hold-down ([#12](https://github.com/andrediashexa/hexarouting/issues/12))
- [x] Extended blocks per subscriber, with a cap ([#13](https://github.com/andrediashexa/hexarouting/issues/13))
- [x] Hairpinning, subscriber to subscriber ([#16](https://github.com/andrediashexa/hexarouting/issues/16))
- [x] Full cone by default, with the restricted cone as a per-pool choice ([#15](https://github.com/andrediashexa/hexarouting/issues/15), [#50](https://github.com/andrediashexa/hexarouting/issues/50))
- [x] FTP, RTSP and PPTP/GRE ALGs, switchable per pool ([#42](https://github.com/andrediashexa/hexarouting/issues/42), [#43](https://github.com/andrediashexa/hexarouting/issues/43), [#44](https://github.com/andrediashexa/hexarouting/issues/44))
- [x] IPFIX export over UDP and TCP ([logging.md](logging.md))
- [x] Dated configuration trail
- [x] Single VTY (`prismash`) with completion and contextual help
- [x] Binary API with real return codes
- [x] Appliance: boot tuning, systemd units, ISO ([appliance.md](appliance.md))
- [x] The ISO is an installation medium: no credentials, guided `install` ([#52](https://github.com/andrediashexa/hexarouting/issues/52))
- [x] **HA: active/standby**, a virtual router on the dataplane interface, with the mapping comparison and the refusal that goes with it ([#6](https://github.com/andrediashexa/hexarouting/issues/6), [#7](https://github.com/andrediashexa/hexarouting/issues/7), [#8](https://github.com/andrediashexa/hexarouting/issues/8), [#9](https://github.com/andrediashexa/hexarouting/issues/9), [ha.md](ha.md)). Sessions are **not** synchronised, which is a refusal by cost and not an omission
- [ ] Migrate `prismash` from the CLI to the binary API

What is still missing, and why each item matters, is in
[roadmap.md](roadmap.md) — including the items that turn out to be already
satisfied by this design rather than needing to be built.

## NAT64 (#485, in progress)

A pool whose inside is IPv6 is being built in phases; what exists and what
each phase adds is in [docs/nat64.md](nat64.md). Phase 1 is arithmetic only
(`src/plugins/bpa/bpa_nat64.h`): the subscriber index over IPv6 prefixes, RFC
6052 and the 24-byte inside key. No datapath uses it yet.
