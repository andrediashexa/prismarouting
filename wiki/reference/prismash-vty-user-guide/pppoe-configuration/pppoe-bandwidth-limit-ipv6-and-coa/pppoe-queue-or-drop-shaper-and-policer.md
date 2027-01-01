# PPPoE: queue or drop (shaper and policer)

This page explains the two ways the box holds a subscriber's download to the plan: putting it in a queue (shaper) or dropping the excess (policer). Read it before you change the default.


:::info
**In short:** the default is the shaper on the download and the policer on the upload. The shaper gives fewer retransmissions and shares the plan evenly between connections; the policer gives less delay when the subscriber saturates the plan. Switching restarts PPPoE and drops all sessions.

:::

# How the shaper works

By default, each session's **download** goes through a queue of its own in the dataplane. What arrives above the plan waits in the queue and leaves at the plan's pace, instead of being dropped.

* The queue holds up to 100 ms of the plan (25,000 bytes on a 2 Mbit/s plan, 250,000 on a 20 Mbit/s one).
* So that a TCP download does not keep it full, the box drops a packet now and then while the wait exceeds 15 ms. This mechanism is called **CoDel**.
* The **upload** stays on a policer: what exceeds the plan is dropped.

# What was measured

On a 20 Mbit/s plan, the shaper against the policer:

| Situation | shaper | policer |
|-----------|--------|---------|
| One TCP connection | 19\.3 Mbit/s, 17 retransmissions | 19\.7 Mbit/s, 823 retransmissions |
| Ping during that connection | 25 ms  | 12 ms   |
| Four connections sharing the plan | evenly (Jain 0.994) | unevenly (Jain 0.832) |
| UDP at 40 Mbit/s | the plan gets through, 19.6 | the plan gets through, 20.3 |
| Ping during that UDP | up to 104 ms: the queue full | 12 ms   |

Jain's index measures how fair the sharing is: 1 means all equal.

Two things to read it right:

* The shaper measures the plan in IP bytes, without the PPPoE and Ethernet headers. That is why a TCP speed test reads a little below 20 (the maximum is 19.47).
* A subscriber sending UDP above the plan non-stop waits, in their own traffic, up to the size of the queue. The other subscribers' traffic is not affected.

# Switching the method

To go back to the policer on the download:

```
prisma# [edit pppoe] rate-limit download policer
```

| Command | What it does |
|---------|--------------|
| `rate-limit download policer` | Download by dropping. |
| `rate-limit download shaper` | Download by queue (the default). |
| `rate-limit upload shaper` or `policer` | The same for the upload (policer is the default). |
| `no rate-limit download` | Goes back to the default. |


:::warning
The switch, in either direction, restarts the PPPoE control plane: **all sessions drop** and dial again, already with the new choice.

:::

**When upgrading a box that already has PPPoE**, the control plane's files are rewritten at the next load of the configuration. At that moment the sessions dial again, once, and the download moves to the shaper.

# How to know it worked

* `show pppoe summary` says what enforces each direction.
* `show pppoe session <id>` shows, for each direction with a shaper, the queue now, the packets that passed straight through and those that waited, the wait (average and maximum) and the drops.
* An NMS follows the queues over SNMP, in `prBngShaper`: what enforces each direction, the queues now and the packets that passed, waited and were dropped, summed over the whole box (see [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT)).

# See also

* [PPPoE: bandwidth limit, IPv6 and CoA](/s/wiki-en/doc/pppoe-bandwidth-limit-ipv6-and-coa-JFKx1cDeRQ) — the page that brings this subject together
