# PPPoE 5: apply and see the first session

Fifth step of the PPPoE guide: apply the configuration, write it to disk and check that the first subscriber connected.

# 8. Apply and save

Check what will go in, apply and save:

```
prisma# [edit] show configuration compare
prisma# [edit] commit comment "BNG: PPPoE na VLAN 100"
prisma# [edit] exit
prisma> save
```

In the `compare`, everything with `+` is what goes in, with the secrets blanked.

`commit` checks the block before applying it. It refuses, saying why, whatever would not work:

* no `interface` or no `gateway`;
* nobody to authenticate, nobody to give addresses;
* access interfaces on two cards;
* a sub-interface without `vlan`;
* an interface the dataplane does not have;
* an `address-pool` outside every CGNAT pool;
* a `dynamic-authorization listen` on an address the box does not hold.

`commit check` says exactly the same before anything is applied. You can run it first, before the maintenance window. Once accepted, `commit` prints a `pppoe:` line saying what the PPPoE control plane did. A change that only re-read RADIUS ends in `no session dropped`.


:::warning
`commit` makes it take effect now; `save` writes it to disk. Without `save`, everything is gone at the next boot.

:::

# 9. Check the first session

Connect a CPE on VLAN 100 with a user your RADIUS knows and check, in this order.

## The control plane and the configuration

```
prisma> show pppoe summary
```

| Line | What it should say |
|------|--------------------|
| `control plane` | `running`. `configured, NOT running` is a control plane that did not come up: see `show log kind exit` |
| `sessions` | How many sessions are active, starting and finishing |
| `session trail` | How many entries the session history has written. `NOT written` is a session the box cannot answer for |
| `access interfaces` | `enp1s0.100`       |
| `radius` and a line per server | The mode, the timers and each server with its role. `failed` beside a server that is not answering |
| `rate limit` | Where the plan comes from and the default, and below it what enforces each direction (shaper or policer) |

## The sessions

```
prisma> show pppoe sessions
```

One line per session: the id (the same `Acct-Session-Id` RADIUS received), the user, the address it got, the plan as download/upload (`-` for no limit) and how long it has been up. A session still authenticating shows `start` in place of the time. With IPv6, the `ipv6` (WAN) and `delegated` (LAN prefix) lines come below it.

## One whole session

Use the id from the first column:

```
prisma> show pppoe session <id>
```

It shows the CPE's MAC, the IPv6 prefixes, the traffic and, for each limited direction, how much passed, how much waited in the queue and how much was dropped. It is the screen for when the subscriber says the plan is not being reached.

## Their traffic in the CGNAT

Use the address the session got:

```
prisma> show cgnat subscriber 100.64.0.10
```

Once the subscriber browses, their port block and sessions appear, as for any subscriber of the pool.

## On your RADIUS

Each session leaves an Accounting-Start, interim updates every 300 s (`interim-interval`) with its bytes and, when it drops, an Accounting-Stop.

## Drop a test session

Use `clear pppoe session <id>` (or `user <name>`, `address <A.B.C.D>`, `all`). The CPE receives a PADT (the end-of-session notice), RADIUS receives the Stop, and the CPE dials again.

# Next step

[PPPoE 6: who had the address](/s/wiki-en/doc/pppoe-6-who-had-the-address-XA9ZogHCle)
