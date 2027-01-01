# FTP on a NAT64 pool

This page explains the only ALG of a NAT64 pool, the FTP one, which ships off and which you turn on only where you need it.


:::info
**In short:** on a NAT64 pool (subscriber with IPv6 only, server with IPv4 only), FTP login works but every listing hangs. The NAT64 pool's `alg ftp` translates the commands between the two halves. The other four ALGs are refused on a NAT64 pool.

:::

# The problem

On a [NAT64 pool](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV) the subscriber only has IPv6 and the server only has IPv4. The IPv6 client speaks `EPSV` and `EPRT` (it has nothing else to speak), and many old IPv4 servers only understand `PASV` and `PORT`. Login works and every listing hangs.

# What the ALG translates

The `alg ftp` of a NAT64 pool is the RFC 6384 ALG, which translates between the two halves:

| The client sends | The server receives | The client gets back |
|------------------|---------------------|----------------------|
| `EPSV`           | `PASV`              | the server's `227` reply rewritten as `229`, with the port only |
| `EPRT` with its own IPv6 address | `PORT` with the public address and a port from the subscriber's block | the server's reply   |
| `EPSV ALL`, or `EPSV` with another protocol | a `NOOP`, in its place | `504` or `522`, answered by the box |
| `ALGS STATUS64`, `ENABLE64`, `DISABLE64` | a `NOOP`, in its place | `216`, with the translation state |

After an `AUTH` the server accepts, the box translates nothing more on that connection: the control channel has become TLS.

# Turning the ALG on

The ALG **ships off**, unlike the ALGs of an IPv4 pool. RFC 6384 itself recommends turning it on only where needed, because with it the `EPSV` to a server that would understand `EPSV` becomes `PASV` for nothing.

Turn it on in the NAT64 pool that serves subscribers with this problem. A NAT64 pool lives under `nat` > `nat64`, beside `cgnat`, not inside it:

```
configure
 nat
  nat64
   pool v6
    alg ftp on
    exit
   exit
  exit
 commit
```

# The other four are refused

**The other four ALGs are refused on a NAT64 pool**, permanently, each one by name in `commit check`:

* **RTSP and SIP** carry addresses in the SDP, and no RFC translates that between IPv6 and IPv4. For SIP, RFC 6157 uses ICE and relays, not a translator rewriting the body.
* **PPTP's GRE and ESP** are not protocols that stateful NAT64 carries.

IPsec crosses NAT64 as NAT-T, on UDP 4500, with no ALG at all.

# How to know it worked

The IPv6 subscriber can list directories on the old IPv4 FTP server, not just log in.

# See also

* [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda) — the overview
* [NAT64: IPv6-only subscribers in the same public space](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV)
