# Checking that the two boxes agree

This page shows how the box compares its own configuration with the peer's, and how to read `show cgnat ha`. It is for whoever maintains a pair.


:::info
**In short:** copy the peer's saved configuration to `/etc/prisma-routing/peer.conf`. Then `show cgnat ha` tells you whether a switchover would leave each subscriber on the same address and block, and `commit` refuses changes that would make the pair diverge.

:::

# The question the check answers

Would a switchover leave each subscriber on the same public address and the same port block? `show cgnat ha` answers that and nothing more.

# Giving the box the peer's configuration

To compare, the box needs the other one's configuration. **VRRP carries no configuration at all**: the RFC advertises a priority and an address, and nothing else. So the peer's configuration arrives as a file:


1. On the other box, run `save`. It writes `/etc/prisma-routing/prisma-routing.conf`.
2. Copy that file to `/etc/prisma-routing/peer.conf` on this box.

# `commit` refuses a change that would diverge

On a box that is part of a pair (with `vrrp` on some interface and a readable `peer.conf`), a candidate that would map subscribers differently from the peer is **refused by pool name**.

`commit diverge` is the word for someone who knows what they are doing. It exists because two boxes are not committed at the same instant: every correct expansion makes the pair diverge between the first commit and the second. The page [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) describes the full refusal.

The same comparison runs in `commit check` and in `commit`. A change that pulls the pair apart shows up when it is made, and not when the other box is needed.


:::info
**On a box that is not part of a pair, this is a warning and never a refusal**, on purpose. With no `vrrp` on any interface, a `peer.conf` there is comparison material, and a file in `/etc` does not create a relationship the configuration does not declare.

**On a box that is part of a pair, it is a refusal, with a word that overrides it.** Every legitimate capacity expansion pulls the pair apart between the first commit and the second. A refusal with no way out would fire in every correct procedure, and the way to escape it would become to stop copying the peer's configuration, which removes the check, not the divergence. That is why `commit diverge` exists.

:::

# How to read `show cgnat ha`

Example of two boxes that diverge:

```
prisma> show cgnat ha
  this box
    mapping fingerprint  50e2b92f23c2707c
    pools                residencial

  role
    enp1s0 vrrp 1   master, holding the address
      address(es)        100.64.3.254
      virtual mac        00:00:5e:00:01:01
      priority           200

  peer, from /etc/prisma-routing/peer.conf
    mapping fingerprint  9e7394fc505d2eff
    pools                residencial
    copied               2026-09-12 09:14:31

  the pair
    every virtual router this box carries has one on the peer with the same id,
    the same address and a different priority

warning: pool 'residencial' does not map subscribers the same way on the two
    boxes, so a failover moves them to other public addresses and port
    blocks, and neither box logs anything
    this box: block-size 2048
    the peer: block-size 1024
```

| Part | What it says |
|------|--------------|
| `this box` | The mapping **fingerprint** of this box (a numeric summary of the math) and the pools |
| `role` | The role of each virtual router, address, virtual MAC and advertised priority |
| `peer, from ...` | The peer's fingerprint, the pools and **when the file was copied** |
| `the pair` | Whether the virtual routers of the two boxes form a real pair |
| `warning: ...` | **Which pool** differs and **which lines** differ |

When the two agree, the last part becomes a single sentence:

```
  the two boxes map every subscriber to the same public address and the same
  port block
```

# The screen also checks the virtual routers

The peer's file is the configuration it saved, so it carries its `vrrp` lines too. Two boxes that map every subscriber the same way can still be a pair that never fails over. When everything is right, you see:

```
  the pair
    every virtual router this box carries has one on the peer with the same id,
    the same address and a different priority
```

Two possible findings, both configuration errors with no symptom until the day it matters:

* **The same priority on both boxes.** RFC 5798 breaks the tie by the higher source address. The pair works, but which box keeps the service is decided by something nobody wrote. The first failover lands wherever the addressing puts it.
* **A** `**vrid**` **that only one of the boxes holds.** There is no standby for that address: the box that has it is alone. A different virtual address under the same `vrid` is this same finding twice, once for each box.

The comparison is by `**vrid**` **and address**, never by interface name. `enp1s0` here can be `enp2s0` there and the pair is correct.

# Next step

* [Which fields must match on the two boxes](/s/wiki-en/doc/which-fields-must-match-on-the-two-boxes-QM4HPBRiJs)
