# The SIP ALG in detail

This page explains what the SIP ALG does and what it leaves alone. It is the ALG that raises the most questions in VoIP tickets.


:::info
**In short:** the ALG only handles **SIP over UDP, port 5060**, and only rewrites an IPv4 address equal to the subscriber's own private address. Everything else goes through as it came in. SIP over TCP and over TLS is not handled.

:::

# Why the detail matters

The industry went the opposite way from ALGs: VoIP providers routinely ask customers to **turn off** the CPE's SIP ALG. An ALG that misinterprets the SDP produces one-way audio and registrations that drop, failures harder to diagnose than the ones it would prevent.

The **SDP** is the part of the SIP message that says where to send the audio (media address and port).

# The single rule

The ALG handles SIP **over UDP, on port 5060**, and is built on a single rule: **it only rewrites a literal IPv4 address equal to the subscriber's own private address.** Everything else leaves as it came in.

From that rule come, for free, the three things that usually go wrong:

* **A phone that already knows its public address** (did STUN, or learned it from `rport`) puts the public address in `Via`, `Contact` and the SDP. None of that matches the private address, so nothing is rewritten: the two NAT traversals do not fight. It is exactly the case that usually turns into "the ALG broke my phone".
* **A response the subscriber sends** carries the caller's `Via`, not the subscriber's. The address does not match, so it is not touched.
* **A message it cannot interpret entirely** goes through **untouched** and is counted. It is never half-rewritten.

# What it rewrites, outbound

| Field | Becomes |
|-------|---------|
| `Via` (the first) | public address:public port |
| `Contact` | public address:public port |
| SDP `c=IN IP4` | public address |
| SDP `m=` | a **reserved even port**, with the one above kept for RTCP |
| `Content-Length` | recalculated when the body changed size |

Rules for media ports:

* each reserved RTP/RTCP pair waits for the first packet for the pool's `alg-expect` timeout, **60 seconds by default**, and is released if nothing arrives;
* an SDP body opens at most **four media flows**: an offer with more is refused whole, instead of half-mapped;
* the pairs are reserved only in the outbound direction, so nothing arriving from outside can use up a subscriber's ports.

On the way back, it returns the **response**'s `Via` exactly as the phone had written it. Without that, the phone itself would discard the response to the call it made.

# What it does not touch, on purpose

| Field | Why |
|-------|-----|
| `From`, `To`, `Call-ID` | they are identities, not places, and the registration authenticates by them |
| `Route`/`Record-Route` | they belong to the proxy |
| SDP `o=` | it identifies the session, it is not a destination |
| `received=`/`rport=` | they are the other side telling the truth about what it saw |


:::warning
**SIP over TCP is not handled**, and that is a decision, not an oversight. A SIP message over TCP is a stream: a parser that sees one segment does not see the end of the message, and an INVITE with SDP often spans more than one segment. A TCP connection on port 5060 crosses the box like any other, with no ALG at all. SIP over TLS (port 5061) nobody can touch.

:::

# Symptom, cause and what to do

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| VoIP registers, but nobody can call the subscriber, or calls have no audio | `sip` ALG off, or SIP over TCP | check `show cgnat alg` and the phone's transport |
| `SIP message not understood, left untouched` going up in `show cgnat drops` | a device with a format the ALG refuses to touch | capture the packet; the ALG does not rewrite when in doubt |
| The VoIP provider asks you to turn off the ALG | the phone already does its own traversal | `alg sip off` on the pool (see [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda)) |

# See also

* [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda) — the overview and how to turn ALGs on and off
* [Per-subscriber limits](/s/wiki-en/doc/per-subscriber-limits-taL61qbA17) — why ALG mappings are not refused by the limits
