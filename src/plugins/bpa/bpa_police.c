/*
 * bpa_police.c - FlowSpec's rates and markings, metered once for every worker
 * (#759).
 *
 * WHY THIS NODE EXISTS. VPP's own, ip4-policer-classify, looks a packet up in
 * the interface's classifier tables and meters it by the policer the session
 * names, on whatever worker it is, with no lock: policer.h says the policer is
 * to be used with one, or from one thread. Measured on VPP 26.06 with 512-byte
 * packets on every worker, a rate of 1 Gb/s with 10 offered:
 *
 *   workers    passed, VPP's node
 *     2          9.07 Gb/s
 *     4          8.70 Gb/s
 *
 * and exact with one. bpa_police.h says how the bucket fills by itself.
 *
 * It is the same lookup, on the same tables, in the same place of the arc, by
 * the same policers and into the same counters: what builds the tables and
 * what reads the counters does not change. What does is the lock, taken once
 * for each run of packets of one policer, and the clock, that does not go back.
 *
 * And it says which table an interface has. VPP's policer_classify_dump takes
 * a vector's length from the middle of it and must not be sent.
 */
#include <vlib/vlib.h>
#include <vnet/vnet.h>
#include <vnet/feature/feature.h>
#include <vnet/ip/ip.h>
#include <vnet/classify/vnet_classify.h>
#include <vpp_plugins/policer/policer.h>
#include "bpa_police.h"
#include "bpa.h"

#define BPA_POLICE_LOCKS 256

typedef struct
{
  CLIB_CACHE_LINE_ALIGN_MARK (cacheline0);
  u32 taken;
} bpa_police_lock_t;

typedef struct
{
  /* the classifier table of an interface, by family: ~0 for none */
  u32 *table[2];
  policer_main_t *policers;
  vlib_combined_counter_main_t *counters;
  /* A lock by the low bits of the policer's index. Two policers that share
   * one wait for each other and are metered right all the same. */
  bpa_police_lock_t lock[BPA_POLICE_LOCKS];
} bpa_police_main_t;

static bpa_police_main_t bpa_police_main;

#define foreach_bpa_police_error                                              \
  _ (DROP, "packets over a rate, dropped", INFO)                              \
  _ (GONE, "packets of a rule whose policer is gone", ERROR)

typedef enum
{
#define _(sym, str, sev) BPA_POLICE_ERROR_##sym,
  foreach_bpa_police_error
#undef _
    BPA_POLICE_N_ERROR,
} bpa_police_error_t;

static vlib_error_desc_t bpa_police_error_counters[] = {
#define _(sym, str, sev) { #sym, str, VL_COUNTER_SEVERITY_##sev },
  foreach_bpa_police_error
#undef _
};

typedef enum
{
  BPA_POLICE_NEXT_DROP,
  BPA_POLICE_N_NEXT,
} bpa_police_next_t;

typedef struct
{
  u32 sw_if_index;
  u32 table;
  u32 policer;
  u8 dropped;
} bpa_police_trace_t;

/* not a unit: a VPP format function over a va_list; `show trace` reads it. */
static u8 *
format_bpa_police_trace (u8 *s, va_list *args)
{
  CLIB_UNUSED (vlib_main_t * vm) = va_arg (*args, vlib_main_t *);
  CLIB_UNUSED (vlib_node_t * node) = va_arg (*args, vlib_node_t *);
  bpa_police_trace_t *t = va_arg (*args, bpa_police_trace_t *);

  return format (s, "BPA police: sw_if_index %d table %d policer %d%s",
		 t->sw_if_index, t->table, t->policer,
		 t->dropped ? ", dropped" : "");
}

/* The policer the first session that matches names, ~0 for none.
 * not a unit: VPP's classifier tables; lab/flowspec.sh and
 * lab/flowspec-rate.sh send it packets. */
static_always_inline u32
bpa_police_lookup (vlib_buffer_t *b, u32 table, f64 now)
{
  while (table != ~0)
    {
      vnet_classify_table_t *t = vnet_classify_table_get (table);
      vnet_classify_entry_t *e = vnet_classify_find_entry_inline (
	t, b->data, vnet_classify_hash_packet_inline (t, b->data), now);

      if (e)
	return e->next_index;
      table = t->next_table_index;
    }
  return ~0;
}

/* The DSCP of the packet, its checksum with it.
 * not a unit: writes a vlib buffer; lab/flowspec.sh reads the mark at the far
 * end. */
static_always_inline void
bpa_police_mark (vlib_buffer_t *b, ip_dscp_t dscp, int is_ip6)
{
  if (is_ip6)
    ip6_set_dscp_network_order (vlib_buffer_get_current (b), dscp);
  else
    {
      ip4_header_t *ip = vlib_buffer_get_current (b);

      ip4_header_set_dscp (ip, dscp);
      ip->checksum = ip4_header_checksum (ip);
    }
}

/* not a unit: a VPP node; lab/flowspec-rate.sh measures it on 1, 2 and 4
 * workers. */
static_always_inline uword
bpa_police_inline (vlib_main_t *vm, vlib_node_runtime_t *node,
		   vlib_frame_t *frame, int is_ip6)
{
  bpa_police_main_t *pm = &bpa_police_main;
  vlib_buffer_t *bufs[VLIB_FRAME_SIZE];
  u16 nexts[VLIB_FRAME_SIZE];
  u32 found[VLIB_FRAME_SIZE], *from = vlib_frame_vector_args (frame);
  u32 n = frame->n_vectors, i, run;
  policer_t *all = pm->policers->policers;
  f64 now = vlib_time_now (vm);

  vlib_get_buffers (vm, from, bufs, n);

  for (i = 0; i < n; i++)
    {
      u32 sw = vnet_buffer (bufs[i])->sw_if_index[VLIB_RX], next = 0;

      if (i + 4 < n)
	{
	  vlib_prefetch_buffer_header (bufs[i + 4], LOAD);
	  CLIB_PREFETCH (bufs[i + 4]->data, CLIB_CACHE_LINE_BYTES, LOAD);
	}
      found[i] = bpa_police_lookup (bufs[i], pm->table[is_ip6][sw], now);
      vnet_feature_next (&next, bufs[i]);
      nexts[i] = next;
    }

  for (i = 0; i < n; i += run)
    {
      u32 idx = found[i], j, res;
      bpa_police_lock_t *l;
      policer_t *p;

      run = bpa_police_run (found + i, n - i);
      if (idx == ~0)
	continue;
      if (PREDICT_FALSE (pool_is_free_index (all, idx)))
	{
	  /* A session outlived its policer. The rule asked for less traffic,
	   * not for more: what it matched does not go on unmetered. */
	  for (j = i; j < i + run; j++)
	    {
	      nexts[j] = BPA_POLICE_NEXT_DROP;
	      bufs[j]->error = node->errors[BPA_POLICE_ERROR_GONE];
	    }
	  continue;
	}

      p = pool_elt_at_index (all, idx);
      l = &pm->lock[idx & (BPA_POLICE_LOCKS - 1)];
      CLIB_SPINLOCK_LOCK (l->taken);
      {
	/* Read under the lock: before it, another worker may have written a
	 * later one while this one waited. */
	u64 t = bpa_police_time (clib_cpu_time_now () >>
				   POLICER_TICKS_PER_PERIOD_SHIFT,
				 p->last_update_time);
	for (j = i; j < i + run; j++)
	  found[j] = vnet_police_packet (
	    p, vlib_buffer_length_in_chain (vm, bufs[j]), POLICE_CONFORM, t);
      }
      CLIB_SPINLOCK_UNLOCK (l->taken);

      for (j = i; j < i + run; j++)
	{
	  res = found[j];
	  vlib_increment_combined_counter (
	    &pm->counters[res], vm->thread_index, idx, 1,
	    vlib_buffer_length_in_chain (vm, bufs[j]));
	  if (p->action[res] == QOS_ACTION_DROP)
	    {
	      nexts[j] = BPA_POLICE_NEXT_DROP;
	      bufs[j]->error = node->errors[BPA_POLICE_ERROR_DROP];
	    }
	  else if (p->action[res] == QOS_ACTION_MARK_AND_TRANSMIT)
	    bpa_police_mark (bufs[j], p->mark_dscp[res], is_ip6);
	  found[j] = idx;
	}
    }

  if (PREDICT_FALSE (node->flags & VLIB_NODE_FLAG_TRACE))
    for (i = 0; i < n; i++)
      if (bufs[i]->flags & VLIB_BUFFER_IS_TRACED)
	{
	  bpa_police_trace_t *t = vlib_add_trace (vm, node, bufs[i], sizeof (*t));

	  t->sw_if_index = vnet_buffer (bufs[i])->sw_if_index[VLIB_RX];
	  t->table = pm->table[is_ip6][t->sw_if_index];
	  t->policer = found[i];
	  t->dropped = nexts[i] == BPA_POLICE_NEXT_DROP;
	}

  /* The drops are counted by the error each buffer carries. */
  vlib_buffer_enqueue_to_next (vm, node, from, nexts, n);
  return n;
}

VLIB_NODE_FN (bpa_ip4_police_node)
(vlib_main_t *vm, vlib_node_runtime_t *node, vlib_frame_t *frame)
{
  return bpa_police_inline (vm, node, frame, 0);
}

VLIB_NODE_FN (bpa_ip6_police_node)
(vlib_main_t *vm, vlib_node_runtime_t *node, vlib_frame_t *frame)
{
  return bpa_police_inline (vm, node, frame, 1);
}

VLIB_REGISTER_NODE (bpa_ip4_police_node) = {
  .name = "bpa-ip4-police",
  .vector_size = sizeof (u32),
  .format_trace = format_bpa_police_trace,
  .n_errors = BPA_POLICE_N_ERROR,
  .error_counters = bpa_police_error_counters,
  .n_next_nodes = BPA_POLICE_N_NEXT,
  .next_nodes = { [BPA_POLICE_NEXT_DROP] = "ip4-drop" },
};

VLIB_REGISTER_NODE (bpa_ip6_police_node) = {
  .name = "bpa-ip6-police",
  .vector_size = sizeof (u32),
  .format_trace = format_bpa_police_trace,
  .n_errors = BPA_POLICE_N_ERROR,
  .error_counters = bpa_police_error_counters,
  .n_next_nodes = BPA_POLICE_N_NEXT,
  .next_nodes = { [BPA_POLICE_NEXT_DROP] = "ip6-drop" },
};

/* Where VPP's node was: after the reassembly and the drops, and before the
 * CGNAT writes an address the tables do not look for. */
VNET_FEATURE_INIT (bpa_ip4_police, static) = {
  .arc_name = "ip4-unicast",
  .node_name = "bpa-ip4-police",
  .runs_after = VNET_FEATURES ("ip4-sv-reassembly-feature",
			       "ip4-policer-classify"),
  .runs_before = VNET_FEATURES ("ipsec4-input-feature", "bpa-out2in",
				"bpa-out2in-handoff", "bpa-in2out-handoff",
				"bpa-in2out"),
};

VNET_FEATURE_INIT (bpa_ip6_police, static) = {
  .arc_name = "ip6-unicast",
  .node_name = "bpa-ip6-police",
  .runs_after = VNET_FEATURES ("ip6-sv-reassembly-feature",
			       "ip6-policer-classify"),
  .runs_before = VNET_FEATURES ("ipsec6-input-feature",
				"bpa-nat64-in2out-handoff",
				"bpa-nat64-in2out"),
};

/*
 * One family's table on an interface: set, replaced, or taken off. A removal
 * names the table that is there, or is refused: what holds it is another's.
 * Replaced in one step, under the barrier of the message that asks.
 * not a unit: needs VPP (the feature arc and the policer plugin);
 * lab/flowspec.sh and lab/flowspec-rate.sh drive it.
 */
static int
bpa_police_set_one (u32 sw_if_index, int is_ip6, u32 table, int is_add)
{
  bpa_police_main_t *pm = &bpa_police_main;
  u32 *at;
  int rv;

  if (is_add && pool_is_free_index (vnet_classify_main.tables, table))
    return VNET_API_ERROR_NO_SUCH_TABLE;
  vec_validate_init_empty (pm->table[is_ip6], sw_if_index, ~0);
  at = vec_elt_at_index (pm->table[is_ip6], sw_if_index);
  if (!is_add && *at != table)
    return VNET_API_ERROR_NO_SUCH_TABLE;
  if ((*at == ~0) == !!is_add)
    {
      rv = vnet_feature_enable_disable (is_ip6 ? "ip6-unicast" : "ip4-unicast",
					is_ip6 ? "bpa-ip6-police" :
						 "bpa-ip4-police",
					sw_if_index, is_add, 0, 0);
      if (rv)
	return rv;
    }
  *at = is_add ? table : ~0;
  return 0;
}

/* not a unit: needs VPP, like bpa_police_set_one() above. */
int
bpa_police_set (u32 sw_if_index, u32 ip4_table, u32 ip6_table, int is_add)
{
  bpa_police_main_t *pm = &bpa_police_main;
  int rv = 0;

  if (!pm->policers)
    {
      pm->policers = policer_get_main ();
      pm->counters = policer_get_counters ();
    }
  if (!pm->policers || !pm->counters)
    return VNET_API_ERROR_FEATURE_DISABLED;
  if (ip4_table != ~0)
    rv = bpa_police_set_one (sw_if_index, 0, ip4_table, is_add);
  if (!rv && ip6_table != ~0)
    rv = bpa_police_set_one (sw_if_index, 1, ip6_table, is_add);
  return rv;
}

/* The table an interface has, ~0 for none.
 * not a unit: reads what bpa_police_set() wrote; lab/flowspec-rate.sh. */
u32
bpa_police_table (u32 sw_if_index, int is_ip6)
{
  bpa_police_main_t *pm = &bpa_police_main;

  return sw_if_index < vec_len (pm->table[is_ip6]) ?
	   pm->table[is_ip6][sw_if_index] :
	   ~0;
}

/* An interface that goes takes its table with it: VPP gives its number to the
 * next one made.
 * not a unit: a VPP callback; lab/flowspec-rate.sh deletes an interface. */
static clib_error_t *
bpa_police_interface (vnet_main_t *vnm, u32 sw_if_index, u32 is_add)
{
  int f;

  if (!is_add)
    for (f = 0; f < 2; f++)
      if (bpa_police_table (sw_if_index, f) != ~0)
	bpa_police_set_one (sw_if_index, f, bpa_police_table (sw_if_index, f),
			    0);
  return 0;
}

VNET_SW_INTERFACE_ADD_DEL_FUNCTION (bpa_police_interface);
