# PPPoE 4: bandwidth plan, Disconnect and CoA

Fourth step of the PPPoE guide: apply to each subscriber the bandwidth plan that comes from RADIUS and, if you want, let RADIUS drop or change a running session.

# 6. The bandwidth plan

Each subscriber's plan comes from RADIUS, in the answer that accepts the login (Access-Accept). Prisma's own attributes (vendor 67033) are the simplest:

| Attribute | What it is |
|-----------|------------|
| `Prisma-Rate-Limit-Down` | Download, in kbit/s (`100000` is 100 Mbit/s) |
| `Prisma-Rate-Limit-Up` | Upload, in kbit/s |

If your RADIUS already sends `Cisco-AVPair` (`rate-limit` or `sub-qos-policy`), it is read too. The accepted formats are in the reference. `Mikrotik-Rate-Limit` is not read.

The dictionary to install on the RADIUS server comes from the box itself:

```
prisma> show aaa radius dictionary
```

For those RADIUS sends no plan at all, set a default plan in the `pppoe` block. Without it, such a session has no limit:

```
prisma# [edit pppoe] rate-limit default 20M/10M
```

## How the limit is enforced

The default suits most people:

* **Download:** goes through a queue per session (a **shaper**), which holds the excess and delivers it at the plan's pace. With it, a TCP speed test reaches the plan with few retransmissions, and the traffic is shared evenly between the subscriber's connections.
* **Upload:** goes through dropping (a **policer**): whatever exceeds the plan is thrown away.

To go back to dropping on the download, use `rate-limit download policer`. The measured comparison of the two is in [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I). The limit applies to IPv4 and IPv6 together.

# 7. Disconnect and CoA (optional)

**Disconnect** and **CoA** (Change of Authorization) are requests that your RADIUS, or the management system behind it, sends to the box to drop a session or change its plan without the subscriber dialling again. Say on which of the box's addresses the requests arrive and who may send them:

```
prisma# [edit pppoe] top
prisma# [edit] aaa
prisma# [edit aaa] radius
prisma# [edit aaa / radius] dynamic-authorization listen 198.51.100.2
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <secret>
prisma# [edit aaa / radius] top
```

* The `listen` address must be one the box holds, outside any VRF other than management's. The PPPoE control plane only takes it when it starts. If it cannot, Disconnect and CoA go unanswered with nothing on screen.
* That is why `commit` refuses `listen` on an address the box does not have (`not on this box`) or on an interface in another VRF (`in vrf <name>`).
* The port is 3799 unless you give another (`port <n>` at the end of `listen`).
* A request from an address that is not a `client`, or with the wrong secret, gets no answer.

| Request | Effect |
|---------|--------|
| Disconnect-Request with `User-Name` or `Acct-Session-Id` | The session drops. The Stop goes out with `Acct-Terminate-Cause = Admin-Reset` |
| CoA-Request with `Prisma-Rate-Limit-Down` and/or `-Up` | The plan changes at once, on the live session |
| CoA-Request with `Session-Timeout` | The session drops when the time runs out |

A CoA carrying something the box does not apply is refused whole (CoA-NAK) and nothing changes.

# Next step

[PPPoE 5: apply and see the first session](/s/wiki-en/doc/pppoe-5-apply-and-see-the-first-session-lJIiS7YQ6J)
