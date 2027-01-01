# Start small and grow only those who need it

This page shows how a dynamic pool serves, at the same time, a device that uses few ports and a household that uses many, without wasting ports.


:::info
**In short:** `block-size` and `max-blocks` together make a **port range per subscriber**. Whoever uses little keeps one small block; whoever uses a lot gets more blocks, one at a time. The cost is more records in the log.

:::

# The port range per subscriber

```
configure
 nat
  cgnat
   pool residencial
    block-size 64
    max-blocks 8
    exit
   exit
  exit
 commit
```

With this:

* a smart meter keeps **64 ports** and never asks for a second block;
* a heavy household reaches 512 on its own, one block at a time, as it fills each one, without anyone configuring anything for it.

With a single 512-port block, the meter would cost the pool the same 512.

`show cgnat pool` shows the range in ports:

```
  per sub      64-512 ports (1-8 blocks, grown one at a time as each fills)
```


:::warning
`block-size` **rebuilds the pool** and drops all its sessions. `max-blocks` does not. Changing both at once is a mapping change, and `commit` refuses until you ask for it by name.

:::

# A larger first allocation

If every new subscriber needs more than one block from the start, `initial-allocation <ports>` hands out a larger first allocation at once. After that, growth continues one block at a time from there.

Example: "first 512, then 256 at a time" is `block-size 256`, `max-blocks 10` and `initial-allocation 512`.

Rules for `initial-allocation`:

* the value must be a whole number of blocks and cannot exceed `max-blocks`;
* it only applies to a **dynamic** pool;
* it is applied in place and changes what the **next** new subscriber receives, without touching anyone who already has a block;
* each block of that first allocation is its own `natEvent 16`;
* `show cgnat pool` then shows the range starting from it.

# The price of a small block

The cost is **logging volume**: each block handed out becomes its own record in the log. The household that reaches eight blocks generates eight records where one large block would generate one.

Rule of thumb: choose the **smallest block that still keeps most subscribers within one**, and use `max-blocks` for the minority.

# How to know it worked

`show cgnat pool` shows the `per sub` line with the range you wanted, for example `64-512 ports (1-8 blocks, ...)`.

# Next step

[Where the extra blocks land](/s/wiki-en/doc/where-the-extra-blocks-land-16egHr9HJ0)
