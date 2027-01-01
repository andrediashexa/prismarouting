# BGP: clear and maintenance without dropping traffic

This page shows how to reset a BGP session and how to take the box out of the traffic path before maintenance, without customers feeling the outage.


:::info
**In short:** `clear bgp <address>` resets the session (it requires an administrator account). `bgp graceful-shutdown` drains traffic to other paths before maintenance; `no bgp graceful-shutdown` undoes it.

:::

# `clear`

```
prisma> clear bgp 200.150.0.2
prisma> clear bgp 200.150.0.2 soft in
```

| Command | What it does |
|---------|--------------|
| `clear bgp <address>` | Resets the session and takes the routes again. |
| `clear bgp <address> soft in` | Reapplies the inbound policy without dropping the session. It requires `soft-reconfiguration inbound` (see [BGP: reading the session when something is wrong](/s/wiki-en/doc/bgp-reading-the-session-when-something-is-wrong-tb3Fqk2irD)). |

It is operational: it changes nothing on disk. It requires an administrator account, because resetting a session is a deliberate outage.

# Maintenance without dropping traffic

```
router bgp 65000
 bgp graceful-shutdown
 exit
```

**Graceful shutdown** (RFC 8326) makes traffic **drain** instead of dropping:

* this box's advertisements go out marked with the graceful shutdown community;
* the routes this box received get local preference zero.

In other words, it stops being the preferred path, and whoever has another path takes over. After the maintenance, `no bgp graceful-shutdown` undoes both things.

# How to know it worked


:::info
Check by the effect, not by the text:

* `show bgp <prefix>` **on the neighbor** should show the `gracefulShutdown` community;
* `show bgp <prefix>` **here** should show local preference 0.

If the configuration has the line and the neighbor does not see the community, the session has not re-advertised yet.

:::

# See also

* [BGP: origin validation (RPKI) and operating the session](/s/wiki-en/doc/bgp-origin-validation-rpki-and-operating-the-session-R3KYxoDOER) — the page that brings this subject together
