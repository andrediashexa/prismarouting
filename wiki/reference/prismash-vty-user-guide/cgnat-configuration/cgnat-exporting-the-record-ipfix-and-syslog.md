# CGNAT: exporting the record (IPFIX and syslog)

This page shows how to send CGNAT block events to a collector. This record is what answers, months later, the question "who was using this public port at that instant?".


:::info
**In short:** you say where to send it (`logging udp`, `logging tcp` or `logging syslog`) and turn it on. Prefer TCP: if the collector goes down, the box keeps what it did not receive and resends it when it comes back.

:::

# The terms

* A **collector** is the server that receives and stores the records.
* **IPFIX** is a standard format for exporting network records. The box sends one record per port block handed out or returned.
* **Syslog** is the text log format that almost every collector understands. Here it goes out in RFC 5424, over TCP.

# Complete example

```
prisma# [edit nat / cgnat] logging udp <collector> src <source>
prisma# [edit nat / cgnat] logging enable
prisma# [edit nat / cgnat] commit
```


1. `logging udp <collector> src <source>` says where the IPFIX export over UDP goes and which address it leaves from.
2. `logging enable` turns on export over UDP.
3. `commit` applies it.

# The commands

They all live inside `nat` > `cgnat`.

## IPFIX over UDP

| Command | What it does |
|---------|--------------|
| `logging udp <collector> src <source> [port <n>]` | where IPFIX export over UDP goes |
| `logging enable` | enables export over UDP |
| `logging disable` | disables export over UDP |
| `logging udp disable` | clears the UDP destination |

## IPFIX over TCP

| Command | What it does |
|---------|--------------|
| `logging tcp <collector> [port <n>]` | exports IPFIX over TCP |
| `logging tcp disable` | stops export over TCP |

## Syslog

| Command | What it does |
|---------|--------------|
| `logging syslog <collector> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]` | exports the same events as RFC 5424 syslog lines, over TCP |
| `logging syslog disable` | stops syslog export |

## Rules

* `src` is not optional.
* The destination has to exist before `enable`. Without it, `commit check` refuses and nothing is applied.
* Without `port`, IPFIX goes to 4739 and syslog to 601.
* UDP, TCP and syslog are independent: you can export over more than one at the same time.

# Why TCP exists

The question that matters is not "did the collector receive it?". It is **"what happens when the collector goes down?"**.

* With UDP, the answer is silence: what was sent while it was away is lost.
* Over TCP — IPFIX or syslog — what the collector did not receive stays stored on the box and is resent, in order, when it comes back.

# Why syslog exists, and `enterprise`

Syslog exists for the collector that does not speak IPFIX, which is most of them.

`enterprise` is mandatory. It is **your** IANA private enterprise number. RFC 5424 reserves names without that suffix for what IANA itself has registered, and every line the box writes carries it. Without it, `commit` refuses the line.


:::warning
`**commit**` **does not warn you when export is missing.** A BPA pool, or a deterministic one with `reserve`, on a box that exports nothing gets **no** warning at `commit`. What says whether the box exports is `show cgnat logging` (and `prisma-routing-selftest`). Check there, because without the record there is no way to say who was using a port.

:::

# How to know it worked

Run `show cgnat logging` and check that the box is exporting to the collector you configured.

# Next step

* [CGNAT: who was at the address (identity)](/s/wiki-en/doc/cgnat-who-was-at-the-address-identity-Sy7zPX83nO)
* [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) — the overview
