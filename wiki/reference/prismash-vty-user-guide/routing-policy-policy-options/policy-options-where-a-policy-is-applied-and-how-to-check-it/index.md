# policy-options: where a policy is applied and how to check it

A written policy does nothing until it is applied somewhere. This page shows every place where a policy can be used and the tools to check what it does before and after `commit`. It is part of [Routing policy (policy-options)](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp).


:::info
**In short:** the most common use is `import` and `export` on a BGP neighbor. The same policy also serves to export to OSPF and IS-IS, filter what is installed (`fib-policy`) and pass routes between VRFs (`vrf-import`). To check: `show policy` says where it is applied, `test policy` simulates, `show policy route` explains a route the box has.

:::

# A complete example

Apply two policies on a BGP neighbor and check:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export SAIDA
 exit-address-family
 exit
```

```
prisma> show policy
policy-statement SAIDA
  terms: 2
  applied: neighbor 10.0.0.2 export, ospf export
```

`import` filters what arrives from the neighbor; `export`, what is advertised to it. After `commit`, `show policy` confirms where each policy is in effect.

# The places where a policy applies

| Where | Command | What for |
|-------|---------|----------|
| BGP neighbor | `neighbor <neighbor> import\|export <policy>` | Filter and change what comes in and what goes out of the session |
| IGP   | `export <policy>` in `router ospf` or `router isis <name>` | Choose what is redistributed into OSPF or IS-IS |
| BGP, beyond the neighbor | `default-originate`, `network`, `aggregate-address`, `advertise`, `table-policy` | Originate, aggregate, advertise conditionally, decide what is installed |
| Forwarding table | `fib-policy <protocol> <policy>` | Decide what from each protocol goes into forwarding |
| IGP default | `default-information originate ... policy` | Decide when OSPF or IS-IS originate the default route |
| Between VRFs | `vrf-import <vrf>\|default policy <policy>` | Pass routes from one VRF to another |

# Where each subject is

| Page | What it answers |
|------|-----------------|
| [policy-options: applying in BGP](/s/wiki-en/doc/policy-options-applying-in-bgp-2LWbPfDAKN) | `import`, `export`, chains, default, network, aggregate, conditional advertisement and `table-policy` |
| [policy-options: applying in OSPF, IS-IS and the FIB](/s/wiki-en/doc/policy-options-applying-in-ospf-is-is-and-the-fib-qbZPQ6JfIQ) | `export` to the IGP, `fib-policy` and the OSPF and IS-IS default |
| [policy-options: routes between VRFs (vrf-import)](/s/wiki-en/doc/policy-options-routes-between-vrfs-vrf-import-RUzcy9UBvz) | Importing routes from another VRF or from the default table |
| [policy-options: show policy and the counters](/s/wiki-en/doc/policy-options-show-policy-and-the-counters-NFktGc6hDH) | Where the policy is, and how many routes each term matched |
| [policy-options: simulating with test policy](/s/wiki-en/doc/policy-options-simulating-with-test-policy-QzaXYfFlNq) | What the policy would do with a prefix, with a described route or with a route the box has |
| [policy-options: which policy decided this route](/s/wiki-en/doc/policy-options-which-policy-decided-this-route-n1T3LleWFP) | `show policy route`: each place a route went through |

# See also

* [Routing policy (policy-options)](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp) — the page that brings this subject together
* [policy-options: what is refused](/s/wiki-en/doc/policy-options-what-is-refused-IWzudrUL28) — what each place does not accept
