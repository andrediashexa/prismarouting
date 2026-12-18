/*
 * bpa_capture.h - the pure part of the per-subscriber capture (#706): the
 * filter that decides whether a packet is the subscriber's and in which
 * direction, and the ring a worker fills with the first bytes of those
 * packets for the control plane to drain.
 *
 * Pure so it is tested without VPP (test/test_bpa_capture.c): the node that
 * calls it only reads the packet and hands the fields over.
 *
 * A capture is of ONE subscriber, or of a handful: the filter holds at most
 * BPA_CAP_MAX_ADDR inside addresses and refuses a request that names none. There
 * is no "match everything" here, by design: the operator's tool captures a
 * customer, not the box.
 *
 * WHAT IS KEPT. The first `snaplen` bytes of the packet, never more than
 * BPA_CAP_MAX_SNAP (256): the headers and the first bytes of the payload, which
 * tell a protocol apart. The rest of the payload is the subscriber's content
 * and is not kept.
 */
#ifndef __included_bpa_capture_h__
#define __included_bpa_capture_h__

#ifdef BPA_STANDALONE
#include "bpa_shim.h"
#else
#include <vlib/vlib.h>
#endif

#define BPA_CAP_MAX_ADDR 16
#define BPA_CAP_MAX_SNAP 256
#define BPA_CAP_MIN_SNAP 64
#define BPA_CAP_DEF_SNAP 96

/* Which side of the subscriber the packet is on. */
#define BPA_CAP_NONE 0
#define BPA_CAP_UP 1   /* the subscriber is the source: before the CGNAT */
#define BPA_CAP_DOWN 2 /* the subscriber is the destination: after it */

typedef struct
{
  u32 addr[BPA_CAP_MAX_ADDR]; /* inside addresses, network order */
  u32 n_addr;
  u8 proto;  /* 0 = any */
  u16 port;  /* 0 = any; matches the subscriber's side of the flow */
} bpa_cap_filter_t;

/*
 * 0 when the filter is usable, else the reason as a negative number: no
 * address (-1), too many (-2), a zero address (-3).
 */
static_always_inline int
bpa_cap_filter_check (const bpa_cap_filter_t *f)
{
  u32 i;

  if (f->n_addr == 0)
    return -1;
  if (f->n_addr > BPA_CAP_MAX_ADDR)
    return -2;
  for (i = 0; i < f->n_addr; i++)
    if (f->addr[i] == 0)
      return -3;
  return 0;
}

/*
 * Is this packet one of the subscriber's, and which way. `sport`/`dport` are
 * host order and 0 for a protocol without ports. Upload wins when both
 * addresses are the subscriber's (a hairpin between two filtered addresses):
 * the packet is one packet and is kept once.
 */
static_always_inline int
bpa_cap_match (const bpa_cap_filter_t *f, u32 src, u32 dst, u8 proto,
	       u16 sport, u16 dport)
{
  u32 i;
  int dir = BPA_CAP_NONE;

  if (f->proto && f->proto != proto)
    return BPA_CAP_NONE;
  for (i = 0; i < f->n_addr; i++)
    {
      if (f->addr[i] == src)
	{
	  dir = BPA_CAP_UP;
	  break;
	}
      if (f->addr[i] == dst)
	dir = BPA_CAP_DOWN;
    }
  if (dir == BPA_CAP_NONE)
    return BPA_CAP_NONE;
  if (f->port && (dir == BPA_CAP_UP ? sport : dport) != f->port)
    return BPA_CAP_NONE;
  return dir;
}

/*
 * Where the IPv4 header is in what the OUTPUT arc hands over. On the output
 * arc of an interface with a rewrite the buffer starts at the link header the
 * rewrite has just written - Ethernet, or Ethernet with one VLAN tag, as the
 * first production box's VLAN sub-interfaces have - and on a midchain (PPPoE) it
 * starts at the IP header. Found by the ethertype and never by the first byte:
 * a destination MAC can begin with 0x4. -1 when it is none of those.
 */
static_always_inline int
bpa_cap_ip_offset (const u8 *p, u32 len)
{
  if (len >= 34 && p[12] == 0x08 && p[13] == 0x00 && (p[14] >> 4) == 4)
    return 14;
  if (len >= 38 && (p[12] == 0x81 || p[12] == 0x88) &&
      (p[12] == 0x81 ? p[13] == 0x00 : p[13] == 0xa8) && p[16] == 0x08 &&
      p[17] == 0x00 && (p[18] >> 4) == 4)
    return 18;
  if (len >= 20 && (p[0] >> 4) == 4)
    return 0;
  return -1;
}

/* ------------------------------------------------------------------ */
/* the ring                                                            */

/* What precedes the bytes of a packet in a slot. */
typedef struct
{
  u64 ts_ns;   /* when, nanoseconds from the clock the caller passes */
  u16 orig_len; /* the packet's length as it was on the wire */
  u16 cap_len;  /* bytes kept, at most the ring's snaplen */
  u8 dir;       /* BPA_CAP_UP or BPA_CAP_DOWN */
  u8 pad[3];
} bpa_cap_rec_t;

/*
 * One writer (a worker) and one reader (the control plane), as in
 * bpa_log_ring.h: `head` is written by the writer and `tail` by the reader,
 * both free-running, and the slot is `index % n_slots`. A full ring DROPS the
 * packet and counts it: the capture says how many it lost, and the datapath
 * never waits.
 */
typedef struct
{
  u32 n_slots;
  u32 slot_size; /* sizeof (bpa_cap_rec_t) + snaplen, 8-aligned */
  u16 snaplen;
  u32 head;
  u32 tail;
  u64 dropped;
  u8 *mem; /* n_slots * slot_size, caller-owned */
} bpa_cap_ring_t;

static_always_inline u32
bpa_cap_slot_size (u16 snaplen)
{
  u32 s = (u32) sizeof (bpa_cap_rec_t) + snaplen;

  return (s + 7u) & ~7u;
}

/* A snaplen the API asked for, clamped into what is allowed. */
static_always_inline u16
bpa_cap_clamp_snap (u32 want)
{
  if (want == 0)
    return BPA_CAP_DEF_SNAP;
  if (want < BPA_CAP_MIN_SNAP)
    return BPA_CAP_MIN_SNAP;
  if (want > BPA_CAP_MAX_SNAP)
    return BPA_CAP_MAX_SNAP;
  return (u16) want;
}

static_always_inline void
bpa_cap_ring_init (bpa_cap_ring_t *r, u32 n_slots, u16 snaplen, u8 *mem)
{
  r->n_slots = n_slots;
  r->snaplen = bpa_cap_clamp_snap (snaplen);
  r->slot_size = bpa_cap_slot_size (r->snaplen);
  r->head = r->tail = 0;
  r->dropped = 0;
  r->mem = mem;
}

/* Writer. 1 when kept, 0 when the ring was full (and counted). */
static_always_inline int
bpa_cap_ring_put (bpa_cap_ring_t *r, u64 ts_ns, u8 dir, const u8 *pkt,
		  u16 orig_len)
{
  bpa_cap_rec_t *rec;
  u16 n;

  if (r->head - r->tail >= r->n_slots)
    {
      r->dropped++;
      return 0;
    }
  rec = (bpa_cap_rec_t *) (r->mem + (u64) (r->head % r->n_slots) * r->slot_size);
  n = orig_len < r->snaplen ? orig_len : r->snaplen;
  rec->ts_ns = ts_ns;
  rec->orig_len = orig_len;
  rec->cap_len = n;
  rec->dir = dir;
  rec->pad[0] = rec->pad[1] = rec->pad[2] = 0;
  __builtin_memcpy ((u8 *) (rec + 1), pkt, n);
  __atomic_store_n (&r->head, r->head + 1, __ATOMIC_RELEASE);
  return 1;
}

/* Reader. The record at the tail, or 0 when empty; bpa_cap_ring_pop moves on. */
static_always_inline const bpa_cap_rec_t *
bpa_cap_ring_peek (const bpa_cap_ring_t *r)
{
  if (__atomic_load_n (&r->head, __ATOMIC_ACQUIRE) == r->tail)
    return 0;
  return (const bpa_cap_rec_t *) (r->mem
				  + (u64) (r->tail % r->n_slots) * r->slot_size);
}

static_always_inline void
bpa_cap_ring_pop (bpa_cap_ring_t *r)
{
  __atomic_store_n (&r->tail, r->tail + 1, __ATOMIC_RELEASE);
}

#endif /* __included_bpa_capture_h__ */
