/*
 * bpa_capture.c - the capture of ONE subscriber's packets (#706): the half of
 * bpa_capture.h that meets VPP. What decides whether a packet is the
 * subscriber's, and what a ring keeps, is the header's and is tested there;
 * this file is the two nodes that ask it, the start and the stop that put them
 * on the inside interfaces' arcs and take them off, the per-worker rings, the
 * drain the control plane reads, and the process that ends a capture at its
 * deadline when nobody else does.
 *
 * WHY NOT `pcap trace`. Measured on the first production box, 2026-12-18: it
 * captured nothing on a VLAN sub-interface, and on the parent interface it
 * filled 150,000 packets in 0.2 s at 390 kpps, every packet twice (before and
 * after the translation). A diagnosis of one customer needs the filter in the
 * dataplane and the subscriber's packets only.
 *
 * WHERE IT LOOKS, on each INSIDE interface of the CGNAT:
 *   - the upload, on the ip4-unicast arc before bpa-in2out: the source is the
 *     subscriber's inside address;
 *   - the download, on the ip4-output arc after the CGNAT has rewritten the
 *     destination: the destination is the subscriber's inside address.
 * That is what a tcpdump on the subscriber's own machine would see. IPv4 only:
 * the CGNAT's subscribers are IPv4 inside addresses, and IPv6 is forwarded,
 * not translated, so its capture is another issue.
 *
 * NOTHING WHEN IDLE. The nodes are on an interface's arc only while a capture
 * runs: with none, no packet meets this file.
 *
 * BOUNDS THE DATAPLANE KEEPS ON ITS OWN, whatever the control plane does: a
 * packet cap (shared by every worker through one counter), a deadline, and a
 * ring per worker that drops, and counts, when full.
 */

#include <vlib/vlib.h>
#include <vnet/vnet.h>
#include <vnet/feature/feature.h>
#include <vnet/ip/ip.h>

#include "bpa.h"
#include "bpa_capture.h"

#define BPA_CAP_RING_SLOTS 50000
#define BPA_CAP_MAX_PACKETS 200000
#define BPA_CAP_MAX_SECONDS 120

typedef struct
{
  u32 sw_if_index;
  u8 on;
} bpa_cap_if_t;

typedef struct
{
  u8 active;
  u8 stopped; /* ended, rings kept until drained */
  u32 id;
  bpa_cap_filter_t filter;
  u16 snaplen;
  u32 max_packets;
  u32 kept; /* packets accepted by every ring, atomic */
  f64 t_start;
  f64 deadline;
  u64 unix_start_ns;
  bpa_cap_ring_t *rings; /* one per thread */
  u8 **mems;
  u32 n_rings;
  u32 next_id;
  bpa_cap_if_t *ifs; /* the inside interfaces */
  u32 read_from;     /* round-robin cursor of the drain */
} bpa_capture_main_t;

static bpa_capture_main_t bpa_capture_main;

/* not a unit: the node's body; it needs frames, buffers and the thread's ring.
 * What it asks - whose packet, which way - is bpa_capture.h's, tested there;
 * what it keeps is driven on a box by lab/capture.sh. */
static_always_inline uword
bpa_capture_inline (vlib_main_t *vm, vlib_node_runtime_t *node,
		    vlib_frame_t *frame, int want)
{
  bpa_capture_main_t *cm = &bpa_capture_main;
  u32 *from = vlib_frame_vector_args (frame);
  u32 n = frame->n_vectors, i, thread = vm->thread_index;
  vlib_buffer_t *bufs[VLIB_FRAME_SIZE];
  u16 nexts[VLIB_FRAME_SIZE];
  f64 now = vlib_time_now (vm);
  int live = cm->active && now < cm->deadline && thread < cm->n_rings;

  vlib_get_buffers (vm, from, bufs, n);
  for (i = 0; i < n; i++)
    {
      vlib_buffer_t *b = bufs[i];
      u32 next;

      if (PREDICT_FALSE (live))
	{
	  const u8 *cur = vlib_buffer_get_current (b);
	  int off = want == BPA_CAP_DOWN ?
		      bpa_cap_ip_offset (cur, b->current_length) :
		      ((b->current_length >= 20 && (cur[0] >> 4) == 4) ? 0 : -1);
	  const ip4_header_t *ip = (const ip4_header_t *) (cur + (off > 0 ? off : 0));

	  if (off >= 0 && b->current_length >= (u32) off + 20)
	    {
	      u16 sp = 0, dp = 0;
	      u32 hl = (((const u8 *) ip)[0] & 15) * 4;

	      if ((ip->protocol == IP_PROTOCOL_UDP ||
		   ip->protocol == IP_PROTOCOL_TCP) &&
		  !(clib_net_to_host_u16 (ip->flags_and_fragment_offset) &
		    0x1fff) &&
		  b->current_length >= (u32) off + hl + 4)
		{
		  const u8 *l4 = (const u8 *) ip + hl;
		  sp = (u16) ((l4[0] << 8) | l4[1]);
		  dp = (u16) ((l4[2] << 8) | l4[3]);
		}
	      if (bpa_cap_match (&cm->filter,
				 clib_net_to_host_u32 (ip->src_address.as_u32),
				 clib_net_to_host_u32 (ip->dst_address.as_u32),
				 ip->protocol, sp, dp) == want &&
		  __atomic_load_n (&cm->kept, __ATOMIC_RELAXED) < cm->max_packets)
		{
		  u64 ts = cm->unix_start_ns +
			   (u64) ((now - cm->t_start) * 1e9);

		  if (bpa_cap_ring_put (&cm->rings[thread], ts, (u8) want,
					(const u8 *) ip,
					(u16) clib_net_to_host_u16 (ip->length)))
		    __atomic_add_fetch (&cm->kept, 1, __ATOMIC_RELAXED);
		}
	    }
	}
      vnet_feature_next (&next, b);
      nexts[i] = (u16) next;
    }
  vlib_buffer_enqueue_to_next (vm, node, from, nexts, n);
  return n;
}

VLIB_NODE_FN (bpa_capture_up_node)
(vlib_main_t *vm, vlib_node_runtime_t *node, vlib_frame_t *frame)
{
  return bpa_capture_inline (vm, node, frame, BPA_CAP_UP);
}

VLIB_NODE_FN (bpa_capture_down_node)
(vlib_main_t *vm, vlib_node_runtime_t *node, vlib_frame_t *frame)
{
  return bpa_capture_inline (vm, node, frame, BPA_CAP_DOWN);
}

VLIB_REGISTER_NODE (bpa_capture_up_node) = {
  .name = "bpa-capture-up",
  .vector_size = sizeof (u32),
  .type = VLIB_NODE_TYPE_INTERNAL,
  .n_next_nodes = 1,
  .next_nodes = { [0] = "error-drop" },
};

VLIB_REGISTER_NODE (bpa_capture_down_node) = {
  .name = "bpa-capture-down",
  .vector_size = sizeof (u32),
  .type = VLIB_NODE_TYPE_INTERNAL,
  .n_next_nodes = 1,
  .next_nodes = { [0] = "error-drop" },
};

/* The upload: before the CGNAT, after shallow reassembly like everything in
 * front of it on this arc (test/test_feature_order.py). */
VNET_FEATURE_INIT (bpa_capture_up_ip4, static) = {
  .arc_name = "ip4-unicast",
  .node_name = "bpa-capture-up",
  .runs_before = VNET_FEATURES ("bpa-in2out", "bpa-in2out-handoff",
				"ip4-lookup"),
  .runs_after = VNET_FEATURES ("ip4-sv-reassembly-feature"),
};

/* The download: on the way out to the subscriber, the destination already
 * rewritten by the CGNAT. */
VNET_FEATURE_INIT (bpa_capture_down_ip4, static) = {
  .arc_name = "ip4-output",
  .node_name = "bpa-capture-down",
  .runs_before = VNET_FEATURES ("interface-output"),
};

/* not a unit: it turns the two nodes on or off on one interface's arcs
 * through vnet_feature_enable_disable(), which is VPP's graph. */
static void
bpa_capture_if_apply (bpa_cap_if_t *f, int on)
{
  if (!!f->on == !!on)
    return;
  vnet_feature_enable_disable ("ip4-unicast", "bpa-capture-up", f->sw_if_index,
			       on, 0, 0);
  vnet_feature_enable_disable ("ip4-output", "bpa-capture-down",
			       f->sw_if_index, on, 0, 0);
  f->on = on;
}

/* not a unit: it is called from bpa_interface_feature_enable_disable(), VPP's
 * graph. It records the inside interfaces and, while a capture runs, puts the
 * nodes on each as it arrives. */
void
bpa_capture_interface_update (u32 sw_if_index, int is_inside, int enable)
{
  bpa_capture_main_t *cm = &bpa_capture_main;
  bpa_cap_if_t *f;
  u32 i;

  for (i = 0; i < vec_len (cm->ifs); i++)
    if (cm->ifs[i].sw_if_index == sw_if_index)
      break;
  if (!enable || !is_inside)
    {
      if (i < vec_len (cm->ifs))
	{
	  bpa_capture_if_apply (&cm->ifs[i], 0);
	  vec_del1 (cm->ifs, i);
	}
      return;
    }
  if (i == vec_len (cm->ifs))
    {
      vec_add2 (cm->ifs, f, 1);
      f->sw_if_index = sw_if_index;
      f->on = 0;
    }
  else
    f = &cm->ifs[i];
  bpa_capture_if_apply (f, cm->active);
}

/* not a unit: it frees the rings under no worker's feet - the caller has
 * synced the workers or knows the capture is stopped. */
static void
bpa_capture_free_rings (bpa_capture_main_t *cm)
{
  u32 i;

  for (i = 0; i < cm->n_rings; i++)
    clib_mem_free (cm->mems[i]);
  vec_free (cm->mems);
  vec_free (cm->rings);
  cm->n_rings = 0;
  cm->stopped = 0;
}

/* not a unit: it starts a capture through VPP's barrier and graph. The bounds
 * it refuses are plain comparisons, driven by lab/capture.sh. */
clib_error_t *
bpa_capture_start (const bpa_cap_filter_t *f, u32 snaplen, u32 max_packets,
		   u32 seconds, u32 *id)
{
  bpa_capture_main_t *cm = &bpa_capture_main;
  vlib_main_t *vm = vlib_get_main ();
  u32 n_threads = vlib_get_n_threads (), i;
  bpa_cap_ring_t *rings = 0;
  u8 **mems = 0;
  u16 snap = bpa_cap_clamp_snap (snaplen);
  u32 size = bpa_cap_slot_size (snap) * BPA_CAP_RING_SLOTS;

  if (cm->active)
    return clib_error_return (0, "capture %u is running", cm->id);
  if (bpa_cap_filter_check (f))
    return clib_error_return (0, "a capture names 1 to %u inside addresses",
			      BPA_CAP_MAX_ADDR);
  if (max_packets == 0 || max_packets > BPA_CAP_MAX_PACKETS)
    return clib_error_return (0, "packets: 1 to %u", BPA_CAP_MAX_PACKETS);
  if (seconds == 0 || seconds > BPA_CAP_MAX_SECONDS)
    return clib_error_return (0, "seconds: 1 to %u", BPA_CAP_MAX_SECONDS);

  vec_validate (rings, n_threads - 1);
  vec_validate (mems, n_threads - 1);
  for (i = 0; i < n_threads; i++)
    {
      mems[i] = clib_mem_alloc_aligned (size, CLIB_CACHE_LINE_BYTES);
      if (!mems[i])
	{
	  while (i--)
	    clib_mem_free (mems[i]);
	  vec_free (rings);
	  vec_free (mems);
	  return clib_error_return (0, "out of memory for the rings");
	}
      bpa_cap_ring_init (&rings[i], BPA_CAP_RING_SLOTS, snap, mems[i]);
    }

  vlib_worker_thread_barrier_sync (vm);
  if (cm->n_rings)
    bpa_capture_free_rings (cm);
  cm->filter = *f;
  cm->snaplen = snap;
  cm->max_packets = max_packets;
  cm->kept = 0;
  cm->rings = rings;
  cm->mems = mems;
  cm->n_rings = n_threads;
  cm->read_from = 0;
  cm->t_start = vlib_time_now (vm);
  cm->deadline = cm->t_start + seconds;
  cm->unix_start_ns = (u64) (unix_time_now () * 1e9);
  cm->id = ++cm->next_id;
  cm->stopped = 0;
  cm->active = 1;
  for (i = 0; i < vec_len (cm->ifs); i++)
    bpa_capture_if_apply (&cm->ifs[i], 1);
  vlib_worker_thread_barrier_release (vm);
  *id = cm->id;
  return 0;
}

/* not a unit: it stops the capture through VPP's barrier and graph. The rings
 * stay until the control plane has drained them. 0 when one was running. */
int
bpa_capture_stop (void)
{
  bpa_capture_main_t *cm = &bpa_capture_main;
  vlib_main_t *vm = vlib_get_main ();
  u32 i;

  if (!cm->active)
    return -1;
  vlib_worker_thread_barrier_sync (vm);
  cm->active = 0;
  cm->stopped = 1;
  for (i = 0; i < vec_len (cm->ifs); i++)
    bpa_capture_if_apply (&cm->ifs[i], 0);
  vlib_worker_thread_barrier_release (vm);
  return 0;
}

/* not a unit: it reads what the dataplane holds. */
void
bpa_capture_status (u8 *active, u32 *id, u32 *kept, u64 *dropped,
		    u32 *left_ms)
{
  bpa_capture_main_t *cm = &bpa_capture_main;
  u32 i;
  f64 now = vlib_time_now (vlib_get_main ());

  *active = cm->active;
  *id = cm->id;
  *kept = __atomic_load_n (&cm->kept, __ATOMIC_RELAXED);
  *dropped = 0;
  for (i = 0; i < cm->n_rings; i++)
    *dropped += cm->rings[i].dropped;
  *left_ms = (cm->active && cm->deadline > now) ?
	       (u32) ((cm->deadline - now) * 1000) :
	       0;
}

/*
 * The drain: records packed one after another into `out`, each
 * [u64 ts_ns][u16 orig_len][u16 cap_len][u8 dir][u8 pad x3][cap_len bytes]
 * (big-endian numbers are the API's job; this is the machine's), up to
 * `max_bytes`. Returns the bytes written. *done is set when the capture has
 * ended and every ring is empty, and the rings are freed then.
 *
 * Called from the API thread, a reader beside the workers' writers: the rings
 * are one-writer-one-reader, so no barrier is needed to pop.
 */
/* not a unit: needs VPP (the API message, the rings and the graph); lab/capture.sh
   drives it and bpa_capture.h holds what it decides. */
u32
bpa_capture_read (u8 *out, u32 max_bytes, u8 *done)
{
  bpa_capture_main_t *cm = &bpa_capture_main;
  u32 written = 0, empty = 0, r;

  *done = 0;
  if (!cm->n_rings)
    {
      *done = 1;
      return 0;
    }
  while (empty < cm->n_rings)
    {
      bpa_cap_ring_t *ring = &cm->rings[cm->read_from % cm->n_rings];
      const bpa_cap_rec_t *rec = bpa_cap_ring_peek (ring);
      u32 need;

      cm->read_from++;
      if (!rec)
	{
	  empty++;
	  continue;
	}
      empty = 0;
      need = (u32) sizeof (*rec) + rec->cap_len;
      if (written + need > max_bytes)
	break;
      clib_memcpy_fast (out + written, rec, need);
      written += need;
      bpa_cap_ring_pop (ring);
    }
  if (!cm->active && cm->stopped)
    {
      for (r = 0; r < cm->n_rings; r++)
	if (bpa_cap_ring_peek (&cm->rings[r]))
	  return written;
      /* Stopped and empty: the workers are not writing any more (the stop
       * synced them), so the rings go. */
      vlib_worker_thread_barrier_sync (vlib_get_main ());
      bpa_capture_free_rings (cm);
      vlib_worker_thread_barrier_release (vlib_get_main ());
      *done = 1;
    }
  return written;
}

/* The deadline when nobody ends the capture: the dataplane's own bound, so a
 * dead control plane cannot leave the nodes on the arcs. */
/* not a unit: needs VPP (the API message, the rings and the graph); lab/capture.sh
   drives it and bpa_capture.h holds what it decides. */
static uword
bpa_capture_expiry_process (vlib_main_t *vm, vlib_node_runtime_t *rt,
			    vlib_frame_t *f)
{
  bpa_capture_main_t *cm = &bpa_capture_main;

  while (1)
    {
      vlib_process_suspend (vm, 1.0);
      if (cm->active && vlib_time_now (vm) >= cm->deadline)
	bpa_capture_stop ();
    }
  return 0;
}

VLIB_REGISTER_NODE (bpa_capture_expiry_node) = {
  .function = bpa_capture_expiry_process,
  .type = VLIB_NODE_TYPE_PROCESS,
  .name = "bpa-capture-expiry",
};

/* not a unit: a CLI handler, VPP's machinery. */
static clib_error_t *
bpa_show_capture_command_fn (vlib_main_t *vm, unformat_input_t *input,
			     vlib_cli_command_t *cmd)
{
  u8 active;
  u32 id, kept, left;
  u64 dropped;

  bpa_capture_status (&active, &id, &kept, &dropped, &left);
  if (!id)
    {
      vlib_cli_output (vm, "no capture has run");
      return 0;
    }
  vlib_cli_output (vm, "capture %u: %s, %u kept, %llu dropped, %u ms left", id,
		   active ? "running" : "ended", kept,
		   (unsigned long long) dropped, left);
  return 0;
}

VLIB_CLI_COMMAND (bpa_show_capture_command, static) = {
  .path = "show bpa capture",
  .short_help = "show bpa capture",
  .function = bpa_show_capture_command_fn,
};

/* not a unit: a CLI handler, VPP's machinery. `set bpa capture <address>
 * [packets <n>] [seconds <n>] | off`, for a bench; the operator's way in is
 * the API. */
static clib_error_t *
bpa_set_capture_command_fn (vlib_main_t *vm, unformat_input_t *input,
			    vlib_cli_command_t *cmd)
{
  bpa_cap_filter_t f;
  ip4_address_t a;
  u32 packets = 10000, seconds = 30, id;
  clib_error_t *e;

  if (unformat (input, "off"))
    return bpa_capture_stop () ? clib_error_return (0, "no capture is running") :
				 0;
  clib_memset (&f, 0, sizeof (f));
  if (!unformat (input, "%U", unformat_ip4_address, &a))
    return clib_error_return (0, "expected an inside address or `off`");
  f.addr[0] = clib_net_to_host_u32 (a.as_u32);
  f.n_addr = 1;
  while (unformat_check_input (input) != UNFORMAT_END_OF_INPUT)
    {
      if (unformat (input, "packets %u", &packets))
	;
      else if (unformat (input, "seconds %u", &seconds))
	;
      else
	return clib_error_return (0, "unknown input `%U'",
				  format_unformat_error, input);
    }
  e = bpa_capture_start (&f, BPA_CAP_DEF_SNAP, packets, seconds, &id);
  if (!e)
    vlib_cli_output (vm, "capture %u started", id);
  return e;
}

VLIB_CLI_COMMAND (bpa_set_capture_command, static) = {
  .path = "set bpa capture",
  .short_help = "set bpa capture <inside-address> [packets <n>] [seconds <n>] "
		"| off",
  .function = bpa_set_capture_command_fn,
};
