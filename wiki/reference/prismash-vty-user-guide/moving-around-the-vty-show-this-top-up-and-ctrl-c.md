# Moving around the VTY: show this, top, up and Ctrl-C

This page shows how to see what you have already typed at the current level, and how to move between configuration levels without getting lost or leaving configuration mode.


:::info
**In short:** `show this` shows the current level in the candidate. `top` goes to the root, `up` goes up one level, `exit` leaves the level. `commit` works at any level, and Ctrl-C never ends the session.

:::

# An annotated example

You enter a pool, go back to the top, enter BGP, and go up one level at a time:

```
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/10
prisma# [edit nat / cgnat / pool residencial] top
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000] address-family ipv4 unicast
prisma# [edit ...r bgp 65000 / address-family ipv4 unicast] up
prisma# [edit router bgp 65000] top
prisma# [edit]
```

Look at the prompt: it shows each nested block, separated by `/`, with the innermost one last. When it gets too long, it is cut from the beginning (`...r bgp 65000`).

# Where am I, and what have I typed: `show this`

```
show this
```

It shows the configuration of the level you are in, in the **candidate**:

| Where you are | What appears |
|---------------|--------------|
| inside a pool | the pool     |
| inside an interface | its entire block: addresses, MTU, VLAN, CGNAT side, VRRP and the routing lines |
| inside `system` or `dataplane` | that level   |
| at the top of configuration mode | the entire candidate |

# Moving through the hierarchy: `top` and `up`

These words move you **within** configuration mode. They do not leave it, and they do not touch the candidate.

| Word | What it does |
|------|--------------|
| `top` | goes to the root of configuration mode, from any depth |
| `up` | goes up one level |
| `up <n>` | goes up `n` levels |

A pool, an interface, an account and an FRR block count as **one level each**. That is why `up` works for all of them.

**Going up more levels than exist is refused.** The box does not "trim" the request, because going up fewer or more levels than you asked leaves you in a place you did not type, and the next statement would land there:

```
prisma# [edit router bgp 65000] up 2
error: up 2: there are only 1 level(s) below the top here
    'top' goes all the way up in one word
```

# `commit` at any level

`**commit**` **works at any level**, including inside a pool, an account and an SNMP user. After it, you stay in the same block. If the applied candidate no longer has that block, the box takes you back to `[edit]` and tells you so.

# Ctrl-C never ends the session

| When you press Ctrl-C | What happens |
|-----------------------|--------------|
| at the prompt         | it discards the line being typed and shows a new prompt |
| during a command      | it interrupts the command and returns the prompt |
| during a `commit`, a `rollback` or a configuration load | it is ignored: the screen shows `^C`, and the commit finishes and says what it did |

The last case is on purpose: a half-applied configuration is worse than a slow one. To leave the session, use `exit` or Ctrl-D.

# See also

* [prismash VTY — user guide](/s/wiki-en/doc/prismash-vty-user-guide-9xi8OdzKV3): the VTY overview
* [VTY modes and prompts](/s/wiki-en/doc/vty-modes-and-prompts-hycq8xtIVt): the table of modes and prompts
* [Discovering commands in the VTY: the ?, abbreviations and refusals](/s/wiki-en/doc/discovering-commands-in-the-vty-the-abbreviations-and-refusals-uWV7Bdn4Q3): what to type at each level
