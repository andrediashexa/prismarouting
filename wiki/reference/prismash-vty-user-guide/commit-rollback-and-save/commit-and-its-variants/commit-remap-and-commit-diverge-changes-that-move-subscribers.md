# commit remap and commit diverge: changes that move subscribers

This page explains the two `commit` locks tied to subscriber mapping: `commit remap` (the change moves people who are already connected) and `commit diverge` (the change makes this box differ from its HA peer). Both turn a silent accident into an explicit decision.


:::info
**In short:** the plain `commit` refuses a change that moves subscribers and shows how many. If that is what you mean, type `commit remap`. On a box with `vrrp`, `commit` also refuses to differ from the peer; if that is one step of your change, type `commit diverge`.

:::

# `commit remap` — the lock against the silent disaster

A plain `commit` **refuses** changes that alter the mapping of existing subscribers (each one's public address and port block). You must ask for them by name, with `commit remap`.

The reason: this is the worst kind of failure possible on this device. Adding a public prefix drops the **whole** subscriber base at the same time, and the machine reports nothing abnormal — because, from its point of view, nothing abnormal happened.

## Example: the refusal and the numbers

The dataplane holds both definitions and runs the same arithmetic it would run afterwards. The count is exact, not an estimate, and it comes with two sample subscribers, from where to where:

```
error: this change re-maps subscribers that already have mappings
    1024 of 1024 subscribers change public address or port block; 512 hold live
    state right now
    100.64.0.5 moves from 200.150.0.17:1536-2047 to 200.150.0.33:2048-2559
    100.64.0.9 moves from 200.150.0.17:2048-2559 to 200.150.0.34:1536-2047
    every session on this pool ends when it is applied. Past answers stay
    resolvable - the configuration trail records which definition was in force
    - but the subscribers do not.
    if that is what you mean, type: commit remap
```

Record that first number in the change ticket: it is how many customers will call.

Which pool fields remap is in [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y).

# `commit diverge` — when the box is paired with another

On a box that **holds a service address together with a peer** — that is, one that has `vrrp` on an interface —, `commit` checks the candidate against the peer's configuration, the one you copied to `/etc/prisma-routing/peer.conf`. It **refuses** a change that would make the two map subscribers in different ways:

```
error: this change maps subscribers differently from the peer
    this box stands for a service address with another one, so a takeover would
    translate them there
error: pool 'business' is on this box and not on the peer, so after a failover
    its subscribers are translated by nothing at all
    nat / cgnat / pool business
    a takeover would put subscribers on blocks the other box never used, and
    neither box would log anything unusual, because nothing unusual happened to
    either of them
    if that is what you mean, type: commit diverge
```

**Why it is a refusal and not a warning.** In deterministic mode the mapping is a function of the configuration. Two boxes with the same pool agree without exchanging a byte. Two boxes with different pools **fail silently**: the failover starts mapping subscribers to blocks the other box never used, and both log a perfectly normal day. There is no symptom to notice later.

**Why there is a word that overrides it.** Two boxes are not committed at the same instant. Every correct capacity expansion makes the pair diverge between the first commit and the second. A refusal with no way out would fire on every correct procedure, and the way out would become "stop copying the peer's configuration", which removes the check instead of the divergence. `commit diverge` is you saying you know, and the commit goes ahead.

**On a box that is not paired, none of this happens.** With no `vrrp` on any interface, a `peer.conf` there is comparison material and nothing more: the box **warns** about the difference and applies, as it always did. No file in `/etc` creates a relationship the configuration does not declare.

# Next step

* [commit cutoff: the prefix that carries your session](/s/wiki-en/doc/commit-cutoff-the-prefix-that-carries-your-session-D96U3tHi4W)
