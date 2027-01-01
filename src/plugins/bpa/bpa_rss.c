/*
 * bpa_rss.c - gives each receive queue of a card to the worker that owns the
 * subscribers arriving on it (#29). The reason, the arithmetic and its tests
 * are in bpa_rsskey.h; here is what needs VPP: which cards, and when.
 *
 * WHEN A CARD CANNOT BE ALIGNED IT IS LEFT, OR PUT BACK, AS THE DRIVER HAS
 * IT, and `show bpa rss` says why. Nothing is lost by that: the handoff
 * nodes carry every packet to its owner, as they always did.
 */
#include <vnet/vnet.h>
#include <vnet/interface/rx_queue_funcs.h>
#include "bpa.h"
#include "bpa_workers.h"
#include "bpa_rsskey.h"
#include "bpa_rss.h"

int bpa_rss_on = 0;

/* One card, by hw_if_index. */
typedef struct
{
  u32 n_in, n_out; /* interfaces over it the CGNAT is on, each way */
  u32 bits, phase; /* what the card has now; bits 0 is the driver's own */
  u8 by_dst;
  u8 why[120];
} bpa_rss_card_t;

static bpa_rss_card_t *bpa_rss_cards;

/* not a unit: it walks bpa_main's pools; what it asks of each is in
 * bpa_rsskey.h, under test/test_bpa_rsskey.c */
static const char *
bpa_rss_want (const bpa_rss_card_t *c, vnet_hw_interface_t *hi, u32 *bits,
	      u32 *phase)
{
  bpa_main_t *bm = &bpa_main;
  bpa_pool_t *p;
  const char *why;

  *bits = 0;
  *phase = ~0u;
  if (!bpa_rss_on)
    return "startup.conf does not ask for it";
  if (c->n_in && c->n_out)
    return "subscribers and the Internet arrive on the same card";
  if (!pool_elts (bm->pools))
    return "there is no pool";
  *bits = bpa_rss_bits (bm->n_workers, vec_len (hi->rx_queue_indices));
  if (!*bits)
    return "it takes one queue a worker, and 2, 4, 8 or 16 workers";
  pool_foreach (p, bm->pools)
    {
      /* The subscribers' card is spread by their own address, and how the
       * public side is cut is nothing to it. */
      if (c->n_out && (why = bpa_rss_pool_refusal (p, bm->n_workers)))
	goto no;
      if (bpa_rss_phase (c->n_out ? &p->outside : &p->inside, bm->n_workers,
			 phase))
	{
	  why = "the pools' ranges start on different boundaries";
	  goto no;
	}
    }
  if (*phase == ~0u)
    *phase = 0; /* NAT64 pools only: their inside is not IPv4 */
  return 0;
no:
  *bits = 0;
  return why;
}

/* not a unit: VPP's queue placement and DPDK's port - see the header */
static void
bpa_rss_apply (u32 hw_if_index)
{
  vnet_main_t *vnm = vnet_get_main ();
  bpa_rss_card_t *c = vec_elt_at_index (bpa_rss_cards, hw_if_index);
  vnet_hw_interface_t *hi = vnet_get_hw_interface_or_null (vnm, hw_if_index);
  bpa_main_t *bm = &bpa_main;
  u32 bits, phase, by_dst = c->n_out != 0, *qi;
  const char *why;

  if (!hi || (!c->n_in && !c->n_out && !c->bits))
    return;
  why = bpa_rss_want (c, hi, &bits, &phase);
  if (!c->n_in && !c->n_out)
    bits = 0, why = "the CGNAT is not on it";
  if (bits && bits == c->bits && phase == c->phase && by_dst == c->by_dst)
    return;
  if ((bits || c->bits) && bpa_dpdk_rss_key (hi, bits, by_dst, &why))
    bits = 0;
  c->bits = bits;
  c->phase = phase;
  c->by_dst = by_dst;
  snprintf ((char *) c->why, sizeof (c->why), "%s", why ? why : "");
  if (!bits)
    return;
  vec_foreach (qi, hi->rx_queue_indices)
    {
      vnet_hw_if_rx_queue_t *q = vnet_hw_if_get_rx_queue (vnm, qi[0]);
      u32 owner = (bpa_rss_low_bits_of (q->queue_id, bits) + phase)
		  & (bm->n_workers - 1);

      vnet_hw_if_set_rx_queue_thread_index (
	vnm, qi[0], bpa_thread_of_wid (bm->owner_wid[owner]));
    }
  vnet_hw_if_update_runtime_data (vnm, hw_if_index);
}

/* not a unit: counts attachments on VPP's interfaces - see the header */
void
bpa_rss_interface_update (u32 sw_if_index, int is_inside, int enable)
{
  vnet_hw_interface_t *hi =
    vnet_get_sup_hw_interface (vnet_get_main (), sw_if_index);
  bpa_rss_card_t *c;
  u32 *n;

  if (!hi)
    return;
  vec_validate (bpa_rss_cards, hi->hw_if_index);
  c = vec_elt_at_index (bpa_rss_cards, hi->hw_if_index);
  n = is_inside ? &c->n_in : &c->n_out;
  if (enable)
    n[0]++;
  else if (n[0])
    n[0]--;
  bpa_rss_apply (hi->hw_if_index);
}

/* not a unit: a walk over the cards - see the header */
void
bpa_rss_refresh (void)
{
  u32 i;

  vec_foreach_index (i, bpa_rss_cards)
    bpa_rss_apply (i);
}

/* not a unit: a VLIB_CLI_COMMAND body, driven by the labs */
static clib_error_t *
bpa_show_rss_command_fn (vlib_main_t *vm, unformat_input_t *input,
			 vlib_cli_command_t *cmd)
{
  vnet_main_t *vnm = vnet_get_main ();
  bpa_rss_card_t *c;

  vec_foreach (c, bpa_rss_cards)
    {
      vnet_hw_interface_t *hi =
	vnet_get_hw_interface_or_null (vnm, c - bpa_rss_cards);

      if (!hi || (!c->n_in && !c->n_out))
	continue;
      if (c->bits)
	vlib_cli_output (vm, "%v: each worker polls its own, by the %s address",
			 hi->name, c->by_dst ? "public" : "subscriber's");
      else
	vlib_cli_output (vm, "%v: handed over, %s", hi->name, c->why);
    }
  return 0;
}

VLIB_CLI_COMMAND (bpa_show_rss_command, static) = {
  .path = "show bpa rss",
  .short_help = "show bpa rss",
  .function = bpa_show_rss_command_fn,
};
