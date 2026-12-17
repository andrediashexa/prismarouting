/*
 * fuzz_l4.c - libFuzzer over what the translation nodes read out of a packet
 * (#676, experiment 0 of #675): bpa_l4_read() and bpa_l4_reass() (bpa_l4_wire.h),
 * then, on what they return, the MSS clamp and the TCP and UDP payload bounds.
 *
 * WHAT IS MODELLED, AND WHY. In the box these run only on packets VPP's
 * ip4-input has already accepted: version 4, a header of at least 20 bytes,
 * and an IP total length that is not longer than the buffer. The harness
 * holds every input to the same, because a crash on a packet ip4-input drops
 * is a crash no box can have. The first byte of the input is not packet: it
 * says whether VPP flagged the packet a non-first fragment, and which side's
 * port is wanted.
 *
 * WHAT IS NOT. The node functions themselves (VLIB_NODE_FN) are not compiled
 * here: they need VPP. #672 lived there, in a caller that read tcp->flags
 * through the null l4h bpa_l4_reass() returns, so this harness cannot reach
 * #672 and is not meant to; experiment 0b drives the real node.
 */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include "bpa_tcp_shim.h"
#include "../../src/plugins/bpa/bpa_l4_wire.h"
#include "../../src/plugins/bpa/bpa_mss.h"

/* bpa.h's bpa_proto_of(), which needs VPP to include: the same mapping. */
static int
proto_of (u8 p)
{
  switch (p)
    {
    case IP_PROTOCOL_TCP: return BPA_PROTO_TCP;
    case IP_PROTOCOL_UDP: return BPA_PROTO_UDP;
    case IP_PROTOCOL_ICMP: return BPA_PROTO_ICMP;
    case IP_PROTOCOL_GRE: return BPA_PROTO_GRE;
    case IP_PROTOCOL_IPSEC_ESP: return BPA_PROTO_ESP;
    }
  return -1;
}

/* A payload bound a parser returned must lie inside the packet: these only
 * compute pointers, so a wrong bound is not a read ASan could see here, and
 * the harness checks it itself. */
#define INSIDE(pl, n, end) \
  do { if ((pl) + (n) > (end)) __builtin_trap (); } while (0)

int
LLVMFuzzerTestOneInput (const uint8_t *data, size_t size)
{
  static u8 *heap;
  vlib_buffer_t b;
  ip4_header_t *ip;
  u8 ctl, *pkt, *end, *pl;
  u32 hlen, ip_len, pl_len;
  u16 port = 0;
  void *l4h = 0;
  int proto;

  /* VPP's default buffer holds 2048 bytes of data; a packet in one buffer
   * is at most that, which is what the shim's buffer carries too. */
  if (size < 1 + 20 || size > 1 + 2048)
    return 0;
  ctl = data[0];
  /* An allocation of exactly the packet, so ASan sees a read one byte past
   * the end of the buffer as the overflow it would be. */
  heap = malloc (size - 1);
  memcpy (heap, data + 1, size - 1);
  pkt = heap;
  ip = (ip4_header_t *) pkt;
  hlen = ip4_header_bytes (ip);
  ip_len = clib_net_to_host_u16 (ip->length);
  if ((ip->ip_version_and_header_length >> 4) != 4 || hlen < 20
      || hlen > size - 1 || ip_len < hlen || ip_len > size - 1)
    goto out;

  memset (&b, 0, sizeof (b));
  memcpy (b.data, pkt, size - 1);
  b.current_data = 0;
  b.current_length = (u16) (size - 1);
  end = pkt + (size - 1);
  proto = proto_of (ip->protocol);
  if (proto < 0)
    goto out;

  if ((ctl & 1) && proto != BPA_PROTO_ESP)
    {
      if (bpa_l4_reass ((u8) proto, ctl & 2, 0x3930, 0x5000, &port, &l4h))
	goto out;
    }
  else if (bpa_l4_read (ip, end, (u8) proto, ctl & 2, &port, &l4h))
    goto out;

  /* What the nodes do next, behind the guard #672 added. */
  if (proto == BPA_PROTO_TCP && l4h)
    {
      tcp_header_t *tcp = l4h;
      bpa_tcp_mss_clamp (tcp, end, 1360);
      /* the payload bounds are taken on the buffer's own copy */
      ip4_header_t *bip = vlib_buffer_get_current (&b);
      u8 *bend = (u8 *) bip + b.current_length;
      if (!bpa_tcp_payload (&b, bip, (tcp_header_t *) ((u8 *) bip + hlen),
			    &pl, &pl_len))
	INSIDE (pl, pl_len, bend);
    }
  if (proto == BPA_PROTO_UDP && l4h)
    {
      ip4_header_t *bip = vlib_buffer_get_current (&b);
      u8 *bend = (u8 *) bip + b.current_length;
      if (!bpa_alg_udp_payload (&b, bip, (udp_header_t *) ((u8 *) bip + hlen),
				&pl, &pl_len))
	INSIDE (pl, pl_len, bend);
    }
out:
  free (heap);
  return 0;
}
