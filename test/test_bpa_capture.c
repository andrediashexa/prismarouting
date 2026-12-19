/*
 * test_bpa_capture.c - the filter and the ring of the per-subscriber capture
 * (#706), as bpa_capture.h has them. No VPP.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bpa_shim.h"
#include "bpa_capture.h"

static int failures = 0;
static unsigned checks = 0;

#define CHECK(cond, ...)                                                      \
  do                                                                          \
    {                                                                         \
      checks++;                                                               \
      if (!(cond))                                                            \
	{                                                                     \
	  failures++;                                                         \
	  printf ("FAIL %s:%d: ", __FILE__, __LINE__);                        \
	  printf (__VA_ARGS__);                                               \
	  printf ("\n");                                                      \
	}                                                                     \
    }                                                                         \
  while (0)

#define A(a, b, c, d) (((u32) (a) << 24) | ((u32) (b) << 16) | ((c) << 8) | (d))

static void
test_filter (void)
{
  bpa_cap_filter_t f;
  u32 sub = A (100, 65, 76, 61), other = A (100, 65, 76, 62), srv = A (8, 8, 8, 8);

  memset (&f, 0, sizeof (f));
  CHECK (bpa_cap_filter_check (&f) == -1, "no address is refused");
  f.n_addr = BPA_CAP_MAX_ADDR + 1;
  CHECK (bpa_cap_filter_check (&f) == -2, "too many addresses are refused");
  f.n_addr = 1;
  f.addr[0] = 0;
  CHECK (bpa_cap_filter_check (&f) == -3, "a zero address is refused");
  f.addr[0] = sub;
  CHECK (bpa_cap_filter_check (&f) == 0, "one address is a filter");

  CHECK (bpa_cap_match (&f, sub, srv, 17, 3074, 30000) == BPA_CAP_UP,
	 "the subscriber as source is upload");
  CHECK (bpa_cap_match (&f, srv, sub, 17, 30000, 3074) == BPA_CAP_DOWN,
	 "the subscriber as destination is download");
  CHECK (bpa_cap_match (&f, other, srv, 17, 3074, 30000) == BPA_CAP_NONE,
	 "another subscriber is none of it");
  CHECK (bpa_cap_match (&f, other, srv, 17, 1, 2) == BPA_CAP_NONE,
	 "and neither is a packet between two others");

  f.proto = 6;
  CHECK (bpa_cap_match (&f, sub, srv, 17, 1, 2) == BPA_CAP_NONE,
	 "a protocol filter drops the other protocol");
  CHECK (bpa_cap_match (&f, sub, srv, 6, 1, 2) == BPA_CAP_UP,
	 "and keeps its own");
  f.proto = 0;

  f.port = 3074;
  CHECK (bpa_cap_match (&f, sub, srv, 17, 3074, 30000) == BPA_CAP_UP,
	 "the port is the subscriber's side: source port on upload");
  CHECK (bpa_cap_match (&f, sub, srv, 17, 5000, 3074) == BPA_CAP_NONE,
	 "the remote's 3074 does not satisfy it");
  CHECK (bpa_cap_match (&f, srv, sub, 17, 30000, 3074) == BPA_CAP_DOWN,
	 "destination port on download");
  CHECK (bpa_cap_match (&f, srv, sub, 17, 3074, 5000) == BPA_CAP_NONE,
	 "the remote's source 3074 on download is not the subscriber's");
  f.port = 0;

  f.n_addr = 2;
  f.addr[1] = other;
  CHECK (bpa_cap_match (&f, srv, other, 17, 1, 2) == BPA_CAP_DOWN,
	 "a second address is matched");
  CHECK (bpa_cap_match (&f, sub, other, 17, 1, 2) == BPA_CAP_UP,
	 "two filtered addresses: one packet, kept once, as upload");
}

static void
test_ip_offset (void)
{
  u8 eth[64], vlan[64], raw[64], v6[64], mac4[64];

  memset (eth, 0, sizeof (eth));
  memset (vlan, 0, sizeof (vlan));
  memset (raw, 0, sizeof (raw));
  memset (v6, 0, sizeof (v6));
  memset (mac4, 0, sizeof (mac4));
  eth[12] = 0x08; eth[13] = 0x00; eth[14] = 0x45;
  vlan[12] = 0x81; vlan[13] = 0x00; vlan[16] = 0x08; vlan[17] = 0x00;
  vlan[18] = 0x45;
  raw[0] = 0x45;
  v6[12] = 0x86; v6[13] = 0xdd; v6[14] = 0x60;
  /* a destination MAC that begins with 0x4 is not an IP header */
  mac4[0] = 0x45; mac4[12] = 0x08; mac4[13] = 0x00; mac4[14] = 0x45;

  CHECK (bpa_cap_ip_offset (eth, 64) == 14, "Ethernet: the header is at 14");
  CHECK (bpa_cap_ip_offset (vlan, 64) == 18,
	 "Ethernet with a VLAN tag: at 18, the first production box's case");
  CHECK (bpa_cap_ip_offset (raw, 64) == 0, "a midchain starts at the IP header");
  CHECK (bpa_cap_ip_offset (v6, 64) == -1, "IPv6 is not found");
  CHECK (bpa_cap_ip_offset (mac4, 64) == 14,
	 "a MAC beginning with 0x4 does not fool it: the ethertype decides");
  CHECK (bpa_cap_ip_offset (eth, 20) == -1, "a short buffer is not guessed at");
}

static void
test_ring (void)
{
  bpa_cap_ring_t r;
  u8 mem[8 * 512], pkt[300];
  const bpa_cap_rec_t *rec;
  u32 i, n = 0;

  for (i = 0; i < sizeof (pkt); i++)
    pkt[i] = (u8) i;

  CHECK (bpa_cap_clamp_snap (0) == BPA_CAP_DEF_SNAP, "no snaplen asked is the default");
  CHECK (bpa_cap_clamp_snap (10) == BPA_CAP_MIN_SNAP, "a tiny snaplen is raised");
  CHECK (bpa_cap_clamp_snap (9000) == BPA_CAP_MAX_SNAP,
	 "a snaplen above the cap is lowered: no payload kept beyond it");
  CHECK (bpa_cap_slot_size (96) % 8 == 0, "a slot is 8-aligned");

  bpa_cap_ring_init (&r, 4, 96, mem);
  CHECK (bpa_cap_ring_peek (&r) == 0, "an empty ring has nothing");

  CHECK (bpa_cap_ring_put (&r, 1000, BPA_CAP_UP, pkt, 300) == 1, "a packet is kept");
  rec = bpa_cap_ring_peek (&r);
  CHECK (rec && rec->orig_len == 300 && rec->cap_len == 96,
	 "a 300-byte packet is kept as 96 and remembers it was 300");
  CHECK (rec && memcmp ((const u8 *) (rec + 1), pkt, 96) == 0, "the bytes are the first 96");
  CHECK (rec && rec->dir == BPA_CAP_UP && rec->ts_ns == 1000, "direction and time");
  bpa_cap_ring_pop (&r);
  CHECK (bpa_cap_ring_peek (&r) == 0, "popped, empty again");

  CHECK (bpa_cap_ring_put (&r, 2, BPA_CAP_DOWN, pkt, 40) == 1, "a short packet");
  rec = bpa_cap_ring_peek (&r);
  CHECK (rec && rec->cap_len == 40 && rec->orig_len == 40, "a short packet keeps its length");
  bpa_cap_ring_pop (&r);

  for (i = 0; i < 10; i++)
    n += (u32) bpa_cap_ring_put (&r, i, BPA_CAP_UP, pkt, 60);
  CHECK (n == 4, "a ring of 4 keeps 4, kept %u", n);
  CHECK (r.dropped == 6, "and counts the 6 it dropped, counted %lu", (unsigned long) r.dropped);

  for (i = 0; i < 4; i++)
    {
      rec = bpa_cap_ring_peek (&r);
      CHECK (rec && rec->ts_ns == i, "the oldest first, in order");
      bpa_cap_ring_pop (&r);
    }
  CHECK (bpa_cap_ring_peek (&r) == 0, "drained");
  CHECK (bpa_cap_ring_put (&r, 99, BPA_CAP_UP, pkt, 60) == 1, "after a drain it takes more");
  CHECK (r.head > r.n_slots, "the indexes are free-running and wrapped the ring");
}

int
main (void)
{
  test_filter ();
  test_ip_offset ();
  test_ring ();
  printf ("%u checks, %d failures\n", checks, failures);
  printf (failures ? "%d FAILURES\n" : "ALL TESTS PASSED\n", failures);
  return failures ? 1 : 0;
}
