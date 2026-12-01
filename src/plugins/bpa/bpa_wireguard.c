/*
 * bpa_wireguard.c - `show bpa wireguard` (#627): each WireGuard peer's
 * state, its current endpoint, its handshake age, the age of the last packet received and sent, its
 * keepalive, and its tunnel's counters, one line a peer.
 *
 * WHY THE PLUGIN READS ANOTHER PLUGIN'S MEMORY. #627 asks for the handshake
 * age on a screen, in SNMP and in the API, and VPP 26.06 keeps it -
 * wg_peer_t.session_derived, written when a handshake completes
 * (wg_timers_session_derived) - but hands it to nobody. Measured on
 * 26.06-release: wireguard_peers_v2_details carries the keys, the endpoint,
 * the allowed prefixes and a flags field of two bits (DEAD, ESTABLISHED);
 * `show wireguard peer` prints the same (and the pre-shared key, in clear);
 * the statistics segment has the nodes' error counters and nothing per
 * peer. The flags do not answer it either: ESTABLISHED is set by the first
 * handshake and cleared only when a key fails, so a peer whose last
 * handshake was eight minutes ago reads exactly like one that rekeyed a
 * second ago. Patching VPP would be a VPP build of our own every release
 * (bpa_transceiver.c's header says why this product does not), so the pool
 * is read where it is: at the offset tools/wg-symbols.sh read out of
 * vpp-dbg for that exact build, after the build-id of the
 * wireguard_plugin.so mapped into this process has been compared with it.
 *
 * ONLY READS, ON THE MAIN THREAD. The peer pool is changed only by the
 * main thread (wg_peer_add and wg_peer_remove are API and CLI handlers),
 * which is the thread running this, so the walk cannot meet a pool being
 * resized. The four timestamps are f64 written by the worker that handled
 * the peer's packets; a read racing a write sees the old or the new value,
 * either of which is a true answer a moment apart. Hence mp-safe: no
 * worker is stopped for it.
 *
 * Every function here is the VPP-facing half and carries `not a unit:`;
 * the line and the arithmetic are bpa_wg.h's, and test/test_bpa_wg.c drives
 * them.
 */

#define _GNU_SOURCE
#include <link.h>
#include <string.h>

#include <vlib/vlib.h>
#include <vnet/vnet.h>
#include <vppinfra/pool.h>

#include "bpa.h"
#include "bpa_xcvr.h"
#include "bpa_wg.h"
#include "bpa_wg_syms.h"

/* VPP's name for a WireGuard tunnel's device class (wireguard_if.c,
 * VNET_DEVICE_CLASS (wg_if_device_class)). A peer whose interface is not of
 * this class was read at an offset that is not a peer's. */
#define BPA_WG_DEV_CLASS "Wireguard Tunnel"

/* More peers than this in the pool is a pointer that is not the pool.
 * VPP's own ceiling is MAX_PEERS (wireguard_peer.c) = 256 * 1024. */
#define BPA_WG_POOL_SANE (256 * 1024)

typedef struct
{
  uword base;
  u8 id[64];
  u32 id_len;
  u8 found;
} bpa_wg_find_t;

/* not a unit: a dl_iterate_phdr callback over the objects mapped into the
 * running VPP; the name test is bpa_wg_is_plugin() and the note walk
 * bpa_xcvr_build_id(), which test/test_bpa_wg.c and test/test_bpa_xcvr.c
 * drive */
static int
bpa_wg_find_plugin (struct dl_phdr_info *info, size_t size, void *arg)
{
  bpa_wg_find_t *f = arg;
  int i;

  if (!bpa_wg_is_plugin (info->dlpi_name))
    return 0;
  f->found = 1;
  f->base = info->dlpi_addr;
  for (i = 0; i < info->dlpi_phnum; i++)
    {
      const ElfW (Phdr) *p = &info->dlpi_phdr[i];
      if (p->p_type != PT_NOTE)
	continue;
      f->id_len = bpa_xcvr_build_id (
	(const u8 *) (info->dlpi_addr + p->p_vaddr), p->p_memsz, f->id,
	sizeof (f->id));
      if (f->id_len)
	break;
    }
  return 1;
}

/* not a unit: reads a field of a peer inside the running VPP's
 * wireguard_plugin.so, at an offset bpa_wg_syms.h holds */
static f64
bpa_wg_f64 (const u8 *peer, uword off)
{
  f64 v;
  clib_memcpy (&v, peer + off, sizeof (v));
  return v;
}

/* not a unit: is `sw_if_index` an interface of this VPP whose device is a
 * WireGuard tunnel - asked of the running interface pool */
static int
bpa_wg_is_tunnel (vnet_main_t *vnm, u32 sw_if_index)
{
  vnet_hw_interface_t *hw;
  vnet_device_class_t *dc;

  if (!vnet_sw_interface_is_valid (vnm, sw_if_index))
    return 0;
  hw = vnet_get_sup_hw_interface (vnm, sw_if_index);
  if (!hw)
    return 0;
  dc = vnet_get_device_class (vnm, hw->dev_class_index);
  return dc && dc->name && !strcmp (dc->name, BPA_WG_DEV_CLASS);
}

/* not a unit: a VLIB_CLI_COMMAND body over the running VPP's peer pool,
 * driven by lab/wireguard.sh - see the header */
static clib_error_t *
bpa_show_wireguard_command_fn (vlib_main_t *vm, unformat_input_t *input,
			       vlib_cli_command_t *cmd)
{
  vnet_main_t *vnm = vnet_get_main ();
  vnet_interface_main_t *im = &vnm->interface_main;
  bpa_wg_find_t f = { 0 };
  u8 *pool;
  f64 now = vlib_time_now (vm);
  u32 i, n, shown = 0, skipped = 0;
  char line[512];

  dl_iterate_phdr (bpa_wg_find_plugin, &f);
  if (!f.found)
    {
      vlib_cli_output (vm, "wireguard: unavailable: the dataplane has no "
			   "wireguard_plugin.so loaded");
      return 0;
    }
  if (!bpa_xcvr_build_id_is (f.id, f.id_len, BPA_WG_SYMS_BUILD_ID))
    {
      /* The refusal that keeps this a read of the right thing: in another
       * build the offset is some other variable, and a pointer read from
       * it is a walk through memory that is not a pool. */
      char got[2 * 64 + 1];
      u32 k;
      for (k = 0; k < f.id_len && k < 64; k++)
	snprintf (got + 2 * k, 3, "%02x", f.id[k]);
      got[2 * k] = 0;
      vlib_cli_output (vm,
		       "wireguard: unavailable: wireguard_plugin.so is build "
		       "%s, the offsets are %s's",
		       f.id_len ? got : "unknown", BPA_WG_SYMS_BUILD_ID);
      return 0;
    }
  clib_memcpy (&pool, (void *) (f.base + BPA_WG_OFF_PEER_POOL),
	       sizeof (pool));
  if (!pool)
    return 0; /* no peer was ever added */
  n = vec_len (pool);
  if (n > BPA_WG_POOL_SANE)
    {
      vlib_cli_output (vm, "wireguard: unavailable: the peer pool's layout "
			   "disagrees (%u entries)",
		       n);
      return 0;
    }
  for (i = 0; i < n; i++)
    {
      const u8 *peer = pool + (uword) i * BPA_WG_PEER_SIZE;
      u32 sw_if_index, flags = 0;
      u16 keepalive, port;
      u8 addr[16];
      char ep[64];
      vlib_counter_t rx = { 0 }, tx = { 0 };
      u8 *name;

      if (pool_is_free_index (pool, i))
	continue;
      clib_memcpy (&sw_if_index, peer + BPA_WG_OFF_WG_SW_IF_INDEX,
		   sizeof (sw_if_index));
      if (!bpa_wg_is_tunnel (vnm, sw_if_index))
	{
	  skipped++;
	  continue;
	}
      clib_memcpy (&keepalive, peer + BPA_WG_OFF_PERSISTENT_KEEPALIVE_INTERVAL,
		   sizeof (keepalive));
      /* flags is an enum, BPA_WG_FLAGS_SIZE bytes; little-endian, so its
       * low bytes are at the offset whatever the width. */
      clib_memcpy (&flags, peer + BPA_WG_OFF_FLAGS,
		   BPA_WG_FLAGS_SIZE < 4 ? BPA_WG_FLAGS_SIZE : 4);
      clib_memcpy (addr, peer + BPA_WG_OFF_DST + BPA_WG_EP_OFF_ADDR, 16);
      clib_memcpy (&port, peer + BPA_WG_OFF_DST + BPA_WG_EP_OFF_PORT,
		   sizeof (port));
      bpa_wg_endpoint_text (ep, sizeof (ep), addr, port);
      vlib_get_combined_counter (
	&im->combined_sw_if_counters[VNET_INTERFACE_COUNTER_RX], sw_if_index,
	&rx);
      vlib_get_combined_counter (
	&im->combined_sw_if_counters[VNET_INTERFACE_COUNTER_TX], sw_if_index,
	&tx);
      name = format (0, "%U%c", format_vnet_sw_if_index_name, vnm,
		     sw_if_index, 0);
      bpa_wg_line (
	line, sizeof (line), i, (char *) name, flags, ep,
	bpa_wg_age (now, bpa_wg_f64 (peer, BPA_WG_OFF_SESSION_DERIVED)),
	bpa_wg_age (now, bpa_wg_f64 (peer, BPA_WG_OFF_LAST_RECEIVED_PACKET)),
	bpa_wg_age (now, bpa_wg_f64 (peer, BPA_WG_OFF_LAST_SENT_PACKET)),
	keepalive, rx.bytes, tx.bytes, rx.packets, tx.packets);
      vec_free (name);
      vlib_cli_output (vm, "%s", line);
      shown++;
    }
  /* Not one peer on a WireGuard tunnel: the offsets do not describe this
   * pool, whatever the build-id said. Said instead of printing nothing,
   * which would read as "no peers". */
  if (skipped && !shown)
    vlib_cli_output (vm, "wireguard: unavailable: the peer pool's layout "
			 "disagrees (no peer is on a WireGuard tunnel)");
  else if (skipped)
    vlib_cli_output (vm, "wireguard: %u peer(s) not shown: their interface "
			 "is not a WireGuard tunnel",
		     skipped);
  return 0;
}

VLIB_CLI_COMMAND (bpa_show_wireguard_command, static) = {
  .path = "show bpa wireguard",
  .short_help = "show bpa wireguard",
  .function = bpa_show_wireguard_command_fn,
  /* Off the worker barrier: see the header. */
  .is_mp_safe = 1,
};
