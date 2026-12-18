/*
 * fuzz_ftp64.c - libFuzzer over the FTP ALG's NAT64 readers, the client's
 * commands and the server's replies (#676, experiment 0 of #675). The input's first
 * byte is the parser state, all eight bits of it; the input's length, odd or
 * even, is the retransmission flag; the rest is the TCP payload.
 */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include "bpa_tcp_shim.h"
#include "../../src/plugins/bpa/bpa_ftp.h"
#include "../../src/plugins/bpa/bpa_ftp.c"

int
LLVMFuzzerTestOneInput (const uint8_t *data, size_t size)
{
  static const u8 host6[16] = { 0x20, 0x01, 0x0d, 0xb8, [15] = 5 };
  /* The size bpa_nat64.c's callers give it: a larger one here would hide
   * a write past theirs from ASan (#695). */
  u8 rep[BPA_FTP64_MAX_LINE], state, *pl;
  u32 rep_len = 0, line_len = 0, n;
  u16 port = 0;

  if (size < 1 || size > 65536)
    return 0;
  n = (u32) size - 1;
  pl = malloc (n ? n : 1);
  memcpy (pl, data + 1, n);
  /* The whole byte: bpa_ftp.c keeps the last reply in bits 5-7 of the
   * state, so every value can reach a parser on a real session (#695). */
  state = data[0];
  bpa_ftp64_client (pl, n, &state, host6, rep, &rep_len, &line_len, &port);
  state = data[0];
  bpa_ftp64_server (pl, n, &state, (u8) (size & 1), rep, &rep_len, &line_len);
  free (pl);
  return 0;
}
