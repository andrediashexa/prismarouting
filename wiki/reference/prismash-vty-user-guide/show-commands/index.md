# show commands

This page helps you find the `prismash` `show` command that answers the question you have in hand. It is for whoever operates the box: from here, each group of commands has a short page, with the output and how to read it.


:::info
**In short:** `show` commands work in operational **and** configuration modes, at any level. Any `show` accepts filters after `|`. Start with the "What to look at first" table and go on to the command's page.

:::

# An example

```
prisma> show interface terse
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   203.0.113.1/24
  enp2s0                     up     down   -      -

  2 interface(s) on the dataplane can forward
  enp2s0: configured up, link down - that is the wire or the far end, not this configuration
```

* `Admin` is what someone configured; `Link` is what the cable is doing.
* `enp1s0` is up/up: normal.
* `enp2s0` is up/down: the configuration is up, and the problem is the cable, the transceiver or the other side. The last line tells you this.

# What to look at first

| Symptom | Command |
|---------|---------|
| "subscriber has no internet" | `show cgnat subscriber <inside-ip>` |
| "packets disappearing" | `show cgnat drops` |
| "the route is there and traffic does not pass" | `show route verbose` |
| "whose was this IP:port?" | `show cgnat translation <ip> <port>` |
| "is the pool going to fill up?" | `show cgnat top` |
| "is the collector receiving?" | `show cgnat logging` |
| "what changed here?" | `show cgnat history` |
| "what am I about to apply?" | `show configuration compare` |
| "did this port go down or did someone shut it down?" | `show interface terse` |
| "what is this port for?" | `show interface description` |
| "the dataplane has no interface at all" | `show hardware` |
| "is the link full?" | `show interface utilization <name>` |
| "how much light is arriving? CRC errors?" | `show interface <name> transceiver` |
| "did the BFD session go down?" | `show bfd peers` |
| "what happened on this box?" | `show log` |

# Map of the pages

| Page | What it answers |
|------|-----------------|
| [show cgnat: the CGNAT questions](/s/wiki-en/doc/show-cgnat-the-cgnat-questions-VXBuBjY9W5) | Everything about a subscriber, the drops, the pools, the ALGs and the port forwards |
| [show cgnat translation: whose IP and port it was](/s/wiki-en/doc/show-cgnat-translation-whose-ip-and-port-it-was-9wGJnINxJF) | Who was behind a public IP and port, now or at a past instant, and how much the answer is worth as evidence |
| [show route: the table that forwards](/s/wiki-en/doc/show-route-the-table-that-forwards-36y4ccKUdi) | What the box really does with a packet, and where the dataplane and routing disagree |
| [show this and show configuration: what is configured](/s/wiki-en/doc/show-this-and-show-configuration-what-is-configured-aHs5Bvva8J) | The configuration of the level you are in, and what the box checked or only passed on |
| [show bgp, ospf and isis: the adjacency and what made it to forwarding](/s/wiki-en/doc/show-bgp-ospf-and-isis-the-adjacency-and-what-made-it-to-forwarding-Vxl3y3MSKR) | The routing sessions and how many of their prefixes are in the table that forwards |
| [show mpls: LDP, labels and RSVP-TE](/s/wiki-en/doc/show-mpls-ldp-labels-and-rsvp-te-qhHoIrBDrn) | Whether MPLS is up, the labels and the RSVP-TE paths |
| [show flowspec: the FlowSpec rules](/s/wiki-en/doc/show-flowspec-the-flowspec-rules-GfF2qYkZaD) | The rules the neighbors sent and what the box did with each one |
| [Filtering and paging a show output](/s/wiki-en/doc/filtering-and-paging-the-output-of-a-show-s8QaOlpMmY) | How to filter with the vertical bar and how to move through an output larger than the screen |
| [show interface: the dataplane's interfaces](/s/wiki-en/doc/show-interface-the-dataplanes-interfaces-bv2Q4byh0N) | The ports, the counters, the MTU, the VRFs and the role of each interface |
| [show hardware and show version: the cards and the versions](/s/wiki-en/doc/show-hardware-and-show-version-the-cards-and-the-versions-n70eYTDJRD) | The cards, what the kernel recognizes, the versions and the daemons that are up |
| [The other show commands](/s/wiki-en/doc/the-other-show-commands-YB5CK9t6oP) | The rest of the operational-mode `show` commands |
| [show log: what happened on the box](/s/wiki-en/doc/show-log-what-happened-on-the-box-zpcJagMlJX) | The event log, its kinds and how to filter |

# See also

* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX) — these commands applied to a real problem
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — what answers for the past
