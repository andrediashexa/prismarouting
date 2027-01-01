# Troubleshooting: which command answers each question

This page puts the question that arrives in the ticket next to the command that answers it. The questions are grouped by subject.

# Subscribers and CGNAT

| Question | Command |
|----------|---------|
| "this subscriber cannot browse" | `show cgnat subscriber <inside-ip>` |
| "packets are being dropped" | `show cgnat drops` |
| "whose was this IP:port?" | `show cgnat translation <ip> <port>` |
| "will the pool fill up?" | `show cgnat top` |
| "how many sessions, per thread?" | `show cgnat session` |
| "is there room for more sessions in CGNAT memory?" | `show cgnat memory` |
| "which ALGs are in effect?" | `show cgnat alg` |
| "is the collector receiving?" | `show cgnat logging`, and `show log kind collector` for when it went away and came back |

# Configuration and audit

| Question | Command |
|----------|---------|
| "who changed the pool, and when?" | `show cgnat history` |
| "has the configuration trail been tampered with?" | `show cgnat history verify` |
| "what am I about to apply?" | `show configuration compare` |
| "what of the saved configuration is waiting for a card?" | `show configuration pending` |
| "who committed, and from where?" | `show log source vty` (or `source api`) |

# The box's event record

| Question | Command |
|----------|---------|
| "what happened on the box?" | `show log` |
| "why did the dataplane restart?" | `show log source dataplane`, and the `started by:` line of `show system uptime` |
| "did this port go down? when, and how many times?" | `show log kind link` |
| "why did the BGP session drop?" | `show log kind bgp` (FRR's reason) and `show log kind bfd` |
| "who logged in to the box, and who got the password wrong?" | `show log kind login` |
| "did the pool run out?" | `show log kind pool` |
| "what was already wrong when the box came up?" | `show log`: the `standing at start:` lines of the first reading at boot |
| "I want to watch events arriving" | `monitor log` (the same filters; Ctrl-C stops) |
| "are the events reaching my syslog?" | `show system logging`; see [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA) |

# Interfaces and links

| Question | Command |
|----------|---------|
| "did the port go down or did someone shut it down?" | `show interface terse` |
| "what is this port for?" | `show interface description` |
| "is the link full?" | `show interface utilization <name>` |
| "how much light reaches this port? is the module OK?" | `show interface <name> transceiver` |
| "is the LACP aggregate whole?" | `show lacp` |
| "does the box reach this destination?" | `ping`, `traceroute` or `mtr` |

# System and hardware

| Question | Command |
|----------|---------|
| "what version is this machine?" | `show version` |
| "which routing daemons are up?" | `show version` |
| "which cards does the box have, and which did it take?" | `show hardware` |
| "which cores do what?" | `show system cpu` |
| "how busy is each core? is there steal?" | `show system cpu cores` |
| "how is memory split?" | `show system memory` |
| "is the box's tuning right? what should change?" | `show system tuning` and `show system tuning advice` |

# See also

* [Troubleshooting: known symptoms](/s/wiki-en/doc/troubleshooting-known-symptoms-ReQUOz8F5b)
* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm)
