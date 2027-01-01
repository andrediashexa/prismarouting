# Where the subscriber's name comes from

This page shows how to make the box put the subscriber's name (PPPoE login, hostname, MAC) in the connection record itself, from a file, from DHCP leases or from RADIUS accounting.


:::info
**In short:** three sources: `identity file` (a map written by your provisioning), `identity dhcp-leases` (the ISC dhcpd lease file) or `identity radius` (the box as a second destination of the BNG's accounting). `show cgnat identity` shows how many entries exist, never the contents.

:::

# Why this exists

A court order names a person. The record names a private address at an instant. Joining the two used to require a second system and a manual step, done under pressure by whoever is on call, which is exactly the condition under which the wrong answer gets sent. The box now carries the identity in the record itself.

# Source 1: a map file

```
nat
 cgnat
  identity file /etc/prisma-routing/subscribers.map
  identity none
  exit
 exit
```

The file is one subscriber per line, written by your provisioning system:

```
# comments and blank lines are ignored
100.64.0.5   joao.silva@isp
100.64.0.6   pppoe-4471
```

Reading rules:

* **The file is read whole or refused whole.** A line that is neither a comment nor `<address> <identity>` is refused stating which line, and the table in effect does not change. A provisioning run that wrote one crooked line may have written another, and a table silently missing a subscriber is precisely the failure this exists to prevent.
* **A repeated address is refused.** Two identities for one address are two answers to the question the judge asks, and choosing one would be the box deciding which subscriber to name.
* **A name longer than 31 characters** is taken in part, and `show cgnat identity` counts how many were truncated: the subscriber exists, and a partial name is better than no record.

# Source 2: DHCP leases

If you run IPoE and already have the answer in your DHCP lease file:

```
nat
 cgnat
  identity dhcp-leases /var/lib/dhcp/dhcpd.leases
  exit
 exit
```

* The grammar is that of ISC dhcpd.
* The identity is the `client-hostname` when the lease has one, and the `hardware ethernet` address when it does not. The first is what support recognizes; the second is what always exists.
* A lease with neither does not become an entry, and that address stays `unknown` instead of getting something made up.
* **Only** `**active**` **leases count.** The file keeps every lease the server has ever written, and a `free` one still carries the name of the last client. Naming a subscriber from one of those would give a court order the wrong answer, with the look of a right one.
* A renewed address appears several times and **the last one wins**, the opposite of the static map's rule. That is why there are two commands, and not one that guesses from the start of the file.

# Source 3: the BNG's RADIUS accounting

If authentication is PPPoE and the answer already exists in a RADIUS:

```
nat
 cgnat
  identity radius secret <shared secret> [port <n>]
  identity radius disable
  exit
 exit
```

* Without `port`, the box listens on 1813, the RADIUS accounting port.
* `identity radius disable` closes the listener.

Here the box **is not the RADIUS server**: it authenticates no one and does not answer Access-Request. It is a second destination for accounting, reading only one thing from it: which subscriber is at which address.

| Accounting message | What the box does |
|--------------------|-------------------|
| `Start` or `Interim` with an address and a name | records who is there |
| `Stop`             | removes the name  |
| `Interim` without an address | nothing; guessing which address it was about is how a subscriber ends up named in someone else's record |

**The secret is mandatory and checked on every packet**, and a packet that does not match is discarded without reply. Without this check, anyone who reaches the port could name any subscriber at any address, and the compliance log would start taking dictation.

The two refusals are counted separately. A bad authenticator is someone else's box (or this one's secret is wrong); a malformed packet is someone's broken client:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
radius accounting: listening on port 1813
  packets    2 received, 1 applied, 1 answered
  refused    1 bad authenticator, 0 malformed
```

**The secret does not come back on any screen.** `show configuration` prints `secret <set, not shown>`, and the saved file keeps the real value, because the box needs to bring up its own listener after a reboot. It is the same treatment the SNMP community already has.

# How to know it worked

```
show cgnat identity
```

The table shows how many entries exist and when it was read. With RADIUS, `applied` goes up with each accepted accounting message and `bad authenticator` stays at zero.

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| `bad authenticator` going up | different secret between the BNG and the box, or a packet from another box | check the secret on both sides |
| `malformed` going up | broken RADIUS client | check who is sending |
| map file refused | a line out of format or a repeated address | fix the line the message points to; the previous table stays in effect |

# Next step

[How the name gets into the record](/s/wiki-en/doc/how-the-name-gets-into-the-record-JzwuqQptGF)
