# Does not forward: naming the card and restarting the dataplane

After fixing the cause, what is left is to say which card the dataplane should take (if needed) and make it come up again. This page shows both steps.


:::warning
**Restarting the dataplane brings forwarding down until it comes back.** Every subscriber loses their port block and open sessions; blocks are allocated again as traffic returns. And the dataplane comes back with the **saved** configuration: run `save` first, or what was applied with `commit` and not saved does not come back.

:::

# 1. Say which card the dataplane should take

```
configure
 system
  dataplane
   interface <name>
 commit
```

* A name the box does not have is refused, and the refusal lists the ones it has.
* The `commit` saves the choice and recalculates the tuning, but does **not** hand the card over. The screen says `NOT IN EFFECT YET` and explains what the handover will bring down.

# 2. Make the dataplane come up again

Use one of two ways. Both require `root` or an account with `operator`.

```
system dataplane restart
```

or

```
system reboot
```

`system dataplane restart`:


1. returns all cards to Linux;
2. recalculates the tuning;
3. takes the cards again;
4. brings the dataplane up with the **saved** configuration.

A card the watchdog had returned is taken again here or on the next boot.

# How to know it worked

```
show interface
show hardware
```


:::success
`show interface` lists the card with the state `up`, and not the phrase `the dataplane has no interface to forward on`; `show hardware` says the dataplane has the card. On the next boot, the self-test shows `[ ok ]` on the card line, `[ ok ] every tuning rule this box can read back is in effect` and no `[FAIL]`.

:::

# See also

* [The box came up and does not forward](/s/wiki-en/doc/the-box-came-up-and-does-not-forward-TecpM6vyxR)
