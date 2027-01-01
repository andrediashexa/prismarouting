# Hub and branches: failures, OSPF and how to check

This page shows how much traffic a tunnel or hub failure costs in this design, when OSPF works over a tunnel, and what to look at to confirm everything is up.


:::info
**In short:** with BFD, losing a tunnel or a hub costs about one second of traffic. Without BFD, it lasts until the BGP hold time. Over WireGuard, use eBGP, not OSPF.

:::

# What a failure costs

Measured in a lab with the configuration from these pages, BFD at its defaults (300 ms, three missed: 900 ms) and a ping every 10 ms between the two branches' LANs:

| Failure | What happens | Traffic lost |
|---------|--------------|--------------|
| One tunnel, branch 1 to hub A, cut | BFD drops the session at both ends; branch 1 moves to hub B, and hub A withdraws branch 1's LAN from branch 2, which moves to hub B too | 0\.8 to 1 s  |
| Hub A dead | BFD drops both branches' sessions to it; both move to hub B | 0\.9 to 1 s  |

Without BFD, the same failure lasts until the BGP hold time: 9 seconds with `timers 3 9` and 3 minutes by default. When hub A comes back, the branches return to it by themselves.

# OSPF over a tunnel

| Tunnel | OSPF |
|--------|------|
| GRE, IPIP and IPsec | supported, point-to-point |
| WireGuard | **not supported** as an ordinary network: the tunnel does not carry OSPF's multicast hellos, and the adjacency only forms with `point-to-multipoint non-broadcast` and a configured `neighbor`. Use eBGP, as in these pages |

# How to know it worked

* `show bgp summary` on a hub: each branch with `*` (accepted from the range), Established, and the last line `* accepted from a listen range: <n> of at most <limit>`.
* `show bfd peers` on every box: each session `up`.
* `show route` on a branch: the other branches' LANs via the tunnel to hub A, and **no** default route and no WAN prefix through a tunnel.
* `show policy OVERLAY-IN` on a hub: the `underlay` and `tunnels` terms counting what they dropped from a branch that announces too much.
* `ping` from one branch's LAN to another's.

# See also

* [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa): the overview
* [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo): taking the traffic off a path that is alive but bad
