# Discovering commands in the VTY: the ?, abbreviations and refusals

This page shows how the VTY helps you find the right command, and what it refuses the moment you type it. It is part of [prismash VTY — user guide](/s/wiki-en/doc/prismash-vty-user-guide-9xi8OdzKV3).


:::info
**In short:** `?` lists what is valid at that point, with a description. TAB completes the word. An abbreviation works when it fits only one statement. A typo that would commit and do nothing (such as an interface name that does not exist) is refused, with the list of what the box has.

:::

# A quick example

You want to configure an interface, but you do not remember its name. `?` lists the ones the box has, with the state of each:

```
prisma# [edit] interface ?
  enp1s0  interface (up)
  enp2s0  interface (up)
  <interface>, or a name that creates one
```

Then, inside it, you can abbreviate:

```
prisma# [edit] interf enp1s0
prisma# [edit interface enp1s0] no shut
prisma# [edit interface enp1s0] descr uplink da transito
prisma# [edit interface enp1s0] mt 9000
```

# The pages on this subject

| Page | What it answers |
|------|-----------------|
| [The ? and TAB: completing commands, names and addresses](/s/wiki-en/doc/the-and-tab-completing-commands-names-and-addresses-0gfD9LobBS) | How to complete a word, a name or an address, and what to remove with `no` |
| [What ? lists at each level](/s/wiki-en/doc/what-lists-at-each-level-siNyizlArB) | The list inside an interface, the words every level has, and the routing blocks |
| [Abbreviations in the VTY: what works and what does not](/s/wiki-en/doc/abbreviations-in-the-vty-what-works-and-what-does-not-mPjXfvIrq8) | When an abbreviation is accepted, when it is refused, and where the word goes in full |
| [Refused on the spot: an interface that does not exist and an FRR line](/s/wiki-en/doc/refused-on-the-spot-an-interface-that-does-not-exist-and-an-frr-line-SNModetOGF) | What the box checks while you type and at `commit`, and what happens at boot |

# See also

* [prismash VTY — user guide](/s/wiki-en/doc/prismash-vty-user-guide-9xi8OdzKV3): the page that brings this subject together
* [VTY modes and prompts](/s/wiki-en/doc/vty-modes-and-prompts-hycq8xtIVt): where you are when you type
