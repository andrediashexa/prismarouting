/*
 * fuzz_rtsp.c - libFuzzer over the RTSP ALG's client_port reader, both
 * directions (#676, experiment 0 of #675). The input is a TCP payload.
 */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include "bpa_shim.h"
#include "../../src/plugins/bpa/bpa_rtsp.h"

int
LLVMFuzzerTestOneInput (const uint8_t *data, size_t size)
{
  bpa_rtsp_pair_t cp;
  u8 *pl;

  if (size > 65535)
    return 0;
  pl = malloc (size ? size : 1);
  memcpy (pl, data, size);
  bpa_rtsp_client_port (pl, (u32) size, 0, &cp);
  bpa_rtsp_client_port (pl, (u32) size, 1, &cp);
  free (pl);
  return 0;
}
