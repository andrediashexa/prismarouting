# Traffic steering: when the tunnel fails and how to follow it

This page shows what happens to a steering rule when its tunnel cannot carry the traffic, how long that takes, and how to see the state of each rule.


:::info
**In short:** a rule "falls back to the routing table" (`FALLEN BACK`) when its tunnel goes down, is demoted by quality or loses its BFD session. It steers again (`steering`) when the tunnel recovers. `show traffic-steering` shows the state and the reason.

:::

# When the tunnel cannot carry the traffic

| The tunnel | What happens | How long it takes (measured) |
|------------|--------------|------------------------------|
| went down (`shutdown`, or the dataplane sees it go down) | the traffic follows the routing table | at once                      |
| demoted by its measured quality | the paths steered over it are taken out, and come back when it is good again | the quality hold time plus one second: 7.5 to 7.7 s with +100 ms on the link and `quality hold 3` |
| its BFD session went down | the steered paths are taken out, and come back when the session comes up | 0\.5 to 1.3 s after the far end stopped answering |

* A tunnel with a BFD session configured that never came up gets no steered traffic.
* A `commit` in the middle of a demotion does not put the traffic back on the bad path.

# Seeing the state of the rules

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

Each rule says whether it is steering (`steering`) or has fallen back to the routing table (`FALLEN BACK`), and why: the tunnel went down, it was demoted (with the figure that demoted it), or its BFD session went down. The packets are the ones the rule's routes counted.

| Where else to look | What it shows |
|--------------------|---------------|
| `show log kind steering` | each rule that fell back to the routing table, with the reason, and each one that steers again |
| SNMP               | the `prSteeringRuleTable` table of PRISMA-ROUTING-MIB; the Zabbix template raises a warning for a rule that fell back to the routing table |
| API                | `ListSteeringRules` carries each rule and its state; the statements are in the `steering` area of `GetConfig` |

# How to know it worked

* `show traffic-steering`: every rule `steering`, and each rule's packets going up while traffic flows.
* `show running-config` shows the `traffic-steering` block as it was typed.
* Test with a `shutdown` on a rule's tunnel: the rule shows `FALLEN BACK` with `tun<n> is down`, and goes back to `steering` at `no shutdown`.

# See also

* [SD-WAN: traffic steering by prefix and DSCP](/s/wiki-en/doc/sd-wan-traffic-steering-by-prefix-and-dscp-R0knLz6vxg): the rules
* [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo): the demotion
