# Answering the management card and address

This page shows the installer's questions about the management network and what each default means.

# 1. The card

```
  A NEW BOX IS CONFIGURED AT ITS CONSOLE, and that is the default
  here: every card this machine has goes to the dataplane, and none
  of them is kept back to be managed on. Answer with a card only if
  this box is reached over the network after it reboots; that card
  is then the one card the dataplane will not claim.

Network cards on this machine:
  a) enp1s0     up     virtio_net   192.0.2.10/24   <- this medium is reaching the network on this one
  b) enp2s0     down   virtio_net   none
  none) no management network   (this box is reached at its console)   <- default

Which card is this box managed on (letter, or a name) [none]:
```

* **The name** is the one Linux gives the card (`enp1s0`, `enp2s0`). It is also the name it shows up with in the VTY afterwards: the installed box keeps the Linux name for each card, including those the dataplane claims.
* **The list shows what each card is**: whether it is up, which driver runs it, which address it is carrying this minute. `enp1s0` and `enp2s0` tell nobody which cable is in which.
* **The card through which the medium itself is reaching the network right now is pointed out in the list**, because it is the one you want when you want one. It is no longer the default.


:::info
**The default is** `**none**`**.** Since 0.76.0 the box claims every card it has on its own, and a new box is configured at its console. Answering with a card is a decision: that card becomes the only one the dataplane will **not** claim. Whoever presses Enter gets the box this product describes, instead of a card set aside without anyone having decided that.

Before this version, the default was the medium's own card, and an unattended installation took that card without anything being said.

:::

# 2. The address

When you answer with a card, the installer next asks how it is addressed:

```
Address: 'dhcp', or one like 10.0.0.2/24 [dhcp]:
```


:::info
**The address default is** `**dhcp**`**.** A virtual machine on a lab network has a DHCP server and no reserved address. An appliance in the rack has a reserved address and often no DHCP. Only one of the two can be the default, and it is the first: whoever presses Enter needs to get a box that works. Whoever is setting up the rack already has the address written down and types it.

The price: a box that answers `dhcp` where nobody answers waits for the client to give up before finishing boot, and then **says on the console** that it has no address.

:::

# 3. The gateway and DNS

With a static address, the installer also asks for the gateway and the DNS servers.

**A gateway outside the address's subnet is refused on the spot**, by arithmetic. The reason: `ifup` would refuse that route when the interface comes up and carry on. The box would come up with an address, no default route, reachable from its own subnet and from nowhere else. From afar, that is indistinguishable from a box that did not boot.

# Next step

[Answering none: who gets the cards](/s/wiki-en/doc/answering-none-who-gets-the-cards-EULZYIGanl)
