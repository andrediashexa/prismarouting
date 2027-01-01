# What ? lists at each level

This page shows what `?` offers inside a block and explains the words that appear at every level. Use it to understand why a word shows up in one place and not in another.


:::info
**In short:** inside a block, `?` shows only what applies there, plus six words every level has (`top`, `up`, `ping`, `traceroute`, `mtr`, `replace`).

:::

# Example: `?` inside an interface

```
prisma# [edit interface enp1s0] ?
  cgnat        this interface's side of the CGNAT
  commit       apply the candidate configuration
  description  what this interface is for
  dhcp         what this interface's DHCP lease is worth
  exit         leave the interface
  ip           routing-protocol settings FRR owns on this interface
  ipv4         IPv4 addressing
  ipv6         IPv6 addressing
  isis         IS-IS settings on this interface
  linux-name   another name for FRR and 'ip' to see this interface by; without one it is its own
  mac-address  the MAC this interface answers to
  mpls         forward MPLS labels on this interface (dataplane and its pair)
  mtr          ping every hop of the path, as a report
  mtu          MTU, on both the dataplane interface and its TAP; unset is 1500
  no           remove a statement from this interface
  ping         send echo requests and say what came back
  pppoe        this interface's PPPoE session, as a client
  replace      a regular expression substituted across this level
  rollback     load a committed revision into the candidate
  save         write the running configuration to disk
  show         display information
  shutdown     take the interface administratively down
  tcp-mss      lower the MSS of TCP handshakes crossing this interface, both ways; IPv6 gets 20 less
  top          go to the top of the configuration
  traceroute   the path to a host, one row per hop
  up           go up one level, or <n> levels
  urpf         drop packets whose source does not route back this way
  vlan         VLAN tag, on a sub-interface
  vrf          the routing table this interface's addresses live in; 0 takes the interface back out of one
  vrrp         stand for a service address together with the peer (RFC 5798), on the dataplane interface where the packets are
```

# Words that appear at every level

| Word | Where it appears |
|------|------------------|
| `top`, `up` | at every level of configuration mode, except the top: there is no level above it, and the box refuses both there |
| `ping`, `traceroute`, `mtr`, `replace` | at every level of configuration mode |
| `rename` | only where there is something to rename from there: at the top, in `nat`, in `cgnat` and `nat64`, inside `router bgp` |

The first six are not configuration statements: they are tools available everywhere.

# Words that appear only in the right place

On a port, `member`, `lacp` and `load-balance` do not appear. They are statements of an `ae<n>` bundle, and only there does `?` offer them.

# The routing blocks

| Block | What `?` offers |
|-------|---------------|
| blocks the VTY models: `router bgp` and its address family, `router ospf`, `router ospf6`, `router isis`, `route-map`, `rpki` and `router static` | the modeled statements, with their arguments |
| FRR blocks it does not model (`vrf`, `key chain` and others) | `exit` and the every-level words; there FRR syntax applies, checked by FRR the moment you type |

# See also

* [Discovering commands in the VTY: the ?, abbreviations and refusals](/s/wiki-en/doc/discovering-commands-in-the-vty-the-abbreviations-and-refusals-uWV7Bdn4Q3): the overview
* [Refused on the spot: an interface that does not exist and an FRR line](/s/wiki-en/doc/refused-on-the-spot-an-interface-that-does-not-exist-and-an-frr-line-SNModetOGF): how FRR checks a line
