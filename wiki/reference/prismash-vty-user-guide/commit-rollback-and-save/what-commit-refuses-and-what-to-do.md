# What commit refuses, and what to do

The refusals of `commit`, one by one. This page is part of [commit, rollback and save](/s/wiki/doc/commit-rollback-and-save-HVsz5GElE1).

## What `commit` refuses, and what to do

Refusing is the strongest thing this equipment does: it knows the box's state and the change at the same time, and there are cases where applying means losing the box.

In the refusals in this section **nothing is applied** - the candidate stays as it is and you remain in the session. All of them are decided before the box touches anything.

There are **two** messages that do not work like that, and they are further below: the routing read-back one and the one about routing that changed nothing. Both are discovered after routing has already received the configuration, and in them the rest of the commit is applied. Before leaving an error believing the box is untouched, read the message: it says which of the cases you have on screen.

The messages appear in English, because that is what the box prints. They are here so you can find yours.

### `this change locks everybody out`

After this change no account would get in over SSH: either none has an authorized key, or password authentication would be turned off for all those that have a password. Give some account a key, or allow password again for one that has one.

### `this change leaves nobody able to configure the box`

Someone still gets in, but nobody who gets in has the administrator role. A CGNAT operator does not grant roles, so the way back would be through a root shell that perhaps nobody has. Give `role administrator` to another account first, or allow root over SSH.

### `cgnat logging enable: UDP export has no collector`

Logging is on and there is nowhere to send it. A box in that state looks like it records everything and delivers nothing - and the record is precisely what needs to exist a year later. Add `logging udp <collector> src <source>` inside `nat` > `cgnat`, or export over TCP with `logging tcp <collector>`, at the same level.

It is worth noting where this is refused: **here**, and not in the dataplane. Refused there, the rest of the change would already have been applied.

### `routing is configured and FRR is not answering`

There is routing configuration in the candidate and routing does not answer. Applying now would mean silently losing everything that is routing. The refusal comes in three lines, and the second and third say where **not** to look:

```
error: routing is configured and FRR is not answering
    'systemctl status frr' and its journal say why; blaming the configuration
    for a daemon that is not running sends somebody to debug the wrong thing
```

The configuration is not the problem. A daemon that is not up refuses nothing, answers nothing and leaves no log in the candidate - whoever goes looking for the error in the configuration will look for a long time.

### `pool '<name>': no prefix-inside` / `no prefix-outside`

A pool missing one of the two sides translates nothing. It is not a setting completed later: a pool accepted like that would be a pool that exists and is useless. The refusal says which of the two is missing and shows the statement that completes it:

```
error: pool 'RFC6598': no prefix-inside and no prefix-outside
    e.g. 'prefix-inside 100.64.0.0/10', 'prefix-outside 203.0.113.0/28'
```

These are the **pool's prefixes** - who arrives (`prefix-inside`) and what it is translated to (`prefix-outside`) -, not the interface role (`interface <name> inside|outside`), which is something else. Up to version 0.148.2 the message said `inside and outside required`.

### `pool '<name>' would be refused`

The dataplane looked at the whole definition - block size, prefix overlap, capacity, and whether the public range collides with a local address - and said no. The next line carries its reason, in its words.

### `block-stride applies to bpa pools only, not to pool <name>`

`block-stride` says how far away the **second** block of a subscriber that filled the first one is, counted along the **mapped** blocks of its public address. In a `deterministic` pool the extra block does not come from there: it comes from the **reserve**, which is a separate set with its own selection rule - a free reserve block on the subscriber's own address, if that worker's slice has one; otherwise, any free block that worker's slice has in the reserve, on any address, as described on the [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) page. That path never goes through the mapped blocks, and that is why `block-stride` is never read there - at no size, and on no machine.

The refusal shows the two conflicting lines, `mode` and `block-stride`, because either one resolves it and which one to change is your decision: remove `block-stride`, or put the pool in `mode bpa`.

It is the same symmetry as `reserve`, which only exists in a deterministic pool: each of the two settings belongs to one mode only, and the equipment prefers to say so rather than store a setting that would never take effect. A pool that **was** dynamic, had `block-stride` and becomes `deterministic` lands exactly here - and this is the time to find out what it is losing, not months later, looking at a screen that promises a distribution the box does not do.

**A file saved by an earlier version** can have both in the same pool, because the combination used to be accepted and `block-stride` simply never applied there. At boot the box **does not refuse** that file: it brings the pool up without `block-stride`, exactly as it was already running, and leaves in the boot log the line `note: block-stride <n> dropped from pool <name>`. The next `save` writes the file without the line. A `rollback` to a revision that still has both loads the revision into the candidate and applies nothing, like any `rollback`; it is the following `commit` that hits the refusal above. On a box that came up this way the pool is already running **without** `block-stride`, so what that `commit` refuses is the line added to a pool that stays where it is - not a new pool. The difference between boot and prompt is deliberate: at boot nobody is watching, and a box that comes up with no pool at all because of a setting that never took effect is a price nobody asked to pay.

### `this box has no interface <name>` and `interface <name>: this box has no such interface`

A statement names an interface that does not exist here. The first form comes from a routing or CGNAT line that points to it; the second, from entering an `interface` block the box does not have. `show interface` lists the names it has, and that is where the name should come from - inventing one is how the problem starts.

**At boot it is different: a card that disappeared does not bring down the rest.** If the saved file cites a card the dataplane does not have when the box comes up - an SFP module the driver refused, a card removed from the server -, the box applies everything that does not depend on it and leaves out only what does: the card's own block, its sub-interfaces, a bundle left with no member, a VRRP `track` on it, the FRR block and any routing line that cites it. Management, routes and the other pools come up normally. The console and the journal warn with `warning: this box does not have: <card>`, and what was left out appears in:

```
show configuration pending
```

While something is pending, `save` is refused (`save: refused, nothing was written`): the configuration in use is missing the card's lines, and writing would be how the file loses them. When the card appears, the box applies on its own what was waiting for it - the same as a boot with the card would do. If someone ran `commit` after the boot, it does not write the file over it: it warns once and leaves the decision to you. To give up what is pending and be able to save again:

```
clear configuration pending
```

Through the API, the `prisma.v1.Configuration` health service stays `NOT_SERVING` while something is pending.

### `a bundle member this box does not have`, `a port in two bundles` and `a bundle member with config of its own`

The three refusals of an LACP bundle (`interface ae<n>`), each with the port name at the end:

```
error: a bundle member this box does not have: ens29
error: a port in two bundles: enp2s0
error: a bundle member with config of its own: enp2s0
```

The first is a `member` with a port the dataplane does not have, almost always a typo. The second is the same port in two bundles: a port can belong to only one. The third is a member with its own address or CGNAT side. A member stops forwarding on its own, so that configuration goes on the `ae<n>`, not on the port. Remove the configuration from the port and put it on the bundle.

### `this next hop is on no connected network: <next hop>`

A static route whose next hop is not on any connected network of this box. It would be accepted and would never forward anything, because there is no interface to reach that address through. Check the address, or configure the interface that should carry it.

### `cannot reach the dataplane: <reason>`

The VTY could not talk to the dataplane, so it can neither apply nor check. It is not a refusal about your change: it is the box saying half of it is not answering. `show version` says which services are up.

### `FRR accepted <n> statement(s) of this commit and did not keep them`

**This is the different refusal.** It is not decided before applying: the box handed the configuration to routing, read back what it kept, and found that part of it is not there. The discovery only exists after applying.

```
error: FRR accepted 1 statement(s) of this commit and did not keep them
    router static / 203.0.113.0/24 next-hop blackhole
    this commit is NOT in effect as written, and nothing was rolled back: the
    rest of it is applied. 'rollback 1' puts the box back
    the configuration this box holds and the one FRR is running are not the
    same; 'show configuration' is this box's, 'start shell' then 'vtysh -c
    "show running-config"' is FRR's
```

Read the second sentence carefully, because it contradicts what holds for all the other refusals: **nothing was undone, and the rest of the commit is in effect**. CGNAT and the box's own configuration are applied. Whoever leaves here thinking the box is as it was will diagnose the wrong box.

`rollback 1` is the way back: it loads the previous revision into the candidate, and you apply it with `commit` like any other.

The refused statements appear one per line, with the block they belong to. Those marked `<- not checked` are the ones this box passed through without reading: they have no grammar here, they went to routing word for word, and they are the ones routing is most likely to have discarded.

The last sentence is what to do next. The two configurations diverged, and there is a command to read each one: `show configuration` shows this box's.

### `the routing half of this commit reached FRR and changed nothing`

The sibling of the previous one, and also discovered **after** applying: CGNAT and the box's own configuration are in effect, and none of the new routing statements took. The box lists up to five of them and gives the two likely causes:

```
error: the routing half of this commit reached FRR and changed nothing
    all 2 new statement(s) are still outstanding
```

The common cause is a stopped routing daemon — `show version` says which are up. The other is harmless: statements that repeat routing's own default value, which it does not store. In both cases the box does not write `commit complete`, because that is the sentence every following diagnosis is built on.

### And the two that are not refusals, but explicit requests

`commit remap` and `commit cutoff` exist because re-mapping subscribers and withdrawing the prefix that carries your session are the two worst things done here by accident. They are described above, and the difference is that these changes **can** be made: they just cannot be made by accident.

They are different words on purpose: one moves the subscribers, the other costs the session you are typing in, and whoever acknowledged one was not warned about the other.

# See also

* [commit, rollback and save](/s/wiki/doc/commit-rollback-and-save-HVsz5GElE1) — the page that brings this subject together
