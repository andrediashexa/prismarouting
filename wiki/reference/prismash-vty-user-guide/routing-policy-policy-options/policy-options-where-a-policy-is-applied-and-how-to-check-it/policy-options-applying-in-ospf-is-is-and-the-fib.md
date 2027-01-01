# policy-options: applying in OSPF, IS-IS and the FIB

This page shows how a policy decides what goes into OSPF and IS-IS, what goes into the forwarding table (the **FIB**, the table the dataplane uses to move packets) and when the IGP originates the default route.


:::info
**In short:** `export <policy>` in `router ospf` or `router isis` redistributes only what the policy accepts; the rest is **not** exported. `fib-policy` is the only way to filter what OSPF and IS-IS install.

:::

# In an IGP: `export <policy>`

Inside `router ospf` or `router isis <name>`, `export <policy>` redistributes into the protocol what the policy accepts, and only that:

```
prisma# [edit] router ospf
prisma# [edit router ospf] export PARA-O-OSPF
```

| Command | Where | What it does |
|---------|-------|--------------|
| `export <policy>` | `router ospf` | Redistributes into OSPF what the policy accepts, coming from `bgp`, `direct`, `kernel`, `static` or `isis`. |
| `export <policy>` | `router isis <name>` | The same for IS-IS, coming from `bgp`, `direct`, `kernel`, `static` or `ospf`, in IPv4 and IPv6 and at both levels. |
| `no export <policy>` | both  | Undoes the export. |

* `from protocol` is what chooses where the route came from. A term without `from protocol` applies to any source.
* The export covers all sources from the start: a term added later applies without typing `export` again.
* `router ospf6` has no `export`.
* A static route can carry a tag: `<prefix> next-hop <destination> tag <n>` in `router static`, and `from tag <n>` matches it. That is how you mark a static route for an `export` or for a condition.

# In the forwarding table: `fib-policy`

In `[edit]`, one policy per protocol decides what goes into the forwarding table, after the protocol has chosen the route:

```
prisma# [edit] fib-policy ospf SO-O-QUE-SERVE
```

| Command | What it does |
|---------|--------------|
| `fib-policy bgp\|ospf\|isis\|static <policy>` | A route the policy rejects is not installed: the protocol keeps it, but traffic does not follow it. `set src <address>` gives the installed route its source address. |
| `no fib-policy <protocol> <policy>` | Undoes it.   |

* This is how you filter what OSPF and IS-IS install: routing has no inbound filter inside these protocols.
* It applies to IPv4 and IPv6.
* A `fib-policy` only accepts `set src`, and nothing that only BGP has.

# The OSPF and IS-IS default

| Command | Where | What it does |
|---------|-------|--------------|
| `default-information originate [always] [metric <n>] [metric-type 1\|2] policy <policy>` | `router ospf` | Without `always`, originates the default while there is a route the policy accepts, among those OSPF redistributes. With `always`, always, with the policy's `set` actions. |
| `default-information originate ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] policy <policy>` | `router isis <name>` | The policy is applied to the default route itself: accepted, the default is originated with its `set` actions; rejected, it is not. |

Here the protocol chooses the routes it looks at, and `from protocol` is refused.


:::warning
In an export to OSPF or IS-IS, a term about something only BGP has (community, AS-path, local preference, next hop) is refused. The full list is in [policy-options: what is refused](/s/wiki-en/doc/policy-options-what-is-refused-IWzudrUL28).

:::

# How to know it worked

`show policy` shows `ospf export`, `fib-policy static` or `ospf default-information` on the policy's `applied:` line.

# See also

* [policy-options: where a policy is applied and how to check it](/s/wiki-en/doc/policy-options-where-a-policy-is-applied-and-how-to-check-it-0uhXAecMzw) — the page that brings this subject together
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — OSPF and IS-IS
