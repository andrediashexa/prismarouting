# prismash VTY — user guide

`prismash` is the single VTY of Prisma Routing: it configures CGNAT **and** routing through the same interface, with a Juniper-style candidate configuration model — you edit, review and only then apply with `commit`.

```mermaid
flowchart LR
    O["operational<br/><code>prisma&gt;</code>"] -->|configure| G["configuration<br/><code>[edit]</code>"]
    G -->|nat| N["nat<br/><code>[edit nat]</code>"]
    N -->|cgnat| C["cgnat<br/><code>[edit nat / cgnat]</code>"]
    C -->|"pool NAME"| P["pool<br/><code>[edit nat / cgnat / pool]</code>"]
    N -->|nat64| N6["nat64<br/><code>[edit nat / nat64]</code>"]
    G -->|"interface NAME"| I["interface<br/><code>[edit interface]</code>"]
    G -->|"router ..."| R["routing<br/><code>[edit router ...]</code>"]
    G -->|system| S["system<br/><code>[edit system]</code>"]
    S -->|"dataplane · cpu · memory · hardware · logging · management"| SD["<code>[edit system / dataplane]</code>"]
    G -->|policy-options| PO["policy<br/><code>[edit policy-options]</code>"]
    G -->|"user NAME"| U["user<br/><code>[edit user]</code>"]
    G -->|"snmp-user NAME"| SU["SNMP user<br/><code>[edit snmp user]</code>"]
    G -->|pppoe| PP["PPPoE<br/><code>[edit pppoe]</code>"]
    G -->|aaa| AA["AAA<br/><code>[edit aaa]</code>"]
    P -->|exit| C
    C -->|exit| N
    N6 -->|exit| N
    N -->|exit| G
    SD -->|exit| S
    S -->|exit| G
    I -->|exit| G
    R -->|exit| G
    PO -->|exit| G
    U -->|exit| G
    SU -->|exit| G
    PP -->|exit| G
    AA -->|exit| G
    G -->|exit| O
```

## Modes and prompts

| Mode | Prompt | How to enter | How to leave |
|------|--------|--------------|--------------|
| Operational | `prisma> ` | it is where the session starts | `exit` ends the session |
| Configuration | `prisma# [edit] ` | `configure`  | `exit`       |
| NAT  | `prisma# [edit nat] ` | `nat`        | `exit`, `up` or `top` |
| CGNAT | `prisma# [edit nat / cgnat] ` | `cgnat`, inside `nat` | `exit`, `up` or `top` |
| NAT64 | `prisma# [edit nat / nat64] ` | `nat64`, inside `nat` | `exit`, `up` or `top` |
| Pool | `prisma# [edit nat / cgnat / pool residencial] ` | `pool <name>`, inside `cgnat` — or inside `nat64`, with `[edit nat / nat64 / pool <name>]` | `exit` goes back to `cgnat` (or `nat64`); `top` goes to the top |
| Interface | `prisma# [edit interface enp1s0] ` | `interface <name>` | `exit`, `up` or `top` |
| User | `prisma# [edit user joao] ` | `user <name>` | `exit`, `up` or `top` |
| SNMP user | `prisma# [edit snmp user nms] ` | `snmp-user <name>` | `exit`, `up` or `top` |
| Static routes | `prisma# [edit router static] ` | `router static` | `exit`, `up` or `top` |
| FRR block | `prisma# [edit router bgp 65000] ` | `router bgp <AS>`, `router ospf`, `router ospf6`, `router isis <name>`, `route-map ...`, `rpki`, `bfd`, `vrf <name>` | `exit`, `up` or `top` |
| System | `prisma# [edit system] ` | `system`     | `exit`, `up` or `top` |
| Card, cores, memory, drivers, logging and management | `prisma# [edit system / dataplane] ` (the prompt names the level) | `dataplane`, `cpu`, `memory`, `hardware`, `logging` or `management`, inside `system` | `exit` goes back to `system` |
| Routing policy | `prisma# [edit policy-options] ` | `policy-options` | `exit`, `up` or `top` |
| PPPoE | `prisma# [edit pppoe] ` | `pppoe`      | `exit`, `up` or `top` |
| AAA  | `prisma# [edit aaa] ` | `aaa`        | `exit`, `up` or `top` |
| RADIUS | `prisma# [edit aaa / radius] ` | `radius`, inside `aaa` | `exit` goes back to `aaa`; `top` goes to the top |

**The prompt starts with the box's name.** On a box with the name the installer gives, or whose name could not be read, it is `prisma`, as on every screen of this wiki; after `hostname edge-01`, the next session — and the very session that ran the `commit` — shows `edge-01> ` and `edge-01# [edit] `. A name longer than 20 characters shows its first 19 and a `~`.

**The prompt names the subject, not just the block type.** `[edit nat / cgnat / pool]` would be the same prompt on a box with twenty pools: it would say you are *in a* pool without saying which, which is exactly the question you have.

Nested blocks appear with the innermost last, separated by `/`, so you can see what contains what. A prompt that is too long is truncated from the beginning — the end is where the next line will land, and it is the half worth the space.

**Ctrl-C never ends the session.** At the prompt, it discards the line being typed and shows a new prompt. During a command, it interrupts the command and returns the prompt. The exception is while a `commit`, a `rollback` or a configuration load is being applied: there Ctrl-C is ignored. The screen shows `^C`, and the commit finishes and says what it did, because a half-applied configuration is worse than a slow one. To leave, `exit` or Ctrl-D.

`**commit**` **works at any level**, including inside a pool, an account and an SNMP user. After it you stay in the same block; if the applied candidate no longer has that block, the box takes you back to `[edit]` and says so.

## Where am I, and what have I typed here

```
show this
```

Shows the configuration of the hierarchy you are in, in the **candidate** — inside a pool, the pool; inside an interface, its entire block (addresses, MTU, VLAN, CGNAT side, VRRP and the routing lines); inside `system` or `dataplane`, that level; at the top of configuration mode, the entire candidate.

## Moving through the hierarchy: `top` and `up`

Two words move you **within** configuration mode, without leaving it and without touching the candidate:

| Word | What it does |
|------|--------------|
| `top` | goes to the root of configuration mode, from any depth |
| `up` | goes up one level |
| `up <n>` | goes up `n` levels |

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

**Neither of them leaves configuration mode.** The candidate remains, configuration mode remains, and you stay where you said. A pool, an interface, an account and an FRR block count as **one level each** — and that is why `up` works for all of them.

**Going up more levels than exist is refused, not trimmed.** Leaving more levels than you asked for leaves you in a place you did not type, and the next statement lands there:

```
prisma# [edit router bgp 65000] up 2
error: up 2: there are only 1 level(s) below the top here
    'top' goes all the way up in one word
```

The VTY's commands and how to discover them have their own pages:

| Page | What it covers |
|------|----------------|
| [VTY commands: operational, configuration and bulk changes](/s/wiki/doc/vty-commands-operational-configuration-and-bulk-changes-XpNOHi8Yhz) | the commands of each mode, `replace pattern` and `rename` |
| [Discovering commands in the VTY: the ?, abbreviations and refusals](/s/wiki/doc/discovering-commands-in-the-vty-the-abbreviations-and-refusals-uWV7Bdn4Q3) | the `?`, abbreviations, and the checks made as you type |

## The work cycle

```
configure                    enters configuration
  ... edits ...              change the candidate, not the machine
show configuration compare   what would change
commit check                 validates without applying
commit                       applies
exit                         returns to operational
save                         writes to disk to survive the boot
```

**Nothing you edit reaches the equipment before** `**commit**`**.** Editing is safe; applying is the deliberate step.

And `commit` does **not** write to disk — `save` does that. A configuration committed but not saved disappears on the next boot. They are two steps because they are two different decisions: *"take effect now"* and *"keep taking effect after a restart"*.

## Blocks with their own page

The blocks with many statements are documented separately, each with the complete table of what it accepts:

| Block | Page |
|-------|------|
| `interface <name>` — addresses, VLAN, VRF, MTU, MAC, CGNAT side, VRRP, OSPF and IS-IS on the interface, loopbacks, bundles | [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) |
| `pool <name>`, inside `nat` > `cgnat` | [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) |
| the `cgnat` level — logging, global timeouts, memory | [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) |
| `router bgp`, `rpki` | [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) |
| `policy-options` — lists, `policy-statement` and terms, applied in BGP, in OSPF and IS-IS and in what goes to the forwarding table | [Routing policy (policy-options)](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp) |
| `router static`, OSPF, IS-IS, route-maps, `ssh`, `user`, `snmp`, `dns` | [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) |
| `pppoe` — access interfaces, addresses, limits, sessions | [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I) |
| `aaa` > `radius` — RADIUS servers, failover, Disconnect and CoA | [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I) |

# See also

* [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd) — the VTY applied from start to finish
* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — addresses, VLAN, VRF and the rest of the interface block
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — field by field, and which ones drop sessions
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — neighbors, peer groups, address families, policy and RPKI
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — static routes, IGPs, accounts and the SNMP agent
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — apply, undo and write
* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — everything the box shows
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip) — ready-made tasks, without building from scratch
