# PPTP, IPsec and the tunnel that hangs on the first file

This page explains how Prisma handles PPTP and IPsec VPNs, where the limits are, and their most misleading symptom: the tunnel that connects and hangs on the first large file.


:::info
**In short:** PPTP uses the Call ID in place of the port; incoming calls and fragmented GRE are not handled. The tunnel that hangs on a large file is **broken PMTUD**; the box delivers the ICMP notice, as long as the tunnel came up through it.

:::

# PPTP: the Call ID plays the role of the port

PPTP carries data in **GRE**, a tunnel protocol that has no ports. That is why the **Call ID** (the number that identifies the call) has to play the role the port would.


:::info
The rewrite changes no size, no sequence number moves, and each message is checked by a 32-bit *magic cookie* and by its own length field before a single byte is touched.

:::

Two PPTP limits worth knowing:

* **Incoming calls are not handled.** A subscriber who receives calls, as a concentrator, has no mapping until the call arrives, and it never arrives.
* **Fragmented GRE is dropped**, because the fragment does not carry the fields that identify the call.

# The tunnel that connects and hangs on the first file

This symptom is worth knowing because it does not look like a CGNAT problem. The subscriber will describe it in a way that sends the diagnosis to the wrong side:

> "The VPN connects fine, I browse the intranet, but when I open a big file it hangs."

What is happening is **broken PMTUD**. When a router on the path cannot carry a large packet, it sends back an ICMP *fragmentation needed* saying the size that would fit.

For plain TCP there is a second safety net: the *MSS clamp*, which you turn on with `tcp-mss` on the pool. Inside a tunnel **there is no MSS to adjust**: the ICMP is the only warning the subscriber gets. If it is lost, small packets go through, large packets vanish, and nothing anywhere complains.

The box delivers that ICMP back to the subscriber, for both PPTP and IPsec. It also rewrites the packet quoted inside it, which is the half that matters: it is from that quoted packet that the subscriber's machine recognizes which connection the warning is about.

## What this requires from you

The tunnel must have been established **through this box**. The warning is bound to the PPTP call at the moment the server accepts it, and disappears when the call is disconnected.

A tunnel that came up before the box entered the path does not have that binding until it reconnects. In practice: after you put the box in the path, ask the subscriber to reconnect the VPN.

## An honest limit, only for IPsec

Two subscribers behind the **same public address**, with IPsec tunnels to the **same gateway**, cannot be told apart: no field on the wire separates them. The first one gets the binding; the second does not.

For PPTP this does not happen, because the Call ID the server hands out separates the two calls. Whoever falls into this IPsec case is served by **NAT-T** (IPsec inside UDP), which is what a modern CPE does on its own.

# Symptom, cause and what to do

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| A PPTP VPN does not connect at all | `pptp` ALG off | check `show cgnat alg` |
| The subscriber does not receive PPTP calls from outside | incoming calls are not handled | product limit |
| The VPN connects and hangs on a large file | PMTUD inside the tunnel, tunnel older than the box | ask the subscriber to reconnect the tunnel |
| A second subscriber on the same public address cannot bring up IPsec with the same gateway | IPsec limit without NAT-T | use NAT-T on the CPE |

# See also

* [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda) — the overview
* [Fragments and ICMP errors](/s/wiki-en/doc/fragments-and-icmp-errors-XuMcSKCOre) — PMTUD outside tunnels
