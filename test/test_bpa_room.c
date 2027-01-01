/*
 * test_bpa_room.c - the room a worker's session table starts with, and what
 * the heap is asked as it fills (bpa_room.h, #776, #460).
 *
 * Mutations shown red: the reserve not divided by the workers; the probe
 * without the hashes' share, which is what brings the abort of #460 back.
 */
#include <stdio.h>
#include "bpa_shim.h"
#include "../src/plugins/bpa/bpa_room.h"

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

int
main (void)
{
  const u64 G = 1ull << 30, M = 1ull << 20;
  u32 n, w;

  /* The box it was measured on: 8 GB, 19 workers, 6 million sessions. */
  n = bpa_room_reserve (8 * G, 19, 88);
  CHECK ((u64) n * 19 > 6000000, "8 GB, 19 workers: only %u each", n);
  for (w = 1; w <= 64; w++)
    {
      n = bpa_room_reserve (8 * G, w, 128);
      CHECK ((u64) n * w * 128 <= G, "%u workers take over an eighth", w);
      CHECK ((u64) (n + 1) * w * 128 > G - w * 128,
	     "%u workers are given less than the eighth", w);
    }
  CHECK (bpa_room_reserve (64 * M, 64, 128) == 0, "a heap too small for it");
  CHECK (bpa_room_reserve (G, 0, 128) == 0 && bpa_room_reserve (G, 1, 0) == 0,
	 "nothing to divide by");
  CHECK (bpa_room_reserve (4096 * G, 1, 128) == 1u << 30, "the index's bound");

  /* Not full: the hashes and the margin. Full: the larger block as well. */
  CHECK (bpa_room_probe (1000, 0, 128, 256, 32 * M)
	   == 32 * M + BPA_ROOM_STEP * 256ull,
	 "the probe of a table with room");
  CHECK (bpa_room_probe (1000, 1, 128, 256, 32 * M)
	   == 192000 + 32 * M + BPA_ROOM_STEP * 256ull,
	 "the probe of a table that has to move");
  CHECK (bpa_room_probe (700000, 0, 88, 256, 32 * M)
	   == 32 * M + 350000 * 256ull,
	 "a large table's hashes double at once: half of it is asked for");

  printf ("  %u checks\n", checks);
  if (failures)
    {
      printf ("\n%d FAILURES\n", failures);
      return 1;
    }
  printf ("\nALL TESTS PASSED\n");
  return 0;
}
