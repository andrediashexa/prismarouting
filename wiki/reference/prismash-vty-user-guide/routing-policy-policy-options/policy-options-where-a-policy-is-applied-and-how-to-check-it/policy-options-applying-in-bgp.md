# policy-options: applying in BGP

This page shows how to use a policy in BGP: on neighbors (`import` and `export`), in a chain, and at the other points of `router bgp` (default, `network`, aggregate, conditional advertisement and `table-policy`).


:::info
**In short:** `neighbor <neighbor> import <policy>` filters what arrives; `export`, what goes out. On a BGP neighbor, what no term decided is **accepted**. A list in brackets applies several policies in a chain.

:::

# On a neighbor: `import` and `export`

Inside `router bgp`, in the address family, per neighbor or per peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export SAIDA
 exit-address-family
 exit
```

| Command | What it does |
|---------|--------------|
| `neighbor <neighbor> import <policy>` | The policy filters and changes what arrives from this neighbor. |
| `neighbor <neighbor> export <policy>` | The policy filters and changes what is advertised to it. |

* The policy must exist: `import` or `export` of a name that no `policy-statement` has is refused at the prompt.
* On a BGP neighbor the routes are BGP routes: a term with a `from protocol` that does not include `bgp` does not apply there.

## A policy chain

In place of one policy, a list in brackets: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`.

* The route goes through the policies in order; the first that accepts or rejects decides.
* `then next policy` passes the route on with what the term changed.
* The same holds for `export [ ... ]` in OSPF and IS-IS.
* A policy cannot appear twice in the same chain.

## How it appears in the running configuration

The neighbor appears with the `route-map` the policy was translated into: `neighbor 10.0.0.2 route-map PO-SAIDA-OUT out`, or `PO-BOGONS+CLIENTES-IN` for a chain. All names that start with `PO-` come from this translation, and a `route-map` or list typed by hand with this prefix is refused.

# In BGP, beyond the neighbor

Inside `router bgp`, in the address family:

| Command | What it does |
|---------|--------------|
| `neighbor <neighbor> default-originate policy <policy>` | Advertises the default route to the neighbor while the BGP table has a route the policy accepts. The policy's `set` actions go on the default. |
| `network <prefix> policy <policy>` | Originates the prefix with the policy's `set` actions. If it rejects, the prefix is not advertised. |
| `aggregate-address <prefix> [summary-only] [policy <policy>] [suppress-policy <policy>]` | Originates the aggregate (a route that summarizes the more specific ones). See below. |
| `neighbor <neighbor> advertise <policy> exist <condition>` | Advertises what the first policy accepts only while the table has a route the condition accepts. |
| `neighbor <neighbor> advertise <policy> non-exist <condition>` | The opposite: advertises only while there is **no** such route. This is the backup advertisement. |
| `table-policy <policy>` | Decides which of BGP's best routes go into the routing table and into forwarding. See below. |

**The aggregate.** `policy` gives the aggregate's `set` actions. `suppress-policy` holds back the more specific routes it accepts and lets the others through. `summary-only` holds back all of them, and that is why it does not go together with `suppress-policy`.

`**table-policy**`**.** A rejected route stays in BGP and is still advertised; it is just not installed. It accepts `set metric` and `set next-hop`.

**Conditional advertisement.** BGP checks the `advertise` condition every 60 seconds. For less, use `bgp conditional-advertisement timer <seconds>` in `router bgp`.

# How to know it worked

`show policy` should list each policy with the place where it was applied, for example `applied: neighbor 10.0.0.2 export`. See [policy-options: show policy and the counters](/s/wiki-en/doc/policy-options-show-policy-and-the-counters-NFktGc6hDH).

# See also

* [policy-options: where a policy is applied and how to check it](/s/wiki-en/doc/policy-options-where-a-policy-is-applied-and-how-to-check-it-0uhXAecMzw) — the page that brings this subject together
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — neighbors, peer groups and address families
