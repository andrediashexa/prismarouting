# PPPoE: bandwidth limit, IPv6 and CoA

This page brings together what RADIUS decides about each PPPoE session: the bandwidth plan, IPv6 and the changes made with the session up (Disconnect and CoA). It is part of [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I).


:::info
**In short:** in the Access-Accept, RADIUS sends the bandwidth limit and, if any, the session's IPv6 prefixes. Later, with `dynamic-authorization`, it can change the limit or drop the session without the subscriber dialing again.

:::

# An example plan

An Access-Accept with `Prisma-Rate-Limit-Down = 20000` and `Prisma-Rate-Limit-Up = 10000` gives the session 20 Mbit/s of download and 10 Mbit/s of upload. On the box:

* the **upload** goes through a policer: whatever exceeds 10 Mbit/s is dropped;
* the **download** goes through a queue (the shaper): whatever arrives above 20 Mbit/s waits and leaves at the plan's pace;
* the session's IPv6, if turned on, shares the same limit with IPv4.

A session for which RADIUS sent no limit gets the `rate-limit default` of the `pppoe` block, if any.

# Where each subject is

| Page | What it answers |
|------|-----------------|
| [PPPoE: bandwidth limit from RADIUS](/s/wiki-en/doc/pppoe-bandwidth-limit-from-radius-602icE2hsn) | The attributes RADIUS sends, `Cisco-AVPair`, the dictionary and the accepted burst |
| [PPPoE: queue or drop (shaper and policer)](/s/wiki-en/doc/pppoe-queue-or-drop-shaper-and-policer-KIojrQUB53) | How the download is queued, what was measured and how to go back to the policer |
| [PPPoE: IPv6 on the sessions](/s/wiki-en/doc/pppoe-ipv6-on-the-sessions-G6tvbgYEyB) | Each session's two prefixes and where they come from |
| [PPPoE: Disconnect and CoA](/s/wiki-en/doc/pppoe-disconnect-and-coa-aJqyhJ0p1h) | Dropping a session, changing the plan or setting a deadline, from RADIUS |

# See also

* [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I) — the page that brings this subject together
* [PPPoE: RADIUS servers (aaa > radius)](/s/wiki-en/doc/pppoe-radius-servers-aaa-radius-ciijuQZr3S) — `rate-profile` and `dynamic-authorization`
