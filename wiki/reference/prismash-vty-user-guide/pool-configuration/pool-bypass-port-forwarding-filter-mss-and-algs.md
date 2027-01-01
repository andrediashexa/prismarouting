# Pool: bypass, port forwarding, filter, MSS and ALGs

This page gathers the settings that change how traffic passes through the pool: what is not translated, the ports opened inward, who can reach a subscriber, the size of TCP segments and the protocols that need help (ALGs). They are all applied **in place**: changing them drops nobody.

# Example

```
prisma# [edit nat / cgnat / pool residencial] bypass destination 198.51.100.0/24
prisma# [edit nat / cgnat / pool residencial] tcp-mss auto
prisma# [edit nat / cgnat / pool residencial] alg ftp on
```


1. Traffic to `198.51.100.0/24` goes out untranslated.
2. The MSS of TCP handshakes is adjusted automatically from the MTUs.
3. The FTP ALG stays on (it already ships on; the line just puts that in writing).

# Bypass — what is not translated

| Command | Argument | Effect |
|---------|----------|--------|
| `bypass source <prefix>` | `<A.B.C.D/M>` | source that needs to keep its own address |
| `bypass destination <prefix>` | `<A.B.C.D/M>` | destination that needs to see the real source |

Bypassed traffic leaves **untranslated and without allocating anything**.

# Port forwarding

```
forward tcp <public-port> to <private-ip> <private-port>
forward udp <public-port> to <private-ip> <private-port>
```

Pins an inbound port to a subscriber: someone on the internet reaches that host through the public port. **The public address is the subscriber's own** — not a spare IP from the pool.

# NAT behavior: who can reach an open mapping

| Command | Effect |
|---------|--------|
| `filter endpoint-independent` | anyone can reach an open mapping (*full cone*) — **default** |
| `filter address-dependent` | only the remote the subscriber contacted (*restricted cone*) |

This matches REQ-8 of RFC 4787.

# MSS clamping

The **MSS** is the maximum size of data in a TCP segment. **MSS clamping** is the box lowering that value at the start of the connection so that segments fit the path.

```
tcp-mss <536-9000>
tcp-mss auto
```

| Command | Effect |
|---------|--------|
| `tcp-mss <536-9000>` | lowers the handshakes' MSS to that value |
| `tcp-mss auto` | derives the value from the MTUs of the interfaces with `cgnat inside` or `cgnat outside`: the smallest of them minus 40 (with the interfaces at the box default, 1500, that gives 1460) |
| `no tcp-mss` | turns it off |

* With `auto`, while no interface is in CGNAT, it has nothing to derive from and lowers nothing.
* Below 536 (the MSS every IPv4 host accepts) the value is useless, and above 9000 it describes no path at all: both are refused.

The failure mode this fixes: without clamping, the peer discards the segment and the connection hangs — silently, with a counter claiming everything was applied.

# ALGs

An **ALG** (*Application Layer Gateway*) helps protocols that carry an address inside the packet content — or, in the case of `esp`, that have no port at all for CGNAT to use. Without the ALG, they announce the private address to the other side and the data connection never gets established.

```
alg ftp  <on|off>
alg rtsp <on|off>
alg pptp <on|off>
alg esp  <on|off>
alg sip  <on|off>
```

| ALG | What it rewrites |
|-----|------------------|
| `ftp` | PORT/EPRT and the 227/229 replies |
| `rtsp` | the `client_port` of the Transport header |
| `pptp` | the control channel and the GRE data channel |
| `esp` | nothing in the payload: it ties the IPsec tunnel to the remote gateway |
| `sip` | `Via`, `Contact` and the SDP of SIP over UDP, and opens the RTP/RTCP pair |

All five ship **on**. `alg <name> off` is the exception written in the pool. `no alg <name>` returns the ALG to the device default, instead of pinning it to a value.

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the overview
* [NAT64 pool: IPv6-only subscribers](/s/wiki-en/doc/nat64-pool-ipv6-only-subscribers-JQgxotuV7L) — what changes in a NAT64 pool
