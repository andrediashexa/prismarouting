# PPPoE and the shaper: prBng

This page describes `prBng`, the part of the Prisma MIB with the PPPoE control plane, the RADIUS servers, CoA requests and the shaper's per-session queues.


:::info
**In short:** since 0.155.3. `prBngState` says whether PPPoE is running; `prBngRadiusTable` carries each RADIUS server; `prBngShaper` carries the queues. Alarm on a server not answering, not on Access-Reject. The PPPoE counters restart when the control plane restarts.

:::

# PPPoE: sessions, RADIUS servers and CoA

`prBng` (`.1.22`) carries the PPPoE control plane: the same accel-ppp `show stat` that `show pppoe summary` reads, with the counters the box adds to it.

* **RADIUS** is the server that checks the subscriber's username and password and says which plan they have.
* **CoA** and **Disconnect** (RFC 5176) are requests RADIUS sends to change the plan of, or drop, a session that is already connected.

| Object | What it returns |
|--------|-----------------|
| `prBngState` | `running`, `stopped` (PPPoE configured and the control plane stopped: nobody can dial in), `notConfigured`, or `noContainers` (a box that runs the dataplane as systemd units) |
| `prBngUptime` | how long the control plane has been up: the counters below count from then |
| `prBngSessionsActive`, `prBngSessionsStarting` | sessions up, and sessions negotiating. `prBngSessionsActive` is always `prBngSessionsStarted` minus `prBngSessionsStopped` |
| `prBngSessionsStarted`, `prBngSessionsStopped` | sessions that came up, and that went down after coming up |
| `prBngCoaAcks`, `prBngCoaNaks`, `prBngDisconnectAcks`, `prBngDisconnectNaks` | the CoA and Disconnect requests answered with ACK and with NAK |
| `prBngDaeDropped` | the CoA or Disconnect requests that got no answer at all: a source that is not a `dynamic-authorization client`, or a wrong secret |
| `prBngRadiusTable` (`.1.22.20`) | one row per `aaa radius` server, indexed by address: the state (`active` or `failed`, during the `dead-time`), the Access-Requests sent, the **Access-Accepts**, the **Access-Rejects**, those with no answer within the `timeout`, and the same for accounting |

How to read it:

* The counters **restart from zero when the control plane restarts** (a commit that changes the `pppoe` block, or a crash). `prBngUptime` shows when that was.
* On a box **without PPPoE**, `prBngState` says `notConfigured`, the counters stay at zero and the server table stays empty: the box answers, it does not error.
* An **Access-Reject** is the server's answer (wrong password, unknown or suspended subscriber). That is why the template collects it and does not alarm on it; what alarms is a server not answering.

# The shaper: each session's queue

`prBngShaper` (`.1.22.30`) carries the box's totals of the per-session PPPoE queues. It is the **shaper** that, by default, enforces the download plan: what goes past the plan waits in a queue instead of being dropped (see *Queue or drop* in [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I)).

| Object | What it returns |
|--------|-----------------|
| `prBngShaperDownLimiter`, `prBngShaperUpLimiter` | what enforces the plan each way: `shaper` (past the plan waits in the queue), `policer` (past the plan is dropped), or `notConfigured` without PPPoE |
| `prBngShaperDownSessions`, `prBngShaperUpSessions` | sessions whose download, and upload, go through the shaper now |
| `prBngShaperQueues` | queues with packets waiting now: subscribers sending more than their plan at this moment |
| `prBngShaperQueuedPackets`, `prBngShaperQueuedOctets` | packets, and bytes, waiting in every queue now |
| `prBngShaperPassed`, `prBngShaperDelayed` | packets within the plan, passed at once, and past it, that waited and left |
| `prBngShaperDroppedQueueFull` | dropped with the session's queue full: the subscriber went past the plan for longer than the queue holds. That is what the plan is for |
| `prBngShaperDroppedCodel` | dropped by CoDel: how a TCP connection is told to slow down to the plan |
| `prBngShaperDroppedBoxBuffers` | dropped because the queues together already held every buffer the box sets aside for them: a shortage of the box, not of the plan |
| `prBngShaperOctets` | bytes sent through the shaper |
| `prBngShaperBuffersHeld`, `prBngShaperBuffersCap` | dataplane buffers the queues hold now, and the most they may hold: a quarter of the total, split over the workers |

How to read it:

* The counters are the whole box's, both directions together, and **do not go back when a session ends**: the dataplane adds what the session counted to a total before removing it.
* They restart from zero only when the **dataplane** restarts (`prSystemDataplaneUptime` shows when). A restart of the PPPoE control plane does not reset them.
* A single session has no row in SNMP: with 16,000 sessions, a table per session would cost the agent about a second per query. For one session, use `show pppoe session <id>`.

# See also

* [The Prisma MIB: CGNAT, records and the box](/s/wiki-en/doc/the-prisma-mib-cgnat-records-and-the-box-LNyhuhtcwu) — the overview
* [The Zabbix template alarms](/s/wiki-en/doc/the-zabbix-template-alarms-pdu4xqMmGY) — the PPPoE and shaper alarms
