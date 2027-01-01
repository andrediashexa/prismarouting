# Fragments and ICMP errors

This page explains two causes of failures that are hard to diagnose: fragmented packets and ICMP error notices. The box already handles both on its own; here you see what to look for when the symptom shows up.


:::info
**In short:** the box ties each fragment to the right session and rewrites the packet carried inside ICMP errors, with the correct checksums. There is nothing to configure. For TCP, `tcp-mss` on the pool is an extra safeguard.

:::

# Fragments

A large packet can be cut into **fragments** along the way. Only the first fragment carries the **layer-4 header** (where the ports are). The others have no port to match against a session.

Without handling, these fragments are dropped, and large DNS, VPN and games break **intermittently**, the hardest symptom to diagnose there is.

The box does a **shallow virtual reassembly**: it keeps the ports of the first fragment and attaches them to the following ones. There is nothing to configure; it is on in the path.


:::info
This handling has an expensive failure mode: if the stored ports are read in the wrong byte order, the node does not find the session and opens another one, **burning one port per fragment**. A subscriber that fragments a lot exhausts their own block by themselves. If you see a subscriber consuming ports with no traffic to justify it, that is the first hypothesis to check.

:::

# ICMP errors: why some sites do not load

An ICMP error (*fragmentation needed*, *time exceeded*, *destination unreachable*) is not a packet about itself. It carries **inside it** a copy of the packet that caused the error, and it is that embedded copy that says which session it is about. The address in there is the subscriber's private one, written before translation.

A box that translates the outer header and ignores the inner one hands the subscriber a notice about a connection they do not recognize. Their stack drops it, and the notice is lost. Two things break:

| What is lost | The symptom that reaches support |
|--------------|----------------------------------|
| PMTUD (*fragmentation needed*) | "some sites do not load": the connection opens, exchanges a little and hangs on the first large packet |
| *time exceeded* | the subscriber's `traceroute` stops working |

**PMTUD** is how a computer finds out the largest packet that fits the path: a router that cannot pass the packet sends back a *fragmentation needed* saying what size would fit.

This box rewrites the embedded packet. And it also rewrites what almost everyone forgets: the **ICMP checksum covers the whole embedded packet**, including the checksum of the IP header inside it. Translating with the wrong checksum is worse than not translating: the subscriber's stack drops the packet, PMTUD stays broken, and the equipment's counter says it worked.


:::info
For plain TCP there is a second safety net, the *MSS clamp* (`tcp-mss` on the pool), which avoids the problem before a notice is needed. **Inside a tunnel there is no MSS to adjust**, and there the ICMP error is the only signal the subscriber has. That case is detailed in [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda), with what it requires of you and where it stops.

:::

# Symptom, cause and what to do

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| A subscriber consumes ports with no traffic to justify it | fragments each opening a new session | it is the first hypothesis to check: look at the sessions in `show cgnat subscriber <inside-ip>` |
| A TCP connection hangs on the first large packet | PMTUD        | check whether the pool has `tcp-mss` |
| A VPN connects and hangs on the first large file | PMTUD inside the tunnel | see [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda) |

# See also

* [NAT behavior and compatibility](/s/wiki-en/doc/nat-behavior-and-compatibility-GcSwkjjgUa) — the overview
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the `tcp-mss` field
