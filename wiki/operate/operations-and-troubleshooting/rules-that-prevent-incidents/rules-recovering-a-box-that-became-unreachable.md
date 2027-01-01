# Rules: recovering a box that became unreachable

This page is for when the box dropped off the network the instant the dataplane came up. You will need the box's console.


:::info
**In short:** a box with no dataplane interface, or without the pair that carries the management address, looks like a working box. From the console, either point the dataplane at the subscriber card only, or give the management card an `interface` block. Then `save`.

:::

# Case 1: the dataplane took the management card and the way back did not work

The box left the network the instant the dataplane came up. From the console, point the dataplane at the subscriber card, and only at it:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit] commit
prisma# [edit] exit
prisma> save
```

With one card named, all the others stay with Linux. **Then restart**, or use `system dataplane restart`, which gives all the cards back to the kernel, redoes the choice and brings the dataplane up again.


:::warning
**Restarting is not overcaution.** `commit` only stores the choice, because changing the card's owner brings down forwarding and every subscriber's port block. You choose the window, and until then the card stays with whoever had it.

:::

A box with no dataplane interface looks like a working box: it answers, logs and accepts configuration, it just does not forward. That is why the self-test says it has no dataplane interface and says what to type to give it one.

# Case 2: the self-test says the card was handed over and nothing carries the address

When the dataplane takes the card the box is reached through (on a single-card box, that is what happens without anyone asking), the box reads from that card the management path it will need back: the address with the mask, the MAC and the gateway. It does this in the same boot, before taking the card from Linux.

That address goes back to the interface's `linux_cp` pair, and the default route goes to Linux behind it. That pair is how the box is reached from then on.

If the pair does not exist, there is nowhere for the address to go back to. The box comes up forwarding and **with nobody able to reach it**, except from the console, where it physically is. The self-test says so on the console, at every boot, as a failure and not as a warning:

```
  [FAIL] this box handed its only card over and NO pair carries the address
        The card this box is reached on was given to the dataplane, and the
        linux_cp pair is where the address the box answers on goes back.
        Without one it comes up forwarding and unreachable from anywhere but
        its console.
        the way back it computed on this boot: enp1s0 192.0.2.10/24
        52:54:00:00:00:01
        without a pair: enp1s0
        give each one an 'interface' block in prismash, and commit:
        the block pairs it under its own name.
```

Read the management path line first (`the way back it computed on this boot:`). It is the address the box had, and whoever is at the console has nowhere else to get it from.

**The fix:**


1. Give the port an `interface` block. The card carries in the dataplane the name it had in Linux, and any block for it creates the pair with that same name. `linux-name` is only needed to choose another.

   ```
   configure
   interface enp1s0
    no shutdown
    exit
   commit
   ```
2. Then `exit` and `save`.


:::warning
**The** `**save**` **is not optional here.** Without it, the pair vanishes at the next boot, and the box ends up in the same place.

:::


:::info
**A warning that is not a failure.** A box that handed over **no** card and runs **no** routing protocol still gets only a warning for not having a pair: `[warn] no linux_cp pair on:`. It is not broken: forwarding CGNAT without a routing protocol is a legitimate configuration of this product.

:::

# How to know it worked

The box answers on the network again at the management address, and the pair `[FAIL]` no longer appears at the next boot.

# Next step

[Rules: a disk died under the records mirror](/s/wiki-en/doc/rules-a-disk-died-under-the-records-mirror-2U1rM5N78Y)
