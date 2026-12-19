/*
 * test_bpa_pfxset.c - which named set an address is in, longest prefix wins
 * (#701): the lookup behind `show traffic by-set`.
 *
 * WHY THESE. The donut is only as true as the longest-prefix rule and the
 * edges of the expansion: a /25 inside a /24, a /16 with a /17 hole, the
 * default route, and the two sets that hold the same prefix. IPv6 is a
 * different structure (a hash probed longest first), so it gets its own.
 */

#include <stdio.h>
#include <string.h>
#include "bpa_shim.h"
#include "../src/plugins/bpa/bpa_pfxset.h"

static int failures = 0;
static unsigned checks = 0;

#define CHECK(cond, ...)                                                      \
  do                                                                          \
    {                                                                         \
      checks++;                                                               \
      if (!(cond))                                                            \
	{                                                                     \
	  printf ("  FAIL: ");                                                \
	  printf (__VA_ARGS__);                                               \
	  printf ("\n");                                                      \
	  failures++;                                                         \
	}                                                                     \
    }                                                                         \
  while (0)

static u32 ip4 (const char *s)
{
  u8 a[4];
  inet_pton (AF_INET, s, a);
  return bpa_pfx_load32 (a);
}

static u32 look6 (const bpa_pfxset_t *t, const char *s)
{
  u8 a[16];
  inet_pton (AF_INET6, s, a);
  return bpa_pfxset_lookup6 (t, bpa_pfx_load64 (a), bpa_pfx_load64 (a + 8));
}

static u32 add (bpa_pfx_t *v, u32 n, const char *text, u32 set)
{
  bpa_pfx_err_t e = bpa_pfx_parse (text, &v[n]);
  CHECK (e == BPA_PFX_OK, "%s parses (%d)", text, e);
  v[n].set = set;
  return n + 1;
}

int main (void)
{
  bpa_pfx_t v[32];
  bpa_pfxset_t t;
  u32 n = 0;

  /* parse: what is refused and why */
  CHECK (bpa_pfx_parse ("10.0.0.0/8", &v[0]) == BPA_PFX_OK && v[0].len == 8 && !v[0].is_v6, "v4 parse");
  CHECK (bpa_pfx_parse ("2001:db8::/32", &v[0]) == BPA_PFX_OK && v[0].is_v6 && v[0].len == 32, "v6 parse");
  CHECK (bpa_pfx_parse ("10.0.0.1/8", &v[0]) == BPA_PFX_ERR_HOSTBITS, "host bits refused");
  CHECK (bpa_pfx_parse ("2001:db8::1/32", &v[0]) == BPA_PFX_ERR_HOSTBITS, "v6 host bits refused");
  CHECK (bpa_pfx_parse ("10.0.0.0/33", &v[0]) == BPA_PFX_ERR_LEN, "v4 length 33");
  CHECK (bpa_pfx_parse ("::/129", &v[0]) == BPA_PFX_ERR_LEN, "v6 length 129");
  CHECK (bpa_pfx_parse ("10.0.0.0", &v[0]) == BPA_PFX_ERR_SYNTAX, "no length");
  CHECK (bpa_pfx_parse ("10.0.0.0/", &v[0]) == BPA_PFX_ERR_SYNTAX, "empty length");
  CHECK (bpa_pfx_parse ("10.0.0.0/-1", &v[0]) == BPA_PFX_ERR_SYNTAX, "negative length");
  CHECK (bpa_pfx_parse ("10.0.0.0/8x", &v[0]) == BPA_PFX_ERR_SYNTAX, "trailing text");
  CHECK (bpa_pfx_parse ("nonsense/8", &v[0]) == BPA_PFX_ERR_SYNTAX, "not an address");
  CHECK (bpa_pfx_parse ("/8", &v[0]) == BPA_PFX_ERR_SYNTAX, "no address");
  CHECK (bpa_pfx_parse ("0.0.0.0/0", &v[0]) == BPA_PFX_OK, "default route allowed");

  /* v4: nested prefixes of every depth, given in a hostile order (longest first) */
  n = add (v, n, "192.0.2.128/25", 3);
  n = add (v, n, "192.0.2.0/24", 2);
  n = add (v, n, "192.0.0.0/16", 1);
  n = add (v, n, "192.0.2.77/32", 4);
  n = add (v, n, "198.51.100.0/22", 5);
  n = add (v, n, "203.0.113.0/24", 6);
  n = add (v, n, "10.0.0.0/8", 0);
  n = add (v, n, "10.128.0.0/9", 7);
  memset (&t, 0, sizeof (t));
  CHECK (bpa_pfxset_build (&t, v, n) == 0, "build");
  CHECK (t.n_prefixes == 8 && t.n_v4 == 8 && t.n_v6 == 0 && t.n_duplicates == 0, "counts %u/%u/%u/%u", t.n_prefixes, t.n_v4, t.n_v6, t.n_duplicates);
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("192.0.2.1")) == 2, "/24 inside /16");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("192.0.2.200")) == 3, "/25 inside /24");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("192.0.2.127")) == 2, "last of the /24's lower half");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("192.0.2.128")) == 3, "first of the /25");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("192.0.2.77")) == 4, "/32 inside a /24");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("192.0.2.76")) == 2, "neighbour of the /32");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("192.0.2.78")) == 2, "other neighbour of the /32");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("192.0.77.1")) == 1, "the /16 outside the /24");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("192.1.0.1")) == BPA_PFX_NONE, "beyond the /16");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("198.51.103.255")) == 5, "last address of a /22");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("198.51.104.0")) == BPA_PFX_NONE, "one past the /22");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("203.0.113.9")) == 6, "plain /24");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("10.1.2.3")) == 0, "/8 below its /9");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("10.200.2.3")) == 7, "/9 inside the /8");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("11.0.0.1")) == BPA_PFX_NONE, "outside every set");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("0.0.0.0")) == BPA_PFX_NONE, "zero address, no default route");
  bpa_pfxset_free (&t);

  /* the default route, with a more specific one inside */
  n = 0;
  n = add (v, n, "0.0.0.0/0", 9);
  n = add (v, n, "8.8.8.0/24", 1);
  memset (&t, 0, sizeof (t));
  CHECK (bpa_pfxset_build (&t, v, n) == 0, "build with a default route");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("8.8.8.8")) == 1, "specific beats the default route");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("8.8.9.8")) == 9, "default route covers the rest");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("255.255.255.255")) == 9, "default route to the end");
  bpa_pfxset_free (&t);

  /* two sets, one prefix: the first keeps it, in either input order */
  n = 0;
  n = add (v, n, "203.0.113.0/24", 1);
  n = add (v, n, "203.0.113.0/24", 2);
  n = add (v, n, "2001:db8::/32", 1);
  n = add (v, n, "2001:db8::/32", 2);
  memset (&t, 0, sizeof (t));
  CHECK (bpa_pfxset_build (&t, v, n) == 0, "build with duplicates");
  CHECK (t.n_duplicates == 2 && t.n_prefixes == 2, "duplicates counted: %u, kept %u", t.n_duplicates, t.n_prefixes);
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("203.0.113.5")) == 1, "first set keeps the v4 prefix");
  CHECK (look6 (&t, "2001:db8::1") == 1, "first set keeps the v6 prefix");
  bpa_pfxset_free (&t);

  /* v6 */
  n = 0;
  n = add (v, n, "2001:db8:1::/48", 3);
  n = add (v, n, "2001:db8::/32", 2);
  n = add (v, n, "2001:db8:1:2::/64", 4);
  n = add (v, n, "2001:db8:1:2::5/128", 5);
  n = add (v, n, "2a00::/12", 6);
  n = add (v, n, "::/0", 8);
  memset (&t, 0, sizeof (t));
  CHECK (bpa_pfxset_build (&t, v, n) == 0, "build v6");
  CHECK (t.n_v6 == 6 && t.n_lens6 == 6, "v6 counts %u lens %u", t.n_v6, t.n_lens6);
  CHECK (look6 (&t, "2001:db8:ffff::1") == 2, "/32");
  CHECK (look6 (&t, "2001:db8:1:ffff::1") == 3, "/48 inside the /32");
  CHECK (look6 (&t, "2001:db8:1:2::9") == 4, "/64 inside the /48");
  CHECK (look6 (&t, "2001:db8:1:2::5") == 5, "/128, the last 64 bits");
  CHECK (look6 (&t, "2001:db8:1:2::6") == 4, "neighbour of the /128");
  CHECK (look6 (&t, "2a0f:ffff::1") == 6, "/12 reaches the last address it covers");
  CHECK (look6 (&t, "2a10::1") == 8, "one past the /12 falls to ::/0");
  CHECK (look6 (&t, "fe80::1") == 8, "::/0 is the rest");
  bpa_pfxset_free (&t);

  /* empty, and no ::/0: a lookup finds nothing and does not crash */
  memset (&t, 0, sizeof (t));
  CHECK (bpa_pfxset_build (&t, v, 0) == 0, "build empty");
  CHECK (bpa_pfxset_lookup4 (&t, ip4 ("1.2.3.4")) == BPA_PFX_NONE, "empty v4");
  CHECK (look6 (&t, "2001:db8::1") == BPA_PFX_NONE, "empty v6");
  bpa_pfxset_free (&t);


  /* against a brute-force reference: 3000 random prefixes of every length,
   * 20000 random addresses, v4 and v6 (the expansion has an edge at every
   * length and a hand-picked list does not visit them all) */
  {
    static bpa_pfx_t big[6000];
    u32 seed = 12345, k, bad4 = 0, bad6 = 0, i;
    u32 nb = 0;
#define RND() (seed = seed * 1664525u + 1013904223u, seed >> 8)
    for (k = 0; k < 3000; k++)
      {
	bpa_pfx_t *p = &big[nb++];
	u32 a = (RND () << 24) ^ (RND () << 12) ^ RND (), len = RND () % 33;
	/* cluster the addresses so that prefixes nest */
	a = (a & 0x00ffffffu) | ((RND () % 4) << 30) | 0x0a000000u;
	if (len < 32)
	  a &= ~0u << (32 - len);
	p->is_v6 = 0;
	p->len = (u8) len;
	memset (p->addr, 0, 16);
	p->addr[0] = a >> 24; p->addr[1] = a >> 16; p->addr[2] = a >> 8; p->addr[3] = a;
	p->set = RND () % 50;
      }
    for (k = 0; k < 3000; k++)
      {
	bpa_pfx_t *p = &big[nb++];
	u32 len = RND () % 129, j;
	p->is_v6 = 1;
	p->len = (u8) len;
	for (j = 0; j < 16; j++)
	  p->addr[j] = (j < 3) ? (j == 0 ? 0x20 : 0) : (RND () % 3);
	for (j = len; j < 128; j++)
	  p->addr[j / 8] &= ~(0x80 >> (j % 8));
	p->set = RND () % 50;
      }
    memset (&t, 0, sizeof (t));
    CHECK (bpa_pfxset_build (&t, big, nb) == 0, "build random");
    for (i = 0; i < 20000; i++)
      {
	u32 a = (RND () << 24) ^ (RND () << 12) ^ RND (), best = BPA_PFX_NONE, bl = 0, j;
	u8 b[16];
	u32 want6 = BPA_PFX_NONE;
	int bl6 = -1;
	a = (a & 0x00ffffffu) | ((RND () % 4) << 30) | 0x0a000000u;
	for (j = 0; j < 3000; j++)
	  {
	    u32 pa = bpa_pfx_load32 (big[j].addr), m = big[j].len ? ~0u << (32 - big[j].len) : 0;
	    if (big[j].len == 0)
	      m = 0;
	    if ((a & m) == pa && (best == BPA_PFX_NONE || big[j].len > bl))
	      {
		best = big[j].set;
		bl = big[j].len;
	      }
	  }
	if (bpa_pfxset_lookup4 (&t, a) != best)
	  bad4++;
	for (j = 0; j < 16; j++)
	  b[j] = (j < 3) ? (j == 0 ? 0x20 : 0) : (RND () % 3);
	for (j = 3000; j < 6000; j++)
	  {
	    u32 bit, ok = 1;
	    for (bit = 0; bit < big[j].len && ok; bit++)
	      if (((big[j].addr[bit / 8] ^ b[bit / 8]) >> (7 - bit % 8)) & 1)
		ok = 0;
	    /* the first equal-length duplicate is the one kept: the lower input index */
	    if (ok && (int) big[j].len > bl6)
	      {
		bl6 = big[j].len;
		want6 = big[j].set;
	      }
	  }
	if (bpa_pfxset_lookup6 (&t, bpa_pfx_load64 (b), bpa_pfx_load64 (b + 8)) != want6)
	  bad6++;
      }
    CHECK (bad4 == 0, "v4 lookups that differ from brute force: %u of 20000", bad4);
    CHECK (bad6 == 0, "v6 lookups that differ from brute force: %u of 20000", bad6);
    bpa_pfxset_free (&t);
  }

  /* the table's own pieces, driven one at a time */
  {
    bpa_pfxset_t d;
    u64 mh, ml;
    u32 c0, c1, ch, r;

    memset (&d, 0, sizeof (d));
    d.root = calloc (65536, sizeof (u32));
    d.h6 = calloc (16, sizeof (bpa_pfx6_ent_t));
    d.h6_mask = 15;
    c0 = bpa_pfx_new_tab (&d, 7);
    c1 = bpa_pfx_new_tab (&d, 9);
    CHECK (c0 == 0 && c1 == 1 && d.n_tabs == 2, "new tables get the next index");
    CHECK (d.tabs[5] == 7 && d.tabs[256 + 5] == 9,
	   "and every slot of one holds the value it was filled with");
    d.root[3] = 4;
    ch = bpa_pfx_child (&d, (u32 *) &d, 3, 0);
    CHECK ((d.root[3] & BPA_PFX_CHILD) && ch == 2 && d.tabs[2 * 256] == 4,
	   "a root slot with a value becomes a table that keeps the value");
    CHECK (bpa_pfx_child (&d, (u32 *) &d, 3, 0) == ch,
	   "and asking again returns the same table, not a new one");
    CHECK (bpa_pfx4_insert (&d, ip4 ("10.1.0.0"), 16, 5) == 0 &&
	     d.root[0x0a01] == 5,
	   "a /16 is one root slot");
    CHECK (bpa_pfx4_insert (&d, ip4 ("10.2.3.0"), 24, 6) == 0 &&
	     (d.root[0x0a02] & BPA_PFX_CHILD),
	   "a /24 hangs a table from the root");
    r = bpa_pfxset_lookup4 (&d, ip4 ("10.2.3.9"));
    CHECK (r == 5, "and is found by lookup, as the set that holds it (value - 1): %u", r);
    bpa_pfx6_mask (0x20010db800000000ull, 0xffffull, 32, &mh, &ml);
    CHECK (mh == 0x20010db800000000ull && ml == 0, "a /32 mask keeps 32 bits");
    bpa_pfx6_mask (0x20010db8ffffffffull, 0xff00000000000000ull, 72, &mh, &ml);
    CHECK (mh == 0x20010db8ffffffffull && ml == 0xff00000000000000ull,
	   "a /72 mask keeps the top half and 8 bits of the bottom");
    bpa_pfx6_mask (1, 2, 128, &mh, &ml);
    CHECK (mh == 1 && ml == 2, "a /128 mask keeps all");
    bpa_pfx6_mask (~0ull, ~0ull, 0, &mh, &ml);
    CHECK (mh == 0 && ml == 0, "a /0 mask keeps nothing");
    CHECK (bpa_pfx6_hash (1, 2, 64) != bpa_pfx6_hash (1, 2, 65) &&
	     bpa_pfx6_hash (1, 2, 64) == bpa_pfx6_hash (1, 2, 64),
	   "the hash depends on the length and is stable");
    CHECK (bpa_pfx6_insert (&d, 0x20010db800000000ull, 0, 32, 8) == 0 &&
	     bpa_pfx6_insert (&d, 0x20010db800000000ull, 0, 32, 8) == 1,
	   "an IPv6 prefix is stored once and a repeat is a duplicate");
    d.lens6[0] = 32;
    d.n_lens6 = 1;
    CHECK (bpa_pfxset_lookup6 (&d, 0x20010db800010000ull, 5) == 7,
	   "and is found by lookup");
    bpa_pfxset_free (&d);
  }

  return bpa_test_verdict (checks, failures);
}
