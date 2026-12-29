# The dataplane card: which one the box claims and how to choose

For anyone with a box that has more than one card, or who needs to keep one for Linux: which card the dataplane takes, how to check it and how to change it. A freshly installed box already forwards without you touching anything here.

## The card the box chooses on its own

**A freshly installed box already forwards.** You do not need to tell it which card to use: the dataplane claims the cards on its own, by a rule that fits in one sentence and can be predicted without looking anything up.


:::info
**The dataplane claims every PCI card this box has, except one reserved for Linux, and never the last one.**

:::

The reserve is **not a new setting**. It is the management network the installer already asked about, read back from the file the installer itself wrote. Anyone who really wants a card kept for Linux says so at installation, and nowhere else afterwards.

The "never the last one" part decides the most common case there is: the single-card virtual machine. There the reserve is ignored and the dataplane keeps the card; otherwise the box would end up installed, correct and forwarding nothing, which is exactly the state this rule exists to end.

A card whose address, MAC and gateway the box **cannot read in full** is not claimed. An address it does not know how to read is an address it would not know how to give back, and handing over the card in that state would be a handover with no return.

### Checking what it chose, and why

```
show hardware
```

Besides listing the cards, the screen explains the decision. On a single-card box, installed with that card as the management network:

```
The dataplane claims it. It is the only card this box has, and a reserve
never takes the last card.
```

On a box installed with no management network (`none`, the default), the sentence says the dataplane keeps all of them and that no card is reserved for Linux, so the box is reached through the console.

On a box with several cards and one reserved at installation, the screen counts the cards (`The dataplane claims 2 of this box's 3 cards`), lists the ones the dataplane claimed under `Claimed by the dataplane:` and the reserved one under

```
Reserved for Linux:
```

followed by the card's name and the sentence saying it is the management network the box was installed with. The name is always the one Linux gave the card (`enp4s0`, `enp2s0`): the box keeps that name for the cards the dataplane claims, and it is the name they show under in `show interface` and in the `[edit interface enp4s0]` prompt. The boot self-test says the same thing on the console, for whoever is looking at the screen and has not typed anything yet.

A box that ate a card silently would be worse than one that asks; and one that spared a card silently would leave the operator with no explanation for a missing card. That is why both halves are stated.

### When you want to choose: `system` > `dataplane`

The command still exists, and its role changed: it used to be a mandatory step, now it is an **override**. It is **exclusive** — naming a card makes the box claim that one and **no other**:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

This is how you keep a card for Linux on a box with several: name the one that carries the subscribers, and all the others stay. `no interface`, at the same level, gives the choice back to the box.

The name is the one **Linux** gives the card. **TAB** and `?` list the ones the box has and mark which one carries the default route:

```
prisma# [edit system / dataplane] interface ?

  enp1s0  carries the default route: its address moves with it
  enp2s0  card
  <nic>
```

Only cards that **have a PCI address** make the list — the only ones the dataplane can receive. `lo`, a bridge, a *bond* and a *veth* do not appear: offering a name the box would refuse right afterwards is the opposite of what this list is for.

### A refusal as you type, and a warning at commit

**On a box that has another card, the one carrying the default route is accepted**, if it is the one you name. It used to be refused, and the refusal said which the other card was. It was removed because a new box is configured on the console, and a refusal that guards the card the box is reached through guards a step nobody takes over the network. At the moment you type, nothing is said. What changes is the `commit`: the paragraph about your session stops saying it is safe and says what the single-card box says, that it goes down along with it:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

**A name the box does not have is also refused, and it says which ones it has:**

```
prisma# [edit system / dataplane] interface eth9
error: dataplane interface eth9: this box has no such interface
    the cards it has: enp1s0, enp2s0
    this is the name LINUX gives the card, which is what the dataplane is
    handed; 'show interface' lists what the dataplane already has, and on a box
    with no card that is nothing
```

In both cases nothing enters the candidate: the refusal comes at the prompt, not after the `commit`.

### `commit` stores and recomputes; the restart is what moves the card

Changing the override does not move any card right away. The handover takes the card away from Linux and drops everything that reaches the box through it, so the `commit` stops exactly before that and says where the limit is:

```
prisma# [edit] commit
dataplane interface: enp2s0
    stored, and the boot tuning was recomputed for it
    NOT IN EFFECT YET: the dataplane claims its card when it starts, and this
    commit does not restart it
    restarting it hands the card over and ends whatever is reaching this box
    through enp2s0. The path this box is routed out of is 'enp1s0', which Linux
    keeps, so this session is not what it costs
    it is not done for you all the same: nothing here has measured what
    stopping the dataplane costs a box carrying traffic
    reboot the box in a window you have chosen, and it comes up forwarding on
    that card
commit complete
```

**The middle paragraph is about your box, and it changes with it.** On this one, management is on `enp1s0`, which Linux keeps, so bringing the dataplane down does not drop your session. On a single-card box the same screen says the session goes down along with it:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

That makes four answers for four boxes, and the box picks its own by reading how it is reached. It is worth noting which way it errs when it cannot read: it **warns**. A box warned about a session that was never going to drop spends a maintenance window it did not need; a box told the session was safe, when it was not, is a box nobody can reach.

## The single-card box

On a virtual machine with one virtual card — which is how most people know this product — there is no second card. The rule already solves it: **the card goes to the dataplane and the management address goes with it**, without you typing anything.

How it works: the dataplane keeps the port and holds, on the Linux side, an interface paired with it. The management address comes to live on that interface. The box stops being reached *beside* the dataplane and starts being reached *through* it. The card keeps the same MAC across the handover, so nothing on the other end of the cable needs to relearn anything.

The way back — address, MAC and gateway — is **computed at boot**, read from the card in the window where it is still readable, and does not survive the boot that computed it. A record written in a `commit` would describe the box as of the day it was written; this one has no way of being stale. The default route is restored on Linux together with the address, which is what keeps the box reachable outside its own subnet.


:::warning
If the box comes up with the card handed over and **nothing** on the other side has taken it, it warns on the console instead of coming up silent:

```
error: the card this box is reached on was handed over and nothing took it
    Linux no longer has enp3s0 and no interface the dataplane holds has
    52:54:00:12:34:56, so there is no pair for 192.0.2.10/24 to go on
    this box has no address and cannot be reached over the network until that
    is repaired from here
    'show hardware' says what the dataplane holds; 'no interface' under
    'system' > 'dataplane' gives the card back at the next start
    the card is named in this file:
    /etc/prisma-routing/tune.env
```

:::

# How to check

* `show hardware` lists the cards the dataplane claimed, and the management one is not among them.
* On a single-card box, the box is still reachable after the restart that hands the card to the dataplane.

# See also

* [Getting started](/s/wiki/doc/getting-started-WksYlCtcGd) — the path from the ISO to the first CGNAT
* [Sizing and requirements](/s/wiki/doc/sizing-and-requirements-IHPnUSMSom) — how many cards the machine needs
* [Management in its own VRF](/s/wiki/doc/management-in-a-vrf-of-its-own-tTlK811qdt) — when management cannot stay on the main network

### A card with no DPDK driver

The dataplane uses cards through DPDK, and not every card has a driver there. The onboard ports of many servers do not: those of the HP DL360 Gen9 (Broadcom BCM5719), for example. Intel X520, X710 and i350 do.

Such a card **works all the same**, through Linux's driver, and Prisma warns at login, in `show interface` and in `show hardware`:

* `NOT LOADED BY DPDK`: the port forwards, but without DPDK's switching capacity. The processor copies every packet. It suits tests, management and light traffic; for subscribers, use a card with a DPDK driver.
* `NOT IN THE DATAPLANE (VPP)`: the port switches and routes nothing. Only Linux has it.

The card the box is reached on stays with Linux.

There are two other cases:

* **DPDK has a driver but cannot start the card.** The warning says `which could not start it`. The box gives the card back to Linux's driver and goes on working. It may be the card's firmware or, on HP ProLiant servers, memory the server itself reserves. `system dataplane restart` tries DPDK again.
* **Linux has no driver either.** The card becomes no interface, and the warning shows it by its PCI address.
