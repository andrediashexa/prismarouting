# Pair: changing pools and going back to the master

This page explains two day-to-day things about the pair: how to change a pool without the boxes diverging, and what happens when the main box comes back after a failure.

# 8. Pool changes on a pair: `commit diverge`

On a box with `vrrp` and a readable `peer.conf`, `commit` **refuses** a change that would make the two map subscribers differently, and says which pool diverges:

```
error: this change maps subscribers differently from the peer
    this box stands for a service address with another one, so a takeover would
    translate them there
```

The refusal ends with `if that is what you mean, type: commit diverge`. Since the two boxes do not get the `commit` at the same instant, every correct expansion goes through this moment. The procedure:


1. On the first box, make the change and confirm with `commit diverge`.
2. On the second, make the same change. With the old `peer.conf`, it may refuse too; use `commit diverge` again.
3. Run `save` on both and copy both files again (see [the peer.conf copy](/s/wiki-en/doc/pair-commit-save-and-the-peerconf-copy-Y6y4jcBgH9)).
4. `show cgnat ha` on both should say again that they map the same way.

`commit check` shows the same refusal, so you can decide before typing `commit`. On a box without `vrrp`, none of this is a refusal: a `peer.conf` there only produces a warning.

The refusal does not see the other box change after the copy: it only sees the file. That is why the date is in `show cgnat ha`.

# 9. `preempt`: whoever comes back, takes over again

`preempt` is always on. When box A comes back (restarted, cable back, priority restored), it **takes back** the service address. The pair ends up where the configuration says, not where the last failure left it.


:::warning
**Coming back is a second switchover.** Connections in progress drop again when box A takes the address back.

:::

To take the active box out of service without powering it off, lower its priority, as described in [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip).

# Next step

[Pair: testing the switchover](/s/wiki-en/doc/pair-testing-the-switchover-TLVaGJQSMl)
