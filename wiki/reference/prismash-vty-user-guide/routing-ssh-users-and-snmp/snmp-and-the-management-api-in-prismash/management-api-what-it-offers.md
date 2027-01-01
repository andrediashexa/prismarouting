# Management API: what it offers

This page sums up what the gRPC management API reads, writes and follows live, and in which version each thing arrived. For the details for whoever writes the client, see [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn).

# Configure

Open a copy of the configuration (the candidate), edit it with VTY lines, compare, validate, apply (including with confirmation), confirm, go back a revision and save.

If someone changes the configuration while your candidate is open, your commit is refused showing the difference, instead of overwriting it.

# Read and follow

* Read interfaces, pools, subscribers, BGP, OSPF, IS-IS, VRRP and bundles.
* Run any `show`.
* Receive interface counters and CGNAT totals live.

## Since 0.149.2

* **lists the routing table** already split into fields (VRF, prefix, next hops, protocol, distance, metric, whether it was the selected one), in pages, with filters by VRF, family, prefix and protocol. Built for the full table: the first page arrives while the rest is still being read, and the whole list is a single snapshot, with no route repeated or missing even if the table changes midway. It also gives the count per VRF and protocol;
* gives the box's **memory** in numbers and the **load of each dataplane worker** — packets per call and the fraction of time spent on packets, because the CPU of a polling worker is always at 100%;
* gives the **link speed** of each interface, to calculate utilization in %;
* keeps **24 hours of history** of the counters, one sample per minute, which survives an API restart (an upgrade, for example): the web interface graph does not start over from zero;
* puts the **revision** and the **comment** in the notice of each commit, so the client knows which commits were its own;
* answers the standard gRPC **health check**, with the same client certificate;
* tells the caller **which account it is and its role** (administrator, CGNAT operator or read-only), without opening a candidate.

## The CGNAT screens, in fields

* who was behind a public address and port, and whether the answer holds for any moment (the deterministic pool, by the formula) or only for now (a dynamic or reserve block, which already belonged to someone else);
* the subscribers closest to running out of blocks;
* the drops;
* the memory and how many sessions still fit;
* each worker's blocks;
* how many identities the box has (never an identity);
* the check of the configuration trail;
* the ALGs turned on in each pool;
* the port forwards;
* whether this box and the HA peer map subscribers the same way.

In a NAT64 pool the subscriber comes as its IPv6 prefix. Each answer also carries the VTY screen, the same as the terminal shows, because it is the same reading.

## The other screens, in fields

* `show ospf interface`: each interface with the area, the state, the cost, the neighbors, the MTU OSPF announces beside the dataplane MTU, and whether the two block the adjacency;
* `show isis interface`: the circuits, the ones without a neighbor, and whether the dataplane is handing IS-IS to the system;
* `show hardware`: the cards Linux has, which one carries the default route, and what the dataplane has already taken;
* `show logging`: the log configuration of each routing daemon;
* since 0.151.14, `show log` — the record of what happened on the box, with the same filters —, and `GetSystem` says why the dataplane and routing last started (`boot`, `operator`, `upgrade` or `unexpected`), so the web interface does not have to guess "it restarted on its own";
* since 0.152.2, it follows the log live (`WatchEvents`, the API's `monitor log`), configures the syslog destinations of `system` > `logging` and reads, in `GetSystem`, whether each one is getting through.

`show snmp mib` and the Zabbix template come **as a file**, already with the box's enterprise number, to import straight into the NMS.

# Network tests: ping, traceroute and mtr

`ping`, `traceroute` and `mtr` arrive **line by line, while they run**, each reply or hop already in fields, with a summary at the end. The same rules as the VTY apply: the same address, the same count (up to 100), the same 300-second limit, and the box refuses with the same words. If the caller gives up midway, the box stops the test.

# See also

* [SNMP and management API in prismash](/s/wiki-en/doc/snmp-and-the-management-api-in-prismash-jphAgYjEAO) — the overview
* [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn) — roles, services, limits and health check
