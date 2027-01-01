# The dataplane card: which one the box claims and how to choose

This page is for you if your box has more than one network card, or if you need to keep one of them for Linux. It explains which card the dataplane takes, how to check it and how to change it. A freshly installed box already forwards without you touching anything here.

The **dataplane** is the part of the box that forwards subscriber packets. To do that it needs to "claim" cards: take the card away from Linux and use it on its own.


:::info
**The rule, in one sentence:** the dataplane claims every PCI card the box has, except one reserved for Linux, and never the last one.

:::

# How the rule works

* **The reserve is not a new setting.** It is the management network the installer already asked about, read back from the file the installer itself wrote. Want to keep a card for Linux? Say so at installation, and nowhere else afterwards.
* **"Never the last one"** solves the most common case: the single-card virtual machine. There the reserve is ignored and the dataplane keeps the card. Without this rule, the box would end up installed, correct and forwarding nothing.
* **An unreadable card is not claimed.** If the box cannot read a card's address, MAC and gateway in full, it does not hand the card over. An address it cannot read is an address it would not be able to give back.

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Check which card the dataplane took](/s/wiki-en/doc/check-which-card-the-dataplane-took-G25CKp7a02) | How to read `show hardware` and what it says on each type of box |
| [Choose the dataplane card](/s/wiki-en/doc/choose-the-dataplane-card-FGf1eCXizh) | The `system` > `dataplane` override, the refusals and what `commit` warns about |
| [Single-card box: management goes along](/s/wiki-en/doc/single-card-box-management-goes-along-Rh5EzIcZRS) | How the box stays reachable when its only card goes to the dataplane |
| [A card with no DPDK driver](/s/wiki-en/doc/a-card-with-no-dpdk-driver-jyuNr9cpla) | What the `NOT LOADED BY DPDK` and `NOT IN THE DATAPLANE (VPP)` warnings mean |

# How to know it worked

* `show hardware` lists the cards the dataplane claimed, and the management one is not among them.
* On a single-card box, the box is still reachable after the restart that hands the card to the dataplane.

# See also

* [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd): the path from the ISO to the first CGNAT
* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom): how many cards the machine needs
* [Management in its own VRF](/s/wiki-en/doc/management-in-a-vrf-of-its-own-tTlK811qdt): when management cannot stay on the main network
