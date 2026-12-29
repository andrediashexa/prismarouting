/* bpa_api.c - the binary API implementation. */

#include <vnet/vnet.h>
#include <vlibapi/api.h>
#include <vlibmemory/api.h>
#include <vnet/ip/ip_types_api.h>
#include <vnet/format_fns.h>

#include "bpa.h"
#include "bpa_radius.h"
#include "bpa_log.h"
#include "bpa_pppoe_client.h"
#include <vnet/ethernet/ethernet_types_api.h>
#include <vnet/fib/fib_table.h>

#include <bpa/bpa.api_enum.h>
#include <bpa/bpa.api_types.h>

#define REPLY_MSG_ID_BASE bpa_main.msg_id_base
#include <vlibapi/api_helper_macros.h>

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_pool_add_del_t_handler (vl_api_bpa_pool_add_del_t *mp)
{
  vl_api_bpa_pool_add_del_reply_t *rmp;
  bpa_pool_t cfg = { 0 };
  /* The binary API has no ALG field yet, so a pool created through it gets
   * the defaults. Adding one is an API change and belongs with the ALG work
   * as a whole, not to whichever ALG lands first. */
  clib_error_t *e = 0;
  u32 *in_b = 0, *in_c = 0, *out_b = 0, *out_c = 0;
  u8 *name;
  int rv = 0, i;

  /* Before the change, cleared after it: an entry can then only ever carry
   * the identity of the request that produced it. */
  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);
  name = format (0, "%s", mp->name);
  /* Not zero: zero is VRF 0, and a client that says nothing must not bind the
   * pool to it. */
  cfg.fib_index = cfg.vrf_id = ~0u;
  cfg.out_fib_index = cfg.out_vrf_id = ~0u;

  if (!mp->is_add)
    {
      e = bpa_pool_del (name);
      goto done;
    }

  if (mp->n_inside > mp->n_prefixes)
    {
      rv = VNET_API_ERROR_INVALID_VALUE;
      goto done;
    }

  for (i = 0; i < mp->n_prefixes; i++)
    {
      ip_prefix_t p;
      u32 base, count;

      ip_prefix_decode2 (&mp->prefixes[i], &p);
      if (ip_prefix_version (&p) != AF_IP4)
	{
	  rv = VNET_API_ERROR_INVALID_ADDRESS_FAMILY;
	  goto done;
	}
      /* One place works a prefix out, and it refuses /0 (#473). */
      if (bpa_prefix_range (clib_net_to_host_u32 (ip_prefix_v4 (&p).as_u32),
			    ip_prefix_len (&p), &base, &count))
	{
	  rv = VNET_API_ERROR_INVALID_VALUE;
	  goto done;
	}

      if (i < mp->n_inside)
	{
	  vec_add1 (in_b, base);
	  vec_add1 (in_c, count);
	}
      else
	{
	  vec_add1 (out_b, base);
	  vec_add1 (out_c, count);
	}
    }

  e = bpa_addr_set_build (&cfg.inside, in_b, in_c, vec_len (in_b));
  if (e)
    goto done;
  e = bpa_addr_set_build (&cfg.outside, out_b, out_c, vec_len (out_b));
  if (e)
    goto done;

  cfg.name = name;
  cfg.block_size = clib_net_to_host_u16 (mp->block_size);
  cfg.port_min = clib_net_to_host_u16 (mp->port_min);
  cfg.port_max = clib_net_to_host_u16 (mp->port_max);
  cfg.policy = (bpa_policy_t) mp->policy;
  cfg.mode = (bpa_mode_t) mp->mode;
  cfg.filter = (bpa_filter_t) mp->filter;
  cfg.max_blocks = mp->max_blocks;
  cfg.initial_blocks = mp->initial_blocks;

  /*
   * Two masks, as the pool stores them: what is enabled, and what the caller
   * actually stated an opinion about. A client that sends zero for both - one
   * written before these fields existed - gets the shipped defaults from
   * bpa_pool_init(), which is why the defaults are resolved there and not
   * assumed here.
   */
  cfg.alg = clib_net_to_host_u32 (mp->alg);
  cfg.alg_set = clib_net_to_host_u32 (mp->alg_set);

  cfg.timeouts.udp = clib_net_to_host_u32 (mp->timeouts.udp);
  cfg.timeouts.icmp = clib_net_to_host_u32 (mp->timeouts.icmp);
  cfg.timeouts.tcp_syn = clib_net_to_host_u32 (mp->timeouts.tcp_syn);
  cfg.timeouts.tcp_trans = clib_net_to_host_u32 (mp->timeouts.tcp_transitory);
  cfg.timeouts.tcp_estab = clib_net_to_host_u32 (mp->timeouts.tcp_established);
  cfg.timeouts.gre = clib_net_to_host_u32 (mp->timeouts.gre);
  cfg.timeouts.port_holddown =
    clib_net_to_host_u32 (mp->timeouts.port_holddown);
  cfg.timeouts.alg_expect = clib_net_to_host_u32 (mp->timeouts.alg_expect);

  cfg.tcp_mss = clib_net_to_host_u16 (mp->tcp_mss);
  cfg.tcp_mss_auto = mp->tcp_mss_auto;
  cfg.block_stride = clib_net_to_host_u16 (mp->block_stride);
  cfg.block_reserve = clib_net_to_host_u16 (mp->block_reserve);

  cfg.vrf_id = clib_net_to_host_u32 (mp->vrf_id);
  cfg.out_vrf_id = clib_net_to_host_u32 (mp->out_vrf_id);
  if (cfg.vrf_id != ~0u)
    {
      cfg.fib_index = fib_table_find (FIB_PROTOCOL_IP4, cfg.vrf_id);
      if (cfg.fib_index == ~0u)
	{
	  rv = VNET_API_ERROR_NO_SUCH_FIB;
	  goto done;
	}
    }
  if (cfg.out_vrf_id != ~0u)
    {
      cfg.out_fib_index = fib_table_find (FIB_PROTOCOL_IP4, cfg.out_vrf_id);
      if (cfg.out_fib_index == ~0u)
	{
	  rv = VNET_API_ERROR_NO_SUCH_FIB;
	  goto done;
	}
    }

  e = bpa_pool_add (&cfg, 0);

done:
  if (e)
    {
      /* The detailed message goes to the log; the client gets a code. */
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      if (!rv)
	rv = VNET_API_ERROR_INVALID_VALUE;
    }
  vec_free (in_b);
  vec_free (in_c);
  vec_free (out_b);
  vec_free (out_c);
  vec_free (name);
  bpa_actor_clear ();
  REPLY_MACRO (VL_API_BPA_POOL_ADD_DEL_REPLY);
}

/* not a unit: a binary API message handler, VPP's machinery on both sides.
 * What the VTY sends through it is driven on a box by lab/nat64.sh. */
static void
vl_api_bpa_nat64_pool_add_t_handler (vl_api_bpa_nat64_pool_add_t *mp)
{
  vl_api_bpa_nat64_pool_add_reply_t *rmp;
  bpa_pool_t cfg = { 0 };
  clib_error_t *e = 0;
  u32 *out_b = 0, *out_c = 0;
  u8 *name;
  int rv = 0, i;

  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);
  name = format (0, "%s", mp->name);
  cfg.fib_index = cfg.vrf_id = ~0u;
  cfg.out_fib_index = cfg.out_vrf_id = ~0u;

  if (mp->n_inside > mp->n_prefixes || mp->n_inside > BPA_NAT64_MAX_PREFIXES)
    {
      rv = VNET_API_ERROR_INVALID_VALUE;
      goto done;
    }
  for (i = 0; i < mp->n_prefixes; i++)
    {
      ip_prefix_t p;
      u32 base, count;

      ip_prefix_decode2 (&mp->prefixes[i], &p);
      /* The inside IPv6 and the public IPv4, each where it belongs. */
      if (ip_prefix_version (&p) != (i < mp->n_inside ? AF_IP6 : AF_IP4))
	{
	  rv = VNET_API_ERROR_INVALID_ADDRESS_FAMILY;
	  goto done;
	}
      if (i < mp->n_inside)
	{
	  clib_memcpy (cfg.inside6_addr[i], &ip_prefix_v6 (&p), 16);
	  cfg.inside6_len[i] = ip_prefix_len (&p);
	  cfg.n_inside6++;
	  continue;
	}
      if (bpa_prefix_range (clib_net_to_host_u32 (ip_prefix_v4 (&p).as_u32),
			    ip_prefix_len (&p), &base, &count))
	{
	  rv = VNET_API_ERROR_INVALID_VALUE;
	  goto done;
	}
      vec_add1 (out_b, base);
      vec_add1 (out_c, count);
    }
  e = bpa_addr_set_build (&cfg.outside, out_b, out_c, vec_len (out_b));
  if (e)
    goto done;

  /* Length 0 leaves the pool to take the well-known prefix. */
  if (mp->nat64_prefix.len)
    {
      clib_memcpy (cfg.nat64_prefix, mp->nat64_prefix.address, 16);
      cfg.nat64_len = mp->nat64_prefix.len;
    }
  e = bpa_nat64_cfg_finish (&cfg, mp->subscriber_length);
  if (e)
    goto done;
  /* The subscribers' table is IPv6, the translated traffic's IPv4. */
  cfg.vrf_id = clib_net_to_host_u32 (mp->vrf_id);
  cfg.out_vrf_id = clib_net_to_host_u32 (mp->out_vrf_id);
  if (cfg.vrf_id != ~0u
      && (cfg.fib_index = fib_table_find (FIB_PROTOCOL_IP6, cfg.vrf_id))
	   == ~0u)
    {
      rv = VNET_API_ERROR_NO_SUCH_FIB;
      goto done;
    }
  if (cfg.out_vrf_id != ~0u
      && (cfg.out_fib_index = fib_table_find (FIB_PROTOCOL_IP4,
					      cfg.out_vrf_id))
	   == ~0u)
    {
      rv = VNET_API_ERROR_NO_SUCH_FIB;
      goto done;
    }

  cfg.name = name;
  cfg.block_size = clib_net_to_host_u16 (mp->block_size);
  cfg.port_min = clib_net_to_host_u16 (mp->port_min);
  cfg.port_max = clib_net_to_host_u16 (mp->port_max);
  cfg.policy = (bpa_policy_t) mp->policy;
  cfg.mode = (bpa_mode_t) mp->mode;
  cfg.filter = (bpa_filter_t) mp->filter;
  cfg.max_blocks = mp->max_blocks;
  cfg.initial_blocks = mp->initial_blocks;
  cfg.block_stride = clib_net_to_host_u16 (mp->block_stride);
  cfg.block_reserve = clib_net_to_host_u16 (mp->block_reserve);
  cfg.timeouts.udp = clib_net_to_host_u32 (mp->timeouts.udp);
  cfg.timeouts.icmp = clib_net_to_host_u32 (mp->timeouts.icmp);
  cfg.timeouts.tcp_syn = clib_net_to_host_u32 (mp->timeouts.tcp_syn);
  cfg.timeouts.tcp_trans = clib_net_to_host_u32 (mp->timeouts.tcp_transitory);
  cfg.timeouts.tcp_estab = clib_net_to_host_u32 (mp->timeouts.tcp_established);
  cfg.timeouts.gre = clib_net_to_host_u32 (mp->timeouts.gre);
  cfg.timeouts.port_holddown =
    clib_net_to_host_u32 (mp->timeouts.port_holddown);
  cfg.timeouts.alg_expect = clib_net_to_host_u32 (mp->timeouts.alg_expect);

  e = bpa_pool_add (&cfg, 0);

done:
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      if (!rv)
	rv = VNET_API_ERROR_INVALID_VALUE;
    }
  vec_free (out_b);
  vec_free (out_c);
  vec_free (name);
  bpa_actor_clear ();
  REPLY_MACRO (VL_API_BPA_NAT64_POOL_ADD_REPLY);
}

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_pool_settings_set_t_handler (vl_api_bpa_pool_settings_set_t *mp)
{
  vl_api_bpa_pool_settings_set_reply_t *rmp;
  bpa_timeouts_t t = { 0 };
  clib_error_t *e;
  u8 *name;
  int rv = 0;

  /* Before the change, cleared after it: an entry can then only ever carry
   * the identity of the request that produced it. */
  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);
  name = format (0, "%s", mp->name);

  t.udp = clib_net_to_host_u32 (mp->timeouts.udp);
  t.icmp = clib_net_to_host_u32 (mp->timeouts.icmp);
  t.tcp_syn = clib_net_to_host_u32 (mp->timeouts.tcp_syn);
  t.tcp_trans = clib_net_to_host_u32 (mp->timeouts.tcp_transitory);
  t.tcp_estab = clib_net_to_host_u32 (mp->timeouts.tcp_established);
  t.gre = clib_net_to_host_u32 (mp->timeouts.gre);
  t.port_holddown = clib_net_to_host_u32 (mp->timeouts.port_holddown);
  t.alg_expect = clib_net_to_host_u32 (mp->timeouts.alg_expect);

  e = bpa_pool_settings_set (name, (bpa_filter_t) mp->filter, mp->max_blocks,
			     mp->initial_blocks,
			     clib_net_to_host_u32 (mp->alg),
			     clib_net_to_host_u32 (mp->alg_set),
			     clib_net_to_host_u16 (mp->tcp_mss),
			     mp->tcp_mss_auto, mp->util_alarm,
			     clib_net_to_host_u16 (mp->block_stride), &t);
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      rv = VNET_API_ERROR_INVALID_VALUE;
    }

  vec_free (name);
  bpa_actor_clear ();
  REPLY_MACRO (VL_API_BPA_POOL_SETTINGS_SET_REPLY);
}

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_bypass_set_t_handler (vl_api_bpa_bypass_set_t *mp)
{
  vl_api_bpa_bypass_set_reply_t *rmp;
  u32 *bases = 0, *counts = 0;
  clib_error_t *e = 0;
  u8 *name;
  int rv = 0, i;

  /* Before the change, cleared after it: an entry can then only ever carry
   * the identity of the request that produced it. */
  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);
  name = format (0, "%s", mp->name);

  for (i = 0; i < mp->n_prefixes; i++)
    {
      ip_prefix_t p;
      u32 count, base;

      ip_prefix_decode2 (&mp->prefixes[i], &p);
      if (ip_prefix_version (&p) != AF_IP4
	  || bpa_prefix_range (clib_net_to_host_u32 (ip_prefix_v4 (&p).as_u32),
			       ip_prefix_len (&p), &base, &count))
	{
	  rv = VNET_API_ERROR_INVALID_VALUE;
	  goto done;
	}
      vec_add1 (counts, count);
      vec_add1 (bases, base);
    }

  e = bpa_bypass_set (name, mp->is_destination, bases, counts,
		      vec_len (bases));

done:
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      if (!rv)
	rv = VNET_API_ERROR_INVALID_VALUE;
    }
  vec_free (bases);
  vec_free (counts);
  vec_free (name);
  bpa_actor_clear ();
  REPLY_MACRO (VL_API_BPA_BYPASS_SET_REPLY);
}

/* not a unit: a binary API message handler, for the reason the one above
 * gives. What the VTY sends through it is driven on a box by
 * lab/cgnat-prefix-list.sh (#589). */
static void
vl_api_bpa_pool_lists_set_t_handler (vl_api_bpa_pool_lists_set_t *mp)
{
  vl_api_bpa_pool_lists_set_reply_t *rmp;
  u32 *bases = 0, *counts = 0;
  char il[64], ol[64];
  clib_error_t *e = 0;
  u8 *name;
  int rv = 0, i;

  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);
  name = format (0, "%s", mp->name);
  /* Bounded copies: the field is 64 bytes and a client may fill it. */
  clib_memcpy (il, mp->inside_list, sizeof (il));
  clib_memcpy (ol, mp->outside_list, sizeof (ol));
  il[sizeof (il) - 1] = 0;
  ol[sizeof (ol) - 1] = 0;

  for (i = 0; i < mp->n_prefixes; i++)
    {
      ip_prefix_t p;
      u32 count, base;

      ip_prefix_decode2 (&mp->prefixes[i], &p);
      if (ip_prefix_version (&p) != AF_IP4
	  || bpa_prefix_range (clib_net_to_host_u32 (ip_prefix_v4 (&p).as_u32),
			       ip_prefix_len (&p), &base, &count))
	{
	  rv = VNET_API_ERROR_INVALID_VALUE;
	  goto done;
	}
      vec_add1 (counts, count);
      vec_add1 (bases, base);
    }

  e = bpa_pool_lists_set (name, il, ol, bases, counts, mp->n_untranslated,
			  vec_len (bases));

done:
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      if (!rv)
	rv = VNET_API_ERROR_INVALID_VALUE;
    }
  vec_free (bases);
  vec_free (counts);
  vec_free (name);
  bpa_actor_clear ();
  REPLY_MACRO (VL_API_BPA_POOL_LISTS_SET_REPLY);
}

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_global_set_t_handler (vl_api_bpa_global_set_t *mp)
{
  vl_api_bpa_global_set_reply_t *rmp;
  bpa_main_t *bm = &bpa_main;
  int rv = 0;
  u32 v;

  /* A zero timeout is not a timeout, so zero means "leave it alone" and needs
   * no separate flag. Writing them one at a time rather than replacing the
   * struct: the caller sends what the configuration says, and what the
   * configuration does not mention is not the caller's to reset. */
#define SET_IF(field, msgfield)                                               \
  v = clib_net_to_host_u32 (mp->timeouts.msgfield);                           \
  if (v)                                                                      \
    bm->timeouts.field = v;

  SET_IF (udp, udp)
  SET_IF (icmp, icmp)
  SET_IF (tcp_syn, tcp_syn)
  SET_IF (tcp_trans, tcp_transitory)
  SET_IF (tcp_estab, tcp_established)
  SET_IF (gre, gre)
  SET_IF (port_holddown, port_holddown)
  SET_IF (alg_expect, alg_expect)
#undef SET_IF

  if (mp->set_block_holddown)
    bm->block_holddown = clib_net_to_host_u32 (mp->block_holddown);

  if (mp->set_session_table)
    {
      /* The same refusal the CLI makes, and for the same reason: the tables
       * are allocated when the first pool is created, and changing the sizing
       * afterwards would describe a table that is not the one in use. */
      if (pool_elts (bm->pools))
	{
	  /* Logged, not only coded. The client attaches the last line of
	   * VPP's log to a refusal so the operator gets a sentence instead of
	   * a number - and a handler that returns a code without writing one
	   * leaves it attaching somebody else's unrelated error. That is
	   * worse than no explanation: it sends the operator to debug a file
	   * permission when the tables are simply already allocated. */
	  vlib_log_err (bm->log_class,
			"session-table: tables already created; set this "
			"before configuring pools");
	  rv = VNET_API_ERROR_INSTANCE_IN_USE;
	}
      else
	{
	  bm->hash_buckets = clib_net_to_host_u32 (mp->session_buckets);
	  bm->hash_memory =
	    ((u64) clib_net_to_host_u32 (mp->session_memory_mb)) << 20;
	}
    }

  REPLY_MACRO (VL_API_BPA_GLOBAL_SET_REPLY);
}

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it, and that it survives a dataplane restart,
 * is driven by lab/dynamic.sh (#633). */
static void
vl_api_bpa_rebalance_set_t_handler (vl_api_bpa_rebalance_set_t *mp)
{
  vl_api_bpa_rebalance_set_reply_t *rmp;
  int rv = 0;

  /* A byte the rebalance tick reads under the barrier, written here on the
   * main thread like the CLI command writes it: the tick runs on the main
   * thread too, so the two never race. */
  bpa_main.rebalance_on = mp->enable ? 1 : 0;

  REPLY_MACRO (VL_API_BPA_REBALANCE_SET_REPLY);
}

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_logging_set_t_handler (vl_api_bpa_logging_set_t *mp)
{
  vl_api_bpa_logging_set_reply_t *rmp;
  ip4_address_t collector;
  clib_error_t *e;
  int rv = 0;

  /* Both halves, in the order the configuration states them: where the
   * records go, then whether they are produced. The two are independent in
   * the dataplane - bpa_log_enable checks VPP's own IPFIX exporter, and the
   * TCP transport is a path of its own - so this is about the box ending
   * where the message says, not about one making the other succeed.
   *
   * A refused transport stops here rather than going on to the state: the
   * caller is about to be told the message failed, and applying half of what
   * it asked for leaves a box nobody described. */
  if (mp->set_tcp)
    {
      ip4_address_decode (mp->collector, &collector);
      e = bpa_log_tcp_enable (&collector, clib_net_to_host_u16 (mp->port),
			      mp->tcp_enable);
      if (e)
	{
	  /* The sentence goes to the log, where the client reads it back and
	   * attaches it to the code - see the session-table refusal above. */
	  vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
	  clib_error_free (e);
	  rv = VNET_API_ERROR_INVALID_VALUE;
	  goto reply;
	}
    }

  if (mp->set_enable)
    {
      e = bpa_log_enable (mp->enable);
      if (e)
	{
	  vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
	  clib_error_free (e);
	  rv = VNET_API_ERROR_INVALID_VALUE;
	}
    }

reply:
  REPLY_MACRO (VL_API_BPA_LOGGING_SET_REPLY);
}

/*
 * The syslog transport (issue #20).
 *
 * A handler of its own beside the one above, matching the message: a syslog
 * collector is a different destination and not another flag on the IPFIX one,
 * and the two run side by side on a box whose collector speaks syslog and
 * whose own tooling reads IPFIX.
 *
 * THE ENTERPRISE NUMBER IS REFUSED AT ZERO, here as at the dataplane CLI.
 * RFC 5424 reserves a structured-data name without an `@enterprise` suffix
 * for names IANA has registered; this product has none, so every line carries
 * the operator's own number and there is nothing sensible to default it to.
 * Refusing at configuration time is the whole point: the alternative is a
 * year of lines a collector silently misparses.
 */
/*
 * The identity table's source (issue #21).
 *
 * The path is copied out of the message and handed to the loader, which reads
 * the file whole or refuses it whole. The refusal's sentence goes to the log
 * where the client reads it back, the way every refusal here does.
 */
/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_identity_set_t_handler (vl_api_bpa_identity_set_t *mp)
{
  vl_api_bpa_identity_set_reply_t *rmp;
  clib_error_t *e;
  char path[256];
  int rv = 0;

  /* Read the way every other string on this API is read - the generated
   * accessor, not the wire layout - so a VPP bump that changes that layout
   * changes it in one place. */
  snprintf (path, sizeof (path), "%s", (const char *) mp->path);

  e = bpa_identity_load (path[0] ? path : 0);
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      rv = VNET_API_ERROR_INVALID_VALUE;
    }

  REPLY_MACRO (VL_API_BPA_IDENTITY_SET_REPLY);
}

/* The same table from a lease file (issue #21). The kind decides the grammar
 * the loader reads the file with; everything else is bpa_identity_set's. */
/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_identity_source_set_t_handler (vl_api_bpa_identity_source_set_t *mp)
{
  vl_api_bpa_identity_source_set_reply_t *rmp;
  clib_error_t *e;
  char path[256];
  int rv = 0;

  snprintf (path, sizeof (path), "%s", (const char *) mp->path);
  if (mp->kind > BPA_IDENTITY_DHCP_LEASES)
    {
      vlib_log_err (bpa_main.log_class,
		    "cgnat identity: kind %u is not one this box reads",
		    mp->kind);
      rv = VNET_API_ERROR_INVALID_VALUE;
      goto reply;
    }

  e = bpa_identity_load_kind (path[0] ? path : 0,
			      (bpa_identity_kind_t) mp->kind);
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      rv = VNET_API_ERROR_INVALID_VALUE;
    }

reply:
  REPLY_MACRO (VL_API_BPA_IDENTITY_SOURCE_SET_REPLY);
}

/* The accounting listener (issue #21). The secret arrives here and stops
 * here: nothing in the dataplane prints it back. */
/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_identity_radius_set_t_handler (vl_api_bpa_identity_radius_set_t *mp)
{
  vl_api_bpa_identity_radius_set_reply_t *rmp;
  clib_error_t *e;
  /*
   * 128 PLUS ROOM FOR THE TERMINATOR (#425), which is one byte more than
   * this buffer used to have.
   *
   * It is not what limits the secret today: measured through BOTH doors, a
   * 128-character secret arrives here as 127 - `string secret[128]` in
   * VPP's own encoding spends a byte on the terminator, exactly as
   * `name[64]` gives 63 usable characters (#423). What this width buys is
   * that the handler is not the SECOND thing shortening it, so the limit an
   * operator is refused by is the field's and not a C buffer's.
   */
  char secret[BPA_RADIUS_SECRET_MAX + 1];
  int rv = 0;

  snprintf (secret, sizeof (secret), "%s", (const char *) mp->secret);
  e = bpa_radius_enable (clib_net_to_host_u16 (mp->port), secret, mp->enable);
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      rv = VNET_API_ERROR_INVALID_VALUE;
    }
  /* The copy on the stack is wiped: a secret that lives on after the call is
   * one more place it can be read from. */
  clib_memset (secret, 0, sizeof (secret));

  REPLY_MACRO (VL_API_BPA_IDENTITY_RADIUS_SET_REPLY);
}

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_logging_syslog_set_t_handler (vl_api_bpa_logging_syslog_set_t *mp)
{
  vl_api_bpa_logging_syslog_set_reply_t *rmp;
  ip4_address_t collector;
  clib_error_t *e;
  int rv = 0;

  if (!mp->enable)
    {
      e = bpa_log_stream_enable (&bpa_log_syslog, 0, 0, 0);
      goto done;
    }

  if (!clib_net_to_host_u32 (mp->enterprise))
    {
      vlib_log_err (bpa_main.log_class,
		    "cgnat logging syslog: an enterprise number is required, "
		    "because RFC 5424 reserves an unsuffixed structured-data "
		    "name for IANA");
      rv = VNET_API_ERROR_INVALID_VALUE;
      goto reply;
    }
  if (mp->facility > 23 || mp->severity > 7)
    {
      vlib_log_err (bpa_main.log_class,
		    "cgnat logging syslog: facility is 0-23 and severity "
		    "is 0-7");
      rv = VNET_API_ERROR_INVALID_VALUE;
      goto reply;
    }

  ip4_address_decode (mp->collector, &collector);
  bpa_log_syslog.wire = BPA_WIRE_SYSLOG;
  bpa_log_syslog.pen = clib_net_to_host_u32 (mp->enterprise);
  bpa_log_syslog.pri = (u32) mp->facility * 8 + mp->severity;
  e = bpa_log_stream_enable (&bpa_log_syslog, &collector,
			     clib_net_to_host_u16 (mp->port), 1);

done:
  if (e)
    {
      /* The sentence goes to the log, where the client reads it back and
       * attaches it to the code - the same route every refusal here takes. */
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      rv = VNET_API_ERROR_INVALID_VALUE;
    }

reply:
  REPLY_MACRO (VL_API_BPA_LOGGING_SYSLOG_SET_REPLY);
}

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_limits_set_t_handler (vl_api_bpa_limits_set_t *mp)
{
  vl_api_bpa_limits_set_reply_t *rmp;
  clib_error_t *e;
  u8 *name;
  int rv = 0;

  /* Before the change, cleared after it: an entry can then only ever carry
   * the identity of the request that produced it. */
  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);
  name = format (0, "%s", mp->name);
  e = bpa_limits_set (name, clib_net_to_host_u32 (mp->max_sessions),
		      clib_net_to_host_u32 (mp->max_rate));
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      rv = VNET_API_ERROR_INVALID_VALUE;
    }

  vec_free (name);
  bpa_actor_clear ();
  REPLY_MACRO (VL_API_BPA_LIMITS_SET_REPLY);
}

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_forward_add_del_t_handler (vl_api_bpa_forward_add_del_t *mp)
{
  vl_api_bpa_forward_add_del_reply_t *rmp;
  bpa_static_t sf = { 0 };
  ip4_address_t priv;
  clib_error_t *e;
  u8 *name;
  int rv = 0;

  /* Before the change, cleared after it: an entry can then only ever carry
   * the identity of the request that produced it. */
  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);
  name = format (0, "%s", mp->name);
  ip4_address_decode (mp->ip_priv, &priv);

  sf.proto = (mp->proto == BPA_API_FWD_UDP) ? BPA_PROTO_UDP : BPA_PROTO_TCP;
  sf.ip_priv = clib_net_to_host_u32 (priv.as_u32);
  sf.port_pub = clib_net_to_host_u16 (mp->port_pub);
  sf.port_priv = clib_net_to_host_u16 (mp->port_priv);

  /* Removing is identified by the public port and the protocol alone; the
   * private fields above are ignored on that path. */
  e = bpa_static_add_del (name, &sf, mp->is_add, 0);
  if (e)
    {
      /* The detailed message goes to the log; the client gets a code. */
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      rv = VNET_API_ERROR_INVALID_VALUE;
    }

  vec_free (name);
  bpa_actor_clear ();
  REPLY_MACRO (VL_API_BPA_FORWARD_ADD_DEL_REPLY);
}

/* not a unit: a binary API message handler, VPP's machinery on both sides.
 * What the VTY sends through it is driven on a box by lab/nat64.sh. */
static void
vl_api_bpa_nat64_forward_add_del_t_handler (
  vl_api_bpa_nat64_forward_add_del_t *mp)
{
  vl_api_bpa_nat64_forward_add_del_reply_t *rmp;
  bpa_static_t sf = { 0 };
  clib_error_t *e;
  u8 *name;
  int rv = 0;

  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);
  name = format (0, "%s", mp->name);
  sf.proto = (mp->proto == BPA_API_FWD_UDP) ? BPA_PROTO_UDP : BPA_PROTO_TCP;
  sf.port_pub = clib_net_to_host_u16 (mp->port_pub);
  sf.port_priv = clib_net_to_host_u16 (mp->port_priv);
  /* The host on an add; a removal names the public port alone. */
  if (mp->is_add)
    {
      sf.has_host6 = 1;
      clib_memcpy (sf.host6, mp->host, 16);
    }
  e = bpa_static_add_del (name, &sf, mp->is_add, 0);
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "%U", format_clib_error, e);
      clib_error_free (e);
      rv = VNET_API_ERROR_INVALID_VALUE;
    }
  vec_free (name);
  bpa_actor_clear ();
  REPLY_MACRO (VL_API_BPA_NAT64_FORWARD_ADD_DEL_REPLY);
}

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_interface_add_del_feature_t_handler (
  vl_api_bpa_interface_add_del_feature_t *mp)
{
  vl_api_bpa_interface_add_del_feature_reply_t *rmp;
  u32 sw_if_index = clib_net_to_host_u32 (mp->sw_if_index);
  int rv;

  VALIDATE_SW_IF_INDEX (mp);

  /* Before the change, cleared after it: an entry can then only ever carry
   * the identity of the request that produced it. */
  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);

  /* The same call the VPP CLI makes, and not a second copy of what it does:
   * this handler once enabled the feature and returned, which left every
   * interface the product attaches without shallow reassembly and with a
   * stale "tcp-mss auto" clamp (#183). */
  rv = bpa_interface_feature_enable_disable (sw_if_index, mp->is_inside,
					     mp->is_add);
  bpa_actor_clear ();

  BAD_SW_IF_INDEX_LABEL;
  REPLY_MACRO (VL_API_BPA_INTERFACE_ADD_DEL_FEATURE_REPLY);
}

/* not a unit: it writes a reply message into an API registration's
 * queue with vl_api_send_msg(); there is no queue outside VPP. */
static void
send_pool_details (bpa_pool_t *p, vl_api_registration_t *reg, u32 context)
{
  vl_api_bpa_pool_details_t *mp;

  mp = vl_msg_api_alloc (sizeof (*mp));
  clib_memset (mp, 0, sizeof (*mp));
  mp->_vl_msg_id =
    ntohs (VL_API_BPA_POOL_DETAILS + bpa_main.msg_id_base);
  mp->context = context;

  clib_strncpy ((char *) mp->name, (char *) p->name, sizeof (mp->name) - 1);
  mp->block_size = clib_host_to_net_u16 (p->block_size);
  mp->port_min = clib_host_to_net_u16 (p->port_min);
  mp->port_max = clib_host_to_net_u16 (p->port_max);
  mp->policy = (vl_api_bpa_policy_t) p->policy;
  mp->mode = (vl_api_bpa_mode_t) p->mode;
  mp->filter = (vl_api_bpa_filter_t) p->filter;
  mp->max_blocks = p->max_blocks;
  mp->initial_blocks = p->initial_blocks;
  mp->block_stride = clib_host_to_net_u16 (p->block_stride);
  mp->block_reserve = clib_host_to_net_u16 (p->block_reserve);
  mp->alg = clib_host_to_net_u32 (p->alg);
  mp->tcp_mss = clib_host_to_net_u16 (p->tcp_mss);
  mp->tcp_mss_auto = p->tcp_mss_auto;
  mp->max_sessions = clib_host_to_net_u32 (p->max_sessions);
  mp->max_rate = clib_host_to_net_u32 (p->max_rate);
  mp->timeouts.udp = clib_host_to_net_u32 (p->timeouts.udp);
  mp->timeouts.icmp = clib_host_to_net_u32 (p->timeouts.icmp);
  mp->timeouts.tcp_syn = clib_host_to_net_u32 (p->timeouts.tcp_syn);
  mp->timeouts.tcp_transitory = clib_host_to_net_u32 (p->timeouts.tcp_trans);
  mp->timeouts.tcp_established = clib_host_to_net_u32 (p->timeouts.tcp_estab);
  mp->timeouts.gre = clib_host_to_net_u32 (p->timeouts.gre);
  mp->timeouts.port_holddown =
    clib_host_to_net_u32 (p->timeouts.port_holddown);
  mp->timeouts.alg_expect = clib_host_to_net_u32 (p->timeouts.alg_expect);
  mp->blocks_per_ip = clib_host_to_net_u32 (p->blocks_per_ip);
  mp->blocks_mapped = clib_host_to_net_u32 (p->blocks_mapped);
  mp->reserve_count = clib_host_to_net_u32 (p->reserve_count);
  mp->capacity = clib_host_to_net_u32 (p->capacity);
  mp->inside_count = clib_host_to_net_u32 (p->inside.count);
  mp->outside_count = clib_host_to_net_u32 (p->outside.count);
  /* The floor, not recomputed here: bpa_pool_guaranteed() is what the CLI
   * prints, and two copies of a capacity figure is how one of them ends up
   * promising subscribers the other knows are refused. */
  mp->n_workers = clib_host_to_net_u32 (bpa_main.n_workers);
  mp->guaranteed =
    clib_host_to_net_u32 (bpa_pool_guaranteed (p, bpa_main.n_workers));

  vl_api_send_msg (reg, (u8 *) mp);
}

/* not a unit: a binary API message handler. VPP's API machinery dispatches it
 * from a message on the shared-memory segment and its reply goes back the
 * same way through REPLY_MACRO - neither exists outside a running VPP.
 * What the VTY sends through it is driven on a box by lab/vty.sh, and the
 * widths of the message fields are read by test/test_prismash_config.py. */
static void
vl_api_bpa_pool_dump_t_handler (vl_api_bpa_pool_dump_t *mp)
{
  vl_api_registration_t *reg;
  bpa_pool_t *p;

  reg = vl_api_client_index_to_registration (mp->client_index);
  if (!reg)
    return;

  pool_foreach (p, bpa_main.pools)
    {
      send_pool_details (p, reg, mp->context);
    }
}

/* not a unit: a binary API message handler, VPP's machinery on both sides.
 * The prefix sets traffic is counted against (#701): the file is read by
 * bpa_pfxset_load(), which refuses it whole and names the line; driven on a
 * box by lab/pfxset.sh. */
static void
vl_api_bpa_pfxset_load_t_handler (vl_api_bpa_pfxset_load_t *mp)
{
  vl_api_bpa_pfxset_load_reply_t *rmp;
  clib_error_t *e;
  char path[256];
  int rv = 0;

  snprintf (path, sizeof (path), "%s", (const char *) mp->path);
  e = bpa_pfxset_load (path);
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "prefix sets: %U", format_clib_error,
		    e);
      clib_error_free (e);
      rv = VNET_API_ERROR_INVALID_VALUE;
    }
  REPLY_MACRO (VL_API_BPA_PFXSET_LOAD_REPLY);
}

/* not a unit: binary API message handlers, VPP's machinery on both sides. The
 * capture of one subscriber (#706): what they refuse is bpa_capture_start()'s,
 * driven on a box by lab/capture.sh. */
static void
vl_api_bpa_capture_start_t_handler (vl_api_bpa_capture_start_t *mp)
{
  vl_api_bpa_capture_start_reply_t *rmp;
  bpa_cap_filter_t f;
  clib_error_t *e;
  u32 id = 0, i;
  int rv = 0;

  clib_memset (&f, 0, sizeof (f));
  f.n_addr = clib_net_to_host_u32 (mp->n_addr);
  for (i = 0; i < f.n_addr && i < BPA_CAP_MAX_ADDR; i++)
    f.addr[i] = clib_net_to_host_u32 (mp->addr[i]);
  f.proto = mp->proto;
  f.port = clib_net_to_host_u16 (mp->port);
  e = bpa_capture_start (&f, clib_net_to_host_u32 (mp->snaplen),
			 clib_net_to_host_u32 (mp->max_packets),
			 clib_net_to_host_u32 (mp->seconds), &id);
  if (e)
    {
      vlib_log_err (bpa_main.log_class, "capture: %U", format_clib_error, e);
      clib_error_free (e);
      rv = VNET_API_ERROR_INVALID_VALUE;
    }
  REPLY_MACRO2 (VL_API_BPA_CAPTURE_START_REPLY,
		({ rmp->id = clib_host_to_net_u32 (id); }));
}

/* not a unit: needs VPP (the API message, the rings and the graph); lab/capture.sh
   drives it and bpa_capture.h holds what it decides. */
static void
vl_api_bpa_capture_stop_t_handler (vl_api_bpa_capture_stop_t *mp)
{
  vl_api_bpa_capture_stop_reply_t *rmp;
  int rv = bpa_capture_stop () ? VNET_API_ERROR_NO_SUCH_ENTRY : 0;

  REPLY_MACRO (VL_API_BPA_CAPTURE_STOP_REPLY);
}

/* not a unit: needs VPP (the API message, the rings and the graph); lab/capture.sh
   drives it and bpa_capture.h holds what it decides. */
static void
vl_api_bpa_capture_status_t_handler (vl_api_bpa_capture_status_t *mp)
{
  vl_api_bpa_capture_status_reply_t *rmp;
  u8 active;
  u32 id, kept, left;
  u64 dropped;
  int rv = 0;

  bpa_capture_status (&active, &id, &kept, &dropped, &left);
  REPLY_MACRO2 (VL_API_BPA_CAPTURE_STATUS_REPLY, ({
		  rmp->active = active;
		  rmp->id = clib_host_to_net_u32 (id);
		  rmp->kept = clib_host_to_net_u32 (kept);
		  rmp->dropped = clib_host_to_net_u64 (dropped);
		  rmp->left_ms = clib_host_to_net_u32 (left);
		}));
}

/* not a unit: needs VPP (the API message, the rings and the graph); lab/capture.sh
   drives it and bpa_capture.h holds what it decides. */
static void
vl_api_bpa_capture_read_t_handler (vl_api_bpa_capture_read_t *mp)
{
  vl_api_bpa_capture_read_reply_t *rmp;
  u32 want = clib_net_to_host_u32 (mp->max_bytes), n;
  u8 done = 0, *buf;
  int rv = 0;

  if (want > 60000)
    want = 60000;
  buf = clib_mem_alloc (want ? want : 1);
  n = bpa_capture_read (buf, want, &done);
  REPLY_MACRO3 (VL_API_BPA_CAPTURE_READ_REPLY, n, ({
		  rmp->done = done;
		  rmp->n_bytes = clib_host_to_net_u32 (n);
		  clib_memcpy (rmp->data, buf, n);
		}));
  clib_mem_free (buf);
}

/* not a unit: a binary API message handler, VPP's machinery on both sides.
 * One details message for each set and one for the traffic in none. */
static void
vl_api_bpa_pfxset_dump_t_handler (vl_api_bpa_pfxset_dump_t *mp)
{
  vl_api_registration_t *reg;
  u32 n = bpa_pfxset_n_sets (), i;

  reg = vl_api_client_index_to_registration (mp->client_index);
  if (!reg)
    return;
  for (i = 0; n && i <= n; i++)
    {
      vl_api_bpa_pfxset_details_t *d;
      vlib_counter_t in, out;

      bpa_pfxset_read (i, &in, &out);
      d = vl_msg_api_alloc (sizeof (*d));
      clib_memset (d, 0, sizeof (*d));
      d->_vl_msg_id = ntohs (VL_API_BPA_PFXSET_DETAILS + bpa_main.msg_id_base);
      d->context = mp->context;
      clib_strncpy ((char *) d->name, bpa_pfxset_name (i), sizeof (d->name) - 1);
      d->is_other = i == n;
      d->is_loaded = 1;
      d->n_prefixes = clib_host_to_net_u32 (bpa_pfxset_prefixes (i));
      d->bytes_in = clib_host_to_net_u64 (in.bytes);
      d->bytes_out = clib_host_to_net_u64 (out.bytes);
      d->packets_in = clib_host_to_net_u64 (in.packets);
      d->packets_out = clib_host_to_net_u64 (out.packets);
      d->loaded_at = clib_host_to_net_u64 ((u64) bpa_pfxset_loaded_at ());
      vl_api_send_msg (reg, (u8 *) d);
    }
}

/* not a unit: a binary API message handler, VPP's machinery on both sides.
 * A WAN set to dial by PPPoE (#643): the session's interface made or
 * removed, bpa_pppoe_client_add_del(); the VTY's commit sends it, driven on
 * a box by lab/pppoe-client.sh. */
static void
vl_api_bpa_pppoe_client_add_del_t_handler (
  vl_api_bpa_pppoe_client_add_del_t *mp)
{
  vl_api_bpa_pppoe_client_add_del_reply_t *rmp;
  vnet_main_t *vnm = vnet_get_main ();
  u32 wan = clib_net_to_host_u32 (mp->wan);
  u32 tap = clib_net_to_host_u32 (mp->tap);
  u32 sw_if_index = ~0;
  u8 *name;
  int rv;

  if (!vnet_sw_if_index_is_api_valid (wan) ||
      (mp->is_add && !vnet_sw_if_index_is_api_valid (tap)))
    {
      rv = VNET_API_ERROR_INVALID_SW_IF_INDEX;
      goto reply;
    }
  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);
  rv = bpa_pppoe_client_add_del (wan, tap, mp->is_add, &sw_if_index);
  if (rv == 0)
    {
      name = format (0, "%U", format_vnet_sw_if_index_name, vnm, wan);
      bpa_audit_pppoe_client (mp->is_add ? "add" : "delete", name);
      vec_free (name);
    }
  bpa_actor_clear ();
  if (!mp->is_add)
    sw_if_index = ~0;
reply:
  REPLY_MACRO2 (VL_API_BPA_PPPOE_CLIENT_ADD_DEL_REPLY,
		({ rmp->sw_if_index = clib_host_to_net_u32 (sw_if_index); }));
}

/* not a unit: a binary API message handler, VPP's machinery on both sides.
 * The host's watcher sends it when pppd's IPCP agrees a session or the
 * session ends (#643), driven on a box by lab/pppoe-client.sh. Not in the
 * configuration trail: a session is the link's state, which redials, and
 * not a change anybody made - the identity is taken all the same, so a
 * future entry cannot be unattributed. */
static void
vl_api_bpa_pppoe_client_session_set_t_handler (
  vl_api_bpa_pppoe_client_session_set_t *mp)
{
  vl_api_bpa_pppoe_client_session_set_reply_t *rmp;
  u32 sw_if_index = clib_net_to_host_u32 (mp->sw_if_index);
  mac_address_t peer;
  int rv;

  VALIDATE_SW_IF_INDEX (mp);
  mac_address_decode (mp->peer, &peer);
  bpa_actor_set ((char *) mp->audit_user, mp->audit_uid);
  rv = bpa_pppoe_client_session_set (sw_if_index, mp->up,
				     clib_net_to_host_u16 (mp->session_id),
				     peer.bytes);
  bpa_actor_clear ();
  BAD_SW_IF_INDEX_LABEL;
  REPLY_MACRO (VL_API_BPA_PPPOE_CLIENT_SESSION_SET_REPLY);
}

/* not a unit: a binary API message handler writing details into the
 * registration's queue; there is no queue outside VPP. Read by the VTY's
 * running configuration and `show pppoe client` (#643). */
static void
vl_api_bpa_pppoe_client_dump_t_handler (vl_api_bpa_pppoe_client_dump_t *mp)
{
  bpa_pppoe_client_main_t *cm = &bpa_pppoe_client_main;
  vl_api_bpa_pppoe_client_details_t *rmp;
  vl_api_registration_t *reg;
  bpa_pppoe_client_t *c;
  mac_address_t peer;

  reg = vl_api_client_index_to_registration (mp->client_index);
  if (!reg)
    return;
  pool_foreach (c, cm->clients)
    {
      rmp = vl_msg_api_alloc (sizeof (*rmp));
      clib_memset (rmp, 0, sizeof (*rmp));
      rmp->_vl_msg_id =
	ntohs (VL_API_BPA_PPPOE_CLIENT_DETAILS + bpa_main.msg_id_base);
      rmp->context = mp->context;
      rmp->sw_if_index = clib_host_to_net_u32 (c->sw_if_index);
      rmp->wan = clib_host_to_net_u32 (c->wan);
      rmp->tap = clib_host_to_net_u32 (c->tap);
      rmp->up = c->up;
      rmp->session_id = clib_host_to_net_u16 (c->up ? c->session_id : 0);
      mac_address_from_bytes (&peer, c->peer);
      mac_address_encode (&peer, rmp->peer);
      vl_api_send_msg (reg, (u8 *) rmp);
    }
}

/* not a unit: needs VPP; lab/flowspec-rate.sh sends it. */
static void
vl_api_bpa_police_set_t_handler (vl_api_bpa_police_set_t *mp)
{
  vl_api_bpa_police_set_reply_t *rmp;
  int rv;

  VALIDATE_SW_IF_INDEX (mp);
  rv = bpa_police_set (clib_net_to_host_u32 (mp->sw_if_index),
		       clib_net_to_host_u32 (mp->ip4_table_index),
		       clib_net_to_host_u32 (mp->ip6_table_index), mp->is_add);
  BAD_SW_IF_INDEX_LABEL;
  REPLY_MACRO (VL_API_BPA_POLICE_SET_REPLY);
}

/* not a unit: needs VPP; lab/flowspec-rate.sh sends it. */
static void
vl_api_bpa_police_get_t_handler (vl_api_bpa_police_get_t *mp)
{
  vl_api_bpa_police_get_reply_t *rmp;
  u32 sw = clib_net_to_host_u32 (mp->sw_if_index);
  int rv = 0;

  REPLY_MACRO2 (VL_API_BPA_POLICE_GET_REPLY, ({
		  rmp->ip4_table_index =
		    clib_host_to_net_u32 (bpa_police_table (sw, 0));
		  rmp->ip6_table_index =
		    clib_host_to_net_u32 (bpa_police_table (sw, 1));
		}));
}

#include <bpa/bpa.api.c>

/* not a unit: it registers this plugin's messages with VPP's API at
 * plugin load, through the api_helper macros. test/test_prismash_config.py
 * reads the .api file those messages are generated from. */
static clib_error_t *
bpa_api_hookup (vlib_main_t *vm)
{
  bpa_main.msg_id_base = setup_message_id_table ();

  /*
   * This one message runs without the API dispatcher's barrier, and takes its
   * own around each thing it changes.
   *
   * It is the message `prismash commit` deletes a pool with, and a delete frees
   * that pool's sessions in budgeted chunks so the datapath keeps running in
   * between. A chunk cannot release a barrier the dispatcher took on its
   * behalf: the release is a no-op at recursion depth, and the commit would
   * stop forwarding for the whole walk exactly as it did before. See
   * bpa_pool_del().
   */
  vl_api_set_msg_thread_safe (vlibapi_get_main (),
			      bpa_main.msg_id_base + VL_API_BPA_POOL_ADD_DEL,
			      1);
  /* The prefix-set load parses a file of tens of thousands of lines and
   * builds a table: all of it outside any barrier, which bpa_pfxset_load()
   * takes itself around the swap alone (#701). Under the dispatcher's
   * barrier the workers would stop for the whole parse. */
  vl_api_set_msg_thread_safe (vlibapi_get_main (),
			      bpa_main.msg_id_base + VL_API_BPA_PFXSET_LOAD,
			      1);
  /* The drain runs a few hundred times a second while a capture does: under
   * the dispatcher's barrier each one would stop every worker. The rings are
   * one writer and one reader, so the read needs none (#706). */
  vl_api_set_msg_thread_safe (vlibapi_get_main (),
			      bpa_main.msg_id_base + VL_API_BPA_CAPTURE_READ,
			      1);
  vl_api_set_msg_thread_safe (vlibapi_get_main (),
			      bpa_main.msg_id_base + VL_API_BPA_CAPTURE_STATUS,
			      1);
  /* Asked at each pass of the FlowSpec watcher: two numbers read (#759). */
  vl_api_set_msg_thread_safe (vlibapi_get_main (),
			      bpa_main.msg_id_base + VL_API_BPA_POLICE_GET, 1);
  return 0;
}

VLIB_API_INIT_FUNCTION (bpa_api_hookup);

/*
 * VPP's own dump of a bridge domain's MAC addresses, answered without stopping
 * the workers (#758): it is what `show segment <name> mac` reads. It walks all
 * 256k buckets of the table whatever is in it, and VPP holds every worker for
 * a message nobody marked: measured on 26.06 at 2.4 GHz, 4.6 ms with no MAC,
 * 9 ms with 4096 and 25 ms with 16384. The walk only reads, and it is the one
 * VPP's own ageing scan (l2fib_scan) makes with the workers running.
 *
 * In a process that ends once it is done: the core's messages get their
 * numbers in a process of VPP's own, after the main loop's entry and after a
 * plugin's own hookup. Marked at either, it changed nothing (measured).
 */
/* not a unit: a VPP process node; it needs the graph and its clock. */
static uword
bpa_core_messages_process (vlib_main_t *vm, vlib_node_runtime_t *rt, vlib_frame_t *f)
{
  u32 id, tries;

  for (tries = 0; tries < 600; tries++)
    {
      id = vl_msg_api_get_msg_index ((u8 *) "l2_fib_table_dump_c25fdce6");
      if (id != ~0)
	{
	  vl_api_set_msg_thread_safe (vlibapi_get_main (), id, 1);
	  break;
	}
      vlib_process_suspend (vm, 0.1);
    }
  return 0;
}

VLIB_REGISTER_NODE (bpa_core_messages_node) = {
  .function = bpa_core_messages_process,
  .type = VLIB_NODE_TYPE_PROCESS,
  .name = "bpa-core-messages",
};
