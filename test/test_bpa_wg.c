/*
 * test_bpa_wg.c - what `show bpa wireguard` decides (#627): which mapped
 * object is the WireGuard plugin, how old a timestamp is, and the line a
 * peer is printed as.
 *
 * WHY THESE. The handshake age is the one number #627 adds that VPP does
 * not say itself, and the three readers (the VTY, the API, the SNMP agent)
 * believe whatever the line says. A zero timestamp - VPP's "never" - read
 * as an age would be a peer that never shook hands reported as one that did
 * at boot; a worker's clock a hair ahead of the main thread's, read as a
 * negative age cast to unsigned, would be a handshake 584 billion years old.
 * The build-id comparison it relies on is test_bpa_xcvr.c's.
 */

#include <stdio.h>
#include <string.h>
#include "bpa_shim.h"
#include "../src/plugins/bpa/bpa_xcvr.h"
#include "../src/plugins/bpa/bpa_wg.h"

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

int
main (void)
{
  char buf[512], t[24];

  printf ("=== bpa_wg_age: VPP's 0 is never, and an age is never negative\n");
  CHECK (bpa_wg_age (1000.0, 0) == -1, "a zero timestamp is not never");
  CHECK (bpa_wg_age (1000.0, 990.5) == 9.5, "an age is now minus then");
  CHECK (bpa_wg_age (1000.0, 1000.0) == 0, "this instant is not 0");
  CHECK (bpa_wg_age (1000.0, 1000.001) == 0,
	 "a worker's clock ahead of the main thread's gave %f",
	 bpa_wg_age (1000.0, 1000.001));
  /* vlib time starts near 0 at boot, so a handshake in the first second
   * is a small positive number, not "never". */
  CHECK (bpa_wg_age (5.0, 0.25) == 4.75, "a handshake at 0.25 s was lost");
  printf ("  [ ok ] never, now minus then, the clock skew, the first second\n");

  printf ("\n=== bpa_wg_age_text: floored whole seconds, or never\n");
  CHECK (!strcmp (bpa_wg_age_text (t, sizeof (t), -1), "never"),
	 "never gave '%s'", t);
  CHECK (!strcmp (bpa_wg_age_text (t, sizeof (t), 9.99), "9"),
	 "9.99 s gave '%s', not floored", t);
  CHECK (!strcmp (bpa_wg_age_text (t, sizeof (t), 0), "0"), "0 gave '%s'",
	 t);
  CHECK (!strcmp (bpa_wg_age_text (t, sizeof (t), 86400.0 * 400), "34560000"),
	 "400 days gave '%s'", t);
  printf ("  [ ok ] never, floor, zero, a long uptime\n");

  printf ("\n=== bpa_wg_is_plugin: the WireGuard plugin and nothing like it\n");
  CHECK (bpa_wg_is_plugin (
	   "/usr/lib/x86_64-linux-gnu/vpp_plugins/wireguard_plugin.so"),
	 "the installed plugin was not recognised");
  CHECK (!bpa_wg_is_plugin (
	   "/usr/lib/x86_64-linux-gnu/vpp_plugins/wireguard_plugin.so.1"),
	 "a name with a suffix was taken");
  CHECK (!bpa_wg_is_plugin ("/usr/lib/vpp_plugins/xwireguard_plugin.so"),
	 "a name ending in the same letters was taken");
  CHECK (!bpa_wg_is_plugin ("wireguard_plugin.so"),
	 "a bare name (no directory) was taken: VPP loads by path");
  CHECK (!bpa_wg_is_plugin (""), "the main program's empty name was taken");
  CHECK (!bpa_wg_is_plugin (0), "a null name was taken");
  printf ("  [ ok ] by path, whole name only\n");

  printf ("\n=== bpa_wg_state: dead first, then established, else trying\n");
  CHECK (!strcmp (bpa_wg_state (0), "handshaking"), "no flag: %s",
	 bpa_wg_state (0));
  CHECK (!strcmp (bpa_wg_state (2), "established"), "ESTABLISHED: %s",
	 bpa_wg_state (2));
  CHECK (!strcmp (bpa_wg_state (1), "dead"), "DEAD: %s", bpa_wg_state (1));
  CHECK (!strcmp (bpa_wg_state (3), "dead"), "both read as %s",
	 bpa_wg_state (3));
  CHECK (!strcmp (bpa_wg_state (0xfc), "handshaking"),
	 "bits VPP does not define were read as a state: %s",
	 bpa_wg_state (0xfc));
  printf ("  [ ok ] the three words, dead winning a race\n");

  printf ("\n=== bpa_wg_endpoint_text: IPv4, IPv6, and none\n");
  {
    u8 a[16] = { 0 };
    char e[64];
    CHECK (!strcmp (bpa_wg_endpoint_text (e, sizeof (e), a, 0), "-"),
	   "no endpoint gave '%s'", e);
    CHECK (!strcmp (bpa_wg_endpoint_text (e, sizeof (e), a, 51820), "-"),
	   "a port with no address gave '%s'", e);
    a[12] = 192, a[13] = 0, a[14] = 2, a[15] = 2;
    CHECK (!strcmp (bpa_wg_endpoint_text (e, sizeof (e), a, 51820),
		    "192.0.2.2:51820"),
	   "IPv4 gave '%s'", e);
    a[15] = 0;
    a[12] = 0; /* 0.0.2.0: still IPv4, the first twelve are zero */
    CHECK (!strcmp (bpa_wg_endpoint_text (e, sizeof (e), a, 1), "0.0.2.0:1"),
	   "an IPv4 address with a zero first byte gave '%s'", e);
    memset (a, 0, 16);
    a[0] = 0x20, a[1] = 0x01, a[2] = 0x0d, a[3] = 0xb8, a[15] = 2;
    CHECK (!strcmp (bpa_wg_endpoint_text (e, sizeof (e), a, 65535),
		    "[2001:db8::2]:65535"),
	   "IPv6 gave '%s'", e);
  }
  printf ("  [ ok ] none, v4, v4 with a zero byte, v6 in brackets\n");

  printf ("\n=== bpa_wg_line: the contract three readers parse\n");
  bpa_wg_line (buf, sizeof (buf), 3, "tun2", 2, "192.0.2.2:51820", 4.9, 0.2,
	       -1, 25, 1180, 2360, 10, 20);
  CHECK (!strcmp (buf, "peer 3 interface tun2 state established endpoint "
		       "192.0.2.2:51820 handshake 4 received 0 sent never "
		       "keepalive 25 rx-bytes 1180 tx-bytes 2360 "
		       "rx-packets 10 tx-packets 20"),
	 "the line was '%s'", buf);
  bpa_wg_line (buf, sizeof (buf), 0, "tun1023", 0, "-", -1, -1, -1, 0,
	       18446744073709551615ULL, 0, 0, 0);
  CHECK (strstr (buf, "handshake never received never sent never "
		      "keepalive 0 rx-bytes 18446744073709551615 ")
	   != 0,
	 "a peer that never shook hands, at a full 64-bit counter: '%s'", buf);
  {
    /* Pairs: an even number of words, each value right after its key. */
    char copy[512], *w, *save;
    int words = 0;
    strcpy (copy, buf);
    for (w = strtok_r (copy, " ", &save); w; w = strtok_r (0, " ", &save))
      words++;
    CHECK (words == 24, "the line has %d words, not 12 pairs", words);
    CHECK (strstr (buf, "state handshaking endpoint - ") != 0,
	   "a peer with no endpoint yet: '%s'", buf);
  }
  printf ("  [ ok ] the exact line, never, 64-bit counters, twelve pairs\n");

  printf ("\n%u check(s)\n", checks);
  if (failures == 0)
    {
      printf ("ALL TESTS PASSED\n");
      return 0;
    }
  printf ("%d FAILURES\n", failures);
  return 1;
}
