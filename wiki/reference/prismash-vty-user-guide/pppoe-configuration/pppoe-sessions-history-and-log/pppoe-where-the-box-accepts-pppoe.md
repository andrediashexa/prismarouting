# PPPoE: where the box accepts PPPoE

This page explains two dataplane protections: the box answers PPPoE only on the access ports, and a MAC is tied to the port where it already has a session. Read it when a CPE gets no answer or when there are CPEs with a repeated MAC.


:::info
**In short:** PPPoE that arrives on the uplink or on an `inside` port is silently dropped and counted. A MAC that already has a session on one port is refused on the others until the session ends.

:::

# Only on the access interfaces

A PADI (the CPE's first request, looking for a concentrator), or any PPPoE frame, that arrives on an interface that is not in the `pppoe` block is dropped in the dataplane and counted. Examples: the uplink, a CGNAT `inside` port. No one answers.

Before this protection, a CPE on the wrong side of the box received PADO and could open a session.

# A MAC belongs to the port where its session is

If the same MAC appears on two access interfaces (a cloned CPE, or two OLTs with the same address), the box **keeps the session that already exists**. It refuses, and counts, the discovery and control from that MAC coming from the other port while the session is alive.

The other port can dial when:

* the subscriber disconnects on the first port (their PADT); or
* 60 s pass after the session's last sign of life (the same time the control plane would take to declare it dead).

Without this, both sessions existed together and each control frame went to the port that had spoken last: one subscriber received the control of the other's session.


:::info
Two **different** subscribers with the same MAC on two ports are not served at the same time: the dataplane identifies the session by the MAC and the session number, without the port. The first one stays; the second waits.

:::

# How to see what was refused

```
prisma> show pppoe summary
```

What was refused is in the dataplane's `show bpa pppoe-access`, in two lines, `discovery` and `session`, each one with:

* how many frames passed;
* how many arrived on an interface that is not an access one (`not-access`);
* how many carried a MAC that belongs to another port (`held`).

# See also

* [PPPoE: sessions, history and log](/s/wiki-en/doc/pppoe-sessions-history-and-log-gfWeSrEExf) — the page that brings this subject together
* [PPPoE: the pppoe block statements](/s/wiki-en/doc/pppoe-the-pppoe-block-statements-LgACn5EJNQ) — how to declare the access interfaces
