/*
 * bpa_pppoe_client.h - a WAN that dials its address by PPPoE (#643): the
 * dataplane's half. bpa_pppoe_client.c has the why.
 */

#ifndef __included_bpa_pppoe_client_h__
#define __included_bpa_pppoe_client_h__

#include <vnet/vnet.h>

typedef struct
{
  u32 wan;	   /* the WAN interface the session is on (a VLAN sub too) */
  u32 wan_sup;	   /* its hardware interface's sw_if_index, to send on */
  u32 tap;	   /* the WAN's Linux pair: pppd's side (a VLAN sub too) */
  u32 tap_sup;	   /* its hardware interface's sw_if_index */
  u32 sw_if_index; /* the session's interface, pppoe-client<n> */
  u32 hw_if_index;
  u16 session_id;  /* host order; valid while up */
  u8 peer[6];	   /* the concentrator's MAC */
  u8 up;	   /* a session the dataplane carries */
} bpa_pppoe_client_t;

typedef struct
{
  bpa_pppoe_client_t *clients; /* pool */
  u32 *by_wan;		       /* sw_if_index -> client index + 1, 0 none */
  u32 *by_tap;		       /* the same for the Linux pair */
} bpa_pppoe_client_main_t;

extern bpa_pppoe_client_main_t bpa_pppoe_client_main;

/* The client whose WAN (or Linux pair) is `sw_if_index`, or 0.
 * not a unit: it reads the plugin's own table; the guard calls it per
 * frame, and lab/wan-pppoe-client-study.sh drives it */
static_always_inline bpa_pppoe_client_t *
bpa_pppoe_client_by (u32 *by, u32 sw_if_index)
{
  bpa_pppoe_client_main_t *cm = &bpa_pppoe_client_main;
  if (sw_if_index >= vec_len (by) || by[sw_if_index] == 0)
    return 0;
  return pool_elt_at_index (cm->clients, by[sw_if_index] - 1);
}

int bpa_pppoe_client_add_del (u32 wan, u32 tap, int is_add,
			      u32 *sw_if_index);
int bpa_pppoe_client_session_set (u32 sw_if_index, int up, u16 session_id,
				  const u8 *peer);
clib_error_t *bpa_pppoe_guard_hook (vlib_main_t *vm);

#endif /* __included_bpa_pppoe_client_h__ */
