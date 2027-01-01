# The ? and TAB: completing commands, names and addresses

This page shows how to use `?` and TAB to find out what to type, without memorizing commands. It works at any level of the VTY.


:::info
**In short:** TAB completes; `?` lists the options with a description. Where the VTY expects a name, both offer what the box really has. After `no`, they offer what is configured there.

:::

# The two tools

| Key | What it does |
|-----|--------------|
| **TAB** | completes the command, or lists the possible options at the point you are at |
| `?` | shows the valid options at that point, each with its description |

Both are **contextual**: inside a pool, `?` lists the pool's fields, not the global commands.

# Names: the box offers what it has

Where the VTY expects a **name**, `?` and TAB complete with what exists:

```
prisma# [edit] interface ?
  enp1s0  interface (up)
  enp2s0  interface (up)
  <interface>, or a name that creates one
```

Below the hint comes a note saying which names **create** an interface:

| Name | What it creates |
|------|-----------------|
| `<parent>.<tag>` | a VLAN sub-interface |
| `loop<n>` | a loopback      |
| `ae<n>` | a LACP bundle (several ports acting as one) |

Any other name the box does not have is refused at `commit`.

Where each list comes from:

| What completes | Where it comes from |
|----------------|---------------------|
| interfaces     | from the **dataplane** (the part that forwards the packets), with the state of each one. `local0` and the TAP of each Linux pair are left out: they are not interfaces you configure |
| pools, accounts, SNMP users, prefix-lists, route-maps, neighbors and peer groups | from the **candidate**: they complete what you are editing, not just what has already been committed |

Completion **ignores upper and lower case** and always inserts the machine's spelling: `ENS19` and `Ens19` complete to `enp2s0`.


:::info
A source that does not answer (the dataplane down, for example) simply offers nothing and leaves the `<interface>` hint in place. A VTY that becomes useless when the dataplane goes down cannot be used to fix it.

:::

# Removing what is configured: `no` + TAB

After `no`, TAB completes **what is configured there**, word by word, and the value comes in full. Removing means typing exactly what exists, and that is where completion helps most.

| Where | What to type | What TAB offers |
|-------|--------------|-----------------|
| inside an interface | `no ipv4 address <TAB>` | the address it has |
| in `router bgp` | `no neighbor <TAB>` | the configured session |
| in a pool | `no prefix-outside <TAB>` | its prefix      |
| at the top | `no user <TAB>` | the accounts    |

In `router bgp`, `no neighbor X` removes the neighbor and all its lines, including those in the address-families. A peer-group that still has members is refused, with the members named.

What the box refuses to remove is not offered: a physical port, the `root` account, the backplane VRF. And `no hostname` never takes the name.

# Optional words and the end of the command: `<Enter>`

After a positional argument, the optional words complete one by one. Here is an example in a static route, with the next-hop already typed:

```
prisma# [edit router static] 10.77.0.0/16 next-hop 10.9.9.2 ?
  bfd          optional
  description  optional
  distance     optional
  tag          optional
  <Enter>      the command is complete: Enter runs it
```

* `d<TAB>` completes the optional word that starts with `d`.
* An optional word already on the line disappears from the list.
* After the keyword comes the hint for its value (`<1-255>`).
* The `<Enter>` line appears in `?` and in double TAB when the command is already complete, together with the optional words, if any.

The same goes for BGP (`network`, `aggregate-address`, `maximum-prefix`), OSPF, IS-IS, route-map and the CGNAT `logging`.

The message "(no known options here; the command is passed to FRR)" is reserved for what the VTY really does not know.

# Addresses

| Where | What completes |
|-------|----------------|
| next-hop of a static route | the neighbors the dataplane has resolved, the BGP neighbors, and the next-hops other routes already use (only those on a network of some interface), plus `blackhole`, `reject` and `Null0` |
| `listen-address` of `ssh`, `snmp` and `api` | the box's own addresses |
| where there is nothing to offer | the format hint: `<A.B.C.D/M>`, `<X:X::X:X/M>`, `<A.B.C.D\|X:X::X:X>` |

# Next step

[What ? lists at each level](/s/wiki-en/doc/what-lists-at-each-level-siNyizlArB)
