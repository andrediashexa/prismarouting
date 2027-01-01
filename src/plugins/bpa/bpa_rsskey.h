/*
 * bpa_rsskey.h - the hash key that makes a card deliver each packet to the
 * worker that owns its subscriber (#29).
 *
 * A card spreads packets over its receive queues with the Toeplitz hash of
 * the addresses and ports. By the driver's own key a packet lands on its
 * owner one time in n, and the handoff nodes carry the rest to another core:
 * measured 87% of them with 8 workers, 86% with 7 on the first production
 * box. The owner is `sub_idx % n`, which with n a power of two is the low
 * bits of an address in BOTH directions:
 *
 *   in2out  the low bits of the inside address
 *   out2in  the low bits of the PUBLIC address. An interleaved pool numbers
 *           a block `blk * outside.count + pub_idx`, so with outside.count a
 *           multiple of n the public address alone says the owner.
 *
 * And the low bits of the hash can be made exactly those. Bit b of the hash
 * is the XOR, over the input bits i that are 1, of key bit i + 31 - b. ONE
 * key bit at i + 31, where i is the input bit `bits - 1` places above the
 * address' lowest, leaves in the low `bits` bits of the hash the low `bits`
 * bits of that address, in reverse order, and nothing of the rest.
 *
 * Measured on a ConnectX-3, 8 workers and 8 queues, 118 million packets:
 * every one arrived on its owner, in both directions.
 *
 * THE HANDOFF STAYS. It is what makes the translation correct; this only
 * makes it find nothing to do. Borrowed blocks still take it.
 *
 * IPv6 HAS THE KEY BITS FROM 127 ON TO ITSELF. IPv4's twelve bytes never
 * reach them, and with zeros there a whole provider's IPv6 - where the bits
 * that land on the one set are the same for every subscriber - would arrive
 * on one queue.
 *
 * Plain functions of their arguments; test/test_bpa_rsskey.c computes the
 * hash a card does and holds them to it.
 */
#ifndef __included_bpa_rsskey_h__
#define __included_bpa_rsskey_h__

#include "bpa_pool.h"

#define BPA_RSS_KEY_MAX 64
/* IPv4: source, destination, two ports. */
#define BPA_RSS_IP4_BITS 96
/* The first key bit no IPv4 packet reaches. */
#define BPA_RSS_IP6_FIRST (BPA_RSS_IP4_BITS + 31)

/* log2 of the worker count when each of `n_queues` queues can belong to one
 * of `n_workers`, and 0 when they cannot. */
static_always_inline u32
bpa_rss_bits (u32 n_workers, u32 n_queues)
{
  u32 b = 0;

  if (n_workers < 2 || n_workers != n_queues || (n_workers & (n_workers - 1)))
    return 0;
  while ((1u << b) < n_workers)
    b++;
  return b;
}

/* The key for a port: by the source address, or by the destination's. */
static_always_inline void
bpa_rss_key (u8 *key, u32 len, u32 bits, int by_dst)
{
  /* Any bytes with no pattern do here; these are the key the DPDK driver of
   * the ConnectX-3 ships. */
  static const u8 noise[40] = {
    0x2c, 0xc6, 0x81, 0xd1, 0x5b, 0xdb, 0xf4, 0xf7, 0xfc, 0xa2,
    0x83, 0x19, 0xdb, 0x1a, 0x3e, 0x94, 0x6b, 0x9e, 0x38, 0xd9,
    0x2c, 0x9c, 0x03, 0xd1, 0xad, 0x99, 0x44, 0xa7, 0xd9, 0x56,
    0x3d, 0x59, 0x06, 0x3c, 0x25, 0xf3, 0xfc, 0x1f, 0xdc, 0x2a,
  };
  u32 i, set = (by_dst ? 63 : 31) - (bits - 1) + 31;

  for (i = 0; i < len; i++)
    key[i] = bits ? 0 : noise[i % 40];
  if (!bits)
    return; /* the driver's own spreading */
  key[set / 8] |= 0x80 >> (set % 8);
  for (i = BPA_RSS_IP6_FIRST; i < len * 8; i++)
    key[i / 8] |= noise[(i / 8) % 40] & (0x80 >> (i % 8));
}

/* The low bits of the address that arrive on queue q: q's bits reversed. */
static_always_inline u32
bpa_rss_low_bits_of (u32 q, u32 bits)
{
  u32 r = 0, b;

  for (b = 0; b < bits; b++)
    r |= ((q >> b) & 1) << (bits - 1 - b);
  return r;
}

/*
 * What to add to an address' low bits to have its index in the set, modulo n
 * (a power of two). Starts at *phase, or anywhere when that is ~0, and is the
 * same for every range or the answer is 1: then no key can serve them all.
 */
static_always_inline int
bpa_rss_phase (const bpa_addr_set_t *s, u32 n, u32 *phase)
{
  u32 i;

  for (i = 0; i < s->n_ranges; i++)
    {
      u32 p = (s->ranges[i].first_idx - s->ranges[i].base) & (n - 1);

      if (*phase == ~0u)
	*phase = p;
      if (*phase != p)
	return 1;
    }
  return 0;
}

/* Why a pool's public side cannot be spread by address, 0 when it can. */
static_always_inline const char *
bpa_rss_pool_refusal (const bpa_pool_t *p, u32 n)
{
  if (p->policy != BPA_POLICY_INTERLEAVED)
    return "its blocks are not interleaved over the public addresses";
  if (p->outside.count & (n - 1))
    return "its public addresses are not a multiple of the workers";
  return 0;
}

#endif /* __included_bpa_rsskey_h__ */
