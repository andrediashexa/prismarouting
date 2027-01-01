# Answering none: who gets the cards

This page explains what happens when you answer `none` to the management network question, and how to keep a card for Linux after installation.

# `none` is also an answer, and it is recorded

Without this record, a box whose operator chose to have no management network and a box installed from a medium that never asked would be the same box on disk. And one of the two needs a warning at every boot, while the other does not.

# `none` decides who gets the cards

The reservation that keeps the dataplane from taking a card **is** this answer. Without it, nothing is reserved for Linux. A card that nothing reserves is a card the dataplane claims at the next boot: all of them, including the one you are using to manage the box.

The box is not lost. The address moves to the pair the dataplane keeps for that card, and the box becomes reachable **through** the dataplane instead of beside it. But it is a path change nobody asked for, and the self-test warns at every boot while this holds:

```
no management network was asked for, and this box is on one anyway
```

# Keeping a card for Linux later

There are two ways.

## From the shell

Write the stanza the installer would have written, in an administrator shell (`start shell`), and reboot the box:

```
F=/etc/network/interfaces.d/prisma-routing
echo "auto enp2s0" >> $F
echo "iface enp2s0 inet dhcp" >> $F
```

A static address takes `inet static` and an `address` line.

## From the VTY, without a shell

Name the subscriber card under `system` > `dataplane` > `interface <card>`. The dataplane then claims only that one, and the rest stay with Linux. See [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).


:::info
Either way, the card only changes owner at the next restart.

:::

# Next step

[What the self-test says about management](/s/wiki-en/doc/what-the-self-test-says-about-management-IXd19tDdJj)
