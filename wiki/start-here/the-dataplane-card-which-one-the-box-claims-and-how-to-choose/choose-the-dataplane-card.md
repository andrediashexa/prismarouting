# Choose the dataplane card

This page is for you if you want to tell the box which card the dataplane should use, instead of leaving it to the automatic choice. The typical case: keeping cards for Linux on a box that has several.


:::info
**In short:** `system` > `dataplane` > `interface <name>` makes the dataplane take **only** that card. `commit` stores the choice, but the card only changes owner at the next restart.

:::

# Name the card

This command used to be a mandatory step. Today it is an **override**: your choice on top of the automatic rule. It is **exclusive**: naming a card makes the box claim that one and **no other**.

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

* Name the card that carries the subscribers. All the others stay with Linux.
* `no interface`, at the same level, gives the choice back to the box.

The name is the one **Linux** gives the card. **TAB** and `?` list the ones the box has and mark which one carries the default route:

```
prisma# [edit system / dataplane] interface ?

  enp1s0  carries the default route: its address moves with it
  enp2s0  card
  <nic>
```

Only cards that **have a PCI address** make the list, the only ones the dataplane can receive. `lo`, a bridge, a *bond* and a *veth* do not appear. The list does not offer a name the box would refuse right afterwards.

# What the box refuses, and what it only warns about

**The card that carries the default route is accepted**, on a box that has another card, if it is the one you name. It used to be refused. The refusal was removed because a new box is configured on the console, and protecting the access card over the network helped nobody at that moment.

At the moment you type, nothing is said. What changes is the `commit`: the paragraph about your session stops saying it is safe and starts saying it goes down along with it:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

**A name the box does not have is refused, and the box says which ones it has:**

```
prisma# [edit system / dataplane] interface eth9
error: dataplane interface eth9: this box has no such interface
    the cards it has: enp1s0, enp2s0
    this is the name LINUX gives the card, which is what the dataplane is
    handed; 'show interface' lists what the dataplane already has, and on a box
    with no card that is nothing
```

A refusal happens at the prompt, not after the `commit`. Nothing enters the candidate (the configuration being edited).

# `commit` stores; the restart is what moves the card

Changing the override does not move any card right away. Handing the card to the dataplane takes it away from Linux and drops everything that reaches the box through it. That is why the `commit` stops exactly before that and says where the limit is:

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

**The middle paragraph is about your box, and it changes with it.** In this example management is on `enp1s0`, which Linux keeps. So bringing the dataplane down does not drop your session. On a single-card box, the same screen says the session goes down along with it:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

There are four possible answers, one for each type of box. The box picks its own by reading how it is reached.


:::warning
When it cannot read how it is reached, the box **warns** that the session may drop. It prefers to err on that side: an unneeded warning costs a maintenance window; a wrong "it is safe" leaves the box with nobody able to reach it.

:::

# How to know it worked

After restarting the box in the window you chose, run `show hardware`. The card you named appears under `Claimed by the dataplane:`, and the others stay with Linux.

# See also

* [Check which card the dataplane took](/s/wiki-en/doc/check-which-card-the-dataplane-took-G25CKp7a02)
* [Single-card box: management goes along](/s/wiki-en/doc/single-card-box-management-goes-along-Rh5EzIcZRS)
* Go back to [The dataplane card](/s/wiki-en/doc/the-dataplane-card-which-one-the-box-claims-and-how-to-choose-83iOHg5ZqD)
