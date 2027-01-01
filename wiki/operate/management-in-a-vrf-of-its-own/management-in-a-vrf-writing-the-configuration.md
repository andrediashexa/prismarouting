# Management in a VRF: writing the configuration

This page writes the management-in-a-VRF configuration and checks it with `commit check`, before applying.

# The example

| What | Value in the example |
|------|----------------------|
| Management card | `enp1s0`             |
| Management addresses | `192.0.2.10/24` and `2001:db8:6::10/64` |
| Management gateway | `192.0.2.1` and `2001:db8:6::1` |
| NOC network | `198.51.100.0/24`    |
| Subscribers' upstream | `203.0.113.254`      |

# 1. Write the configuration

```
configure
 vrf mgmt table 100
 interface enp1s0
  vrf 100
  exit
 vrf mgmt
  ip route 0.0.0.0/0 192.0.2.1
  ip route 198.51.100.0/24 192.0.2.1
  ipv6 route ::/0 2001:db8:6::1
  exit
 router static
  0.0.0.0/0 next-hop 203.0.113.254
  exit
 system
  management
   vrf mgmt
   exit
  exit
```

| Line | What it changes |
|------|-----------------|
| `vrf mgmt table 100` | makes the VRF `mgmt` in Linux, on table 100 |
| `interface enp1s0` / `vrf 100` | the management card goes into table 100, with its addresses, IPv4 and IPv6 |
| `vrf mgmt` / `ip route`, `ipv6 route` | management's routes, inside the VRF: both defaults and any other network you administer the box from |
| `router static` / `0.0.0.0/0 next-hop` | the subscribers' default, in the main table, which now has nothing to compete with |
| `system` > `management` > `vrf mgmt` | tells the box its own services live in the VRF. Without it, the card goes into the VRF and the box does **not** answer on it |

Watch out for:

* `router static` is the main table only. A VRF's static routes go in its `vrf <name>` block, closed by `exit` or `exit-vrf`.
* The next hop of each of the VRF's routes has to be on a network the management card reaches.
* An interface's `vrf` block and Linux's VRFs are in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn).


:::info
**For SSH to answer only on management**, list both of its addresses in `ssh listen-address`, as in `snmp` and `api`: `ssh listen-address 192.0.2.10 2001:db8:6::10`. With management in the VRF, `commit` accepts those addresses.

:::

# 2. Check before applying

```
commit check
```

| The refusal starts with | What is missing |
|-------------------------|-----------------|
| `management vrf mgmt: no such VRF here` | the line `vrf mgmt table 100` |
| `management vrf mgmt: no interface is in it` | the `vrf 100` on the management card. With nobody in it, the box's own traffic would go to a table with no way out |
| `interface enp1s0: Linux's, so 'vrf' alone applies` | the card is Linux's only, and its block has something besides `vrf` |
| `interface enp1s0: vrf 100 has no VRF device` | the card is Linux's only, and no `vrf <name> table 100` makes its table |
| `this next hop is on no connected network:` | a route in the VRF points at a gateway the management card does not reach |

`commit check` also refuses a `vrf` on an interface neither the dataplane nor Linux has. That is usually a mistyped name.

# Next step

[Management in a VRF: applying and checking](/s/wiki-en/doc/management-in-a-vrf-applying-and-checking-slBQXHCtnB)
