/*
 * test_bpa_police.c - a rate metered by several workers (#759): the clock that
 * does not go back, and the packets taken under one lock.
 *
 * WHY THESE. A worker one tick behind the last one made VPP's own meter
 * subtract a later time from an earlier one in u64 and fill the bucket: nine
 * times the rate went through. And a run that is one short, or one long, meters
 * a packet by its neighbour's policer.
 */

#include <stdio.h>
#include "bpa_shim.h"
#include "../src/plugins/bpa/bpa_police.h"

static int failures = 0;

#define CHECK(cond, what)                                                     \
  do                                                                          \
    {                                                                         \
      if (cond)                                                               \
	printf ("  [ ok ] %s\n", what);                                       \
      else                                                                    \
	{                                                                     \
	  printf ("  FAIL: %s\n", what);                                      \
	  failures++;                                                         \
	}                                                                     \
    }                                                                         \
  while (0)

int
main (void)
{
  u32 mixed[] = { 7, 7, 7, ~0, ~0, 7 };

  CHECK (bpa_police_time (100, 90) == 100, "a later clock is taken");
  CHECK (bpa_police_time (90, 90) == 90, "the same one adds nothing");
  CHECK (bpa_police_time (89, 90) - 90 == 0,
	 "one tick behind adds nothing, where the subtraction was 2^64 - 1");

  CHECK (bpa_police_run (mixed, 6) == 3, "a run ends where the policer changes");
  CHECK (bpa_police_run (mixed + 3, 3) == 2, "packets of no rule are a run too");
  CHECK (bpa_police_run (mixed + 5, 1) == 1, "the last packet is a run of one");
  CHECK (bpa_police_run (mixed, 2) == 2, "and none goes past the frame's end");
  CHECK (bpa_police_run (mixed, 0) == 0, "of nothing, nothing");

  printf (failures ? "\n%d FAILURES\n" : "\nALL TESTS PASSED\n", failures);
  return failures != 0;
}
