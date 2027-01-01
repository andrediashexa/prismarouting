/*
 * test_bpa_rsskey.c - the key that makes a card deliver to the owner worker
 * (bpa_rsskey.h, #29), held against the Toeplitz hash itself and against the
 * pool's own arithmetic.
 *
 * Mutations shown red: the key bit one place off; the queue's bits not
 * reversed; the IPv6 half left at zero; the phase ignored.
 */
#include <stdio.h>
#include <string.h>
#include "bpa_shim.h"
#include "../src/plugins/bpa/bpa_rsskey.h"

static int failures = 0;
static unsigned checks = 0;

#define CHECK(cond, ...)                                                      \
  do                                                                          \
    {                                                                         \
      checks++;                                                               \
      if (!(cond))                                                            \
	{                                                                     \
	  printf ("  FAIL: ");                                               \
	  printf (__VA_ARGS__);                                               \
	  printf ("\n");                                                      \
	  failures++;                                                         \
	}                                                                     \
    }                                                                         \
  while (0)

/* The hash as the card computes it. */
static u32
toeplitz (const u8 *key, const u8 *in, u32 n_bytes)
{
  u32 h = 0, i, b;

  for (i = 0; i < n_bytes * 8; i++)
    if (in[i / 8] & (0x80 >> (i % 8)))
      for (b = 0; b < 32; b++)
	{
	  u32 k = i + b;
	  if (key[k / 8] & (0x80 >> (k % 8)))
	    h ^= 0x80000000u >> b;
	}
  return h;
}

static u64 seed = 88172645463325252ull;
static u32
rnd (void)
{
  seed ^= seed << 13;
  seed ^= seed >> 7;
  seed ^= seed << 17;
  return (u32) (seed >> 16);
}

static void
put32 (u8 *p, u32 v)
{
  p[0] = v >> 24, p[1] = v >> 16, p[2] = v >> 8, p[3] = v;
}

static u32
hash4 (const u8 *key, u32 src, u32 dst, u32 ports)
{
  u8 in[12];

  put32 (in, src), put32 (in + 4, dst), put32 (in + 8, ports);
  return toeplitz (key, in, 12);
}

int
main (void)
{
  u8 key[BPA_RSS_KEY_MAX];
  u32 bits, t, q, len;

  /* The hash above is the real one: Microsoft's first verification vector. */
  {
    static const u8 ms[40] = {
      0x6d, 0x5a, 0x56, 0xda, 0x25, 0x5b, 0x0e, 0xc2, 0x41, 0x67,
      0x25, 0x3d, 0x43, 0xa3, 0x8f, 0xb0, 0xd0, 0xca, 0x2b, 0xcb,
      0xae, 0x7b, 0x30, 0xb4, 0x77, 0xcb, 0x2d, 0xa3, 0x80, 0x30,
      0xf2, 0x0c, 0x6a, 0x42, 0xb7, 0x3b, 0xbe, 0xac, 0x01, 0xfa,
    };
    u32 h = hash4 (ms, 0x420995bb, 0xa18e6450, (2794u << 16) | 1766);
    CHECK (h == 0x51ccc178, "the test's own hash is wrong: %08x", h);
  }

  CHECK (bpa_rss_bits (8, 8) == 3, "8 workers, 8 queues");
  CHECK (bpa_rss_bits (16, 16) == 4, "16 and 16");
  CHECK (bpa_rss_bits (2, 2) == 1, "2 and 2");
  CHECK (bpa_rss_bits (7, 7) == 0, "7 is no power of two");
  CHECK (bpa_rss_bits (19, 8) == 0, "a queue cannot belong to two workers");
  CHECK (bpa_rss_bits (1, 1) == 0 && bpa_rss_bits (0, 0) == 0, "one or none");

  for (len = 40; len <= 52; len += 12)
    for (bits = 1; bits <= 5; bits++)
      for (t = 0; t < 4000; t++)
	{
	  u32 n = 1u << bits, src = rnd (), dst = rnd (), ports = rnd ();

	  bpa_rss_key (key, len, bits, 0);
	  q = hash4 (key, src, dst, ports) % n;
	  CHECK (bpa_rss_low_bits_of (q, bits) == src % n,
		 "%u bits, by source: %08x on queue %u", bits, src, q);
	  bpa_rss_key (key, len, bits, 1);
	  q = hash4 (key, src, dst, ports) % n;
	  CHECK (bpa_rss_low_bits_of (q, bits) == dst % n,
		 "%u bits, by destination: %08x on queue %u", bits, dst, q);
	}

  /* One provider's IPv6: a /32, a /64 a subscriber, random hosts. */
  for (t = 0; t < 2; t++)
    {
      u32 seen[8] = { 0 }, i;
      u8 in[36];

      bpa_rss_key (key, 40, 3, t);
      for (i = 0; i < 8000; i++)
	{
	  u8 *sub = in + (t ? 16 : 0), *far = in + (t ? 0 : 16);

	  put32 (sub, 0x280447e4), put32 (sub + 4, i % 1000);
	  put32 (sub + 8, rnd ()), put32 (sub + 12, rnd ());
	  put32 (far, 0x2a001450), put32 (far + 4, 0x40010800);
	  put32 (far + 8, 0), put32 (far + 12, 0x200e);
	  put32 (in + 32, (rnd () << 16) | 443);
	  seen[toeplitz (key, in, 36) % 8]++;
	}
      for (q = 0; q < 8; q++)
	CHECK (seen[q] > 700 && seen[q] < 1300,
	       "IPv6, key %u: queue %u has %u of 8000", t, q, seen[q]);
    }

  /* No bits: the whole key has no pattern, and no zeros left behind. */
  memset (key, 0, sizeof (key));
  bpa_rss_key (key, 40, 0, 0);
  CHECK (key[0] == 0x2c && key[39] == 0x2a, "the plain key");

  /* The phase: the owner is the index, and the card sees the address. */
  {
    bpa_addr_set_t s = { 0 };
    u32 phase = ~0u, a;

    s.n_ranges = 2;
    s.ranges[0] = (bpa_range_t){ .base = 0x64400003, .count = 8 };
    s.ranges[1] =
      (bpa_range_t){ .base = 0x6440010b, .count = 16, .first_idx = 8 };
    CHECK (bpa_rss_phase (&s, 8, &phase) == 0, "two ranges that agree");
    for (a = 0; a < 16; a++)
      CHECK (((0x6440010b + a) + phase) % 8 == (8 + a) % 8, "phase of %u", a);
    s.ranges[1].base++;
    phase = ~0u;
    CHECK (bpa_rss_phase (&s, 8, &phase) == 1, "two ranges that do not");
    s.n_ranges = 1;
    phase = 1;
    CHECK (bpa_rss_phase (&s, 8, &phase) == 1, "another pool's phase");
  }

  /* A block's owner is its public address', by the pool's own split. */
  {
    bpa_pool_t p = { 0 };
    u32 pub, blk;

    p.policy = BPA_POLICY_INTERLEAVED;
    p.outside.count = 1024;
    bpa_divisor_init (&p.div, 1024);
    CHECK (bpa_rss_pool_refusal (&p, 8) == 0, "a /22 over 8 workers");
    for (pub = 0; pub < 1024; pub++)
      for (blk = 0; blk < 252; blk += 7)
	CHECK (bpa_join (&p, pub, blk) % 8 == pub % 8, "block %u of %u", blk,
	       pub);
    p.outside.count = 1020;
    CHECK (bpa_rss_pool_refusal (&p, 8) != 0, "1020 addresses over 8");
    p.outside.count = 1024;
    p.policy = BPA_POLICY_INTERLEAVED + 1;
    CHECK (bpa_rss_pool_refusal (&p, 8) != 0, "another policy");
  }

  printf ("%s: %u checks, %d failures\n", failures ? "FAILED" : "PASSED",
	  checks, failures);
  return failures ? 1 : 0;
}
