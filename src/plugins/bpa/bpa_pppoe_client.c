/*
 * bpa_pppoe_client.c - a WAN that dials its address by PPPoE (#643): the
 * session's interface in the dataplane, `set bpa pppoe-client` and `show bpa
 * pppoe-client`.
 *
 * WHY NOT VPP's OWN SESSION. A PPPoE session is symmetric on the wire - the
 * peer's MAC, the session id, then PPP - and VPP's pppoe plugin's session
 * object carries the client side as it is: measured in
 * lab/wan-pppoe-client-study.sh, a session pppd dialled and handed to it
 * with `create pppoe session` carried 5 of 5 pings sent by VPP. But the
 * plugin only makes a session for a MAC its link table has learned, from
 * discovery frames that pass through its own pppoe-cp-dispatch (-2,
 * "vnet_pppoe_add_del_session returned -2", without), and its tables are not
 * exported. Learning it there would send the concentrator's PADO and PADS to
 * the BNG's control plane, and list the WAN's session among the
 * subscribers'. So the session's interface is this plugin's: the rewrite,
 * the length fixup and the stacking are the pppoe plugin's own (pppoe.c in
 * VPP 26.06, a midchain adjacency on the WAN's tx), the decapsulation is the
 * guard's (bpa_pppoe_guard.c), and the BNG never sees the WAN.
 *
 * THE INTERFACE OUTLIVES THE SESSION. It is made when the WAN is set to
 * dial and kept through every redial: the routes, the Linux pair and FRR's
 * default through it stay where they are, and the link goes down while
 * there is no session, so a route through it stops resolving and FRR's
 * next default takes over - the way a lost DHCP lease does (#631).
 */

#include <vlib/vlib.h>
#include <vnet/vnet.h>
#include <vnet/ethernet/ethernet.h>
#include <vnet/adj/adj_midchain.h>
#include <vnet/adj/adj_nbr.h>
#include <vnet/fib/fib_table.h>
#include <vnet/fib/fib_entry.h>
#include <vnet/fib/fib_source.h>
#include <vnet/ip/ip4.h>
#include <vnet/ip/ip6.h>

/* libvnet exports it, and VPP 26.06's packages do not ship the header that
 * declares it (vnet/dpo/interface_tx_dpo.h): the pppoe plugin, built in
 * VPP's tree, includes it from there. */
extern void interface_tx_dpo_add_or_lock (dpo_proto_t proto, u32 sw_if_index,
					  dpo_id_t *dpo);
/* The same for vnet/adj/adj_mcast.h. */
extern void adj_mcast_midchain_update_rewrite (adj_index_t adj_index,
					       adj_midchain_fixup_t fixup,
					       const void *fixup_data,
					       adj_flags_t flags, u8 *rewrite,
					       u8 offset, u32 mask);

#include "bpa.h"
#include "bpa_pppoe_guard.h"
#include "bpa_pppoe_client.h"

bpa_pppoe_client_main_t bpa_pppoe_client_main;

#define BPA_PPPOE_CLIENT_MTU 1492 /* RFC 2516: 1500 less the 8 PPPoE adds */

/* not a unit: a device-name formatter VPP calls with a va_list */
static u8 *
format_bpa_pppoe_client_name (u8 *s, va_list *args)
{
  u32 instance = va_arg (*args, u32);
  return format (s, "pppoe-client%u", instance);
}

/* not a unit: VPP calls it on `set interface state`; the link is up only
 * while there is a session, needs the interface table */
static clib_error_t *
bpa_pppoe_client_admin_up_down (vnet_main_t *vnm, u32 hw_if_index, u32 flags)
{
  bpa_pppoe_client_main_t *cm = &bpa_pppoe_client_main;
  bpa_pppoe_client_t *c;
  int up = 0;

  pool_foreach (c, cm->clients)
    if (c->hw_if_index == hw_if_index)
      up = c->up;
  vnet_hw_interface_set_flags (
    vnm, hw_if_index,
    (flags & VNET_SW_INTERFACE_FLAG_ADMIN_UP) && up ?
      VNET_HW_INTERFACE_FLAG_LINK_UP :
      0);
  return 0;
}

/* NO TX FUNCTION, as the pppoe plugin's session class has none: with one,
 * the midchain's packets went to it after ip4-midchain - a device tx that
 * dropped them, 5 pings sent and none on the wire, traced in
 * lab/wan-pppoe-client-study.sh - and not to the WAN's tx they are stacked
 * on. */
VNET_DEVICE_CLASS (bpa_pppoe_client_device_class) = {
  .name = "bpa-pppoe-client",
  .format_device_name = format_bpa_pppoe_client_name,
  .admin_up_down_function = bpa_pppoe_client_admin_up_down,
};

/* not a unit: the client of a session interface, under the interface table */
static bpa_pppoe_client_t *
bpa_pppoe_client_of (u32 sw_if_index)
{
  bpa_pppoe_client_main_t *cm = &bpa_pppoe_client_main;
  bpa_pppoe_client_t *c;
  pool_foreach (c, cm->clients)
    if (c->sw_if_index == sw_if_index)
      return c;
  return 0;
}

/* not a unit: the Ethernet and PPPoE headers of the session, as pppoe.c
 * builds a server session's - VPP calls it with the interface table */
static u8 *
bpa_pppoe_client_build_rewrite (vnet_main_t *vnm, u32 sw_if_index,
				vnet_link_t link_type, const void *dst)
{
  bpa_pppoe_client_t *c = bpa_pppoe_client_of (sw_if_index);
  vnet_sw_interface_t *si;
  vnet_hw_interface_t *hi;
  ethernet_header_t *eh;
  u8 *pp, *rw = 0;
  int len = sizeof (ethernet_header_t) + 8, tagged = 0;

  if (!c)
    return 0;
  si = vnet_get_sw_interface (vnm, c->wan);
  if (si->type == VNET_SW_INTERFACE_TYPE_SUB && si->sub.eth.flags.one_tag)
    {
      len += sizeof (ethernet_vlan_header_t);
      tagged = 1;
    }
  vec_validate_aligned (rw, len - 1, CLIB_CACHE_LINE_BYTES);
  eh = (ethernet_header_t *) rw;
  pp = (u8 *) (eh + 1);
  eh->type = clib_host_to_net_u16 (ETHERNET_TYPE_PPPOE_SESSION);
  if (tagged)
    {
      ethernet_vlan_header_t *vh = (ethernet_vlan_header_t *) (eh + 1);
      eh->type = clib_host_to_net_u16 (ETHERNET_TYPE_VLAN);
      vh->type = clib_host_to_net_u16 (ETHERNET_TYPE_PPPOE_SESSION);
      vh->priority_cfi_and_id = clib_host_to_net_u16 (si->sub.eth.outer_vlan_id);
      pp = (u8 *) (vh + 1);
    }
  hi = vnet_get_sup_hw_interface (vnm, c->wan);
  clib_memcpy (eh->src_address, hi->hw_address, 6);
  clib_memcpy (eh->dst_address, c->peer, 6);
  pp[0] = 0x11; /* version 1, type 1 */
  pp[1] = 0;	/* code: session data */
  *(u16 *) (pp + 2) = clib_host_to_net_u16 (c->session_id);
  *(u16 *) (pp + 4) = 0; /* the length, filled per packet */
  *(u16 *) (pp + 6) = clib_host_to_net_u16 (
    link_type == VNET_LINK_IP6 ? BPA_PPP_IP6 : BPA_PPP_IP4);
  return rw;
}

/* not a unit: per packet, from the adjacency; the PPPoE length is the
 * payload's, the PPP protocol included (RFC 2516), as pppoe_fixup sets it */
static void
bpa_pppoe_client_fixup (vlib_main_t *vm, const ip_adjacency_t *adj,
			vlib_buffer_t *b, const void *data)
{
  uword l2 = (uword) data;
  u8 *pp = vlib_buffer_get_current (b) + l2;
  *(u16 *) (pp + 4) =
    clib_host_to_net_u16 (vlib_buffer_length_in_chain (vm, b) - l2 - 6);
}

/* not a unit: VPP calls it for each adjacency on the interface; stacks the
 * session's rewrite on the WAN's tx, as pppoe_update_adj does */
static void
bpa_pppoe_client_update_adj (vnet_main_t *vnm, u32 sw_if_index, adj_index_t ai)
{
  bpa_pppoe_client_t *c = bpa_pppoe_client_of (sw_if_index);
  ip_adjacency_t *adj = adj_get (ai);
  dpo_id_t dpo = DPO_INVALID;
  vnet_sw_interface_t *si;
  uword l2 = sizeof (ethernet_header_t);

  if (!c)
    return;
  si = vnet_get_sw_interface (vnm, c->wan);
  if (si->type == VNET_SW_INTERFACE_TYPE_SUB && si->sub.eth.flags.one_tag)
    l2 += sizeof (ethernet_vlan_header_t);
  if (adj->lookup_next_index == IP_LOOKUP_NEXT_MCAST)
    adj_mcast_midchain_update_rewrite (
      ai, bpa_pppoe_client_fixup, (void *) l2, ADJ_FLAG_NONE,
      bpa_pppoe_client_build_rewrite (vnm, sw_if_index, adj->ia_link, 0), 0,
      0);
  else
    adj_nbr_midchain_update_rewrite (
      ai, bpa_pppoe_client_fixup, (void *) l2, ADJ_FLAG_NONE,
      bpa_pppoe_client_build_rewrite (vnm, sw_if_index, adj->ia_link, 0));
  interface_tx_dpo_add_or_lock (vnet_link_to_dpo_proto (adj->ia_link),
				c->wan, &dpo);
  adj_nbr_midchain_stack (ai, &dpo);
  dpo_reset (&dpo);
}

VNET_HW_INTERFACE_CLASS (bpa_pppoe_client_hw_class) = {
  .name = "bpa-pppoe-client",
  .build_rewrite = bpa_pppoe_client_build_rewrite,
  .update_adjacency = bpa_pppoe_client_update_adj,
  .flags = VNET_HW_INTERFACE_CLASS_FLAG_P2P,
};

/* not a unit: makes or removes an interface and hooks the guard; needs the
 * dataplane, driven by lab/pppoe-client.sh. Returns a VNET_API_ERROR. */
int
bpa_pppoe_client_add_del (u32 wan, u32 tap, int is_add, u32 *sw_if_index)
{
  bpa_pppoe_client_main_t *cm = &bpa_pppoe_client_main;
  vnet_main_t *vnm = vnet_get_main ();
  bpa_pppoe_client_t *c = bpa_pppoe_client_by (cm->by_wan, wan);
  u32 idx;

  if (!is_add)
    {
      if (!c)
	return VNET_API_ERROR_NO_SUCH_ENTRY;
      cm->by_wan[c->wan] = 0;
      cm->by_tap[c->tap] = 0;
      vnet_sw_interface_set_flags (vnm, c->sw_if_index, 0);
      vnet_reset_interface_l3_output_node (vlib_get_main (), c->sw_if_index);
      vnet_delete_hw_interface (vnm, c->hw_if_index);
      pool_put (cm->clients, c);
      return 0;
    }
  if (c)
    {
      /* The same WAN set again: the pair may have moved, nothing else. */
      if (c->tap != tap)
	{
	  cm->by_tap[c->tap] = 0;
	  c->tap = tap;
	  c->tap_sup = vnet_get_sup_sw_interface (vnm, tap)->sw_if_index;
	  vec_validate (cm->by_tap, tap);
	  cm->by_tap[tap] = c - cm->clients + 1;
	}
      *sw_if_index = c->sw_if_index;
      return 0;
    }
  if (bpa_pppoe_client_by (cm->by_tap, tap) || wan == tap)
    return VNET_API_ERROR_VALUE_EXIST;
  if (bpa_pppoe_guard_hook (vlib_get_main ()))
    return VNET_API_ERROR_FEATURE_DISABLED;
  pool_get_zero (cm->clients, c);
  idx = c - cm->clients;
  c->wan = wan;
  c->tap = tap;
  c->wan_sup = vnet_get_sup_sw_interface (vnm, wan)->sw_if_index;
  c->tap_sup = vnet_get_sup_sw_interface (vnm, tap)->sw_if_index;
  c->hw_if_index = vnet_register_interface (
    vnm, bpa_pppoe_client_device_class.index, idx,
    bpa_pppoe_client_hw_class.index, idx);
  c->sw_if_index = vnet_get_hw_interface (vnm, c->hw_if_index)->sw_if_index;
  vnet_sw_interface_set_mtu (vnm, c->sw_if_index, BPA_PPPOE_CLIENT_MTU);
  /* L3 out through tunnel-output, which takes the midchain's stacked tx, as
   * the pppoe plugin sets for its sessions: without it the packets left by
   * local0-output, "interface is down" (traced, the study's section 6). */
  vnet_set_interface_l3_output_node (vlib_get_main (), c->sw_if_index,
				     (u8 *) "tunnel-output");
  vec_validate (cm->by_wan, wan);
  vec_validate (cm->by_tap, tap);
  cm->by_wan[wan] = idx + 1;
  cm->by_tap[tap] = idx + 1;
  *sw_if_index = c->sw_if_index;
  return 0;
}

/* not a unit: an adjacency walk's callback, rebuilding one rewrite */
static adj_walk_rc_t
bpa_pppoe_client_adj_walk (adj_index_t ai, void *ctx)
{
  bpa_pppoe_client_update_adj (vnet_get_main (), *(u32 *) ctx, ai);
  return ADJ_WALK_RC_CONTINUE;
}

/*
 * THE ROUTES LINUX TOOK AWAY WITHOUT SAYING SO. When the session ends the
 * host's watcher takes the interface's Linux end down, and Linux deletes
 * every route through it with no netlink message - so linux_nl kept the
 * default's path through pppoe-client<n> beside the one zebra installed
 * next (WAN2's, as an add), and the entry kept the ATTACHED flag the
 * session's interface route gave it: a tunnel's destination then resolved
 * as on-link on WAN2, ARP for the hub on WAN2, never answered (measured in
 * lab/pppoe-client.sh, `show ip fib 0.0.0.0/0` with both paths). So the
 * session's end removes the linux_cp sources' paths through the interface
 * here, first - the entry left with none loses the source, and its flags
 * with it - which is what Linux did to its own table.
 */
typedef struct
{
  u32 sw_if_index;
  fib_source_t *srcs;	    /* linux_cp's: lcp-rt, lcp-rt-dynamic */
  fib_node_index_t *feis; /* entries sourced by one of them */
} bpa_pppoe_client_flush_t;

/* not a unit: a fib_source_walk() callback over VPP's registered sources */
static walk_rc_t
bpa_pppoe_client_src_cb (fib_source_t id, const char *name,
			 fib_source_priority_t prio, fib_source_behaviour_t bh,
			 void *ctx)
{
  bpa_pppoe_client_flush_t *f = ctx;
  if (name && strncmp (name, "lcp-rt", 6) == 0)
    vec_add1 (f->srcs, id);
  return WALK_CONTINUE;
}

/* not a unit: a fib_table_walk() callback over a running FIB */
static fib_table_walk_rc_t
bpa_pppoe_client_fei_cb (fib_node_index_t fei, void *ctx)
{
  bpa_pppoe_client_flush_t *f = ctx;
  fib_source_t *src;
  vec_foreach (src, f->srcs)
    if (fib_entry_is_sourced (fei, *src))
      {
	vec_add1 (f->feis, fei);
	break;
      }
  return FIB_TABLE_WALK_CONTINUE;
}

/* not a unit: it edits the running FIB; driven by lab/pppoe-client.sh's
 * concentrator gone, the hub reached over WAN2 */
static void
bpa_pppoe_client_flush_routes (u32 sw_if_index)
{
  bpa_pppoe_client_flush_t f = { .sw_if_index = sw_if_index };
  fib_protocol_t fproto;
  fib_table_t *ft;
  fib_node_index_t *fei;

  fib_source_walk (bpa_pppoe_client_src_cb, &f);
  if (!vec_len (f.srcs))
    return;
  for (fproto = FIB_PROTOCOL_IP4; fproto <= FIB_PROTOCOL_IP6; fproto++)
    {
      u32 *tables = 0, *ti;
      if (fproto == FIB_PROTOCOL_IP4)
	pool_foreach (ft, ip4_main.fibs)
	  vec_add1 (tables, ft->ft_index);
      else
	pool_foreach (ft, ip6_main.fibs)
	  vec_add1 (tables, ft->ft_index);
      vec_foreach (ti, tables)
	{
	  vec_reset_length (f.feis);
	  fib_table_walk (*ti, fproto, bpa_pppoe_client_fei_cb, &f);
	  vec_foreach (fei, f.feis)
	    {
	      fib_route_path_t *rpaths = fib_entry_encode (*fei), *rp,
			       *mine = 0;
	      fib_prefix_t pfx = *fib_entry_get_prefix (*fei);
	      fib_source_t *src;
	      vec_foreach (rp, rpaths)
		if (rp->frp_sw_if_index == sw_if_index)
		  vec_add1 (mine, *rp);
	      if (vec_len (mine))
		vec_foreach (src, f.srcs)
		  if (fib_entry_is_sourced (*fei, *src))
		    fib_table_entry_path_remove2 (*ti, &pfx, *src, mine);
	      vec_free (mine);
	      vec_free (rpaths);
	    }
	}
      vec_free (tables);
    }
  vec_free (f.feis);
  vec_free (f.srcs);
}

/* not a unit: a session given to (or taken from) the dataplane, after
 * pppd's IPCP; needs the adjacency table, driven by lab/pppoe-client.sh */
int
bpa_pppoe_client_session_set (u32 sw_if_index, int up, u16 session_id,
			      const u8 *peer)
{
  vnet_main_t *vnm = vnet_get_main ();
  bpa_pppoe_client_t *c = bpa_pppoe_client_of (sw_if_index);
  u32 admin;

  if (!c)
    return VNET_API_ERROR_INVALID_SW_IF_INDEX;
  if (up && (session_id == 0 || session_id == 0xffff))
    return VNET_API_ERROR_INVALID_VALUE; /* RFC 2516 reserves both */
  if (!up && c->up)
    bpa_pppoe_client_flush_routes (sw_if_index);
  c->up = up != 0;
  if (up)
    {
      c->session_id = session_id;
      clib_memcpy (c->peer, peer, 6);
    }
  /* Every adjacency rebuilt with the new peer and session id. Walked, not
   * vnet_update_adjacency_for_sw_interface(), which rebuilds the ONE
   * adjacency it is given: given none, it took VPP down (SIGSEGV in
   * update_adj, measured on the first run of the study). */
  adj_nbr_walk (sw_if_index, FIB_PROTOCOL_IP4, bpa_pppoe_client_adj_walk,
		&sw_if_index);
  adj_nbr_walk (sw_if_index, FIB_PROTOCOL_IP6, bpa_pppoe_client_adj_walk,
		&sw_if_index);
  admin = vnet_sw_interface_get_flags (vnm, sw_if_index) &
	  VNET_SW_INTERFACE_FLAG_ADMIN_UP;
  vnet_hw_interface_set_flags (vnm, c->hw_if_index,
			       admin && c->up ? VNET_HW_INTERFACE_FLAG_LINK_UP :
						0);
  return 0;
}

/* not a unit: a VLIB_CLI_COMMAND body, driven by lab/pppoe-client.sh */
static clib_error_t *
bpa_set_pppoe_client_command_fn (vlib_main_t *vm, unformat_input_t *input,
				 vlib_cli_command_t *cmd)
{
  bpa_pppoe_client_main_t *cm = &bpa_pppoe_client_main;
  vnet_main_t *vnm = vnet_get_main ();
  unformat_input_t _line, *line = &_line;
  u32 wan = ~0, tap = ~0, sid = 0, sw = ~0;
  u8 peer[6] = { 0 };
  int del = 0, session = -1, rv;
  clib_error_t *error = 0;

  if (!unformat_user (input, unformat_line_input, line))
    return clib_error_return (0, "set bpa pppoe-client <wan> ...");
  while (unformat_check_input (line) != UNFORMAT_END_OF_INPUT)
    {
      if (unformat (line, "tap %U", unformat_vnet_sw_interface, vnm, &tap))
	;
      else if (unformat (line, "session down"))
	session = 0;
      else if (unformat (line, "session %u peer %U", &sid,
			 unformat_ethernet_address, peer))
	session = 1;
      else if (unformat (line, "del"))
	del = 1;
      else if (wan == ~0 &&
	       unformat (line, "%U", unformat_vnet_sw_interface, vnm, &wan))
	;
      else
	{
	  error = clib_error_return (0, "unknown input '%U'",
				     format_unformat_error, line);
	  goto done;
	}
    }
  if (wan == ~0)
    {
      error = clib_error_return (0, "which WAN interface");
      goto done;
    }
  if (del || tap != ~0)
    {
      rv = bpa_pppoe_client_add_del (wan, tap, !del, &sw);
      if (rv)
	{
	  error = clib_error_return (0, "pppoe-client: error %d", rv);
	  goto done;
	}
      if (!del)
	vlib_cli_output (vm, "%U", format_vnet_sw_if_index_name, vnm, sw);
    }
  if (session >= 0)
    {
      bpa_pppoe_client_t *c = bpa_pppoe_client_by (cm->by_wan, wan);
      if (!c)
	{
	  error = clib_error_return (0, "%U does not dial: no tap given",
				     format_vnet_sw_if_index_name, vnm, wan);
	  goto done;
	}
      rv = bpa_pppoe_client_session_set (c->sw_if_index, session, (u16) sid,
					 peer);
      if (rv)
	error = clib_error_return (0, "session: error %d", rv);
    }
done:
  unformat_free (line);
  return error;
}

VLIB_CLI_COMMAND (bpa_set_pppoe_client_command, static) = {
  .path = "set bpa pppoe-client",
  .short_help = "set bpa pppoe-client <wan> [tap <pair>] "
		"[session <id> peer <mac> | session down] [del]",
  .function = bpa_set_pppoe_client_command_fn,
};

/* not a unit: a VLIB_CLI_COMMAND body, driven by lab/pppoe-client.sh -
 * whose lines it reads by these words */
static clib_error_t *
bpa_show_pppoe_client_command_fn (vlib_main_t *vm, unformat_input_t *input,
				  vlib_cli_command_t *cmd)
{
  bpa_pppoe_client_main_t *cm = &bpa_pppoe_client_main;
  vnet_main_t *vnm = vnet_get_main ();
  bpa_pppoe_client_t *c;

  if (pool_elts (cm->clients) == 0)
    {
      vlib_cli_output (vm, "pppoe-client: none");
      return 0;
    }
  pool_foreach (c, cm->clients)
    {
      vlib_cli_output (vm, "%U wan %U pair %U %s", format_vnet_sw_if_index_name,
		       vnm, c->sw_if_index, format_vnet_sw_if_index_name, vnm,
		       c->wan, format_vnet_sw_if_index_name, vnm, c->tap,
		       c->up ? "up" : "down");
      if (c->up)
	vlib_cli_output (vm, "  session %u peer %U", c->session_id,
			 format_ethernet_address, c->peer);
    }
  return 0;
}

VLIB_CLI_COMMAND (bpa_show_pppoe_client_command, static) = {
  .path = "show bpa pppoe-client",
  .short_help = "show bpa pppoe-client",
  .function = bpa_show_pppoe_client_command_fn,
};
