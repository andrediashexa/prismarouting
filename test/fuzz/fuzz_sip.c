/*
 * fuzz_sip.c - libFuzzer over the SIP ALG's parser and the growth it plans
 * (#676, experiment 0 of #675). The input is a UDP payload: the SIP port is reachable
 * from the internet and scanned continuously (bpa_l4_wire.h says so).
 */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include "bpa_shim.h"
#include "../../src/plugins/bpa/bpa_sip.h"

int
LLVMFuzzerTestOneInput (const uint8_t *data, size_t size)
{
  bpa_sip_msg_t m;
  u8 *pl;
  u32 clen_at = 0;

  if (size > 65535)
    return 0;
  pl = malloc (size ? size : 1);
  memcpy (pl, data, size);
  memset (&m, 0, sizeof (m));
  if (bpa_sip_parse (pl, (u32) size, &m) == BPA_SIP_PARSED)
    {
      bpa_sip_growth (&m, 0x64400005u, &clen_at);
      bpa_sip_our_via (&m, 0xc8000001u, 40000);
    }
  free (pl);
  return 0;
}
