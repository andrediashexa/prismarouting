# CGNAT: who was at the address (identity)

This page shows how to make the CGNAT record carry the subscriber's identity, not just the private address. It is for whoever answers court orders.


:::info
**In short:** a court order names a person; the record names a private address at an instant. With `identity`, the box reads who was at that address at the instant of allocation and puts it in the record. No one has to cross-reference two databases under pressure.

:::

# The terms

**RADIUS** is the server that authenticates subscribers; **accounting** is the messages the BNG (the subscribers' concentrator) sends to it saying who connected and with which address.

# Where the identity can come from

All the commands live inside `nat` > `cgnat`.

| Command | Where the identity comes from |
|---------|-------------------------------|
| `identity file <path>` | a file with one line per subscriber: `<inside-address> <identity>` |
| `identity dhcp-leases <path>` | the DHCP server's leases file (ISC dhcpd format); only active leases count |
| `identity radius secret <secret> [port <n>]` | the RADIUS accounting the BNG already sends; without `port`, 1813 |
| `identity radius disable` | stops listening to accounting |
| `identity none` | no table: every record says `unknown` |

# What to know

* The box is **not** a RADIUS server. It only listens to accounting, checks each packet against the shared secret and discards without reply what does not check out.
* Without `secret`, `commit` refuses the line.
* The file path is configuration; the file's content is not.
* **No screen shows an identity.** `show cgnat identity` says how many the box has and when it read them.
* The RADIUS secret comes out as `<set, not shown>` in `show running-config`.

# How to know it worked

Run `show cgnat identity`: it should show how many identities the box has and when it read them.

# Next step

* [CGNAT: global timeouts](/s/wiki-en/doc/cgnat-global-timeouts-gkXZvoGXRC)
* [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) — the overview
