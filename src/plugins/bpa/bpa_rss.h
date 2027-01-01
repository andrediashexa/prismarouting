/* bpa_rss.h - each card's queues given to the workers that own what arrives
 * on them (#29). bpa_rsskey.h says how and holds the arithmetic. */
#ifndef __included_bpa_rss_h__
#define __included_bpa_rss_h__

#include <vnet/vnet.h>

/* `bpa { rss-align on }` in startup.conf. Off unless the tuner asked for it:
 * a card's hash is changed only where that was measured on the card. */
extern int bpa_rss_on;

/* The CGNAT was put on an interface, or taken off it. */
void bpa_rss_interface_update (u32 sw_if_index, int is_inside, int enable);
/* A pool came or went: the same question, for every card it may change. */
void bpa_rss_refresh (void);

/* bpa_transceiver.c: the one place that calls into DPDK. */
int bpa_dpdk_rss_key (vnet_hw_interface_t *hi, u32 bits, int by_dst,
		      const char **why);

#endif
