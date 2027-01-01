# Protocols and ALGs

This page tells you which protocols cross this CGNAT on their own, which need an ALG and which are **not supported**. It is for whoever is diagnosing "it works on the LAN, but not over the internet".


:::info
**In short:** five ALGs come ready and **on** in every IPv4 pool: `ftp`, `rtsp`, `pptp`, `esp` and `sip` (SIP over UDP only). You only touch them to turn off one that gets in the way. When in doubt, the ALG leaves the packet untouched instead of rewriting it wrong.

:::

# Why some protocols need help

Some protocols carry an address or port **inside the payload** (the contents of the packet). They break behind any NAT, unless the NAT rewrites the payload too. The control channel comes up, announces a private address to the other side, and the data connection never gets established.

The **ALG** (*Application-Level Gateway*) is the part of the box that understands these protocols and rewrites that announcement. Think of a translator who fixes the sender's address written inside the letter, not just on the envelope.

# What is built

There are five, which you can turn on and off per pool with `alg <name> <on|off>`. All come **on**: a pool that says nothing about ALGs has all five working.

| ALG | What it rewrites | Symptom without it |
|-----|------------------|--------------------|
| `ftp` | `PORT`/`EPRT` and the 227/229 replies | FTP works in passive mode and fails in active mode, still common in industrial and legacy equipment |
| `rtsp` | the `client_port` of the Transport header | IP cameras and some streamers: works on the LAN, black frame from outside |
| `pptp` | the control channel and the GRE data channel | VPN to an old corporate concentrator does not connect at all |
| `esp` | nothing in the payload: it only binds the tunnel to the remote gateway | several subscribers behind one public address cannot do IPsec without NAT-T |
| `sip` | `Via`, `Contact` and the SDP (`c=` and `m=`) of SIP **over UDP**, and opens the RTP/RTCP pair | VoIP registers, but nobody can call the subscriber, or the call completes with no audio |

## Turning an ALG off or back on

The command is for the opposite case: turning off one that gets in the way, or turning back on one that someone turned off.


1. Turn it off (or on, with `on`) on the pool:

   ```
   configure
    nat
     cgnat
      pool residencial
       alg sip off
       exit
      exit
     exit
    commit
   ```
2. To erase the choice and go back to the default (on), use `no alg sip` in the same place.

It is a setting **applied in place**: it does not drop sessions.

## Seeing what is in effect

To see what the **dataplane** (the part of the box that forwards packets) is actually applying, and not what the file says, pool by pool, with all five and the state of each:

```
show cgnat alg
```

# What is NOT built

| Protocol | Symptom | Status |
|----------|---------|--------|
| **SIP over TCP/TLS** | uncommon on residential CPE; TLS is untouchable by any NAT | absent, by decision |
| **TFTP** | provisioning of some CPE | absent, by decision: it will not be built |
| **Plain GRE** (without PPTP) | simple GRE tunnel, with no control channel | not translated: it has no per-flow identifier, and several subscribers behind one address could not be told apart. It is dropped with its own counter |

Deliberately **not** going to be built: H.323, MGCP, SCCP, MSRPC, NetBIOS, IRC/DCC, TFTP and DNS.

# The rule that protects traffic

A malformed or unexpected payload **leaves the packet untouched** and increments a counter. It is never rewritten when in doubt.

The reason: an ALG that rewrites a payload it misinterpreted is worse than no ALG at all, because it corrupts traffic that would merely have failed to connect.

That is why, to verify an ALG, you look at the **captured packet**, not the counter. An ALG increments its counter whether the rewrite came out right or not.

## The ALG counters

Each ALG's counters appear in `show cgnat drops`, in the part that lists everything else the CGNAT counted, only those not at zero: `SIP messages rewritten` next to `SIP message not understood, left untouched`, and the same pair for FTP, RTSP and PPTP.

* A "rewritten" counter going up says the ALG is seeing the protocol.
* A "not understood" counter going up says there is a device whose format it refuses to touch.

# Diagnosis: an application does not work behind the CGNAT

| What you see | Likely cause | What to do |
|--------------|--------------|------------|
| The protocol carries an address in the payload: FTP, RTSP, PPTP, SIP/UDP, ESP | ALG off, or a format the ALG refuses | check the ALG on the pool with `show cgnat alg` and the counters in `show cgnat drops` |
| The protocol is SIP/TCP, TFTP or plain GRE | there is no ALG for it in this product | see the "What is NOT built" table above |
| Connects and hangs midway | MSS / PMTUD  | use `tcp-mss auto` on the pool; inside a tunnel, see [PPTP, IPsec and the tunnel that hangs](/s/wiki-en/doc/pptp-ipsec-and-the-tunnel-that-hangs-on-the-first-file-mSnTTf1Vey) |
| None of the above | filtering or session | `show cgnat drops` and [NAT behavior and compatibility](/s/wiki-en/doc/nat-behavior-and-compatibility-GcSwkjjgUa) |

# The pages on this topic

| Page | What it answers |
|------|-----------------|
| [PPTP, IPsec and the tunnel that hangs on the first file](/s/wiki-en/doc/pptp-ipsec-and-the-tunnel-that-hangs-on-the-first-file-mSnTTf1Vey) | The limits of PPTP and IPsec, and PMTUD inside tunnels |
| [The SIP ALG in detail](/s/wiki-en/doc/the-sip-alg-in-detail-dtAXb6V7Jd) | What the SIP ALG rewrites, what it does not touch and why it does not handle SIP over TCP |
| [FTP on a NAT64 pool](/s/wiki-en/doc/ftp-on-a-nat64-pool-cf5Zj1uUEx) | The RFC 6384 ALG, off by default |

# See also

* [NAT behavior and compatibility](/s/wiki-en/doc/nat-behavior-and-compatibility-GcSwkjjgUa) — when the problem is filtering, not payload
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the `alg` and `tcp-mss` fields
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip) — how to turn on an ALG step by step
