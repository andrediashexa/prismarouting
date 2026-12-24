# Discovering commands in the VTY: the ?, abbreviations and refusals

How the VTY helps you find the right command, and what it refuses on the spot. This page is part of [prismash VTY — user guide](/s/wiki/doc/prismash-vty-user-guide-9xi8OdzKV3).

## Discovering commands

Two tools, always available:

* **TAB** completes the command or lists the possible options at the point you are at.
* `**?**` shows the valid options at that point, each with its description.

And where the tree expects a **name**, both complete with what the box actually has:

```
prisma# [edit] interface ?
  enp1s0  interface (up)
  enp2s0  interface (up)
  <interface>, or a name that creates one
```

Below the hint comes a note saying which names **create** an interface: `<parent>.<tag>` creates a VLAN sub-interface, `loop<n>` a loopback and `ae<n>` a LACP bundle. Any other name the box does not have is refused at `commit`.

Interfaces come from the dataplane, with their state. `local0` and the TAP of each Linux pair are left out of the list: they are not interfaces you configure. Pools, accounts and SNMP users come from the **candidate** — so they complete what you are editing, not just what has already been committed.

A source that cannot answer simply offers nothing and leaves the hint in place: a VTY that becomes useless when the dataplane goes down is a VTY that cannot be used to fix it.

Both are contextual: inside a pool, `?` lists the pool's fields, not the global commands.

### Removing what is configured: `no` + TAB

After `no`, TAB completes **what is configured there**, word by word, and the value comes in full — removing means typing exactly what exists, and that is where completion helps most:

* inside an interface, `no ipv4 address <TAB>` inserts the address it has;
* in `router bgp`, `no neighbor <TAB>` offers the configured session; `no neighbor X` removes the neighbor and all its lines, including those in the address-families (a peer-group that still has members is refused, with the members named);
* in a pool, `no prefix-outside <TAB>` offers its prefix;
* `no user <TAB>` lists the accounts.

What the box refuses to remove is not offered: a physical port, the `root` account, the backplane VRF, and `no hostname` never takes the name.

### Optional words and the end of the command: `<Enter>`

After a positional argument, the optional words complete one by one. In a static route, once the next-hop is typed, `distance`, `tag` and `description` appear (`d<TAB>` completes); the one already on the line disappears from the list; after the keyword comes the hint for its value (`<1-255>`). The same goes for BGP (`network`, `aggregate-address`, `maximum-prefix`), OSPF, IS-IS, route-map and the CGNAT `logging`.

When the command is already complete, `?` and double TAB show a `<Enter>` line — together with the optionals, if any:

```
prisma# [edit router static] 10.77.0.0/16 next-hop 10.9.9.2 ?
  bfd          optional
  description  optional
  distance     optional
  tag          optional
  <Enter>      the command is complete: Enter runs it
```

The message "(no known options here; the command is passed to FRR)" is reserved for what the VTY really does not know.

### Addresses

The next-hop of a static route completes with the neighbors the dataplane has resolved, the BGP neighbors and the next-hops other routes already use — only those on a network of some interface — plus `blackhole`, `reject` and `Null0`. The `listen-address` of `ssh`, `snmp` and `api` completes with the box's own addresses. Where there is nothing to offer, the hint shows the format: `<A.B.C.D/M>`, `<X:X::X:X/M>`, `<A.B.C.D|X:X::X:X>`.

## Abbreviations

You do not need to type the whole word. **Any abbreviation that fits a single statement counts as the whole statement** — the box completes it for you before reading the line:

```
prisma# [edit] interf enp1s0
prisma# [edit interface enp1s0] no shut
prisma# [edit interface enp1s0] descr uplink da transito
prisma# [edit interface enp1s0] mt 9000
```

is exactly the same as `interface enp1s0`, `no shutdown`, `description uplink da transito` and `mtu 9000`. The words that count are the same ones `?` and TAB offer at that point, so what the box accepts and what it offers never disagree.

**What is stored is always the full spelling.** `show this`, `show configuration` and the file `save` writes never show `no shut`: `mt 9000` appears as `mtu 9000`, and an interface brought up with `no shut` simply no longer has the `shutdown` line - the box only writes `shutdown` when the interface is down. Abbreviation exists for your fingers, not for the file.

### An ambiguous abbreviation is refused, with the candidates

```
prisma# [edit interface enp1s0] i 1
error: an ambiguous abbreviation
    'i' begins 4 statements here: ip, ipv4, ipv6, isis
    type enough of one to tell them apart, or '?' to read what each does
```

The box does not choose for you. `ipv address 10.0.0.1/24` is also refused: there are two address families, and guessing would put the address in the wrong one.

### What is **not** abbreviated

* **Names that are yours**, not the box's: the name of an interface, a pool, an account. `show interface Te` looks for an interface called `Te`; it does not become `show interface terse`.
* **FRR statements** inside a routing block (`router bgp`, `route-map`, `router ospf`). There the full FRR syntax applies, and this VTY models only part of it — abbreviating against a partial model would swap a statement routing was going to execute for another. Inside `interface`, on the contrary, abbreviation works: `no shut` is `no shutdown`, and `bandwidth`, `link-detect` and the other FRR words pass through to it intact.
* **Statements inside a pool, an account (**`**user**`**) and an SNMP user (**`**snmp-user**`**).** In these three blocks the word goes in full.
* **A configuration file** edited by hand. The file is read at every boot, with nobody watching, and an abbreviation there is refused with the list of what the interface understands. Always write the full word — which is what `save` does.

## An interface name that does not exist is refused

```
error: interface enp2s1: this box has no such interface
    it has: enp1s0, enp2s0
    (a linux_cp pair answers to both its dataplane name and its Linux one)
    the statement would commit and do nothing
```

`interface enp2s1` — a typo for `enp2s0` — would commit cleanly, appear in the running configuration and do nothing. The refusal comes at `commit` and at `commit check`, and **lists what the box has**, because it already knows: it is the same source completion comes from, and whoever gets only a "no" has to go looking.

It applies to **any** `interface` block with any statement inside — address, MTU, description, CGNAT side, VRRP, an OSPF line — and to the `interface <name> inside|outside` that the `cgnat` level still accepts.

A card that Linux has and the dataplane has not yet taken gets a different refusal, because the reason is different: `the dataplane does not hold this card`. The card appears in `show hardware`, and the dataplane only takes cards when it starts — `system dataplane restart` is what hands it over, without rebooting the box.

The exceptions are the names that **create** an interface: `interface loop<n>`, `interface ae<n>` and `interface <parent>.<tag>`, whose parent must exist. They are on the interface configuration page.


:::info
A `linux_cp` interface answers to **more than one name** when the `linux-name` is different — the dataplane one (`enp1s0`) and the Linux one (`vppwan0`). Both are accepted, because both are real and FRR uses the second. A card without `linux-name` is called `enp1s0` on both sides.

:::


:::warning
At boot it is different: a card the saved file names and the dataplane does not have does **not** bring the file down. The box applies everything that does not depend on it and leaves waiting only what does — the card's block, its sub-interfaces, the routing lines that name it —, warns on the console and lists what was left out in `show configuration pending`. A line the VTY cannot read, on the other hand, gets the file refused **whole**: applying half a file leaves the box holding half of it.

With the dataplane unreachable the name check is **skipped, not failed**: a VTY that cannot commit while the dataplane is down is a VTY that cannot be used to fix it.

:::

## An FRR line is checked the moment it is typed

Inside a routing block, and at the top for the lines that go to FRR, the line is handed to FRR itself for checking **before** it goes to the candidate. A line it does not accept is refused at the prompt, with its answer, and nothing is stored:

```
prisma# [edit router bgp 65000] netwrk 10.0.0.0/8
error: not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: netwrk 10.0.0.0/8
    '?' lists what this level takes
```

It is FRR's entire grammar, and it works even with the protocol daemon stopped. A block FRR refuses is not opened. If FRR could not be consulted, the line is stored and the prompt says it was not checked; `commit` checks again.

## What `?` offers

Inside a block, only what applies there:

```
prisma# [edit interface enp1s0] ?
  cgnat        this interface's side of the CGNAT
  description  what this interface is for
  dhcp         what this interface's DHCP lease is worth
  exit         leave the interface
  ip           routing-protocol settings FRR owns on this interface
  ipv4         IPv4 addressing
  ipv6         IPv6 addressing
  isis         IS-IS settings on this interface
  linux-name   another name for FRR and 'ip' to see this interface by; without one it is its own
  mac-address  the MAC this interface answers to
  mtr          ping every hop of the path, as a report
  mtu          MTU, on both the dataplane interface and its TAP; unset is 1500
  no           remove a statement from this interface
  ping         send echo requests and say what came back
  pppoe        this interface's PPPoE session, as a client
  replace      a regular expression substituted across this level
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

Six of those lines are not statements: `top`, `up`, `ping`, `traceroute`, `mtr` and `replace` are **words every level of configuration mode has**, and they appear in all of them. `rename` appears only where there is something to rename from there — at the top, in `nat`, in `cgnat` and `nat64`, inside `router bgp`. At the top of configuration mode, `top` and `up` are left out of the list — there is no level above, and the box refuses both there.

On a port, `member`, `lacp` and `load-balance` do not appear: they are statements of an `ae<n>` bundle, and only there does `?` offer them.

The routing blocks this VTY models — `router bgp` and its address family, `router ospf`, `router ospf6`, `router isis`, `route-map`, `rpki` and `router static` — offer the modeled statements, with their arguments. An FRR block it does not model (`vrf`, `key chain` and others) offers `exit` and the every-level words; there FRR syntax applies, checked by FRR the moment you type.

Where the tree expects a **name**, the box answers: interfaces come from the dataplane with their state, and pools, accounts, SNMP users, prefix-lists, route-maps, neighbors and peer groups come from the **candidate** — they complete what is being edited, not just what has already been committed.

Completion **ignores upper and lower case** and always inserts the machine's spelling: `ENS19` and `Ens19` complete to `enp2s0`.


:::info
A source that does not answer — the dataplane down, for example — offers nothing and leaves the `<interface>` hint in place. A VTY that becomes unusable when the dataplane goes down is a VTY that cannot be used to fix it.

:::

The prompt names where you are, including which pool or which interface: `[edit interface enp2s0]`. Without that, a statement typed one block after the intended one lands on the wrong interface, without warning.

# See also

* [prismash VTY — user guide](/s/wiki/doc/prismash-vty-user-guide-9xi8OdzKV3) — the page that brings this subject together
