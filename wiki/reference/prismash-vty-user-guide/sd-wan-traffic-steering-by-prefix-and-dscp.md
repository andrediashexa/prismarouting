# SD-WAN: traffic steering by prefix and DSCP

How to send a LAN's traffic for a prefix, carrying a DSCP mark, or both - voice over one link, a site over another - through a tunnel you choose, and leave the rest where the routing table sends it. For whoever already has tunnels between the sites.


:::info
Steering overrides the routing table only for the traffic a rule takes. When the rule's tunnel cannot carry it - it went down, it was demoted by its measured quality (the page *SD-WAN: path selection by link quality*) or its BFD session went down - the traffic goes back to where the routing table sends it, by itself.

:::

## 1. The rules

```
configure
 traffic-steering
  interface ens20
  rule BRANCH-B
   match destination 203.0.113.0/24
   via tun1
   exit
  rule VOICE
   match dscp ef
   via tun1
   exit
  rule VOICE-HQ
   match destination 198.51.100.128/25
   match dscp ef
   via tun0
   exit
  exit
 commit
```

| Statement | Where | What it does |
|-----------|-------|--------------|
| `traffic-steering` | configuration mode | the level; `no traffic-steering` takes the whole block out |
| `interface <interface>` | inside it | a LAN the rules apply to, for the traffic arriving on it; repeatable |
| `rule <name>` | inside it | a rule, made by entering it: 1 to 32 letters, digits, `.`, `_` or `-` |
| `match destination <prefix>` | inside the rule | the destination prefix it takes, IPv4 or IPv6; without it, any destination |
| `match dscp <value>` | inside the rule | the DSCP mark it takes: 0 to 63, `ef`, `af11` to `af43`, `cs0` to `cs7` or `default`; the two ECN bits are not read; without it, any DSCP |
| `via tun<n>` | inside the rule | the tunnel its traffic leaves by |

Each statement is taken out with `no` in front: `no interface <interface>`, `no rule <name>`, and inside the rule `no match destination`, `no match dscp`, `no via`.

* **The most specific prefix decides between rules**, as on any router: in the example, an EF packet to 198.51.100.200 leaves by tun0 (VOICE-HQ's /25), any other EF packet by tun1 (VOICE), and anything to 203.0.113.0/24 by tun1, whatever its DSCP (BRANCH-B).
* **The box's own traffic stays where it is.** A packet to one of the box's addresses, or to a subnet it is connected to, is never steered, even with a rule for any destination.
* **IPv4 and IPv6.** A rule with a destination steers the destination's family; one with only a DSCP steers each family its tunnel has an address of.

`commit check` refuses, before the dataplane is touched: a rule that takes nothing (no destination and no DSCP) or names no tunnel; a tunnel the configuration does not have, or with no address of the rule's family; two rules with the same match (`dscp ef` and `dscp 46` are the same); a rule for a destination inside a subnet the box is connected to; an interface that is a tunnel, a loopback or a VLAN sub-interface, or that has CGNAT; interfaces in different VRFs, or a rule's tunnel in a VRF other than theirs; and a VRF numbered 2147483000 to 2147483646, the tables steering uses.

## 2. When the tunnel cannot carry the traffic

| The tunnel | What happens | How long it takes (measured) |
|------------|--------------|------------------------------|
| went down (`shutdown`, or the dataplane sees it go) | the traffic follows the routing table | at once                      |
| demoted by its measured quality | the paths steered over it are taken out, and come back when it is good again | the quality hold time and a second more: 7.5 to 7.7 s with +100 ms on the link and `quality hold 3` |
| its BFD session went down | the steered paths are taken out, and come back when it is up | 0\.5 to 1.3 s after the far end stopped answering |

A tunnel with a BFD session configured that never came up is not steered over. A `commit` in the middle of a demotion does not put the traffic back on the bad path.

## 3. Seeing it

```
prisma> show traffic-steering
  interfaces  pg0
  families    IPv4, IPv6
  rule R1     203.0.113.0/24, any DSCP, via tun1
              FALLEN BACK 5 s ago: tun1 demoted: latency 104.6 ms over 60 ms;
              4000 packets matched
  rule R2     any destination, DSCP ef, via tun1
              FALLEN BACK 5 s ago: tun1 demoted: latency 104.6 ms over 60 ms;
              9000 packets matched
  rule R3     198.51.100.128/25, DSCP ef, via tun0
              steering for 46 s; 2000 packets matched
  classifier  IPv4 dscp 46 9000 packets, IPv4 any 5000 packets, IPv6 dscp 46
              5000 packets, IPv6 any 1000 packets
```

Each rule says whether it is steering (`steering`) or has fallen back to the routing table (`FALLEN BACK`) and why: the tunnel went down, it was demoted (with the figure that demoted it) or its BFD session went down. The packets are the ones the rule's routes counted.

* `show log kind steering`: each rule that fell back to the routing table, with the reason, and each one that steers again.
* SNMP: PRISMA-ROUTING-MIB's `prSteeringRuleTable`, and the Zabbix template raises a warning for a rule that fell back.
* API: `ListSteeringRules` carries each rule and its state; the statements are in `GetConfig`'s area `steering`.

# How to check

* `show traffic-steering`: every rule `steering`, and each one's packets going up while traffic flows;
* `show running-config` shows the `traffic-steering` block as it was typed;
* a `shutdown` on a rule's tunnel: the rule shows `FALLEN BACK` with `tun<n> is down`, and goes back to `steering` at `no shutdown`.

# See also

* [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo) — the demotion that takes a rule off its tunnel
* [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa) — the tunnels between the sites
* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) — the tunnels
