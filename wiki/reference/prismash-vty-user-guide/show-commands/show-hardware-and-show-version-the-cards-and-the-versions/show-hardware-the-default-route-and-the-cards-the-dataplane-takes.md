# show hardware: the default route and the cards the dataplane takes

This page explains the most important part of `show hardware`: which card carries the default route and which cards the dataplane will claim. Read it before you decide anything about cards, so you do not lose access to the box.


:::info
**In short:** the card marked `*** carries the DEFAULT ROUTE ***` is the path the box is reached over. The dataplane claims **every card except one reserved for Linux** (the management card recorded at install), **and never the last one**. Below the list, the screen says this about this box, with the names.

:::

# The `*** carries the DEFAULT ROUTE ***` mark

This is the most important half of the screen. The card that carries the default route is the path this box is reached over. It is the question to ask before you decide anything about cards.

# Which cards the dataplane takes

The box does not wait for someone to name the dataplane's card. It claims **every card it has, except one reserved for Linux** (the one on the management network recorded at install), **and never the last one**.

Below the list, the screen says this about this box, with the names. It also says what happens to the default route card if the dataplane takes it:

```
  2 NIC(s) on this box, as Linux has them
  The dataplane claims 1 of this box's 2 cards. It claims every card this box
  has except one reserved for Linux, and never the last one.
  Claimed by the dataplane:
    ens1f0
  Reserved for Linux:
    eno1
  It is the management network this box was installed with.
  'interface <name>' under 'system', 'dataplane' claims that card alone
  instead.
  'eno1' carries the default route: it is how this box is reached. If the
  dataplane takes it, named or claimed, its address moves onto the linux_cp
  pair the dataplane keeps for it, and this box is then reached through the
  dataplane rather than beside it.
```

How to read it:

* `Claimed by the dataplane:` lists the cards the dataplane will take.
* `Reserved for Linux:` lists the one that stays with Linux, and the next line says why.
* The last paragraph warns what happens if the dataplane takes the default route card: the address moves to the pair the dataplane keeps, and the box is then reached **through** the dataplane.

## The count is the box's, not the list's

A card the dataplane has already taken disappears from Linux. On a box with one management card and two data cards already handed over, the list shows only the management card.

The screen adds to Linux's cards the ones the tuning claimed at this boot (the `dev` blocks in `/etc/vpp/startup.conf`). It says `claims 2 of this box's 3 cards`, with the two under `Claimed by the dataplane:` and the management card under `Reserved for Linux:`.


:::info
Up to 0.153.3, the screen counted that list as the whole box: it said the management card was *"the only card this box has"*, that the dataplane would take it and that this would happen at the next boot. It did not happen; the reservation held.

:::

## Choosing the card yourself

`interface <card>` under `system` > `dataplane` is an **explicit choice**: the box claims that card and no other, and the screen says so instead of the rule. `no interface`, at the same level, hands the choice back to the box.

# The special cases

| Situation | What the screen says |
|-----------|----------------------|
| The default route is on a card that is **not** the one reserved at install | It warns that the box will claim it at the next dataplane start. This is where you find out the reservation was not made |
| The box has **only that** card | It goes to the dataplane anyway (the reservation never keeps the last one), and the management address goes along to the pair the dataplane keeps (below) |
| No default route | It says so, instead of simply marking nothing |
| The default route is on something the list does not hold | It **names** that thing: a bridge, a *bond*, a VLAN, a card without a PCI address |
| A card Linux sees and the dataplane does **not yet** have | It names the card below the list (for example, one installed while the box was on), says the dataplane does not have it yet and that `system reboot` solves it, saying first what the restart costs |

## Single-card box

The box is then reached **through** the dataplane. The card keeps its MAC, so nothing outside needs to learn a new address. The screen says this and closes with:

```
  Nothing is armed and nothing has to be confirmed.
```

There is no `commit confirmed` and no restart to confirm in this handover. The step by step is in [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).

## No default route, or one on something that is not a card

With no default route at all:

```
  no interface carries a default route on this box, so none of them is the
  management path by that test.
```

With the default route on a bridge, a *bond*, a VLAN or a card without PCI:

```
  none of these carries the default route. It is on 'br0', which is not a PCI
  NIC, and that is still the path this box is reached over.
```

**Why name it.** A list with no mark at all would be read as *"none of these is the management path"*, and that is exactly the reading that costs you the box.

# See also

* [show hardware: reading the list of cards](/s/wiki-en/doc/show-hardware-reading-the-list-of-cards-fV2OCh6vG2) — the columns and each card's driver
* [Interface: the dataplane's cards](/s/wiki-en/doc/interface-the-dataplane-cards-1Rx96eSEZs) — how to hand over a card with `system` > `dataplane`
* [show hardware and show version](/s/wiki-en/doc/show-hardware-and-show-version-the-cards-and-the-versions-n70eYTDJRD) — the overview
