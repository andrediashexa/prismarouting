# BGP in a VRF

This page shows how to give a customer VRF its own BGP. A **VRF** is a separate routing table inside the box, like a virtual router.


:::info
**In short:** `router bgp <AS> vrf <name>` accepts the same neighbors, families and policies as the main block. The VRF must exist in Linux, with `vrf <name> table <n>`.

:::

# An annotated example

```
configure
 vrf red table 10
 interface enp2s0
  vrf 10
  exit
 router bgp 65000 vrf red
  neighbor 10.10.0.2 remote-as 65010
  address-family ipv4 unicast
   neighbor 10.10.0.2 activate
  exit-address-family
  exit
 commit
```


1. `vrf red table 10`: creates the device for VRF `red` in Linux, in table 10.
2. `interface enp2s0` > `vrf 10`: puts the interface in the same table (the interfaces' `vrf <n>` must be the same number as `table`) (see [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn)).
3. `router bgp 65000 vrf red`: the VRF's BGP, with one neighbor and the IPv4 family.

# Rules

* **The local AS is the block's.** The same neighbor AS can be eBGP in one block and iBGP in another, and the `maximum-prefix` warning follows that (see [BGP: warning for an eBGP session without maximum-prefix](/s/wiki-en/doc/bgp-warning-for-an-ebgp-session-without-maximum-prefix-eAdgM3zr7r)).
* **Routes between VRFs** cross with `vrf-import`, through a policy. See [policy-options: routes between VRFs (vrf-import)](/s/wiki-en/doc/policy-options-routes-between-vrfs-vrf-import-RUzcy9UBvz).
* **Names that start with** `**prisma-**` belong to the box's own VRFs: `vrf <name> table` refuses them, and no route goes into them or out of them by `vrf-import`.
* The same neighbor address in the main block and in the VRF block are two different neighbors.

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — the overview
* [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp) — `vrf-import` and the policies
