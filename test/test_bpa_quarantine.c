/*
 * test_bpa_quarantine.c - when the hold-down queue gives its consumed front
 * back (bpa_quarantine.h, #707).
 *
 * The model is the queue of bpa_session.c as arithmetic: a push appends, the
 * drain pops from the head, and `len` is what vec_len() says. Run with the old
 * rule (reset only when the queue empties) the length grows without bound on a
 * queue that never empties - which is the 34 hours of the first production box;
 * run with the new one it stays within twice the live entries.
 *
 * Mutation shown red: compact_due always 0 -> the bound checks fail.
 */
#include <stdio.h>
#include "bpa_shim.h"
#include "../src/plugins/bpa/bpa_quarantine.h"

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

/* A steady churn: every tick one entry is queued and, once `live` are
 * waiting, one is drained. Returns the longest the vector ever was. */
static u32
churn (int compact, u32 live, u32 ticks, u32 *final_len)
{
  u32 head = 0, len = 0, longest = 0, t;

  for (t = 0; t < ticks; t++)
    {
      len++;				/* vec_add2 */
      if (len - head > live)
	head++;				/* the drain pops the oldest */
      if (head >= len)
	{				/* the old rule: reset when empty */
	  len = 0;
	  head = 0;
	}
      else if (compact && bpa_quarantine_compact_due (head, len))
	{
	  len -= head;			/* vec_delete (q, head, 0) */
	  head = 0;
	}
      if (len > longest)
	longest = len;
    }
  *final_len = len;
  return longest;
}

int
main (void)
{
  u32 fin, longest;

  printf ("=== when the consumed front is given back ===\n");
  CHECK (!bpa_quarantine_compact_due (0, 0), "an empty queue has nothing to give back");
  CHECK (!bpa_quarantine_compact_due (4095, 4095), "a front under the minimum is kept");
  CHECK (bpa_quarantine_compact_due (4096, 4096), "a front of the minimum and no live entry is given back");
  CHECK (!bpa_quarantine_compact_due (4096, 20000),
	 "a front shorter than what still waits is kept: the move would cost more than it frees");
  CHECK (bpa_quarantine_compact_due (10000, 20000), "a front as long as what waits is given back");
  CHECK (bpa_quarantine_compact_due (65536, 65536 + 65536), "the cap of live entries gives back at 65536");

  printf ("\n=== a queue that never empties ===\n");
  longest = churn (0, 60000, 20000000, &fin);
  CHECK (longest > 19000000, "the old rule keeps every entry ever queued: %u of 20,000,000", longest);
  longest = churn (1, 60000, 20000000, &fin);
  CHECK (longest <= 2 * 60000 + BPA_QUARANTINE_COMPACT_MIN,
	 "the new rule: the vector is never longer than twice the live entries plus the minimum (%u)", longest);
  CHECK (fin <= 2 * 60000 + BPA_QUARANTINE_COMPACT_MIN, "and it ends within that bound (%u)", fin);
  longest = churn (1, 65536, 20000000, &fin);
  CHECK (longest <= 2 * 65536 + BPA_QUARANTINE_COMPACT_MIN,
	 "at the queue's own cap of 65536 the bound is %u, %u entries at 24 bytes is under 3.2 MB",
	 2 * 65536 + BPA_QUARANTINE_COMPACT_MIN, longest);
  longest = churn (1, 100, 20000000, &fin);
  CHECK (longest <= 2 * 100 + BPA_QUARANTINE_COMPACT_MIN,
	 "a short queue does not compact on every pop: the longest is %u", longest);

  return bpa_test_verdict (checks, failures);
}
