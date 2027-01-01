# Installation: the management network

This page explains how the installation sets up the management network (the card and the address you use to administer the box) and what it warns about an old medium. It is part of [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB).

**An appliance that cannot be reached after rebooting is not an appliance.** That is why the installer asks, together with the other questions and before any write, **on which card** the box is managed and **how it is addressed**.


:::info
**In short:** the default is `none`, and a new box is configured at its console. Answer with a card only if the box will be reached over the network after the reboot: that card becomes the only one the dataplane (the part that forwards packets) does not take for itself.

:::

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Answering the management card and address](/s/wiki-en/doc/answering-the-management-card-and-address-UjGcwX7Sqc) | The card list, the address, the gateway and the defaults |
| [Answering none: who gets the cards](/s/wiki-en/doc/answering-none-who-gets-the-cards-EULZYIGanl) | What `none` decides, and how to keep a card for Linux later |
| [What the self-test says about management](/s/wiki-en/doc/what-the-self-test-says-about-management-IXd19tDdJj) | Each boot self-test line about the management network |
| [Old medium with an SSH key](/s/wiki-en/doc/old-medium-with-an-ssh-key-2LHx8TV0av) | The warning about host keys on the medium, and what it means |

# How to know it worked

On the first boot without the medium, the self-test shows `[ ok ] managed on <card>` with the address and route below it, or `[info] no management network was asked for at install time` if you answered `none`.

# See also

* [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB): the page that brings this subject together
* [The dataplane card](/s/wiki-en/doc/the-dataplane-card-which-one-the-box-claims-and-how-to-choose-83iOHg5ZqD): which card the box takes on its own
