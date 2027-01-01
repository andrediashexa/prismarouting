# Event log: sending it to the NOC's syslog

This page configures the event record's syslog destinations, helps you choose between UDP and TCP and shows how to check that the events are arriving.


:::info
**In short:** `host <address> protocol tcp` under `system` > `logging`, `commit`, `save`. It takes effect at once, with nothing restarted. Check with `show system logging`.

:::

# 1. Configure the destinations

You need an account with `role administrator`. In configuration mode:

```
configure
 system
  logging
   host 192.0.2.10
   host 192.0.2.11 protocol tcp severity warning
   exit
  exit
 commit
```

The full form is `host <address> [port <n>] [protocol udp|tcp] [severity <level>] [source-address <address>] [vrf <name>]`:

| Option | If nothing is said | What it does for you |
|--------|--------------------|----------------------|
| `<address>` | —                  | the collector, IPv4 or IPv6. **An address, never a name**: the box whose DNS failed is precisely the one that most needs to send its events |
| `protocol udp\|tcp` | `udp`              | UDP: one datagram per event. TCP: a stream with octet-counting framing (RFC 6587), and nothing is lost while the collector is away |
| `port <n>` | 514 over UDP, 601 over TCP | the collector's port |
| `severity error\|warning\|notice\|info` | `info` (everything) | the minimum level sent: that one and the more severe |
| `source-address <address>` | whatever the route picks | the source address the collector sees; of the same family as the collector |
| `vrf <name>` | the routes of the box's Linux | the VRF the event leaves through; it must be a `vrf <name> table <n>` of the configuration, or `commit check` refuses |

* Up to four destinations, one per address.
* A second `host` for the same address replaces the first.
* `no host <address>` stops sending there.
* `show this`, inside `logging`, shows what is configured.

**It takes effect at** `**commit**`**, with nothing restarted.** The commit says how many destinations there are (`logging: 2 remote syslog destination(s)`), the record gets a `settings` event, and the watcher starts sending within a second. Run `save` so the configuration survives a boot.


:::info
**A new destination starts from now.** What was already in the record before the commit is not sent; for the past, use `show log`. From then on, each destination keeps track of how far it has received.

:::

# 2. Choose UDP or TCP

The sender is the event watcher itself, and its queue is the record itself. Each destination keeps its position, which only advances after a send that succeeded. That position survives a restart of the watcher and a reboot.

|     | TCP | UDP |
|-----|-----|-----|
| Collector down | the box tries again every 30 s and, when it comes back, sends what waited, in order | the box only notices the failure if the system says so (an unreachable port answered, a route that does not exist) |
| What is lost | nothing, as long as the record covers the time away (about 3000 events). A collector away for longer loses what has already left the record | a collector that simply disappears is not noticed, and what was sent meanwhile is lost |
| Repeats | a connection that breaks in the middle of a send may make the collector see a repeated event, never a gap | —   |

For a NOC that needs the whole timeline, use TCP.


:::info
**With PPPoE, the head of the session trail leaves through here, at** `**info**`**.** It is the off-box copy that `show pppoe history verify` compares the trail with. A destination with `severity notice` or more severe does not receive it: keep at least one collector at `info`.

:::

# 3. Management in a VRF: which way the event leaves

A **VRF** is a separate routing table inside the same box.

* **Destination without** `**vrf**`**:** leaves through the routes of the box's Linux. With management in a VRF of its own (`system` > `management` > `vrf <name>`), what the box itself originates, including these events, leaves through management's routes, **unless** the main table has a specific route to the collector.
* **Destination with** `**vrf <name>**`**:** always leaves through that VRF, whatever route the main table has.

```
configure
 system
  logging
   host 2001:db8:100::10 protocol tcp source-address 2001:db8:100::2 vrf mgmt
   exit
  exit
 commit
```

Use `vrf` when you want the path not to depend on what the main table learns. Use `source-address` when the collector or its firewall filters by source. Management in a VRF is in [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) and in [Management in a VRF of its own](/s/wiki-en/doc/management-in-a-vrf-of-its-own-tTlK811qdt).

# How to know it worked


1. **See whether the box is delivering.** Any account can run:

   ```
   prisma> show system logging
   ```

   You get one line per destination, with the address, the port, the protocol and the minimum level. Below it comes what the watcher said of it:

   ```
   192.0.2.10:514 udp  info and above
     sending
     sent 12 event(s) since the watcher started, the last at 2026-10-07 14:02:11
   [2001:db8:100::10]:601 tcp  warning and above  from 2001:db8:100::2  vrf mgmt
     ready
     sent 0 event(s) since the watcher started
   ```
2. **Cause an event.** Open a new SSH session to the box: within 10 s the record gets a `login` at `notice`. For a destination with `severity warning`, an attempt with a wrong password produces a `login` at `warning`. On the box:

   ```
   prisma> show log kind login last 5
   ```
3. **Look at both ends.** The same line should reach the collector, with APP-NAME `prisma-routing` and MSGID `LOGIN`. On the box, `show system logging` moves to `sending` and the counter goes up.

| What appears in `show system logging` | What it means | What to do |
|-------------------------------------|---------------|------------|
| `ready`                             | the destination was read and there has been no event of its level to send yet | cause an event of its level (step 2) |
| `sending`                           | the last send succeeded | nothing    |
| `not reached: <reason>; tried again every 30 s` | the collector was not reached, with the reason the system gave (`connection refused`, for example); over TCP nothing that was waiting is lost | check the collector, the port and the route to it |
| `not forwarding yet: the watcher (prisma-routing-events-watch) has not said` | the watcher has not made a pass since the commit, or has been stopped for more than a minute | wait a few seconds; if it does not change, the watcher is stopped |
| `no remote syslog destination: the record stays on the box ('show log')` | nothing configured in `system` > `logging` | configure a `host` (step 1 of the configuration) |


:::success
`sending` in `show system logging`, the same event in `show log` and on the collector: the box's event record is reaching the NOC.

:::

# Next step

[Event log: what reaches the collector](/s/wiki-en/doc/event-log-what-reaches-the-collector-aWyJuT7msv)
