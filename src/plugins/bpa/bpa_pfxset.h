/*
 * bpa_pfxset.h - which named set of prefixes an address belongs to, longest
 * prefix wins (#701): the lookup behind `show traffic by-set`, the counters
 * prisma-web turns into the "what share of the traffic is each content" donut.
 *
 * WHY NOT VPP'S MTRIE. ip4_mtrie_16_t is usable outside a FIB, but it draws
 * its plies from one global pool shared with the routes, it cannot be built
 * aside and swapped, and VPP 26.06 has no IPv6 one at all (the IPv6 FIB is a
 * bihash). This is one small structure for both families that is built whole,
 * published with one pointer store, and tested with nothing but calls.
 *
 * IPv4: a 2^16 root indexed by the top 16 bits, and 256-entry tables for the
 * third and fourth byte that exist only where a prefix longer than /16 does
 * (DIR-16-8-8). A lookup is one to three dependent loads and no hash. Prefixes
 * are inserted shortest first and each is EXPANDED over the slots it covers,
 * so a longer prefix overwrites a shorter one's slots and "longest wins" is a
 * property of the order, not a comparison made at lookup time.
 *
 * IPv6: one open-addressing hash of (masked address, length), probed from the
 * longest length present to the shortest. The lengths present in a content
 * catalogue are a handful (/29 to /48), so a lookup is that many probes; the
 * measurement that decides whether it is too many is in #701, not here.
 *
 * AN ENTRY. 0 is "no set"; otherwise the set index plus one; with the top bit
 * set it is instead the index of a 256-entry table one level down.
 *
 * TWO SETS HOLDING THE SAME PREFIX: the one pushed first keeps it, and the
 * build counts the other as a duplicate. Refusing the request would make a
 * catalogue in which Google's range is also YouTube's unloadable, and the
 * client cannot know which of two sets an operator means.
 *
 * WHY A HEADER. bpa_pfxset.c is the VPP-facing half (the node, the counters,
 * the CLI) and is excused from unit tests for that; what decides which set an
 * address is in is here, where test/test_bpa_pfxset.c drives it.
 */

#ifndef __included_bpa_pfxset_h__
#define __included_bpa_pfxset_h__

#include <stdlib.h>
#include <arpa/inet.h>

/* What a lookup returns for an address in no set. */
#define BPA_PFX_NONE 0xffffffffu

#define BPA_PFX_CHILD 0x80000000u

/* One prefix to load: family, length, the address in network order, and the
 * index of the set it belongs to. */
typedef struct
{
  u8 is_v6;
  u8 len;
  u8 addr[16];
  u32 set;
} bpa_pfx_t;

typedef struct
{
  u64 hi, lo; /* the address masked to len, host order, hi = first 8 bytes */
  u32 val;    /* set index plus one; 0 = slot free */
  u8 len;
} bpa_pfx6_ent_t;

typedef struct
{
  u32 *root;	     /* 65536 entries */
  u32 *tabs;	     /* n_tabs tables of 256 entries */
  u32 n_tabs, cap_tabs;
  bpa_pfx6_ent_t *h6; /* hash, power of two long, never more than half full */
  u32 h6_mask;
  u8 lens6[129];     /* lengths present, longest first */
  u32 n_lens6;
  u32 n_prefixes;    /* loaded */
  u32 n_duplicates;  /* skipped: the same prefix already held by a set */
  u32 n_v4, n_v6;
} bpa_pfxset_t;

/* Why a prefix text was refused, for the API and the VTY to print. */
typedef enum
{
  BPA_PFX_OK = 0,
  BPA_PFX_ERR_SYNTAX,	/* not address/length */
  BPA_PFX_ERR_LEN,	/* length outside 0..32 / 0..128 */
  BPA_PFX_ERR_HOSTBITS, /* bits set beyond the length: 10.0.0.1/8 */
} bpa_pfx_err_t;

static inline u32
bpa_pfx_load32 (const u8 *a)
{
  return ((u32) a[0] << 24) | ((u32) a[1] << 16) | ((u32) a[2] << 8) | a[3];
}

static inline u64
bpa_pfx_load64 (const u8 *a)
{
  return ((u64) bpa_pfx_load32 (a) << 32) | bpa_pfx_load32 (a + 4);
}

/* `192.0.2.0/24` or `2001:db8::/32` into a bpa_pfx_t (set left as it was).
 * A prefix with bits beyond its length is REFUSED rather than masked: the
 * client that sends 10.0.0.1/8 is wrong about what it holds, and a silent
 * mask hides that. A bare address without a length is refused too. */
static inline bpa_pfx_err_t
bpa_pfx_parse (const char *text, bpa_pfx_t *out)
{
  char buf[64];
  const char *slash = strchr (text, '/');
  size_t n = slash ? (size_t) (slash - text) : 0;
  char *end;
  long len;
  u32 i;

  if (!slash || n == 0 || n >= sizeof (buf) || slash[1] == 0)
    return BPA_PFX_ERR_SYNTAX;
  memcpy (buf, text, n);
  buf[n] = 0;
  len = strtol (slash + 1, &end, 10);
  if (*end || end == slash + 1 || slash[1] == '-' || slash[1] == '+')
    return BPA_PFX_ERR_SYNTAX;
  memset (out->addr, 0, 16);
  if (inet_pton (AF_INET, buf, out->addr) == 1)
    out->is_v6 = 0;
  else if (inet_pton (AF_INET6, buf, out->addr) == 1)
    out->is_v6 = 1;
  else
    return BPA_PFX_ERR_SYNTAX;
  if (len < 0 || len > (out->is_v6 ? 128 : 32))
    return BPA_PFX_ERR_LEN;
  out->len = (u8) len;
  for (i = out->len; i < (out->is_v6 ? 128u : 32u); i++)
    if (out->addr[i / 8] & (0x80 >> (i % 8)))
      return BPA_PFX_ERR_HOSTBITS;
  return BPA_PFX_OK;
}

static inline void
bpa_pfxset_free (bpa_pfxset_t *t)
{
  free (t->root);
  free (t->tabs);
  free (t->h6);
  memset (t, 0, sizeof (*t));
}

/* A new table of 256 entries, every one `fill` (the value of the slot it
 * hangs from, pushed down so that a longer prefix inside a shorter one leaves
 * the rest of the shorter one's range as it was). Returns its index, or
 * BPA_PFX_NONE when out of memory. */
static inline u32
bpa_pfx_new_tab (bpa_pfxset_t *t, u32 fill)
{
  u32 i, *p;

  if (t->n_tabs == t->cap_tabs)
    {
      u32 cap = t->cap_tabs ? t->cap_tabs * 2 : 64;
      u32 *n = realloc (t->tabs, (size_t) cap * 256 * sizeof (u32));
      if (!n)
	return BPA_PFX_NONE;
      t->tabs = n;
      t->cap_tabs = cap;
    }
  p = t->tabs + (size_t) t->n_tabs * 256;
  for (i = 0; i < 256; i++)
    p[i] = fill;
  return t->n_tabs++;
}

/* The slot of `e` as a table, creating the table when the slot is a plain
 * value. */
static inline u32
bpa_pfx_child (bpa_pfxset_t *t, u32 *slot_is_root, u32 slot_idx, u32 tab_of)
{
  u32 e = slot_is_root ? t->root[slot_idx] : t->tabs[(size_t) tab_of * 256 + slot_idx];
  u32 c;

  if (e & BPA_PFX_CHILD)
    return e & ~BPA_PFX_CHILD;
  c = bpa_pfx_new_tab (t, e);
  if (c == BPA_PFX_NONE)
    return c;
  if (slot_is_root)
    t->root[slot_idx] = BPA_PFX_CHILD | c;
  else
    t->tabs[(size_t) tab_of * 256 + slot_idx] = BPA_PFX_CHILD | c;
  return c;
}

/* Insert one IPv4 prefix. MUST be called shortest length first. 0 on
 * success, -1 when out of memory. */
static inline int
bpa_pfx4_insert (bpa_pfxset_t *t, u32 addr, u32 len, u32 val)
{
  u32 i, n, start;

  if (len <= 16)
    {
      start = len == 0 ? 0 : (addr >> 16) & (0xffffu << (16 - len));
      n = 1u << (16 - len);
      for (i = 0; i < n; i++)
	t->root[start + i] = val;
      return 0;
    }
  {
    u32 one = 1;
    u32 c2 = bpa_pfx_child (t, &one, addr >> 16, 0);
    if (c2 == BPA_PFX_NONE)
      return -1;
    if (len <= 24)
      {
	start = (addr >> 8) & 0xff & (0xffu << (24 - len));
	n = 1u << (24 - len);
	for (i = 0; i < n; i++)
	  t->tabs[(size_t) c2 * 256 + start + i] = val;
	return 0;
      }
    {
      u32 c3 = bpa_pfx_child (t, NULL, (addr >> 8) & 0xff, c2);
      if (c3 == BPA_PFX_NONE)
	return -1;
      start = addr & 0xff & (0xffu << (32 - len));
      n = 1u << (32 - len);
      for (i = 0; i < n; i++)
	t->tabs[(size_t) c3 * 256 + start + i] = val;
    }
  }
  return 0;
}

static inline u32
bpa_pfx6_hash (u64 hi, u64 lo, u32 len)
{
  u64 h = hi * 0x9e3779b97f4a7c15ull;
  h ^= (lo + len) * 0xc2b2ae3d27d4eb4full;
  h ^= h >> 29;
  h *= 0x94d049bb133111ebull;
  h ^= h >> 32;
  return (u32) h;
}

/* The address masked to `len` bits, as the two halves a key is made of. */
static inline void
bpa_pfx6_mask (u64 hi, u64 lo, u32 len, u64 *mhi, u64 *mlo)
{
  if (len >= 128)
    {
      *mhi = hi;
      *mlo = lo;
    }
  else if (len > 64)
    {
      *mhi = hi;
      *mlo = len == 64 ? 0 : lo & (~0ull << (128 - len));
    }
  else
    {
      *mhi = len == 0 ? 0 : hi & (~0ull << (64 - len));
      *mlo = 0;
    }
}

/* Insert one IPv6 prefix; 1 when it was a duplicate (skipped), 0 stored. */
static inline int
bpa_pfx6_insert (bpa_pfxset_t *t, u64 hi, u64 lo, u32 len, u32 val)
{
  u64 mhi, mlo;
  u32 h, i = 0;

  bpa_pfx6_mask (hi, lo, len, &mhi, &mlo);
  h = bpa_pfx6_hash (mhi, mlo, len) & t->h6_mask;
  while (t->h6[h].val)
    {
      if (t->h6[h].len == len && t->h6[h].hi == mhi && t->h6[h].lo == mlo)
	return 1;
      h = (h + 1) & t->h6_mask;
      if (++i > t->h6_mask)
	return 1;
    }
  t->h6[h].hi = mhi;
  t->h6[h].lo = mlo;
  t->h6[h].len = (u8) len;
  t->h6[h].val = val;
  return 0;
}

/* The order prefixes are inserted in: shortest first, then by address, then
 * the order they were given (so the first set to hold a prefix is the one
 * that keeps it). */
typedef struct
{
  const bpa_pfx_t *p;
  u32 seq;
} bpa_pfx_ref_t;

static inline int
bpa_pfx_cmp (const void *a, const void *b)
{
  const bpa_pfx_ref_t *x = a, *y = b;
  int c;

  if (x->p->is_v6 != y->p->is_v6)
    return (int) x->p->is_v6 - (int) y->p->is_v6;
  if (x->p->len != y->p->len)
    return (int) x->p->len - (int) y->p->len;
  c = memcmp (x->p->addr, y->p->addr, 16);
  if (c)
    return c;
  return x->seq < y->seq ? -1 : x->seq > y->seq;
}

/* Build `t` from `n` prefixes. `t` MUST be zeroed. 0 on success, -1 when out
 * of memory (and `t` is freed). The built table is read-only from here on: to
 * change the sets, build another and swap the pointer. */
static inline int
bpa_pfxset_build (bpa_pfxset_t *t, const bpa_pfx_t *ps, u32 n)
{
  bpa_pfx_ref_t *r = malloc ((n ? n : 1) * sizeof (*r));
  u32 i, n6 = 0, cap6 = 16, prev_len = 0xffff, prev_v6 = 2;
  u8 seen[129];

  memset (seen, 0, sizeof (seen));
  if (!r)
    return -1;
  for (i = 0; i < n; i++)
    {
      r[i].p = &ps[i];
      r[i].seq = i;
      n6 += ps[i].is_v6;
    }
  qsort (r, n, sizeof (*r), bpa_pfx_cmp);
  t->root = calloc (65536, sizeof (u32));
  while (cap6 < (n6 + 1) * 2)
    cap6 *= 2;
  t->h6 = calloc (cap6, sizeof (bpa_pfx6_ent_t));
  t->h6_mask = cap6 - 1;
  if (!t->root || !t->h6)
    goto fail;
  for (i = 0; i < n; i++)
    {
      const bpa_pfx_t *p = r[i].p;
      u32 val = p->set + 1;

      if (i && p->is_v6 == prev_v6 && p->len == prev_len &&
	  !memcmp (p->addr, r[i - 1].p->addr, 16))
	{
	  t->n_duplicates++;
	  continue;
	}
      prev_v6 = p->is_v6;
      prev_len = p->len;
      if (p->is_v6)
	{
	  if (bpa_pfx6_insert (t, bpa_pfx_load64 (p->addr),
			       bpa_pfx_load64 (p->addr + 8), p->len, val))
	    {
	      t->n_duplicates++;
	      continue;
	    }
	  seen[p->len] = 1;
	  t->n_v6++;
	}
      else
	{
	  if (bpa_pfx4_insert (t, bpa_pfx_load32 (p->addr), p->len, val))
	    goto fail;
	  t->n_v4++;
	}
      t->n_prefixes++;
    }
  for (i = 129; i-- > 0;)
    if (seen[i])
      t->lens6[t->n_lens6++] = (u8) i;
  free (r);
  return 0;
fail:
  free (r);
  bpa_pfxset_free (t);
  return -1;
}

/* The set an IPv4 address (host order) is in: its index, or BPA_PFX_NONE. */
static inline u32
bpa_pfxset_lookup4 (const bpa_pfxset_t *t, u32 a)
{
  u32 e = t->root[a >> 16];

  if (e & BPA_PFX_CHILD)
    {
      e = t->tabs[(size_t) (e & ~BPA_PFX_CHILD) * 256 + ((a >> 8) & 0xff)];
      if (e & BPA_PFX_CHILD)
	e = t->tabs[(size_t) (e & ~BPA_PFX_CHILD) * 256 + (a & 0xff)];
    }
  return e ? e - 1 : BPA_PFX_NONE;
}

/* The set an IPv6 address (hi = its first 8 bytes, lo = its last 8, both host
 * order) is in: its index, or BPA_PFX_NONE. */
static inline u32
bpa_pfxset_lookup6 (const bpa_pfxset_t *t, u64 hi, u64 lo)
{
  u32 k;

  for (k = 0; k < t->n_lens6; k++)
    {
      u32 len = t->lens6[k], h;
      u64 mhi, mlo;

      bpa_pfx6_mask (hi, lo, len, &mhi, &mlo);
      h = bpa_pfx6_hash (mhi, mlo, len) & t->h6_mask;
      while (t->h6[h].val)
	{
	  if (t->h6[h].len == len && t->h6[h].hi == mhi && t->h6[h].lo == mlo)
	    return t->h6[h].val - 1;
	  h = (h + 1) & t->h6_mask;
	}
    }
  return BPA_PFX_NONE;
}

#endif
