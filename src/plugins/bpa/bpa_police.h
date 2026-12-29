/*
 * bpa_police.h - what bpa_police.c decides without a packet (#759).
 */
#ifndef included_bpa_police_h
#define included_bpa_police_h

/* u32, u64: vppinfra's in the plugin, bpa_shim.h's in the unit test. */

/*
 * The time a policer's bucket is refilled to: never before the last one.
 *
 * VPP's vnet_police_packet() computes `time - last_update_time` in u64. A
 * worker that read its clock a moment before another worker wrote a later one
 * gets a number near 2^64, and the bucket is filled to its limit. With two
 * workers and ten times the rate offered, that let through nine times the
 * rate, measured on 26.06.
 */
static_always_inline u64
bpa_police_time (u64 now, u64 last)
{
  return now > last ? now : last;
}

/*
 * How many of `idx[0..n]` in a row name the same policer: the packets that are
 * metered under one lock. An attack is one rule, so a frame is one run.
 */
static_always_inline u32
bpa_police_run (const u32 *idx, u32 n)
{
  u32 i = 1;

  while (i < n && idx[i] == idx[0])
    i++;
  return n ? i : 0;
}

#endif
