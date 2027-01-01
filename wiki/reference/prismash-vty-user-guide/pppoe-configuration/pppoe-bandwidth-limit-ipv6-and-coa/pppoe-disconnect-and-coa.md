# PPPoE: Disconnect and CoA

This page shows what your RADIUS (or IXC) can change on a live session, without the subscriber dialing again: drop it, change the plan or give it a deadline.


:::info
**In short:** turn on `dynamic-authorization listen` and register each server in `dynamic-authorization client`. A request with something the box does not apply is refused in full with CoA-NAK; a request from someone who is not a `client` gets no answer.

:::

# Turning it on

```
prisma# [edit aaa / radius] dynamic-authorization listen 10.0.0.1
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <secret>
```

The box starts listening on `10.0.0.1`, port 3799, and accepts requests only from `192.0.2.10` with that secret. Turning on `dynamic-authorization` restarts the PPPoE control plane (all sessions drop once). The full statements are in [PPPoE: RADIUS servers (aaa > radius)](/s/wiki-en/doc/pppoe-radius-servers-aaa-radius-ciijuQZr3S).

# What RADIUS can ask for

| Request | How | What happens |
|---------|-----|--------------|
| **Drop a session** | Disconnect-Request, identifying it by `User-Name` or by `Acct-Session-Id` | The box answers Disconnect-ACK, the session drops and the Stop goes out with `Acct-Terminate-Cause = Admin-Reset`. |
| **Change the bandwidth limit** | CoA-Request with `Prisma-Rate-Limit-Down` and/or `-Up`, or with a rate `Cisco-AVPair` | It takes effect immediately, on the live session. An absent direction stays as it was; 0 removes the limit in that direction. |
| **Give the session a deadline** | `Session-Timeout` in a CoA-Request | The session drops when it expires. |

# What is refused

A CoA-Request is refused **in full** with CoA-NAK, and nothing changes, when it carries:

* an attribute the box does not apply (a `Mikrotik-Rate-Limit`, a `Filter-Id`);
* a rate above 10 Gbit/s;
* a malformed rate `Cisco-AVPair`;
* a `sub-qos-policy` without `rate-profile`.

A request from an address that is not a `client`, or with the wrong secret, **gets no answer at all**.

# How to know it worked

* After a bandwidth CoA, `show pppoe sessions` shows the new limit in the session's download/upload column.
* After a Disconnect, the session disappears from `show pppoe sessions` and RADIUS receives the Accounting-Stop with `Admin-Reset`.

# See also

* [PPPoE: bandwidth limit, IPv6 and CoA](/s/wiki-en/doc/pppoe-bandwidth-limit-ipv6-and-coa-JFKx1cDeRQ) — the page that brings this subject together
* [PPPoE: what commit refuses](/s/wiki-en/doc/pppoe-what-commit-refuses-8P6XaeGxhP) — the `dynamic-authorization` refusals
