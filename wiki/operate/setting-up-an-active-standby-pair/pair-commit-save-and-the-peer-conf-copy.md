# Pair: commit, save and the peer.conf copy

This page applies the pair's configuration and lets each box know the other's configuration, so they can check each other.

# 3. `commit`, and what `commit check` refuses

Before `commit`, run `commit check` to check the candidate. Two refusals are specific to `vrrp`, and both come out at `check` already, not halfway through applying.

A virtual router with no address:

```
error: interface enp1s0: vrrp 1 has no address
    a virtual router with nothing to stand for would elect a master that
    answers for nothing
```

A `track` pointing at an interface the box does not have:

```
error: interface enp1s0: vrrp 1: no interface enp5s0
    the dataplane does not have the interface this virtual router was told to
    track
```

And `vrrp` on an interface the box does not have is refused with the same words as any other line on a non-existent interface. Fix it and run `commit`.


:::warning
**Changing a virtual router that already exists costs two elections.** The router is not edited in place: the box deletes it and builds it again. If it holds the service address, the partner takes over during the rebuild, and `preempt` hands it back right after. The box warns before applying:

```
  changing vrrp 1 on enp1s0 restarts it: this box stops advertising while it is
  rebuilt, the peer takes the address, and preempt hands it back - two
  elections, a few seconds apart
```

Connections in progress drop at both switchovers. Creating a new router costs nothing; changing any field of an existing one is a maintenance-window change.

:::

# 4. `save` on each box, and the copy to the other


1. **Save on both boxes.** `commit` makes it take effect now; `save` makes it survive a boot.

   ```
   save
   ```

   The box answers `configuration saved to /etc/prisma-routing/prisma-routing.conf`.
2. **Copy each box's file to the other.** For one box to check the other, it needs the other's configuration. VRRP carries no configuration at all, so it arrives as a file:
   * the file box A's `save` wrote goes to box B's `/etc/prisma-routing/peer.conf`;
   * B's goes to the same path on A.

   The copy is made with `scp` by an administrator account. `root` or `prisma-admin` get a real shell; from inside the VTY, `start shell` opens one. On box B, for example:

   ```
   scp prisma-admin@<box-a>:/etc/prisma-routing/prisma-routing.conf /etc/prisma-routing/peer.conf
   ```


:::warning
**The file carries the password hashes and public keys of the other box's accounts.** Do not leave `peer.conf` readable by everyone, and do not copy that file off the two boxes.

:::

**Copy it again whenever you change the other box.** There is no session between the two: `peer.conf` is whatever was copied last. `show cgnat ha` prints the date of the copy precisely so that a stale file shows up.

# Next step

[Pair: checking the pair](/s/wiki-en/doc/pair-checking-the-pair-PELMqj2zk5)
