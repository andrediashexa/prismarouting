# show flowspec: the FlowSpec rules

This page shows how to see the BGP FlowSpec rules the neighbors sent and what the box did with each one. Use it when you turn on attack mitigation by FlowSpec, or when a rule is not dropping what it should.


:::info
**In short:** **FlowSpec** (RFC 8955 and 8956) is a way to send filter rules over BGP ("drop everything from this source to this port"). **Receiving is not applying:** nothing is dropped until you say, with `flowspec interface` and `flowspec peer`, whom to accept from and where to apply. `show flowspec` gives the state of each rule; only `enforced` means the dataplane has the rule.

:::

# What the screen lists

`show flowspec` lists each BGP FlowSpec rule that `bgpd` (FRR's BGP) holds:

* which neighbor it came from;
* what it says to do;
* what it matches;
* the **state**.

The family only exists for a neighbor you have activated: `address-family ipv4 flowspec` (or `ipv6 flowspec`) and `neighbor <address> activate`.

# Example: whom to accept from and where to apply

```
flowspec interface vppwan0
flowspec peer 10.0.0.2
flowspec peer 10.0.0.2 maximum-rules 200
flowspec maximum-rules 500
```

* `flowspec interface vppwan0` applies the accepted rules on the input of `vppwan0`.
* `flowspec peer 10.0.0.2` accepts the rules from this neighbor.
* `flowspec peer 10.0.0.2 maximum-rules 200` limits this neighbor to 200 rules.
* `flowspec maximum-rules 500` is the ceiling for the whole box.

## The ceilings

* `flowspec maximum-rules` is the box's ceiling: 1000 if nothing is set.
* `flowspec peer <address> maximum-rules <n>` is that neighbor's ceiling inside it, so a neighbor that sends thousands of rules does not take the place of the others.
* Only a rule that is being applied counts.
* The ones over the ceiling show as `refused`, with the reason: `more than 200 rules from 10.0.0.2`.
* This limit protects the dataplane, not the memory of `bgpd`.

# How to read the state

| State | Means |
|-------|-------|
| `received` | `bgpd` has the rule; no `flowspec peer` accepts it, or nothing was configured: **it is not being applied** |
| `pending` | The box chose the rule and the dataplane has not yet confirmed it has it |
| `enforced` | The dataplane **returned** the rule when the box read it: it is dropped on the input of each `flowspec interface` |
| `refused` | The rule was refused, and the `dataplane` line says why, naming what is missing |

`enforced` only appears when the box has read the rule back from VPP (the dataplane engine). The box never says "applied" because it meant to apply.

**How much has matched.** Under each applied rule appears `matched <n> packets, <n> bytes; dropped <n>`, updated every 10 seconds, without stopping traffic. Only redirection is not counted.

# What the dataplane can do

## Actions

| Action | What it does |
|--------|--------------|
| `drop` | Drops        |
| `rate-limit` | Limits the rate, with a VPP policer: lets through what fits and drops the excess (a burst of one tenth of a second, never less than 3000 bytes) |
| `mark` | Rewrites the DSCP and limits nothing |
| Redirect to a VRF | Has the traffic routed by the VRF that declares `rt redirect import <rt>` in `router bgp <AS> vrf <name>`, `address-family ipv4 unicast`. If none or more than one declares it, the rule is refused |

Rate and marking are a VPP policer, attached by an input classifier.

## What you can match

**By the ACL**, each component with **one** operand:

* source and destination prefix;
* protocol;
* port (source, destination or either of the two);
* ICMP type and code;
* *one* TCP flag bit.

**By the VPP input classifier**, what the ACL cannot express:

* packet length;
* DSCP;
* fragment type;
* port, length, type and code ranges.

The classifier accepts up to 64 sessions per rule; above that the rule is refused, never approximated. It applies to IPv4 without options and to IPv6, always without a VLAN tag. On IPv6 it also matches the flow label; a packet with an extension header, other than the fragment header, does not match a protocol or port rule. A port rule without a protocol applies to TCP and UDP.

## What is refused or stays pending

* A rule with more than one operand in a component (`= 53 , = 80`) is refused, because FRR prints "and" and "or" the same way and the box does not guess.
* The length, DSCP, fragment, range, rate, marking and redirect rules only work on a plain Ethernet port. On a subinterface, tunnel or loopback, they are refused.
* If `traffic-steering` already uses the same interface, the redirect stays `pending`, with the reason.
* A rule with two of these actions together, or with sampling, is refused.
* Redirect to an IP and redirect of an IPv6 rule are refused, each by name.

# The protections before applying

**Who can speak about which destination.** Before applying, the box checks whether that neighbor **may** speak about that destination (RFC 8955 and 9117). It must be the one that announces the route to that destination, or the rule must have been born inside your network (iBGP, empty AS path). What does not pass shows as `refused`, with the reason.

If your mitigation system is in another AS, it does not announce these routes: use `flowspec peer <address> validation off` for it only.

**Two neighbors with the same rule.** When two accepted neighbors announce the same rule, the action of the BGP best path wins.

**The box's own addresses.**

* A rule whose destination **is** an address of the box itself is refused.
* One whose prefix only **contains** one (the gateway of the network under attack, for example) is applied with that address let through before the `drop` (or the policer), so as not to drop BGP or management access.
* This also applies to the classifier rules. Up to 0.162.6, they did not have this protection.

# When the rule goes away

* The rule leaves the dataplane within one round of the watcher (10 s) after the neighbor withdraws it or the session goes down.
* A box where `bgpd` does not answer says it **does not answer**, and that is different from `no FlowSpec rule received`.


:::warning
**FRR limit:** a rule that `bgpd` itself cannot read (for example, a `!=` operand on a port) makes FRR 10.7.1 drop the neighbor's session with an UPDATE error. This is FRR's behavior, and the box cannot prevent it.

:::

# The rule history

To know what happened and when, use `show log kind flowspec`. Each rule applied, refused or withdrawn becomes an event, with the neighbor, the rule and the reason. More than 10 rules from the same neighbor changing together become a single event, with the count.

# See also

* [show log: what happened on the box](/s/wiki-en/doc/show-log-what-happened-on-the-box-zpcJagMlJX) — the event log
* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the overview and the roadmap
