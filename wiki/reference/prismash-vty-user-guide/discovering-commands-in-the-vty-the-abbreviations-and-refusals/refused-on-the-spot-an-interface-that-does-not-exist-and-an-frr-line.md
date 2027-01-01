# Refused on the spot: an interface that does not exist and an FRR line

This page shows two errors the VTY catches before they become a problem: an interface name the box does not have, and a line FRR does not understand. It also explains what changes at boot.


:::info
**In short:** a wrong interface name is refused at `commit` and at `commit check`, with the list of interfaces that exist. A routing line is checked by FRR itself as soon as you press Enter; if FRR does not accept it, nothing is stored.

:::

# An interface name that does not exist

```
error: interface enp2s1: this box has no such interface
    it has: enp1s0, enp2s0
    (a linux_cp pair answers to both its dataplane name and its Linux one)
    the statement would commit and do nothing
```

Without this refusal, `interface enp2s1` (a typo for `enp2s0`) would commit cleanly, appear in the running configuration, and do nothing.

* **When it appears:** at `commit` and at `commit check`.
* **What it shows:** the list of what the box has. It is the same source completion uses, so you do not have to go looking.
* **Where it applies:** in **any** `interface` block, with any statement inside (address, MTU, description, CGNAT side, VRRP, an OSPF line), and in the `interface <name> inside|outside` that the `cgnat` level still accepts.
* **Exceptions:** the names that **create** an interface: `interface loop<n>`, `interface ae<n>` and `interface <parent>.<tag>` (the parent must exist). They are on the interface configuration page.

**A card that Linux has and the dataplane has not yet taken.** The refusal is different, because the reason is different: `the dataplane does not hold this card`. The card appears in `show hardware`. The dataplane only takes cards when it starts: `system dataplane restart` hands the card over to it, without rebooting the box.


:::info
A `linux_cp` interface (the pair that links a dataplane interface to Linux) answers to **more than one name** when the `linux-name` is different: the dataplane one (`enp1s0`) and the Linux one (`vppwan0`). Both are accepted, because both are real and FRR uses the second. A card without `linux-name` is called `enp1s0` on both sides.

:::


:::warning
**At boot it is different.** A card that the saved file names and the dataplane does not have does **not** bring the file down. The box applies everything that does not depend on it and leaves waiting only what does (the card's block, its sub-interfaces, the routing lines that name it). It warns on the console and lists what was left out in `show configuration pending`.

A line the VTY cannot read, on the other hand, gets the **whole** file refused: applying half a file would leave the box holding half of it.

With the dataplane unreachable, the name check is **skipped, not failed**: a VTY that cannot commit while the dataplane is down cannot be used to fix it.

:::

# An FRR line is checked the moment you type it

Inside a routing block, and at the top for the lines that go to FRR, the line is handed to FRR itself for checking **before** it goes to the candidate. If FRR does not accept it, the line is refused at the prompt, with FRR's answer, and nothing is stored:

```
prisma# [edit router bgp 65000] netwrk 10.0.0.0/8
error: not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: netwrk 10.0.0.0/8
    '?' lists what this level takes
```

* It is FRR's entire grammar, and it works even with the protocol daemon stopped.
* A block FRR refuses is not opened.
* If FRR could not be consulted, the line is stored and the prompt warns that it was not checked. `commit` checks it again.

# See also

* [Discovering commands in the VTY: the ?, abbreviations and refusals](/s/wiki-en/doc/discovering-commands-in-the-vty-the-abbreviations-and-refusals-uWV7Bdn4Q3): the overview
* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn): the names that create an interface
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1): `show configuration pending`
