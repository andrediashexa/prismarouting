# VTY modes and prompts

This page explains which mode you are in and how to read the prompt. It is for anyone starting out with the VTY, and for anyone who wants to look up a specific prompt.


:::info
**In short:** the prompt shows the box's name, the mode, and the exact block you are in. Each block has its own way in and out.

:::

# An annotated example

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial]
```

* `prisma>` is operational mode: the session starts here.
* `configure` takes you to configuration mode; the `>` becomes `#` and `[edit]` appears.
* Each block you enter is added to the prompt, separated by `/`, and its name appears (`pool residencial`).

# Modes and prompts

| Mode | Prompt | How to enter | How to leave |
|------|--------|--------------|--------------|
| Operational | `prisma> ` | it is where the session starts | `exit` ends the session |
| Configuration | `prisma# [edit] ` | `configure`  | `exit`       |
| NAT  | `prisma# [edit nat] ` | `nat`        | `exit`, `up` or `top` |
| CGNAT | `prisma# [edit nat / cgnat] ` | `cgnat`, inside `nat` | `exit`, `up` or `top` |
| NAT64 | `prisma# [edit nat / nat64] ` | `nat64`, inside `nat` | `exit`, `up` or `top` |
| Pool | `prisma# [edit nat / cgnat / pool residencial] ` | `pool <name>`, inside `cgnat`, or inside `nat64`, with `[edit nat / nat64 / pool <name>]` | `exit` goes back to `cgnat` (or `nat64`); `top` goes to the top |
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

The **FRR** in the table is the routing software that runs inside the box (BGP, OSPF, IS-IS).

# How to read the prompt

* **It starts with the box's name.** On a box with the name the installer gives, or whose name could not be read, it is `prisma`, as on every screen of this wiki. After `hostname borda-01`, the next session, and the very session that ran the `commit`, shows `borda-01> ` and `borda-01# [edit] `.
* **Long names are cut.** A name longer than 20 characters shows its first 19 characters and a `~`.
* **It names the subject, not just the block type.** A prompt `[edit nat / cgnat / pool]` would look the same on a box with twenty pools: it would say you are *in a* pool without saying which one. That is why the name appears: `[edit interface enp2s0]`. Without it, a statement typed one block after the intended one would land on the wrong interface, with no warning.
* **A long prompt is cut from the beginning.** The end is where the next line will land, and that is the part that matters.

# Next step

[Moving around the VTY: show this, top, up and Ctrl-C](/s/wiki-en/doc/moving-around-the-vty-show-this-top-up-and-ctrl-c-RANiPKvWA6)
