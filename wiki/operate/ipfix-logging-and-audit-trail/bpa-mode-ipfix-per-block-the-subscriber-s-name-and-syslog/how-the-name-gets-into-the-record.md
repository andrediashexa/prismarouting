# How the name gets into the record

This page explains at what moment the box takes the subscriber's name, how it appears on each transport, and what happens when the box does not know who it was.


:::info
**In short:** the name is taken **at the instant of allocation**, and the release repeats the same name. An unknown address goes out as `unknown`, and the record goes out anyway. The name goes in IPFIX over TCP and in syslog; UDP carries no identity.

:::

# When the name is taken

* **The identity is taken at the instant of allocation**, not at the time the record goes out. Between one and the other the lease may have changed owner, and a record naming whoever has the address afterwards would be well formed, kept, and wrong.
* **The release repeats the name the allocation stated.** The block keeps the name it was announced with, and the release record reads that name back, even if the table changed in the meantime (a lease that changed owner, a RADIUS `Stop`, a rewritten map). That way either of the two records answers a court order on its own, and what it says about last month is what was true last month.
* When there is no stored name (a subscriber the table never had), the release consults the table in effect at that instant.

# When the box does not know

**An address the box does not know becomes** `**unknown**`**, and the record goes out anyway.** A missing record is worse than an incomplete one, and the collector needs to distinguish "the box does not know" from "the box did not say".

# It is personal data

**Nothing prints an entry.** `show cgnat identity` says how many entries exist and when the file was read. On a box without a table, it says that every record will say `unknown`:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
```

No other screen on this box carries identity. Its presence in the log is the reason the log is protected.

# On each transport

| Transport | How the name goes |
|-----------|-------------------|
| syslog    | `subscriberId`, inside the structured data |
| IPFIX over TCP | element **371** `userName` |
| IPFIX over UDP | it does not go: it keeps the seven RFC 8158 fields, with no identity |


:::info
The block record's template id went from 256 to 258 because of the identity. IPFIX does not allow one id to mean two sets of fields, and a collector with 256 cached would read the first bytes of the identity as a pool id. If your collector keeps templates, it will simply wait for the new one, which the box resends every minute.

:::

# IPv6-only subscriber, from a NAT64 pool

On a [NAT64 pool](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV), what names the subscriber is the `Delegated-IPv6-Prefix` (RFC 4818 attribute 123), the prefix the BNG delegated.

* The record carries the name of the delegation that **covers** the subscriber's prefix: a /56 delegated to each customer of a pool cut into /56s, or a /48 that covers all of a company's /56s.
* A delegation longer than the subscriber (a /60 inside a /56) covers only part of it, and the record says `unknown`.
* A new delegation replaces any other it overlaps: the delegated prefix now belongs to that customer, and the old entry is a `Stop` that did not arrive.

# When the box itself is the BNG

When the box itself is the BNG (PPPoE), it records who held each inside address itself: the session history, `show pppoe history`. It is written at the start and the end of each session, whether or not RADIUS answers, hash-chained like the configuration trail and kept on the same log volume.

The inside address and the instant of a block record lead to the subscriber with `show pppoe history address <address> at <time>`. See [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I).

# Accounting is read all the time

**Accounting is read every second, with or without export on.** Before, it was only read after the first IPFIX template went out (up to one template interval after `logging enable`), and every block allocated in the meantime went out `unknown` even though the BNG had already said who it was.

# Next step

[When your collector only speaks syslog](/s/wiki-en/doc/when-your-collector-only-speaks-syslog-hRGK92VAqy)
