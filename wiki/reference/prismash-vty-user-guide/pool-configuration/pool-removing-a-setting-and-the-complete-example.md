# Pool: removing a setting and the complete example

This page shows how to remove a setting from a pool with `no`, what each removal does, and gives a whole example pool. It is part of [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y).


:::info
**In short:** `no <setting>`, inside the pool, removes the setting and the pool goes back to **inheriting** the default. Three fields (`block-size`, `policy`, `mode`) cannot be removed, only changed. The NAT64 pool has its own page: [NAT64 pool: IPv6-only subscribers](/s/wiki-en/doc/nat64-pool-ipv6-only-subscribers-JQgxotuV7L).

:::

# Removing a setting: `no`

Inside the pool block, `no <setting>` removes the setting. `no ?` lists what can be removed, and `?` after the word keeps offering the argument:

```
prisma# [edit nat / cgnat / pool residencial] no ?
  alg                  stop choosing for one ALG; the pool takes the device default again
  block-stride         let the pool place a subscriber's extra blocks wherever it has one free
  bypass               stop excluding a prefix from translation
  filter               go back to endpoint-independent filtering
  forward              remove one inbound port forward
  initial-allocation   a new subscriber starts with one block again
  max-blocks           go back to one block per subscriber
  max-session-rate     no per-subscriber session rate cap
  max-sessions         no per-subscriber session cap
  nat64-prefix         go back to the well-known 64:ff9b::/96
  outside-vrf          leave translated traffic where it was
  ports                go back to the device's own port range
  prefix-inside        remove one subscriber prefix
  prefix-list-inside   stop taking the subscribers from a prefix-list
  prefix-list-outside  stop taking the public addresses from a prefix-list
  prefix-outside       remove one public prefix
  reserve              give the reserved blocks back to the formula; this too re-maps subscribers
  subscriber-length    no subscriber length; an IPv6 inside needs one
  tcp-mss              stop clamping the MSS
  timeout              stop overriding one timeout; the pool inherits the global again
  utilisation-alarm    stop alarming on block utilisation
  vrf                  serve every VRF again
```

**Removing is not the same as setting to the default.** Removing a timeout, an ALG or a limit makes the pool go back to **inheriting** the global one, and the line disappears from the configuration instead of appearing in it with a number. Example: after `no timeout udp`, a global `timeout udp 300` changed later applies to the pool again.

# Three settings cannot be removed

`block-size`, `policy` and `mode` **always have a value**. There is no pool without a block size, without a policy and without a mode. So `no block-size 512` would have nothing to mean: removing the line would not remove the setting, it would only make the configuration stop saying what the pool keeps doing.

Typing `no block-size 512` inside the pool is refused, and the refusal says what to do instead:

```
error: block-size cannot be removed
    every pool has one, so there is no state without it
    set the value you want instead: block-size <64-32768>
```

`policy` and `mode` answer the same way, changing the field name and what to type instead: `policy interleaved|blocked` and `mode deterministic|bpa`.

To change any of the three, type the value you want. They are mapping fields: the change rebuilds the pool and requires `commit remap`.

# `ports`, `vrf` and `outside-vrf` go back to an "unstated" state

These three accept `no`. The state they go back to is not a value: it is the **absence** of one, which means something else.

| Command | What it goes back to |
|---------|----------------------|
| `no ports` | the device's own port range |
| `no vrf` | serves **every** VRF, which is not the same answer as `vrf 0` |
| `no outside-vrf` | leaves the translated traffic where it already was |

All three are also mapping fields: removing them rebuilds the pool.

# Removing something that is not there

`no prefix-inside 10.0.0.0/8` on a pool that does not have that prefix is refused, with the prefix written back. The pool keeps the prefix you wanted; almost always what happened was a typo:

```
error: the pool has no prefix-inside 10.0.0.0/8
```

On the other hand, `no timeout udp` on a pool that does not override the UDP timeout is accepted silently. The state afterward is exactly what was asked: this pool overrides nothing.

# Complete example

A pool from scratch to save, with the interfaces and the check before applying:

```
configure
 nat
  cgnat
   pool residencial
    prefix-inside 100.64.0.0/10
    prefix-outside 203.0.113.0/24
    block-size 512
    ports 1024 65535
    policy interleaved
    mode deterministic
    timeout udp 300
    timeout tcp-established 7440
    max-sessions 2000
    max-session-rate 200
    utilisation-alarm 85
    tcp-mss auto
    alg ftp on
    alg pptp on
    bypass destination 198.51.100.0/24
    exit
   exit
  exit
 interface enp1s0
  cgnat inside
  exit
 interface enp2s0
  cgnat outside
  exit
 show configuration compare
 commit check
 commit comment "pool residencial inicial"
 exit
save
```


1. `nat` > `cgnat` > `pool residencial` creates the pool, and the lines that follow define the fields.
2. The `interface` blocks mark the subscribers' port (`cgnat inside`) and the outgoing port (`cgnat outside`).
3. `show configuration compare` shows what will change.
4. `commit check` validates without applying.
5. `commit comment` applies and leaves a note on the revision.
6. `save` writes to disk, to survive a reboot.

The example uses `mode deterministic`, the default. For BPA, replace the line with `mode bpa` and configure the export of the record ([CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb)).


:::warning
**The path to the pool has changed.** The one-line form (`nat cgnat pool residencial`, or the older `cgnat pool residencial`) is **no longer accepted**, neither typed nor in a saved file. After upgrading a box, run `save` before restarting: it rewrites the file already in the `nat` > `cgnat` block, and the next boot reads the whole file.

:::

# How to know it worked

`show configuration compare` answers `no differences` after `commit`, and `show cgnat pool residencial` shows the pool with the fields you typed.

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the page that gathers this topic
