# VTY commands: operational, configuration and bulk changes

This page is the index of the VTY commands: what exists in operational mode, what exists in configuration mode, and how to change many lines at once. It is part of [prismash VTY — user guide](/s/wiki-en/doc/prismash-vty-user-guide-9xi8OdzKV3).


:::info
**In short:** in operational mode (`prisma>`) you look, test and restart things. In configuration mode (`prisma# [edit]`) you build the candidate and apply it with `commit`. To change a value in many lines, use `replace pattern`. To change a name and everything that points to it, use `rename`.

:::

# A commented example

A typical session goes through both modes:

```
prisma> ping 8.8.8.8
prisma> mtr 8.8.8.8 count 10
```

First you check that the box reaches the destination (any account can do this). Then you enter configuration mode, replace a /30 across the whole candidate and review before storing:

```
prisma# [edit] replace pattern "200\.150\.0\.16/30" with 200.150.0.20/30 | compare
```

The `| compare` only shows what would change. Without it, the change goes to the candidate, and `commit` applies it.

# The pages on this topic

| Page | What it answers |
|------|-----------------|
| [Operational mode commands](/s/wiki-en/doc/operational-mode-commands-p0NRnJZu4o) | Each `prisma>` command: view, monitor, test, clear sessions, revisions |
| [System commands: upgrade, restart and power off](/s/wiki-en/doc/system-commands-upgrade-restart-and-power-off-WRC5HnfVpn) | `system upgrade`, `system dataplane restart`, `system reboot`, `system shutdown`, `start shell`, `install` |
| [Testing reachability: ping, traceroute and mtr](/s/wiki-en/doc/testing-reachability-ping-traceroute-and-mtr-ftt9IrnKto) | The three probes, their limits and what is refused |
| [Configuration mode commands](/s/wiki-en/doc/configuration-mode-commands-9jkxHOzrYa) | Each `[edit]` block and command, and where each one has its page |
| [Statements that moved](/s/wiki-en/doc/statements-that-moved-BoZydio4zO) | The old forms of CGNAT, static routes, the dataplane, NAT64 and RADIUS |
| [replace pattern: changing a text in many lines](/s/wiki-en/doc/replace-pattern-changing-a-text-in-many-lines-RW2I6VokKr) | Replace an expression across the whole candidate or in one level, with a dry run |
| [rename: renaming and following the references](/s/wiki-en/doc/rename-renaming-and-following-the-references-FgoUwPJVBn) | Rename a pool, a list, a route-map, a peer-group or an interface |

# See also

* [prismash VTY — user guide](/s/wiki-en/doc/prismash-vty-user-guide-9xi8OdzKV3): the page that brings this topic together
* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm): everything the box shows
