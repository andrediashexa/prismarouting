/*
 * bpa_ipsec.c - `bpa ipsec restack <interface> sa <id>` (#628): put an IPsec
 * interface's adjacencies on its outbound SA's CURRENT far end.
 *
 * WHY THE PLUGIN DOES THIS. VPP 26.06 stacks an IPsec interface's adjacency
 * on its outbound SA's tunnel destination through a midchain delegate
 * (ipsec_itf.c, ipsec_itf_adj_stack -> adj_midchain_delegate_stack), and a
 * delegate, once made, tracks the destination it was made with for the
 * adjacency's whole life: adj_midchain_delegate_stack reuses an existing
 * delegate and ignores the prefix it is handed, and unstack leaves the
 * delegate in place (adj_midchain_delegate.c). So the far end of a tunnel
 * whose peer moves to another address - a branch whose line got a new one -
 * can never change. Measured in lab/ipsec.sh: charon followed the branch to
 * 192.0.2.4, prisma-ike-sync gave the dataplane the new outbound SA and made
 * the protection again from nothing, and box a still ARPed for 192.0.2.3:
 * the adjacency was stacked on the old address. Removing the delegate first
 * (adj_midchain_delegate_remove) and stacking again makes a new one, which
 * tracks the new address. prisma-ike-sync (src/ike/ikesync.py) asks for this
 * whenever a tunnel's outbound SA reaches another address than the one
 * before it.
 *
 * ON THE MAIN THREAD, under the barrier: it changes adjacencies the workers
 * forward through, as VPP's own protection updates do. Both functions are
 * VPP's graph and carry `not a unit:`; lab/ipsec.sh drives them.
 */

#include <vlib/vlib.h>
#include <vnet/vnet.h>
#include <vnet/adj/adj.h>
#include <vnet/adj/adj_nbr.h>
#include <vnet/fib/fib_types.h>
#include <vnet/ipsec/ipsec.h>

#include "bpa.h"

/* Exported by libvnet, declared in headers vpp-dev does not install
 * (adj_midchain_delegate.h, ipsec_itf.h). */
extern void adj_midchain_delegate_remove (adj_index_t ai);
extern void ipsec_itf_adj_stack (adj_index_t ai, u32 sai);

typedef struct
{
  u32 sa_index;
  u32 n;
} bpa_ipsec_restack_t;

/* not a unit: an adj_nbr_walk callback over the running FIB's adjacencies;
 * lab/ipsec.sh's "new address" rows drive it */
static adj_walk_rc_t
bpa_ipsec_restack_one (adj_index_t ai, void *arg)
{
  bpa_ipsec_restack_t *r = arg;

  adj_midchain_delegate_remove (ai);
  ipsec_itf_adj_stack (ai, r->sa_index);
  r->n++;
  return ADJ_WALK_RC_CONTINUE;
}

/* not a unit: a VLIB_CLI_COMMAND body over the running VPP's interfaces,
 * SAD and FIB, driven by lab/ipsec.sh - see the header */
static clib_error_t *
bpa_ipsec_restack_command_fn (vlib_main_t *vm, unformat_input_t *input,
			      vlib_cli_command_t *cmd)
{
  vnet_main_t *vnm = vnet_get_main ();
  ipsec_main_t *im = &ipsec_main;
  bpa_ipsec_restack_t r = { .sa_index = ~0, .n = 0 };
  u32 sw_if_index = ~0, sa_id = ~0;
  fib_protocol_t proto;
  uword *p;

  if (!unformat (input, "%U sa %u", unformat_vnet_sw_interface, vnm,
		 &sw_if_index, &sa_id))
    return clib_error_return (0, "expected: bpa ipsec restack <interface> "
				 "sa <id>");
  p = hash_get (im->sa_index_by_sa_id, sa_id);
  if (!p)
    return clib_error_return (0, "no SA %u", sa_id);
  r.sa_index = p[0];
  FOR_EACH_FIB_IP_PROTOCOL (proto)
  {
    adj_nbr_walk (sw_if_index, proto, bpa_ipsec_restack_one, &r);
  }
  vlib_cli_output (vm, "restacked %u adjacency(ies) of %U on SA %u", r.n,
		   format_vnet_sw_if_index_name, vnm, sw_if_index, sa_id);
  return 0;
}

VLIB_CLI_COMMAND (bpa_ipsec_restack_command, static) = {
  .path = "bpa ipsec restack",
  .short_help = "bpa ipsec restack <interface> sa <id>",
  .function = bpa_ipsec_restack_command_fn,
};
