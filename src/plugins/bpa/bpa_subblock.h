/*
 * bpa_subblock.h - one port block a subscriber holds, and what is read off
 * the list of them (#472).
 *
 * Out of bpa_session.h, which only VPP compiles, so the arithmetic over a
 * subscriber's blocks has a unit test: test/test_bpa_subblock.c.
 */
#ifndef __included_bpa_subblock_h__
#define __included_bpa_subblock_h__

#include "bpa_pool.h"
#include "bpa_ports.h"
#ifdef BPA_STANDALONE
#include "bpa_vec_shim.h"
#endif

/*
 * A block's maps of ports in use, one for each protocol that has ports of its
 * own (#752): the public port a TCP session took is free for a UDP one, so a
 * block of 512 is 512 of each. What keeps the two apart on the wire is the key
 * of the out2in table, which has always carried the protocol; the one map
 * there was before was the only thing that did not. ICMP identifiers and the
 * Call IDs of PPTP share the third.
 */
#define BPA_MAP_TCP   0
#define BPA_MAP_UDP   1
#define BPA_MAP_OTHER 2
#define BPA_N_MAPS    3

/* `proto` is a bpa_proto_t, NOT the number in the IP header: written against 6
 * and 17 at first, this sent every protocol to the third map, one map for all
 * again, and nine labs of the NAT passed (lab/ports-per-protocol.sh did not). */
static_always_inline u32
bpa_map_of (u8 proto)
{
  return proto == BPA_PROTO_TCP	  ? BPA_MAP_TCP
	 : proto == BPA_PROTO_UDP ? BPA_MAP_UDP
				  : BPA_MAP_OTHER;
}

/*
 * One port block held by a subscriber, with its bitmaps.
 *
 * A subscriber usually holds exactly one. It gets a second when the first
 * fills, the per-subscriber cap allows it, and the pool has a block to give:
 * off the free list in dynamic mode, out of the reserve in deterministic mode.
 * A deterministic pool with NO reserve has none to give, because the formula
 * already assigns every mapped block to somebody (issue #39).
 */
typedef struct
{
  bpa_block_t blk;   /* public address and port range */
  bpa_portmap_t map[BPA_N_MAPS];
} bpa_subblock_t;

/* The words of storage bpa_subblock_init() wants for a block of `n_ports`. */
static_always_inline u32
bpa_subblock_words (u32 n_ports)
{
  return BPA_N_MAPS * ((n_ports + 63) / 64);
}

/* Every map of a block empty, over one allocation: map[0].bits is what is
 * given back to free it. */
static_always_inline void
bpa_subblock_init (bpa_subblock_t *sb, u16 n_ports, u64 *storage)
{
  u32 m;

  for (m = 0; m < BPA_N_MAPS; m++)
    bpa_portmap_init (&sb->map[m], n_ports,
		      storage + m * (((u32) n_ports + 63) / 64));
}

/*
 * How full a subscriber's blocks are, across all of them: the ports in use of
 * each map, and the ports held, which is the same number for every map.
 *
 * Summed from the port bitmaps, which the allocator maintains anyway, so
 * nothing new is counted per packet and the session table is never walked.
 */
static_always_inline void
bpa_subblocks_usage_each (const bpa_subblock_t *blocks, u32 *used, u32 *total)
{
  const bpa_subblock_t *sb;
  u32 m;

  *total = 0;
  for (m = 0; m < BPA_N_MAPS; m++)
    used[m] = 0;
  vec_foreach (sb, blocks)
    {
      *total += sb->map[0].n_ports;
      for (m = 0; m < BPA_N_MAPS; m++)
	used[m] += sb->map[m].n_ports - sb->map[m].n_free;
    }
}

/*
 * The one figure for "how full": the ports in use of the FULLEST map. Not the
 * sum, which would call a subscriber with 300 of TCP and 300 of UDP past its
 * 512 ports, nor the average, which would call one with every UDP port taken
 * half empty while it is losing traffic.
 */
static_always_inline void
bpa_subblocks_usage (const bpa_subblock_t *blocks, u32 *used, u32 *total)
{
  u32 each[BPA_N_MAPS], m;

  bpa_subblocks_usage_each (blocks, each, total);
  *used = 0;
  for (m = 0; m < BPA_N_MAPS; m++)
    if (each[m] > *used)
      *used = each[m];
}

/*
 * A port for a new session, from the blocks the subscriber already holds,
 * oldest first: the offset, with `*blk_idx` naming its block, or -1 when
 * every block is full FOR THIS PROTOCOL (`map`, from bpa_map_of) - the caller
 * then decides whether another block can be had. Port preservation only applies to the block whose range contains the
 * original port, which is normally the first; elsewhere any free port will
 * do.
 */
static_always_inline int
bpa_subblocks_alloc (bpa_subblock_t *blocks, u32 map, u16 port_priv,
		     u32 *blk_idx)
{
  u32 i;

  for (i = 0; i < vec_len (blocks); i++)
    {
      bpa_subblock_t *sb = &blocks[i];
      int preferred = -1, off;

      if (port_priv >= sb->blk.port_lo && port_priv <= sb->blk.port_hi)
	preferred = port_priv - sb->blk.port_lo;
      off = bpa_portmap_alloc (&sb->map[map], preferred);
      if (off >= 0)
	{
	  *blk_idx = i;
	  return off;
	}
    }
  return -1;
}

/*
 * The fill alarm's next state, from how full the subscriber is (`pct`) and
 * the pool's threshold: returns 1 exactly when this allocation CROSSED it and
 * a line is to be logged. Ten points of hysteresis on the way down, so a
 * subscriber sitting on the threshold does not produce a line every time a
 * port is freed and taken. Evaluated where a port is taken and nowhere else:
 * utilisation only rises there.
 */
static_always_inline int
bpa_alarm_step (u8 *alarmed, u32 pct, u32 threshold)
{
  if (!*alarmed && pct >= threshold)
    {
      *alarmed = 1;
      return 1;
    }
  if (*alarmed && pct + 10 < threshold)
    *alarmed = 0;
  return 0;
}

#endif /* __included_bpa_subblock_h__ */
