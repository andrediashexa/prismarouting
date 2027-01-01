# Static routes: the router static block

This page shows how to create static routes: the routes you write by hand, with no protocol at all. It is the first thing you configure on a new box.


:::info
**In short:** inside `router static`, each route is `<prefix> next-hop <next-hop>`. A route is the pair prefix + next hop: typing the same pair again changes the route. Routes for a VRF go in the `vrf <name>` block.

:::

# Full example

```
configure
 router static
  0.0.0.0/0 next-hop 200.150.0.1
  192.168.0.0/24 next-hop 172.16.0.1 distance 200 tag 100 description link para o POP-2
  2001:db8::/32 next-hop 2001:db8:0:1::1
  exit
 commit
```


1. The IPv4 default route goes out via `200.150.0.1`.
2. `192.168.0.0/24` goes out via `172.16.0.1`, with distance 200, tag 100 and a description.
3. `2001:db8::/32` is IPv6 — the family comes from the prefix itself.

# The commands

| Command | What it does |
|---------|--------------|
| `<prefix> next-hop <next-hop\|interface\|blackhole\|Null0\|reject>` | a static route |
| `... distance <1-255>` | the administrative distance (the preference between routes from different sources); without it the routing one applies |
| `... tag <1-4294967295>` | a numeric tag, which a redistribution policy can match |
| `... bfd [multi-hop] [source <address>] [profile <name>]` | the route leaves the table while the BFD session to the next hop is down ([BFD](/s/wiki-en/doc/bfd-neighbor-loss-in-milliseconds-xljPCoP6gW)) |
| `... description <text>` | your own text about the route, up to 63 characters; always goes last |
| `no <prefix> next-hop <next-hop>` | removes the route, with whatever distance, tag and description it has |
| `exit`  | leaves the block |

* `distance` and `tag` can come in any order.
* **A route is the prefix and the next hop.** Typing the same pair again changes that route, it does not create a second one next to it. To change only the description, type the whole route again with the new description.
* **The family comes from the prefix.** A prefix with colons is IPv6 and cannot be anything else, so there is no command per family. Asking for the family again would give the operator a chance to contradict themselves.
* **The description is kept on the box itself**, because routing has nowhere to keep it. It appears in `show configuration` and `show running-config` next to the route, goes into `commit` and `rollback` like any other change, and disappears on its own if the route ceases to exist.


:::warning
**The form** `**route <prefix> <next-hop>**` **inside the block no longer exists.** It is refused at the prompt and also in a saved file. A box whose saved file still has this form refuses the whole file at boot and comes up with no configuration at all. On a box that has a static route, run `save` after upgrading and before rebooting: it writes the routes in effect already in the new form. [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) explains.

:::

# Next hop outside any network: refused

`commit check` refuses a next hop that is on no connected network:

```
error: this next hop is on no connected network: 172.31.99.1
    router static / 10.55.0.0/16 next-hop 172.31.99.1
    the route would be accepted and never reach the forwarding table
```

If accepted, this route would stay in FRR and never reach the forwarding table.

The refusal names the route **in the block it is in** — `router static / 10.55.0.0/16 next-hop ...` — and not as a loose line. That holds even when the route was typed at the top level, in routing's spelling, `ip route ...`: the box shows where the route lives in the configuration, which is where you will edit it. A static route inside a VRF has no top-level spelling to look for, and that is why the block appears.

# Routes for a VRF

`**router static**` **is the main table.** The static routes of a VRF (a separate routing table) go in routing's `vrf <name>` block, in its spelling — `ip route <prefix> <next-hop>` or `ipv6 route ...` —, and the block closes with `exit` or `exit-vrf`:

```
configure
 vrf red
  ip route 10.55.0.0/16 172.31.99.1
  exit-vrf
 commit
```

* `commit check` checks the next hop in the table **of that VRF**, not in the main one: a next hop that only exists in the main table is refused there, and one that only exists in the VRF is accepted.
* A VRF that routing does not have active yet — without the `vrf <name> table <n>` that creates its device in Linux — has no table to check against. The box says those routes were not checked, and does not refuse.

# How to know it worked

`show route` should list the route with the next hop and the interface, and `forward` in the `Kind` column (see [See the route table and the daemons](/s/wiki-en/doc/see-the-route-table-and-the-daemons-UgHRP7sBZd)).

# Next step

* [OSPF and OSPFv3: the router ospf and router ospf6 blocks](/s/wiki-en/doc/ospf-and-ospfv3-the-router-ospf-and-router-ospf6-blocks-9lRDdg9jtS)
