# BGP: warning for an eBGP session without maximum-prefix

This page explains the warning `commit` shows when an eBGP session has no `maximum-prefix`, why it exists and when it does not appear.


:::info
**In short:** without `maximum-prefix`, a neighbor that leaks the full table fills the box until memory runs out. The box **warns, never refuses**, and warns only once, for the change that created the situation. iBGP sessions are left out.

:::

# The warning

```
warning: this eBGP session has no 'maximum-prefix': a peer that leaks a full
    table fills this box and nothing here stops it. 'neighbor 200.150.0.2
    maximum-prefix 10000' tears the session down instead of the box
    neighbor 200.150.0.2 remote-as 65001
```

To fix it, the message itself suggests the line: `neighbor 200.150.0.2 maximum-prefix 10000`, which drops the session (and not the box) above 10,000 prefixes.

# Why it exists

A neighbor that leaks the full table into equipment sized for a few thousand routes brings the equipment down. BGP **prevents nothing by default**: routing accepts every prefix the neighbor sends until memory runs out. `maximum-prefix` is the only sentence that drops the session instead of the equipment.

# Why it is only a warning

The choice belongs to whoever operates the box. A route server, a customer whose table is known to be small and a lab link run without a limit on purpose.

# When the warning appears, and when it does not

* **It speaks once.** The warning comes out for the neighbors that **this change** puts in that state. A box with three transits deliberately without a limit would carry three warnings on every commit for the rest of its life, and an alarm that is always on is an alarm nobody reads.
* **iBGP is left out**, by design: on the other side is equipment of the same operator, the table is the one this AS already decided to carry, and a limit there fires when the network grows, not when someone leaks. This holds for a `remote-as` equal to the stanza's own AS and for `remote-as internal`.
* **On a peer group, it covers all members.** A `maximum-prefix` on the group is where someone with six transits sets the limit only once.
* `maximum-prefix-out` **does not cover it**: that sentence limits what **this** box advertises, which is another subject.
* **In a VRF**, the local AS is the block's: the same neighbor AS can be eBGP in one block and iBGP in another, and the warning follows that.

# See also

* [BGP: routing policy, refusals and warnings](/s/wiki-en/doc/bgp-routing-policy-refusals-and-warnings-hT4cEWyj6k) — the page that brings this subject together
* [BGP: router bgp and neighbor commands](/s/wiki-en/doc/bgp-router-bgp-and-neighbor-commands-kINoEOebAL) — the `maximum-prefix` syntax
