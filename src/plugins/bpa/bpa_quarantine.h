/*
 * bpa_quarantine.h - when the hold-down queue gives its consumed front back
 * (#707).
 *
 * The queue is a vector with a head index: the drain advances the head
 * instead of shifting the vector. It reset the vector only when the queue
 * EMPTIED, "the common case between bursts". On a box that never idles it
 * never empties, so the vector kept every entry ever queued: 24 bytes for
 * each port a session released, for as long as the dataplane lived. Measured
 * on the first production box (2026-12-19): 1.8 to 2.4 million sessions
 * expired per worker in the 5.5 hours after a restart, six workers, about
 * 47 MB of main heap an hour, and the dataplane aborted `Out-of-memory` in
 * bpa_session_free() after 34.5 hours with the 3 GB heap full - the vector
 * doubling needs the old copy and the new one at once.
 *
 * The rule here: when the consumed front is at least BPA_QUARANTINE_COMPACT_MIN
 * entries AND at least as long as what is still waiting, the live part moves
 * to the front and the head returns to zero. The cost of a move is the live
 * length, paid after at least that many pops, so it is O(1) a pop; and the
 * vector can never be longer than twice the live entries plus the minimum -
 * with the queue capped at BPA_QUARANTINE_MAX, about 3 MB a worker.
 */
#ifndef BPA_QUARANTINE_H
#define BPA_QUARANTINE_H


#define BPA_QUARANTINE_COMPACT_MIN 4096

/* Should the consumed front of a queue of `len` entries, `head` of them
 * already drained, be given back now? */
static_always_inline int
bpa_quarantine_compact_due (u32 head, u32 len)
{
  return head >= BPA_QUARANTINE_COMPACT_MIN && head >= len - head;
}

#endif
