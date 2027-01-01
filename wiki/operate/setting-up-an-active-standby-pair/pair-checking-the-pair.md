# Pair: checking the pair

Three places tell you whether the pair is set up: `show cgnat ha` (the whole pair), `show interface` (one port) and the boot self-test. This page shows what each one should say.

# 5. `show cgnat ha` on both boxes

```
show cgnat ha
```

The screen answers three questions, in this order.

**1. What this box maps:** the mapping fingerprint and the pools.

```
  this box
    mapping fingerprint  <digest>
    pools                <pools>
```

**2. Its role:** each virtual router, with the state, the addresses, the virtual MAC and the priority it is **advertising**. On box A, with everything in place, the state is `master, holding the address`; on B, `backup`. If the advertised priority differs from the configured one, the line gives both numbers:

```
      priority           50 (configured 200, and something it tracks is down)
```

That is an unplugged cable, not a VRRP problem.

**3. The pair:** read from `peer.conf`, with the date of the copy on the `copied` line. With the virtual routers matched:

```
    every virtual router this box carries has one on the peer with the same id,
    the same address and a different priority
```

and with the pools identical:

```
  the two boxes map every subscriber to the same public address and the same
  port block
```

| Warning in its place | What it means | What to do |
|----------------------|---------------|------------|
| the same priority on both boxes | the addressing decides who holds the service | change the priority of one of them |
| a virtual router only one box has | there is no backup for that address | declare the same id and address on the other |
| a pool that does not map the same way | the switchover changes the address and block of that pool's subscribers | make the pool identical on both boxes and copy `peer.conf` again |
| no `peer.conf`, or unreadable | the box does not claim the two agree | make the [peer.conf copy](/s/wiki-en/doc/pair-commit-save-and-the-peerconf-copy-Y6y4jcBgH9) |

`show cgnat ha peer <file>` compares against another file instead of `peer.conf`.

# 6. `show interface` gives the port's role

To look at a single port, during a failure:

```
show interface enp1s0
```

On a port with a virtual router, the screen shows the role and each service address with the virtual MAC:

```
    vrrp 1      master, holding the address
                100.64.3.254 on 00:00:5e:00:01:01
```

On the backup box, the line says `backup`. It is the role read from the dataplane, not the configuration. A port with no virtual router shows no line at all.

# 7. The boot self-test

On every boot, the box compares the `vrrp` lines of the saved file with what the dataplane really has, and says on the console:

```
  [ ok ] every virtual router the saved configuration names is on the
         dataplane: 1 holding an address, 1 standing by
```

If the file declares a router the dataplane did not accept, the line is `[FAIL]` and says which one (interface and id). The box is in the pair only on paper, and the other holds the service alone, with no backup. The reason for the refusal is in the `prisma-routing` journal. A box with no `vrrp` gets no line at all.

# Next step

[Pair: changing pools and going back to the master](/s/wiki-en/doc/pair-changing-pools-and-going-back-to-the-master-hU0dls29y8)
