# PPPoE: sessions, history and log

This page shows how to view and drop the PPPoE sessions that are up. It is what you use day to day in the NOC: check whether a subscriber is connected, with which address and plan, and end a session. It is part of [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I).


:::info
**In short:** `show pppoe sessions` lists who is connected; `show pppoe session <id>` details one session; `clear pppoe session ...` drops it. The history of who had each address and the control plane log are on the child pages.

:::

# An example

```
prisma> show pppoe summary
```

The summary says whether the PPPoE control plane is running, how many sessions are active, starting and ending, and each RADIUS server. From there, `show pppoe sessions` lists the sessions, and the id in the first column is what you use in `show pppoe session <id>` or `clear pppoe session <id>`.

# Viewing the sessions

| Command | What it shows |
|---------|---------------|
| `show pppoe sessions` | One line per session: the id, the user, the address, the limit (download/upload, `-` with no limit) and how long it has been up. A session still authenticating says `start` in place of the time. A session with IPv6 has below it an `ipv6` line with the WAN prefix and a `delegated` line with the delegated prefix. |
| `show pppoe session <id>` | An entire session: the IPv6 prefixes, the CPE's MAC, the traffic and the limit. See below what it shows for each direction. |
| `show pppoe summary` | Whether the PPPoE control plane is running, how many sessions are active, starting and ending, each RADIUS server (with `failed` if the control plane marked it as down) and the configuration summary. |

What `show pppoe session <id>` shows for each limited direction:

* **with a policer** (drop): how many packets it let through and how many it dropped;
* **with a shaper** (queue): what is in the queue now, how many packets passed straight through and how many waited, how long they waited (average and maximum) and what was dropped: queue full, CoDel, or the box's buffers.

# Dropping sessions

| Command | What it does |
|---------|--------------|
| `clear pppoe session <id>` | Ends a session. The id is the one in the first column of `show pppoe sessions`, the same `Acct-Session-Id` RADIUS received. |
| `clear pppoe session user <name>` | Ends a user's sessions. |
| `clear pppoe session address <A.B.C.D>` | Ends the session that has that inside address, found in `show pppoe sessions`. |
| `clear pppoe session all` | Ends all of them. |

An ended session sends PADT to the CPE (PPPoE's end-of-session notice) and Accounting-Stop to RADIUS. The CPE dials again.

The interfaces the dataplane creates for the sessions never go into the configuration: they are subscribers dialing, not something someone configured.

# Through the management API

All of this is also in the management API (gRPC), with typed fields:

* the sessions, a session with its policers, the summary with the history and refusal counters;
* the history and the chain verification;
* `clear` by id, user, address or all.

The `pppoe` and `aaa` blocks are read and written as fields by `GetConfig` and `SetConfig`. Secrets never come back on a read.

# The rest of this subject

| Page | What it answers |
|------|-----------------|
| [PPPoE: who had this address (session history)](/s/wiki-en/doc/pppoe-who-had-this-address-session-history-sQcAZqftyu) | Which subscriber used an address at a past instant, and how to prove the history was not edited |
| [PPPoE: where the box accepts PPPoE](/s/wiki-en/doc/pppoe-where-the-box-accepts-pppoe-UkpDRNdAiO) | Why the box ignores PPPoE outside the access ports and what it does with a repeated MAC |
| [PPPoE: the control plane log](/s/wiki-en/doc/pppoe-the-control-plane-log-aoowg9W5eY) | Starts, stops and RADIUS failures in `show log` |

# See also

* [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I) — the page that brings this subject together
