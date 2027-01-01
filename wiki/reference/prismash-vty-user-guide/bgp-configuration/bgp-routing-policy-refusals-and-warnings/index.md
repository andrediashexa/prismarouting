# BGP: routing policy, refusals and warnings

This page brings together what decides what a BGP session carries (the routing policy) and what the box refuses or warns about before sending the configuration to routing. It is part of [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44).


:::info
**In short:** write the policy in `policy-options` and apply it with `neighbor <neighbor> import` or `export`. Routing's own route-maps are also accepted. The box **refuses** what would silently leave a session mute (a neighbor without an AS, a route-map that does not exist) and **warns** about what is risky but may be on purpose (eBGP without `maximum-prefix`).

:::

# A complete example

Reject, on the transit's inbound, a prefix from another AS:

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list OUTRO-AS
prisma# [edit policy-options / prefix-list OUTRO-AS] 198.51.100.0/24
prisma# [edit policy-options / prefix-list OUTRO-AS] exit
prisma# [edit policy-options] community NOSSA members 65000:100
prisma# [edit policy-options] policy-statement DO-TRANSITO
prisma# [edit policy-options / policy-statement DO-TRANSITO] term sem-outro-as
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] from prefix-list OUTRO-AS
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] then reject
```

And apply it in the address family:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export PARA-O-TRANSITO
 exit-address-family
```

The term `sem-outro-as` rejects `198.51.100.0/24`; everything else that no term decides is **accepted**, as in Junos.

# Where each subject is

| Page | What it answers |
|------|-----------------|
| [BGP: policy-options on a session](/s/wiki-en/doc/bgp-policy-options-on-a-session-nbeZQO8CFs) | The summary of `policy-options` for BGP, how to apply it and how to check it |
| [BGP: the same policy exported to OSPF and IS-IS](/s/wiki-en/doc/bgp-the-same-policy-exported-to-ospf-and-is-is-g9LXmTlZ7q) | Using `policy-options` to redistribute into the IGP |
| [BGP: route-maps and routing's own lists](/s/wiki-en/doc/bgp-route-maps-and-routings-own-lists-aOJtp6WQC4) | Routing's own form, and what `prismash` checks in it |
| [BGP: what is refused before routing](/s/wiki-en/doc/bgp-what-is-refused-before-routing-vkdZZPTZ7f) | A neighbor without an AS, a nonexistent group, a route-map that does not exist |
| [BGP: warning for an eBGP session without maximum-prefix](/s/wiki-en/doc/bgp-warning-for-an-ebgp-session-without-maximum-prefix-eAdgM3zr7r) | Why the box warns, and when the warning does not appear |

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — the page that brings this subject together
* [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp) — the full `policy-options` reference
