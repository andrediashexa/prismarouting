# Abbreviations in the VTY: what works and what does not

This page explains when you can type just the beginning of a word, and when you have to write it in full. Use it to type faster without landing on the wrong statement.


:::info
**In short:** an abbreviation that fits a single statement counts as the whole statement. If it fits more than one, it is refused with the list of candidates. Your own names, FRR lines, pools, accounts, SNMP users and configuration files are not abbreviated.

:::

# Example

```
prisma# [edit] interf enp1s0
prisma# [edit interface enp1s0] no shut
prisma# [edit interface enp1s0] descr uplink da transito
prisma# [edit interface enp1s0] mt 9000
```

This is exactly the same as `interface enp1s0`, `no shutdown`, `description uplink da transito` and `mtu 9000`. The box completes the word before reading the line.

The words accepted are the same ones `?` and TAB offer at that point. So what the box accepts and what it offers never disagree.

# What is stored is the full word

Abbreviation exists for your fingers, not for the file. `show this`, `show configuration` and the file `save` writes never show `no shut`:

* `mt 9000` appears as `mtu 9000`;
* an interface brought up with `no shut` simply no longer has the `shutdown` line. The box only writes `shutdown` when the interface is down.

# An ambiguous abbreviation: refused, with the candidates

```
prisma# [edit interface enp1s0] i 1
error: an ambiguous abbreviation
    'i' begins 4 statements here: ip, ipv4, ipv6, isis
    type enough of one to tell them apart, or '?' to read what each does
```

The box does not choose for you. `ipv address 10.0.0.1/24` is also refused: there are two address families, and guessing would put the address in the wrong one.

# What is **not** abbreviated

| What | Why |
|------|-----|
| **Names that are yours**, not the box's: the name of an interface, a pool, an account | `show interface Te` looks for an interface called `Te`; it does not become `show interface terse` |
| **FRR statements** inside a routing block (`router bgp`, `route-map`, `router ospf`) | there the full FRR syntax applies, and the VTY models only part of it; abbreviating against a partial model would swap a statement routing was going to execute for another |
| **Statements inside a pool, an account (**`**user**`**) and an SNMP user (**`**snmp-user**`**)** | in these three blocks the word goes in full |
| **A configuration file** edited by hand | the file is read at every boot, with nobody watching; an abbreviation there is refused with the list of what the interface understands. Always write the full word, as `save` does |

Inside `interface`, on the contrary, abbreviation works: `no shut` is `no shutdown`, and `bandwidth`, `link-detect` and the other FRR words pass through to it intact.

# See also

* [Discovering commands in the VTY: the ?, abbreviations and refusals](/s/wiki-en/doc/discovering-commands-in-the-vty-the-abbreviations-and-refusals-uWV7Bdn4Q3): the overview
* [The ? and TAB: completing commands, names and addresses](/s/wiki-en/doc/the-and-tab-completing-commands-names-and-addresses-0gfD9LobBS)
