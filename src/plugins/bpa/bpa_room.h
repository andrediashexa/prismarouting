/*
 * bpa_room.h - how many sessions a worker's table has room for from the
 * start, and how often the heap is asked about the rest (#776, #460).
 *
 * A session pool that is full moves to a block half as large again, and it is
 * the worker that copies it, in the middle of a packet. Measured on a DL360
 * Gen9 with 19 workers while the table climbed to 6 million sessions: 1.67%
 * of 2.5 Mpps lost, in the handoff queues of the worker that had stopped. On
 * the same dataplane with the room already there: 0.08%.
 *
 * Plain arithmetic, so test/test_bpa_room.c holds it.
 */
#ifndef __included_bpa_room_h__
#define __included_bpa_room_h__

/*
 * The part of the heap the session records get reserved. A session takes
 * about 300 bytes all told and its record 88 of them, so an eighth of the
 * heap is room for nearly half of what the heap can hold - 12 million
 * sessions in 8 GB - and leaves the hashes what they need in a small one. A
 * worker that gets more than its room still grows past it.
 */
#define BPA_ROOM_HEAP_DIV 8
/* Fewer than this is not worth a block: the copy is too short to matter. */
#define BPA_ROOM_MIN 4096
/*
 * New sessions a worker makes between two questions to the heap: often enough
 * that what another worker or a route took since is seen, and seldom enough
 * to cost nothing.
 */
#define BPA_ROOM_STEP 4096

/* Sessions to reserve for each of `n_owners` workers in a heap of
 * `heap_bytes`, 0 for a heap too small to reserve any. */
static inline u32
bpa_room_reserve (u64 heap_bytes, u32 n_owners, u32 session_bytes)
{
  u64 n;

  if (!n_owners || !session_bytes)
    return 0;
  n = heap_bytes / BPA_ROOM_HEAP_DIV / n_owners / session_bytes;
  if (n < BPA_ROOM_MIN)
    return 0;
  return n > (1u << 30) ? (1u << 30) : (u32) n;
}

/*
 * What to ask the heap for before session `len` is made: the pool's next
 * block when it is full (`moves`), the hashes' growth, and the margin for
 * everything else that allocates meanwhile.
 *
 * THE HASHES ARE ASKED FOR HALF THE TABLE, NOT FOR THE STEP. Their buckets
 * fill together, so they double almost at once: asked for only the next 4,096
 * sessions' worth, a dataplane with 150,000 routes in a 512 MB heap aborted
 * in clib_bihash_add_del_16_8 (lab/heap-full.sh).
 */
static inline u64
bpa_room_probe (u64 len, int moves, u32 session_bytes, u32 hash_bytes,
		u64 margin)
{
  u64 bytes = len * session_bytes;
  u64 half = len / 2 > BPA_ROOM_STEP ? len / 2 : BPA_ROOM_STEP;

  return (moves ? bytes + bytes / 2 : 0) + half * hash_bytes + margin;
}

#endif /* __included_bpa_room_h__ */
