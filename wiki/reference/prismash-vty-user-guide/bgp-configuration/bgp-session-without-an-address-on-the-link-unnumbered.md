# BGP: session without an address on the link (unnumbered)

This page shows how to bring up a transit or peering with a directly connected neighbor without spending a /30 on the link. The session comes up over the link-local address (IPv6 `fe80::`) both sides already have, and the neighbor is the **interface**.


:::info
**In short:** `neighbor <interface> interface remote-as external`. Use the name routing knows the interface by. The other side must send router advertisements (RA); without them the session stays in Idle with AS 0.

:::

# An annotated example

```
router bgp 65000
 neighbor vppwan0 interface remote-as external
 address-family ipv4 unicast
  neighbor vppwan0 activate
 exit-address-family
 exit
```

* `neighbor vppwan0 interface`: the neighbor is whoever is on the other side of `vppwan0`.
* `remote-as` goes on the same line, and accepts `external`, `internal` or the AS number. `external` is the common case: any AS other than yours will do, which is exactly what you want on a point-to-point link where the other side is the one that says who it is.
* `activate` in the IPv4 family: the session carries IPv4. IPv4 routes over an IPv6 session are what `capability extended-nexthop` handles (see [BGP: router bgp and neighbor commands](/s/wiki-en/doc/bgp-router-bgp-and-neighbor-commands-kINoEOebAL)).

## With a peer group

The form with a peer group is the same:

```
 neighbor UPLINKS peer-group
 neighbor UPLINKS remote-as external
 neighbor vppwan0 interface peer-group UPLINKS
```

# Which interface name to use

The name there is the name by which **routing** knows the interface: the same one that is valid in `passive-interface` and in the OSPF and IS-IS stanzas. A `linux_cp` interface goes by more than one name, and whoever writes the dataplane name gets a warning saying which is the other one:

```
warning: FRR knows this interface as vppwan0, not host-veth-vpp: written this
    way the session has nothing to run over
    neighbor host-veth-vpp interface remote-as external
```

**How to read the warning:** the reason comes first and the refused sentence comes last, on a line of its own. The sentence is what you will look for in `show configuration` and type again, so it comes out whole and in one piece; the reason is wrapped at the console width.

# When the session stays in Idle with AS 0


:::warning
The link must carry the neighbor's router advertisements for routing to discover the link-local address of the other side. That is how a session without an address finds whom to talk to. Without them the session stays in Idle with AS 0, even with the whole configuration right.

:::

* On this side there is nothing to enable: what arrives on the interface is delivered to routing.
* If the session stays in Idle with AS 0, what is missing is on the other side or along the way: a neighbor that does not advertise, or a link that does not deliver link-local multicast.

# How to know it worked

* `show bgp summary`: the session should leave Idle and show the neighbor's AS.
* `show bgp neighbors <interface>`: shows the learned address when it arrives, and `(unspec)` while it has not arrived.

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — the overview
* [BGP: what is refused before routing](/s/wiki-en/doc/bgp-what-is-refused-before-routing-vkdZZPTZ7f) — an unnumbered session pointed at an interface that does not exist
