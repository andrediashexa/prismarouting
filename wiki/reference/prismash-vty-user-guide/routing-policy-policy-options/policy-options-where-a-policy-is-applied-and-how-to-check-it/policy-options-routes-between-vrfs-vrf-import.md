# policy-options: routes between VRFs (vrf-import)

This page shows how a VRF receives routes from another VRF, or from the default table, filtered by a policy. A **VRF** is a separate routing table inside the same box, like a virtual router for a customer or a service.


:::info
**In short:** `vrf-import <vrf> policy <policy>` inside `router bgp ... vrf <name>`. Only what a term accepted comes in. One policy per address family; to treat each source differently, use `from source-vrf`.

:::

# An annotated example

Inside `router bgp <asn> vrf <vrf>` (or `router bgp <asn>`, which is the default table), in the address family:

```
router bgp 65000 vrf red
 address-family ipv4 unicast
  vrf-import svc policy LEAK
  vrf-import default policy LEAK
 exit-address-family
 exit
```

The VRF `red` starts receiving the BGP routes of VRF `svc` and of the default table that the `LEAK` policy accepts, with its `set` actions.

# The commands

| Command | What it does |
|---------|--------------|
| `vrf-import <vrf>\|default policy <policy>` | The VRF receives the routes the policy accepts, with its `set` actions. What no term accepted stays out. |
| `vrf-import <vrf>\|default` | Imports everything, without a policy, in a family that does not have a policy yet. |
| `no vrf-import <vrf>\|default` | Undoes it. The policy goes away together with the family's last import. |

# Rules

**One policy per address family.** Routing applies the same policy to all the VRFs a family imports. That is why a second policy in the same family is refused, and so is an import without a policy in a family that already has one. To treat each source differently, use `from source-vrf` in the terms. This holds for IPv4 and IPv6, each family with its own.

**What the policy can change.**

* Accepted: `set local-preference`, `set community`, `set large-community`, `set med`, `set metric`, `set origin` and `set weight`.
* Refused: `set next-hop`. The next hop is the source VRF's, and traffic goes through it.
* Refused: `set extended-community`. The route targets are what routing itself uses to import.
* Refused: `from neighbor`. The imported route comes from a VRF, not from a neighbor; `from source-vrf` is what says which VRF.

**No** `**rd**` **and no** `**route-target**`**.** Routing chooses them by itself for this kind of import.

**The Linux VRF comes from** `**vrf <name> table <n>**`**.** The routing VRF needs a Linux VRF with the same name. Declare it with `vrf red table 10`, in the same table as the `vrf 10` of its interfaces (see [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn)).

**The box's own VRFs.** `prisma-bp`, and any VRF whose name starts with `prisma-`, belongs to the box itself: no route goes into it or out of it, neither by `vrf-import` nor by routing's `import vrf` typed by hand.

# The connected subnet also crosses over

When the source VRF has `redistribute connected` and the other one imports it, routing installs that route in Linux pointing to the source VRF itself, without a next hop. Since 0.149.0, the box carries that route into the dataplane on its own: the importing VRF looks up the destination in the source VRF's table.

There is nothing to configure. Each route carried appears once in the journal, with the names of the VRFs:

```
prisma-routing-leaks: 10.10.0.0/24 in svc, through red (VPP table 30, a lookup in table 10): installed
```

It goes away by itself when the import is undone, and comes back by itself after a dataplane restart.


:::info
Up to 0.148.16, the route existed in BGP and in Linux, but not in the dataplane, and a host on the connected subnet could not be reached from the other VRF.

:::

# How to know it worked

* `show policy` shows `vrf-import` on the policy's `applied:` line.
* `test policy <policy> rib <prefix> vrf <source> at vrf-import` simulates the import of a route the box has (see [policy-options: simulating with test policy](/s/wiki-en/doc/policy-options-simulating-with-test-policy-QzaXYfFlNq)).

# See also

* [policy-options: where a policy is applied and how to check it](/s/wiki-en/doc/policy-options-where-a-policy-is-applied-and-how-to-check-it-0uhXAecMzw) — the page that brings this subject together
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — BGP in a VRF
