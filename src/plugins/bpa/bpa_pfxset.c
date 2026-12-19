/*
 * bpa_pfxset.c - traffic counted per named set of prefixes (#701): the half of
 * bpa_pfxset.h that meets VPP. What decides which set an address is in is the
 * header's (and is unit-tested there); this file is the node that asks it for
 * every packet, the counters it adds to, the loader that builds a table aside
 * and swaps it in, and the CLI that prints the result.
 *
 * WHERE IT COUNTS. On the interfaces the CGNAT runs on, before the CGNAT's own
 * nodes, so the address it reads is a PUBLIC one in both directions:
 *   - an OUTSIDE interface counts the packet's SOURCE ("in", the download:
 *     the remote end is where it came from), before bpa-out2in rewrites the
 *     destination;
 *   - an INSIDE interface counts the packet's DESTINATION ("out", the upload),
 *     before bpa-in2out rewrites the source.
 * IPv6 is forwarded, not translated, so the same two nodes sit on its arc. What
 * the box forwards between two interfaces that have no CGNAT role is not
 * counted, and the API says so.
 *
 * NOTHING FOR AN EMPTY LIST. The nodes are on an interface's arc only while a
 * table is loaded: with no sets a packet does not meet this file at all.
 *
 * THE SWAP. A table is parsed and built whole, outside the barrier; the
 * pointer, the names and the counters are replaced inside it, so a worker
 * never reads half of one table and half of another's counter vector.
 */

#include <vlib/vlib.h>
#include <vnet/vnet.h>
#include <vnet/feature/feature.h>
#include <vnet/ip/ip.h>
#include <vlibapi/api.h>
#include <vlibmemory/api.h>
#include <ctype.h>
#include <stdio.h>
#include <sys/stat.h>

#include "bpa.h"
#include "bpa_pfxset.h"

#define BPA_PFXSET_MAX_SETS	1024
#define BPA_PFXSET_MAX_PREFIXES 2000000
#define BPA_PFXSET_NAME_MAX	63

typedef struct
{
  u32 sw_if_index;
  u8 is_inside;
  u8 on; /* the counting node is on this interface's arcs */
} bpa_pfxset_if_t;

typedef struct
{
  bpa_pfxset_t *cur; /* NULL: counting is off */
  u32 n_sets;
  char **names;	     /* n_sets names */
  u32 *set_n_prefixes;
  f64 loaded_at;
  vlib_combined_counter_main_t cm_in;
  vlib_combined_counter_main_t cm_out;
  bpa_pfxset_if_t *ifs;
} bpa_pfxset_main_t;

/* The counters live in the stats segment (VPP puts a combined counter there
 * whenever it has a name), so they are NEVER vlib_free_combined_counter()ed:
 * that vec_free()s a vector that is not on the main heap, and the next thing to
 * register in the segment - a packet-generator interface's error counters, in
 * lab/pfxset.sh - died in vlib_stats_create_counter. A reload validates the
 * counters to the new size (they only grow) and zeroes them. */
static bpa_pfxset_main_t bpa_pfxset_main = {
  .cm_in = { .name = "pfxset-in", .stat_segment_name = "/bpa/pfxset/in" },
  .cm_out = { .name = "pfxset-out", .stat_segment_name = "/bpa/pfxset/out" },
};

/* not a unit: the node's body; it needs frames, buffers and the thread's
 * counters. What it asks - which set an address is in - is bpa_pfxset.h's,
 * tested there; the sums are driven on a box by lab/pfxset.sh. */
static_always_inline uword
bpa_pfxset_inline (vlib_main_t *vm, vlib_node_runtime_t *node,
		   vlib_frame_t *frame, int is_out)
{
  bpa_pfxset_main_t *pm = &bpa_pfxset_main;
  const bpa_pfxset_t *t = pm->cur;
  vlib_combined_counter_main_t *cm = is_out ? &pm->cm_out : &pm->cm_in;
  u32 *from = vlib_frame_vector_args (frame);
  u32 n = frame->n_vectors, i, thread = vm->thread_index;
  vlib_buffer_t *bufs[VLIB_FRAME_SIZE];
  u16 nexts[VLIB_FRAME_SIZE];

  vlib_get_buffers (vm, from, bufs, n);
  for (i = 0; i < n; i++)
    {
      vlib_buffer_t *b = bufs[i];
      const u8 *h = vlib_buffer_get_current (b);
      u32 set = BPA_PFX_NONE, bytes = 0, next;

      if (PREDICT_TRUE (t != 0))
	{
	  if ((h[0] >> 4) == 4)
	    {
	      const ip4_header_t *ip = (const ip4_header_t *) h;
	      set = bpa_pfxset_lookup4 (
		t, clib_net_to_host_u32 (is_out ? ip->dst_address.as_u32 :
						  ip->src_address.as_u32));
	      bytes = clib_net_to_host_u16 (ip->length);
	    }
	  else if ((h[0] >> 4) == 6)
	    {
	      const ip6_header_t *ip = (const ip6_header_t *) h;
	      const ip6_address_t *a = is_out ? &ip->dst_address :
						&ip->src_address;
	      set = bpa_pfxset_lookup6 (t, clib_net_to_host_u64 (a->as_u64[0]),
					clib_net_to_host_u64 (a->as_u64[1]));
	      bytes = clib_net_to_host_u16 (ip->payload_length) + 40;
	    }
	  else
	    goto next;
	  if (set == BPA_PFX_NONE)
	    set = pm->n_sets;
	  if (PREDICT_TRUE (set <= pm->n_sets))
	    vlib_increment_combined_counter (cm, thread, set, 1, bytes);
	}
    next:
      vnet_feature_next (&next, b);
      nexts[i] = (u16) next;
    }
  vlib_buffer_enqueue_to_next (vm, node, from, nexts, n);
  return n;
}

VLIB_NODE_FN (bpa_pfxset_in_node)
(vlib_main_t *vm, vlib_node_runtime_t *node, vlib_frame_t *frame)
{
  return bpa_pfxset_inline (vm, node, frame, 0);
}

VLIB_NODE_FN (bpa_pfxset_out_node)
(vlib_main_t *vm, vlib_node_runtime_t *node, vlib_frame_t *frame)
{
  return bpa_pfxset_inline (vm, node, frame, 1);
}

VLIB_REGISTER_NODE (bpa_pfxset_in_node) = {
  .name = "bpa-pfxset-in",
  .vector_size = sizeof (u32),
  .type = VLIB_NODE_TYPE_INTERNAL,
  .n_next_nodes = 1,
  .next_nodes = { [0] = "error-drop" },
};

VLIB_REGISTER_NODE (bpa_pfxset_out_node) = {
  .name = "bpa-pfxset-out",
  .vector_size = sizeof (u32),
  .type = VLIB_NODE_TYPE_INTERNAL,
  .n_next_nodes = 1,
  .next_nodes = { [0] = "error-drop" },
};

/* Before the CGNAT's nodes and after shallow reassembly, as everything in
 * front of the CGNAT on these arcs is (test/test_feature_order.py): the
 * source or destination read here is the public one. */
VNET_FEATURE_INIT (bpa_pfxset_in_ip4, static) = {
  .arc_name = "ip4-unicast",
  .node_name = "bpa-pfxset-in",
  .runs_before = VNET_FEATURES ("bpa-out2in", "bpa-out2in-handoff",
				"ip4-lookup"),
  .runs_after = VNET_FEATURES ("ip4-sv-reassembly-feature"),
};

VNET_FEATURE_INIT (bpa_pfxset_out_ip4, static) = {
  .arc_name = "ip4-unicast",
  .node_name = "bpa-pfxset-out",
  .runs_before = VNET_FEATURES ("bpa-in2out", "bpa-in2out-handoff",
				"ip4-lookup"),
  .runs_after = VNET_FEATURES ("ip4-sv-reassembly-feature"),
};

VNET_FEATURE_INIT (bpa_pfxset_in_ip6, static) = {
  .arc_name = "ip6-unicast",
  .node_name = "bpa-pfxset-in",
  .runs_before = VNET_FEATURES ("bpa-nat64-in2out", "bpa-nat64-in2out-handoff",
				"ip6-lookup"),
  .runs_after = VNET_FEATURES ("ip6-sv-reassembly-feature"),
};

VNET_FEATURE_INIT (bpa_pfxset_out_ip6, static) = {
  .arc_name = "ip6-unicast",
  .node_name = "bpa-pfxset-out",
  .runs_before = VNET_FEATURES ("bpa-nat64-in2out", "bpa-nat64-in2out-handoff",
				"ip6-lookup"),
  .runs_after = VNET_FEATURES ("ip6-sv-reassembly-feature"),
};

/* not a unit: it turns this plugin's two nodes on or off on one interface's
 * arcs through vnet_feature_enable_disable(), which is VPP's graph. */
static void
bpa_pfxset_if_apply (bpa_pfxset_if_t *f, int on)
{
  const char *node = f->is_inside ? "bpa-pfxset-out" : "bpa-pfxset-in";

  if (!!f->on == !!on)
    return;
  vnet_feature_enable_disable ("ip4-unicast", node, f->sw_if_index, on, 0, 0);
  vnet_feature_enable_disable ("ip6-unicast", node, f->sw_if_index, on, 0, 0);
  f->on = on;
}

/* not a unit: it is called from bpa_interface_feature_enable_disable(), VPP's
 * graph. It records which interfaces the CGNAT runs on and, while a table is
 * loaded, puts the counting node on each as it arrives. */
void
bpa_pfxset_interface_update (u32 sw_if_index, int is_inside, int enable)
{
  bpa_pfxset_main_t *pm = &bpa_pfxset_main;
  bpa_pfxset_if_t *f;
  u32 i;

  for (i = 0; i < vec_len (pm->ifs); i++)
    if (pm->ifs[i].sw_if_index == sw_if_index)
      break;
  if (!enable)
    {
      if (i < vec_len (pm->ifs))
	{
	  bpa_pfxset_if_apply (&pm->ifs[i], 0);
	  vec_del1 (pm->ifs, i);
	}
      return;
    }
  if (i == vec_len (pm->ifs))
    {
      vec_add2 (pm->ifs, f, 1);
      f->sw_if_index = sw_if_index;
      f->on = 0;
    }
  else
    f = &pm->ifs[i];
  f->is_inside = is_inside;
  bpa_pfxset_if_apply (f, pm->cur != 0);
}

/* A set name: letters, digits, dot, dash, underscore. Nothing else is in a
 * name a catalogue gives its contents, and a name is printed in a table.
 *
 * not a unit: it is static to the file that holds VPP's clib_error_t and its
 * CLI, which does not compile outside VPP; lab/pfxset.sh reads the refusal of
 * a bad name. */
static int
bpa_pfxset_name_ok (const char *s)
{
  size_t n = strlen (s), i;

  if (n == 0 || n > BPA_PFXSET_NAME_MAX)
    return 0;
  for (i = 0; i < n; i++)
    if (!isalnum ((unsigned char) s[i]) && s[i] != '.' && s[i] != '-' &&
	s[i] != '_')
      return 0;
  return 1;
}

/* not a unit: it reads a file, builds the table and swaps it under VPP's
 * worker barrier. The decisions it makes about a line are the header's
 * bpa_pfx_parse(), tested there; what it refuses is driven by
 * lab/pfxset.sh. */
clib_error_t *
bpa_pfxset_load (const char *path)
{
  bpa_pfxset_main_t *pm = &bpa_pfxset_main;
  vlib_main_t *vm = vlib_get_main ();
  bpa_pfxset_t *nt = 0, *old;
  bpa_pfx_t *ps = 0;
  char **names = 0, **old_names;
  u32 *counts = 0, *old_counts;
  FILE *fp;
  char line[512];
  u32 lineno = 0, i;
  clib_error_t *err = 0;

  if (!path || !path[0])
    goto swap;

  fp = fopen (path, "r");
  if (!fp)
    return clib_error_return (0, "cannot open %s", path);
  while (fgets (line, sizeof (line), fp))
    {
      char *name, *text, *save = 0;
      bpa_pfx_t p;
      bpa_pfx_err_t e;
      u32 set;

      lineno++;
      if (!strchr (line, '\n') && !feof (fp))
	{
	  err = clib_error_return (0, "line %u is too long", lineno);
	  goto out;
	}
      name = strtok_r (line, " \t\r\n", &save);
      if (!name || name[0] == '#')
	continue;
      text = strtok_r (0, " \t\r\n", &save);
      if (!text || strtok_r (0, " \t\r\n", &save))
	{
	  err = clib_error_return (0, "line %u: expected `<set> <prefix>`",
				   lineno);
	  goto out;
	}
      if (!bpa_pfxset_name_ok (name))
	{
	  err = clib_error_return (
	    0, "line %u: a set name is 1 to 63 letters, digits, . - _", lineno);
	  goto out;
	}
      for (set = 0; set < vec_len (names); set++)
	if (!strcmp (names[set], name))
	  break;
      if (set == vec_len (names))
	{
	  if (set >= BPA_PFXSET_MAX_SETS)
	    {
	      err = clib_error_return (0, "more than %u sets",
				       BPA_PFXSET_MAX_SETS);
	      goto out;
	    }
	  vec_add1 (names, strdup (name));
	  vec_add1 (counts, 0);
	}
      if (!strcmp (text, "-"))
	continue;
      e = bpa_pfx_parse (text, &p);
      if (e != BPA_PFX_OK)
	{
	  err = clib_error_return (
	    0, "line %u: %s: %s", lineno, text,
	    e == BPA_PFX_ERR_HOSTBITS ? "bits set beyond the length" :
	    e == BPA_PFX_ERR_LEN      ? "length out of range" :
					"not an address/length");
	  goto out;
	}
      if (vec_len (ps) >= BPA_PFXSET_MAX_PREFIXES)
	{
	  err = clib_error_return (0, "more than %u prefixes",
				   BPA_PFXSET_MAX_PREFIXES);
	  goto out;
	}
      p.set = set;
      vec_add1 (ps, p);
      counts[set]++;
    }
out:
  fclose (fp);
  if (err)
    goto fail;
  if (vec_len (names) == 0)
    {
      err = clib_error_return (0, "no set in the file");
      goto fail;
    }
  nt = calloc (1, sizeof (*nt));
  if (!nt || bpa_pfxset_build (nt, ps, vec_len (ps)))
    {
      err = clib_error_return (0, "out of memory building the table");
      free (nt);
      nt = 0;
      goto fail;
    }
  vec_free (ps);

swap:
  vlib_worker_thread_barrier_sync (vm);
  old = pm->cur;
  old_names = pm->names;
  old_counts = pm->set_n_prefixes;
  pm->cur = 0;
  pm->n_sets = vec_len (names);
  pm->names = names;
  pm->set_n_prefixes = counts;
  if (nt)
    {
      vlib_validate_combined_counter (&pm->cm_in, pm->n_sets);
      vlib_validate_combined_counter (&pm->cm_out, pm->n_sets);
      for (i = 0; i <= pm->n_sets; i++)
	{
	  vlib_zero_combined_counter (&pm->cm_in, i);
	  vlib_zero_combined_counter (&pm->cm_out, i);
	}
      pm->loaded_at = unix_time_now ();
    }
  pm->cur = nt;
  /* The nodes go on the interfaces' arcs, or off them, inside the same
   * barrier: a worker never runs the node against a table that is not there
   * yet, nor an arc that points at a node about to go. */
  for (i = 0; i < vec_len (pm->ifs); i++)
    bpa_pfxset_if_apply (&pm->ifs[i], pm->cur != 0);
  vlib_worker_thread_barrier_release (vm);

  if (old)
    {
      bpa_pfxset_free (old);
      free (old);
    }
  for (i = 0; i < vec_len (old_names); i++)
    free (old_names[i]);
  vec_free (old_names);
  vec_free (old_counts);
  return 0;

fail:
  for (i = 0; i < vec_len (names); i++)
    free (names[i]);
  vec_free (names);
  vec_free (counts);
  vec_free (ps);
  if (nt)
    {
      bpa_pfxset_free (nt);
      free (nt);
    }
  return err;
}

/* not a unit: it reads the counters of the running dataplane, summed over its
 * threads by VPP. */
void
bpa_pfxset_read (u32 idx, vlib_counter_t *in, vlib_counter_t *out)
{
  bpa_pfxset_main_t *pm = &bpa_pfxset_main;

  vlib_get_combined_counter (&pm->cm_in, idx, in);
  vlib_get_combined_counter (&pm->cm_out, idx, out);
}

/* not a unit: it hands the API the table's shape. */
u32
bpa_pfxset_n_sets (void)
{
  return bpa_pfxset_main.cur ? bpa_pfxset_main.n_sets : 0;
}

/* not a unit: it hands the API a set's name, the last index being "other". */
const char *
bpa_pfxset_name (u32 idx)
{
  return idx < bpa_pfxset_main.n_sets ? bpa_pfxset_main.names[idx] : "other";
}

/* not a unit: it hands the API a set's prefix count. */
u32
bpa_pfxset_prefixes (u32 idx)
{
  return idx < bpa_pfxset_main.n_sets ? bpa_pfxset_main.set_n_prefixes[idx] : 0;
}

/* not a unit: it hands the API the moment the table was loaded. */
f64
bpa_pfxset_loaded_at (void)
{
  return bpa_pfxset_main.loaded_at;
}

/* not a unit: a CLI handler, VPP's machinery. */
static clib_error_t *
bpa_show_pfxset_command_fn (vlib_main_t *vm, unformat_input_t *input,
			    vlib_cli_command_t *cmd)
{
  u32 n = bpa_pfxset_n_sets (), i;

  if (!n)
    {
      vlib_cli_output (vm, "no prefix sets loaded: traffic is not counted");
      return 0;
    }
  vlib_cli_output (vm, "%-24s %10s %14s %14s %14s %14s", "set", "prefixes",
		   "packets-in", "bytes-in", "packets-out", "bytes-out");
  for (i = 0; i <= n; i++)
    {
      vlib_counter_t in, out;

      bpa_pfxset_read (i, &in, &out);
      vlib_cli_output (vm, "%-24s %10u %14llu %14llu %14llu %14llu",
		       bpa_pfxset_name (i), bpa_pfxset_prefixes (i),
		       (unsigned long long) in.packets,
		       (unsigned long long) in.bytes,
		       (unsigned long long) out.packets,
		       (unsigned long long) out.bytes);
    }
  return 0;
}

VLIB_CLI_COMMAND (bpa_show_pfxset_command, static) = {
  .path = "show bpa pfxset",
  .short_help = "show bpa pfxset",
  .function = bpa_show_pfxset_command_fn,
};

/* not a unit: a CLI handler, VPP's machinery. `set bpa pfxset <file>|off`:
 * the same load the binary API does, for a bench and for an operator
 * debugging with vppctl. */
static clib_error_t *
bpa_set_pfxset_command_fn (vlib_main_t *vm, unformat_input_t *input,
			   vlib_cli_command_t *cmd)
{
  u8 *path = 0;
  clib_error_t *e;

  if (unformat (input, "off"))
    return bpa_pfxset_load (0);
  if (!unformat (input, "%s", &path))
    return clib_error_return (0, "expected a file or `off`");
  vec_add1 (path, 0);
  e = bpa_pfxset_load ((char *) path);
  vec_free (path);
  return e;
}

VLIB_CLI_COMMAND (bpa_set_pfxset_command, static) = {
  .path = "set bpa pfxset",
  .short_help = "set bpa pfxset <file> | off",
  .function = bpa_set_pfxset_command_fn,
};
