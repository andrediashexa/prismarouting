# PPPoE: RADIUS servers (aaa > radius)

This page explains the `aaa` > `radius` block: which servers authenticate the subscribers, in what order they are used, where the accounting goes and how the secrets are kept.


:::info
**In short:** register up to 8 servers with `server`. In `failover` mode (the default), requests always go to the one with the lowest `priority`; a server that does not answer stays out for a while, and only **one** subscriber feels the wait. Changing this block drops no sessions, except for the first server and `dynamic-authorization`.

:::

# An annotated example

```
prisma# [edit aaa / radius] server 192.0.2.10 secret <secret> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <secret> priority 2
prisma# [edit aaa / radius] server 192.0.2.20 secret <secret> role acct priority 3
prisma# [edit aaa / radius] dynamic-authorization listen 10.0.0.1
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <secret>
```


1. `192.0.2.10` is tried first; `192.0.2.11` comes in if it does not answer. Both authenticate and receive accounting.
2. `192.0.2.20` with `role acct` only receives accounting.
3. `dynamic-authorization listen 10.0.0.1`: the box starts receiving Disconnect and CoA on this address, on port 3799.
4. `dynamic-authorization client 192.0.2.10 ...`: only this server, with this secret, can send them.

# The statements

## Servers

| Statement | What it does |
|-----------|--------------|
| `server <address> secret <secret> [auth-port <n>] [acct-port <n>] [role auth\|acct\|both] [priority <1-255>]` | A server. Up to 8. Details just below. |
| `mode failover` or `mode round-robin` | How the servers are used. `failover` if omitted. |
| `nas-identifier <name>` | The NAS-Identifier sent (the name the box uses to introduce itself to RADIUS). `prisma-routing` if omitted. |

The `server` options:

* **Ports:** 1812 (authentication) and 1813 (accounting) if omitted.
* `role auth` only authenticates; `role acct` only receives accounting; `both` (the default) does both.
* `priority`: the lowest is tried first. Without it, the server goes after the last one.

## Timers

| Statement | What it does |
|-----------|--------------|
| `timeout <1-60>` | Seconds a request waits for an answer. 3 if omitted. |
| `retries <0-10>` | Resends to the same server before moving to the next. 1 if omitted. |
| `dead-time <1-3600>` | Seconds a server that did not answer stays out. 30 if omitted. |
| `interim-interval <seconds>` | Interim accounting updates: 0 (none) or 60 to 86400. 300 if omitted. |

## Disconnect, CoA and named plans

| Statement | What it does |
|-----------|--------------|
| `dynamic-authorization listen <address> [port <n>]` | Where the box receives Disconnect and CoA (RFC 5176). Port 3799 if omitted. |
| `dynamic-authorization client <address> secret <secret>` | A server that can send Disconnect and CoA, with its secret. Up to 16. |
| `rate-profile <name> down <rate> up <rate>` | The rates that a `Cisco-AVPair` `sub-qos-policy` with that name means. Up to 64. |

**CoA** (Change of Authorization) is the request RADIUS sends to change a live session; **Disconnect** is the one that drops it. How to use both, and `rate-profile`, is in [PPPoE: Disconnect and CoA](/s/wiki-en/doc/pppoe-disconnect-and-coa-aJqyhJ0p1h) and in [PPPoE: bandwidth limit from RADIUS](/s/wiki-en/doc/pppoe-bandwidth-limit-from-radius-602icE2hsn).

# How the servers are chosen

## `failover` (the default)

See in the diagram what happens when the first server dies: only the first subscriber waits.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant P as Prisma
    participant R1 as RADIUS priority 1
    participant R2 as RADIUS priority 2
    P->>R1: Request for subscriber X
    Note over P,R1: no answer in timeout seconds,<br/>resent retries times
    P->>R2: The same request goes to the next one
    R2-->>P: Answer: X connects
    Note over P,R1: R1 stays out for dead-time seconds
    P->>R2: Request for subscriber Y, straight to the next one
    R2-->>P: Answer: Y connects without waiting
    Note over P,R1: once dead-time passes, R1 is the first again
```

* Every request goes to the server with the lowest `priority`.
* If it does not answer within `timeout` seconds, `retries` times, the request goes to the next one. The one that did not answer stays out for `dead-time` seconds: the next subscriber already goes straight to the next one.
* With the defaults, a dead server costs **one** subscriber 6 seconds and the others none.
* Once the `dead-time` passes, it becomes the first again.
* Two servers with the same `priority` share the load between them.

## `round-robin`

Each request goes to the next active server, in rotation. Accounting-Starts also rotate; the Interims and the Stop of a session always go to the server that received its Start.

## Accounting

* It follows the same choice, among the servers that receive accounting.
* The Interims and the Stop of a session go to the server that received its Start, as long as it answers.
* With no accounting server (all `role auth`), accounting is off, and `show pppoe summary` says so.
* **A session is never dropped because accounting went unanswered.**

# The secrets

The secret of each server and each `client` is kept in the saved configuration, so that a `rollback` can restore it. It **never appears on a screen**:

* `show running-config`, `show configuration` and `show configuration compare` show `<set, not shown>`;
* in a `compare`, changing the secret appears as one removed line and one added line, neither with the value;
* a `local-user` password is treated the same way.

A secret with a space, comma, quotes or `#` is refused as soon as you type it: it would break the generated configuration.

# How to know it worked

```
prisma> show pppoe summary
```

Each server appears in the list. One the control plane marked as down appears with `failed`. The failures and recoveries are also in `show log kind radius` (see [PPPoE: the control plane log](/s/wiki-en/doc/pppoe-the-control-plane-log-aoowg9W5eY)).

# See also

* [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I) — the overview
* [PPPoE: what commit refuses](/s/wiki-en/doc/pppoe-what-commit-refuses-8P6XaeGxhP) — the `aaa` > `radius` refusals are there too
