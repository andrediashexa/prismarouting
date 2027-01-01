# Interface, bundle, route and dataplane refusals

These refusals appear when the configuration names a port, a bundle or a next hop that does not exist on this box, or when the VTY cannot reach the dataplane. In all of them, nothing is applied.

# `this box has no interface <name>` and `interface <name>: this box has no such interface`

**What it means:** a command names an interface that does not exist here.

* The first form comes from a routing or CGNAT line that points to it.
* The second comes from entering an `interface` block the box does not have.

**What to do:** `show interface` lists the names the box has, and that is where the name should come from. Making one up is how the problem starts.

## At boot it is different: a card that disappeared does not bring down the rest

If the saved file names a card the dataplane does not have when the box comes up — an SFP module the driver refused, a card removed from the server —, the box applies everything that does not depend on it. Only what depends on it is left out:

* the card's own block and its sub-interfaces;
* a bundle left with no member;
* a VRRP `track` on it;
* the FRR block and any routing line that names it.

Management, routes and the other pools come up normally. The console and the journal warn with `warning: this box does not have: <card>`, and what was left out appears in:

```
show configuration pending
```

* While something is pending, `save` is refused (`save: refused, nothing was written`). The configuration in use is missing the card's lines, and writing would be how the file loses them.
* When the card shows up, the box applies on its own what was waiting for it — the same thing a boot with the card would do.
* If someone ran `commit` after the boot, it does not write the file over that: it warns once and leaves the decision to you.
* Through the API, the `prisma.v1.Configuration` health service stays `NOT_SERVING` while something is pending.

To give up what is pending and be able to save again:

```
clear configuration pending
```

# LACP bundle refusals

A **bundle** (`interface ae<n>`) joins several physical ports into a single link, using the LACP protocol. There are three refusals, each with the port name at the end:

```
error: a bundle member this box does not have: ens29
error: a port in two bundles: enp2s0
error: a bundle member with config of its own: enp2s0
```

| Refusal | What it means | What to do |
|---------|---------------|------------|
| `a bundle member this box does not have` | a `member` with a port the dataplane does not have, almost always a typo | fix the port name |
| `a port in two bundles` | the same port in two bundles; a port can belong to only one | remove the port from one of them |
| `a bundle member with config of its own` | a member with its own address or CGNAT side; a member no longer forwards on its own | remove the configuration from the port and put it on `ae<n>` |

# `this next hop is on no connected network: <next hop>`

**What it means:** a static route whose next hop is not on any connected network of this box. It would be accepted and would never forward anything, because there is no interface to reach that address through.

**What to do:** check the address, or configure the interface that should carry it.

# `cannot reach the dataplane: <reason>`

**What it means:** the VTY could not talk to the dataplane, so it can neither apply nor check. It is not a refusal about your change: it is the box saying that half of it is not answering.

**What to do:** `show version` says which services are up.

# See also

* [What commit refuses, and what to do](/s/wiki-en/doc/what-commit-refuses-and-what-to-do-2MvPweAfAP) — all the messages
