/*
 * bpa_wg.h - what `show bpa wireguard` decides that can go wrong quietly
 * (#627): which mapped object is VPP's WireGuard plugin, how old a timestamp
 * is, and the one line a peer is printed as.
 *
 * WHY THIS IS A HEADER. bpa_wireguard.c is the half that needs a running VPP
 * - dl_iterate_phdr over the loaded dataplane, the peer pool at an offset
 * read from vpp-dbg (bpa_wg_syms.h), the interface counters - and is excused
 * from unit tests for that. The line it prints is read by three parsers (the
 * VTY's `show tunnel`, the API's ListTunnels and the SNMP agent), so its
 * shape is fixed here, where test/test_bpa_wg.c holds it with nothing but
 * numbers: an age that read a zero timestamp as "56 years" or a negative one
 * as a huge unsigned number would be a handshake age every reader believes.
 */

#ifndef __included_bpa_wg_h__
#define __included_bpa_wg_h__

#include <stdio.h>
#include <string.h>
#include <arpa/inet.h>

/* wg_peer_t.flags, as wireguard_peer.h (VPP 26.06) numbers them. */
#define BPA_WG_FLAG_DEAD	1
#define BPA_WG_FLAG_ESTABLISHED 2

/* A peer's state in one word, off its flags. DEAD first: VPP sets it when
 * the endpoint cannot be reached and clears ESTABLISHED in the same step
 * (wg_peer_adj_stack), and a peer could only carry both in a race between
 * the two writes - dead is the one an operator has to act on. Neither is a
 * peer still trying: VPP sets ESTABLISHED only when a handshake completes
 * (wireguard_input.c), and clears it when a key fails. */
static_always_inline const char *
bpa_wg_state (u32 flags)
{
  if (flags & BPA_WG_FLAG_DEAD)
    return "dead";
  if (flags & BPA_WG_FLAG_ESTABLISHED)
    return "established";
  return "handshaking";
}

/* A wg_peer_endpoint_t's address (an ip46_address_t: 16 bytes, IPv4 in the
 * last four with the first twelve zero) and port, as the line writes it
 * into `buf` (`n` bytes): `a.b.c.d:port`, `[x:x::x]:port`, or `-` for the
 * all-zero address - a peer added with no endpoint, which VPP fills from
 * the first authenticated packet the far side sends (measured: a peer added
 * with 0.0.0.0 port 0 read 192.0.2.2:51820 after the far side's handshake).
 * The port is in host order: VPP keeps it as the API gave it. Returns
 * `buf`. */
static_always_inline char *
bpa_wg_endpoint_text (char *buf, u32 n, const u8 addr[16], u16 port)
{
  static const u8 zero[16];
  char a[INET6_ADDRSTRLEN];

  if (!memcmp (addr, zero, 16))
    snprintf (buf, n, "-");
  else if (!memcmp (addr, zero, 12))
    {
      inet_ntop (AF_INET, addr + 12, a, sizeof (a));
      snprintf (buf, n, "%s:%u", a, port);
    }
  else
    {
      inet_ntop (AF_INET6, addr, a, sizeof (a));
      snprintf (buf, n, "[%s]:%u", a, port);
    }
  return buf;
}

/* The age, in seconds, of a VPP timestamp `then` at `now` (both
 * vlib_time_now() seconds), or -1 for "never". VPP leaves a time it never
 * set at 0 - wg_peer_init() zeroes the peer, and session_derived is written
 * only when a handshake completes - and vlib time starts near 0 at boot, so
 * 0 is never a moment that happened. A `then` later than `now` is a worker's
 * clock a hair ahead of the main thread's (VPP keeps each thread's time with
 * an offset to the main one, not identical to it) and reads as 0, not as a
 * negative age. */
static_always_inline f64
bpa_wg_age (f64 now, f64 then)
{
  if (then == 0)
    return -1;
  if (then > now)
    return 0;
  return now - then;
}

/* `age` (bpa_wg_age) as the screen writes it into `buf` (`n` bytes): whole
 * seconds, floored, or "never". Returns `buf`. */
static_always_inline char *
bpa_wg_age_text (char *buf, u32 n, f64 age)
{
  if (age < 0)
    snprintf (buf, n, "never");
  else
    snprintf (buf, n, "%llu", (unsigned long long) age);
  return buf;
}

/* Is the mapped object named `path` (dl_phdr_info.dlpi_name) VPP's
 * WireGuard plugin? By the file's name, at the end of the path: VPP loads
 * plugins by absolute path from its plugin directories. */
static_always_inline int
bpa_wg_is_plugin (const char *path)
{
  static const char want[] = "/wireguard_plugin.so";
  size_t n = path ? strlen (path) : 0, w = sizeof (want) - 1;

  return n >= w && !strcmp (path + n - w, want);
}

/* One peer, the line `show bpa wireguard` prints, into `buf` (`n` bytes).
 * Its state from `flags` (bpa_wg_state), `endpoint` as bpa_wg_endpoint_text
 * wrote it, ages as bpa_wg_age gives them. Returns what snprintf returns.
 *
 * THE SHAPE IS A CONTRACT: keyword then value, single spaces, one line, so
 * each reader splits on whitespace and takes pairs. A field added goes on
 * the end. */
static_always_inline int
bpa_wg_line (char *buf, u32 n, u32 index, const char *ifname, u32 flags,
	     const char *endpoint, f64 handshake, f64 received, f64 sent,
	     u32 keepalive, u64 rx_bytes, u64 tx_bytes, u64 rx_packets,
	     u64 tx_packets)
{
  char h[24], r[24], s[24];

  return snprintf (buf, n,
		   "peer %u interface %s state %s endpoint %s handshake %s "
		   "received %s sent %s keepalive %u rx-bytes %llu tx-bytes "
		   "%llu rx-packets %llu tx-packets %llu",
		   index, ifname, bpa_wg_state (flags), endpoint,
		   bpa_wg_age_text (h, sizeof (h), handshake),
		   bpa_wg_age_text (r, sizeof (r), received),
		   bpa_wg_age_text (s, sizeof (s), sent), keepalive,
		   (unsigned long long) rx_bytes, (unsigned long long) tx_bytes,
		   (unsigned long long) rx_packets,
		   (unsigned long long) tx_packets);
}

#endif /* __included_bpa_wg_h__ */
