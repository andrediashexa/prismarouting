# Installation: the management network

How the installer sets up the management network, and what it warns about an old medium. This page is part of [Appliance installation](/s/wiki/doc/appliance-installation-gliHrNahhB).

## Management network

**An appliance that cannot be reached after rebooting is not an appliance.** The installer asks, together with the other questions and before any write, **on which card** the box is managed and **how it is addressed**:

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

The list uses the name Linux gives the card (`enp1s0`, `enp2s0`), which is also the name it shows up with in the VTY afterwards: the installed box keeps the Linux name for each card, including those the dataplane claims. The list shows **what each card is** - whether it is up, which driver runs it, which address it is carrying this minute - because `enp1s0` and `enp2s0` tell nobody which cable is in which. The card through which the medium itself is reaching the network right now is pointed out in the list, because it is the one the operator wants when they want one: it is no longer the default.


:::info
**The default is** `**none**`**.** Since 0.76.0 the box claims every card it has on its own, and a new box is configured at its console. Answering with a card is a decision: that card becomes the only one the dataplane will **not** claim. Whoever presses Enter gets the box this product describes, instead of a card set aside without anyone having decided that.

Before this version the default was the medium's own card, and an unattended installation took that card without anything being said - with nobody watching, which is exactly when the decision should not be made on its own.

:::

When you answer with a card, the installer next asks how it is addressed:

```
Address: 'dhcp', or one like 10.0.0.2/24 [dhcp]:
```


:::info
**The address default is** `**dhcp**`**.** A virtual machine on a lab network has a DHCP server and no reserved address; an appliance in the rack has a reserved address and often no DHCP. Only one of the two can be the default, and it is the first: whoever presses Enter needs to get a box that works. Whoever is setting up the rack already has the address written down in front of them and types it - it is an answer in both cases.

The price is stated: a box that answers `dhcp` where nobody answers waits for the client to give up before finishing boot, and then **says on the console** that it has no address.

:::

With a static address, the installer also asks for the gateway and the DNS servers. **A gateway outside the address's subnet is refused on the spot**, by arithmetic: `ifup` refuses that route when the interface comes up and carries on, so the box would come up with an address, no default route, reachable from its own subnet and from nowhere else. From afar that is indistinguishable from a box that did not boot.

`none` is also an answer, and it is **recorded**. Without the file, a box whose operator chose to have no management network and a box installed from a medium that never asked are the same box on disk - and one of the two needs to be shouted about at every boot while the other does not.


:::warning
**Answering** `**none**` **also decides who gets the cards.** The reservation that keeps the dataplane from taking a card **is** this answer: without it, nothing is reserved for Linux, and a card that nothing reserves is a card the dataplane claims at the next boot — all of them, including the one you are using to manage the box.

The box is not lost: the address moves to the pair the dataplane keeps for that card, and it becomes reachable **through** the dataplane instead of beside it. But it is a path change nobody asked for, and the self-test warns at every boot while this holds:

```
no management network was asked for, and this box is on one anyway
```

To keep a card for Linux later, write the stanza the installer would have written — in an administrator shell (`start shell`) — and reboot the box:

```
F=/etc/network/interfaces.d/prisma-routing
echo "auto enp2s0" >> $F
echo "iface enp2s0 inet dhcp" >> $F
```

A static address takes `inet static` and an `address` line. The other way, without a shell, is to name the subscriber card in the VTY under `system` > `dataplane` > `interface <card>`: the dataplane then claims only that one, and the rest stay with Linux. See [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).

:::

### What the box says afterwards

The boot self-test reads **the same file** back at every boot and reports what happened with it:

| Line in the self-test | Meaning |
|-----------------------|---------|
| `[ ok ] managed on enp1s0 (dhcp)` | with the address and route printed below |
| `[warn] enp1s0 is up with no default route` | it has an address, no default route, and no gateway was asked for |
| `[FAIL] ... has an address and no default route` | **the gateway answered did not take.** The line names the gateway that did not go in |
| `[FAIL] ... has no address` | DHCP with no reply, or `ifup` failed |
| `[FAIL] management network: this box has no card called enp1s0` | the installation card is no longer in the box. Lists the ones that are |
| `[FAIL] no management network: nothing was ever written for one` | medium up to 0.72.0. The line carries the commands that fix it from that console |
| `[info] no management network was asked for at install time` | answered `none`, and the box really is console-only |
| `[warn] no management network was asked for, and this box is on one anyway` | answered `none`, but Linux has a card with an address — and it is a card the dataplane claims at the next boot |


:::success
**The address is printed at every boot**, and that is half the reason DHCP can be the default: a box whose address nobody chose still tells whoever is standing in front of the serial console where to `ssh`.

:::

## Old media carry an SSH key, and the installation warns

Old media of this product came with the SSH host keys already made inside the image. Every box installed from one of those media answered with the same key, and its private half is on the medium itself.

Those keys do not go to disk: the installation deletes what came on the medium and generates a new pair, for this box. When the medium carries keys, it says so on the console:

```
==>   this medium carries ssh host keys; they are not going on the disk:
==>     ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key
==>   every box installed from this medium answers with them
```


:::warning
**The freshly installed box is clean; the warning is about the medium.** The other boxes installed from that same medium keep answering with that key until someone generates new keys on each one. The procedure, and what it costs those who manage them, are in [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX), in the section about the self-test saying the SSH keys were not generated on the box.

:::

A new medium carries no key at all, and in that case the installation says nothing of the kind.

# See also

* [Appliance installation](/s/wiki/doc/appliance-installation-gliHrNahhB) — the page that brings this subject together
