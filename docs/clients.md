# For API clients

What each release changes for a program that talks to the box over the
management API (`prisma.v1`, [docs/api.md](api.md)) - written for the web
interface (prisma-web), which vendors the contract and compares this file
against the release it last vendored. Newest first, one entry per release,
including releases that change nothing a client sees (they say so, so a gap
is never a question).

| | |
|---|---|
| **Who** | Written by whoever cuts the release, in the same commit; read by every API client's maintainers. |
| **What** | Per release: the contract's sha256, API-visible behaviour (errors, limits, units, ordering, health), new or changed fields (unit, counter or gauge, reset, sentinels, 0 vs absent), known bugs a client must work around and the release that fixes them, the lab box's version and upgrade windows, and bench results only when they change what a client should do. |
| **Where** | This file. The contract is `api/prisma/v1/prisma.proto` and `api/health/v1/health.proto`; the full reference is docs/api.md; the box's own changes are in CHANGELOG.md. |
| **When** | Every release, at merge time. A release with no entry here is a release this file failed. |

The lab box clients test against is the X520 bench, **10.40.200.166**. An
upgrade there recreates the management container: the API is gone for about a
minute (74 s measured on 0.149.4, from the upgrade command to the service
answering) and every open stream and session ends. Upgrades are announced here
and to the prisma-web session before they run.


The contract before 0.149.2 - ConfigService, OperationalService's reads,
TelemetryService.Subscribe and Show - has no entry here: it is described rpc by
rpc in [docs/api.md](api.md). Which VTY command each rpc reaches, and which
commands no rpc reaches yet, is [docs/api-coverage.md](api-coverage.md),
generated from the VTY's grammar.

## 0.163.4 - A FlowSpec rate limit holds with any number of workers

* **Contract:** unchanged (`prisma.proto` sha256 `37c21b9c07c22e1775bac7377da06d717129f4ee74c25da36030cb2d82f84b44`, the same as 0.163.3). A rate that `ListFlowspecRules` says is enforced is now held with more than one worker (#759).

## 0.163.3 - Layer-2 segments over VXLAN

* **Contract:** additive (`prisma.proto` sha256 `37c21b9c07c22e1775bac7377da06d717129f4ee74c25da36030cb2d82f84b44`). New: `OperationalService.ListSegments` and `ListSegmentMacs` (#758), with `Segment`, `SegmentPort`, `SegmentRemote` and `SegmentMac`. `in_dataplane` is read from the dataplane and never assumed; `unreadable` means it did not answer; the packet counters start when the tunnel is made. The `segment` statements are written as lines through `Edit`.
* **Releases 0.158.4 to 0.163.2 have no entry here.** What they changed for a client is in `CHANGELOG.md` and in the contract's own comments.

## 0.158.3 - The IOS-XE interop rows are measured

* **Contract:** unchanged (`prisma.proto` sha256 `dfc628c47b307b1972c5a2142599a9cf83dd192deaec2b2a14608723570fb5b1`, the same as 0.158.2).
* **Behaviour:** none; `docs/sdwan.md`'s interop table only (#652). A patch release: the API is down only for the usual upgrade window.

## 0.158.2 - An IPsec peer that comes back from another address is answered

* **Contract:** unchanged (`prisma.proto` sha256 `dfc628c47b307b1972c5a2142599a9cf83dd192deaec2b2a14608723570fb5b1`, the same as 0.158.1).
* **Behaviour:** an IPsec tunnel whose peer behind a NAT changes address now carries traffic again within seconds (#655); before, `ListTunnels` showed the peer at its new address with the IKE SA established while nothing crossed the tunnel until the next CHILD rekey. A patch release: the API is down only for the usual upgrade window.

## 0.158.1 - A tunnel the box starts again is accepted by IOS-XE

* **Contract:** unchanged (`prisma.proto` sha256 `dfc628c47b307b1972c5a2142599a9cf83dd192deaec2b2a14608723570fb5b1`, the same as 0.158.0).
* **Behaviour:** an IPsec tunnel whose peer deleted its IKE SA is started again by the box with its CHILD SA (#654). Against IOS-XE it used to stay down until the peer initiated (34 s measured); it is now back in about 3 s. `ListTunnels` and `ListEvents` show it, as before. A patch release: the API is down only for the usual upgrade window.

## 0.158.0 - The medium dials a PPPoE WAN from its first boot

* **Contract:** unchanged (`prisma.proto` sha256 `dfc628c47b307b1972c5a2142599a9cf83dd192deaec2b2a14608723570fb5b1`, the same as 0.157.5). This entry also stands for 0.157.6 to 0.157.10, which had none and changed no message, field or number either.
* **A minor: the medium changes.** Its installer installs the PPPoE client's script (#644), so a box installed from this medium dials a WAN with `ipv4 address pppoe` at its first boot; one installed from 0.157.0 did so only after its first upgrade. Nothing in `ListInterfaces`' `pppoe` changes: on such a box it said `"stopped"` or `"unknown"` until then.
* **Behaviour since 0.157.5, through `Show` only:** `show route` prints a tunnel route's underlay hop (0.157.7); a box with a dialling WAN no longer aborts the dataplane on `show bpa pppoe-access` (0.157.6). An IPsec tunnel whose peer deleted a duplicate IKE SA is re-established instead of staying down (0.157.9): `ListInterfaces` and `ListEvents` show it come back.
* **The lab box** is upgraded the usual way, with the usual window (about a minute with the API gone).

## 0.157.5 - A PPPoE client on a branch's WAN

* **Contract:** additive (`prisma.proto` sha256 `dfc628c47b307b1972c5a2142599a9cf83dd192deaec2b2a14608723570fb5b1`; 0.157.4's was `c44170be3767b582714dfa326ac5d82a9a3f53e4ff461ce8cbc50429154847df`). New fields and one new message only, no number reused or renumbered: `InterfaceConfig` 20-25 (`ipv4_pppoe`, `pppoe_username`, `pppoe_password`, `pppoe_password_set`, `pppoe_service_name`, `pppoe_distance`), `Interface.pppoe` (12) and the message `PppoeClient`. A client built on 0.157.4's proto keeps working: it does not see the new fields.
* **A WAN that dials by PPPoE** (#643): `ipv4 address pppoe`, `pppoe username <name>`, `pppoe password <password>`, `pppoe service-name <name>` and `pppoe default-route distance <1-255>` under `interface <wan>`, written through `SetConfig` as `InterfaceConfig.ipv4_pppoe` and the `pppoe_*` fields, or as lines through `Edit`. **`pppoe_password` is write-only**: `GetConfig` answers it empty, with `pppoe_password_set` saying whether one is held; a `SetConfig` that leaves it empty keeps the one the box holds, and the reply's lines show `pppoe password <set, not shown>`. `pppoe_distance` 0 is no statement (254, as `dhcp_distance`). `Check` refuses an interface that dials with an IPv4 address typed or `ipv4_dhcp`, with no username or password, that is also a BNG access interface (`PppoeConfig`'s interfaces), that has no Linux pair, or that is in a VRF; a `pppoe_*` field set on an interface that does not dial is refused as a line (`'ipv4 address pppoe' comes first`).
* **`ListInterfaces`**: the WAN's `pppoe` (`PppoeClient`), unset on an interface that does not dial: `state` `"up"` (a session the dataplane carries), `"dialling"`, `"failed"` (`last_failure` says why, in pppd's words - "PAP authentication failed", "Timeout waiting for PADO packets"), `"stopped"` or `"unknown"` (the box's pppoe-client container said nothing for 30 s); `session_id`, `concentrator` (a MAC), `address`, `peer` and `dns` empty or 0 when not up; `uptime_seconds` a gauge since the session came up; `last_failure_seconds` -1 with none; `distance`, `preferred` (the preferred default among the sessions and the leases) and `followed_by` as `DhcpLease` has them. The session's address is on the interface the dataplane carries it on, `session_interface` (`pppoe-client<n>`), which `ListInterfaces` lists as an interface of its own with that /32 in `addresses`; the WAN's own `addresses` do not carry it. `pppoe-client<n>` is the box's, made by the WAN's statement: it never appears in `GetConfig`, `GetRunning` or `ShowCandidate`, and a client SHOULD NOT configure it.
* **Behaviour:** `ListEvents` gains the kind `"pppoe-client"` (a session up, one lost, a dial refused, `reason` pppd's words). `Show` of `show pppoe client [<interface>]` is the screen. The box's default routes a session gives are FRR's, tagged as a lease's (3631631631), and `GetRunning` never carries them. A patch release: the API is down only for the usual upgrade window.

## 0.157.4 - Traffic steered over a tunnel by prefix and DSCP

* **Contract:** additive (`prisma.proto` sha256 `c44170be3767b582714dfa326ac5d82a9a3f53e4ff461ce8cbc50429154847df`; 0.157.0's was `d6dfe41bb51e95360624e4de12d7eb497005a8e84f348beacd0ddca316fc85fc`). New only, no number reused or renumbered: the rpc `OperationalService.ListSteeringRules` with `ListSteeringRulesRequest`, `ListSteeringRulesResponse` and `SteeringRule`; `TypedConfig.steering` (34) with `SteeringConfig` and `SteeringRuleConfig`. A client built on 0.157.0's proto keeps working: it does not see them.
* **Steering** (#642): the `traffic-steering` block - `interface <name>` (repeatable), and `rule <name>` with `match destination <prefix>`, `match dscp <0-63|ef|af11..af43|cs0..cs7|default>` and `via tun<n>` - written as lines through `Edit` at path `["traffic-steering"]` and `["traffic-steering", "rule <name>"]`, read as fields in GetConfig area `"steering"`: a match not said is `""` (any destination, any DSCP); `dscp` is as written (`"ef"`, `"46"`).
* **`ListSteeringRules`** is `show traffic-steering` typed: per rule `state` `"steering"`, `"fallen back"` or `"not applied"`, and `""` when the path prober cannot be read - `unreadable` says why, and a rule is then NOT known to steer. `reason` is the box's sentence for a fall back (`"tun1 is down"`, `"tun1 demoted: latency 92.6 ms over 60 ms"`, `"tun1's BFD session to 10.255.1.2 is down"`), `state_seconds` how long it has been in that state, `packets` a counter of the packets its routes matched since the policy tables were last rebuilt (a commit that changes the block rebuilds them), -1 when not read. Poll it no faster than every 5 s: it reads the dataplane's counters per rule.
* **Behaviour:** `ListEvents` gains the kind `"steering"` (a rule fallen back, with why, or steering again). `Show` of `show traffic-steering` is the screen. A VRF numbered 2147483000-2147483646 is now refused at `commit check`: those are the policy tables'. A patch release: the API is down only for the usual upgrade window.

## 0.157.0 - SD-WAN on the medium

* **Contract:** unchanged (`prisma.proto` sha256 `d6dfe41bb51e95360624e4de12d7eb497005a8e84f348beacd0ddca316fc85fc`, the same as 0.156.18). No message, field or number changes, and no screen a client reads changed.
* **A minor: the medium changes.** The ISO now carries `vpp-crypto-engines` among the host's packages and `prisma-ike` among its images, and its installer makes the IKE directories (#635). A box installed from this medium has every SD-WAN part of 0.156.9-0.156.16 from its first boot; a box upgraded to it gets nothing new over 0.156.16 through the API.
* **The lab box** is upgraded the usual way, with the usual window (about a minute with the API gone).

## 0.156.18 - The medium's first boot keeps its memory

* **Contract:** unchanged (`prisma.proto` sha256 `d6dfe41bb51e95360624e4de12d7eb497005a8e84f348beacd0ddca316fc85fc`, the same as 0.156.17). No message, field or number changes.
* **Behaviour:** none a client asks for (#639). A box whose tuning asks for no hugepages - a live medium, an installed box before its tuning reboot, a box with no core to isolate - no longer holds the 2 GB of 2M hugepages VPP's packaged `80-vpp.conf` took and nothing used: about 2 GB more memory available there, and `HugePages_Total` reads 0 instead of 1024. A tuned box (hugepages on its kernel command line) is unchanged.
* **Operators on 0.156.14 to 0.156.17:** nothing leaks; the watcher of events and its children were measured flat for ten minutes. The console's `netlink: 24 bytes leftover ... python3` every few seconds (since 0.156.12) is prisma-ike-sync's dump request and harmless; it stops with this release. On an untuned box the 2 GB comes back at the first boot after the upgrade, or whenever the tuner next runs (a commit that restarts it); to have it now, `sysctl -w vm.nr_hugepages=0` - only on a box whose `/proc/cmdline` carries no `hugepages=`.

## 0.156.17 - Two labs red on master

* **Contract:** unchanged (`prisma.proto` sha256 `d6dfe41bb51e95360624e4de12d7eb497005a8e84f348beacd0ddca316fc85fc`, the same as 0.156.16). No message, field or number changes.
* **Behaviour:** none a client sees (#636). Two labs were fixed, not the box: `lab/nat64.sh` now commits `api permit-root yes` before asking `ListTop` with a root certificate, which 0.156.4 (#621) made the box refuse otherwise - a client using a root certificate still needs that statement. The release carries no change to the upgrade artifact's code: the API is down only for the usual upgrade window.

## 0.156.16 - Paths chosen by measured link quality

* **Contract:** additive (`prisma.proto` sha256 `d6dfe41bb51e95360624e4de12d7eb497005a8e84f348beacd0ddca316fc85fc`; 0.156.15's was `de265adc745fab238a35a1e1a1822e92362014697cbc7bbc172e22f3787f69ef`). New fields only, no number reused or renumbered: `TunnelConfig` 29-35 (`quality_probe`, `quality_destination`, `quality_loss`, `quality_latency`, `quality_jitter`, `quality_hold`, `quality_hysteresis`) and `Tunnel` 37-52 (`quality_probe`, `quality_destination`, `quality_state`, `quality_reason`, `quality_loss_percent`, `quality_latency_ms`, `quality_jitter_ms`, `quality_out_loss_percent`, `quality_back_loss_percent`, `quality_out_jitter_ms`, `quality_back_jitter_ms`, `quality_probes`, `quality_local_preference`, `quality_prepend`, `quality_since_seconds`, `quality_unreadable`). A client built on 0.156.15's proto keeps working: it does not see the new fields.
* **A measured path** (#630): `quality probe stamp|icmp [destination <address>]`, `quality threshold [loss <1-100>] [latency <1-60000>] [jitter <1-60000>]`, `quality hold <0-3600>` and `quality hysteresis <0-90>` under `interface tun<n>`, written as lines through `Edit` at path `interface tun<n>` and read as `TunnelConfig.quality_*`: `quality_probe` "" is a tunnel not measured; a threshold not set is 0; `quality_hold` and `quality_hysteresis` -1 are unset (the defaults, 10 s and 20 %).
* **`ListTunnels`** carries the measurement in `Tunnel.quality_*`, empty, 0 or -1 on a tunnel not measured. `quality_state` is `"good"`, `"demoted"` or `"measuring"`, and `""` when the prober cannot be read - `quality_unreadable` says why, and the figures are then -1: not "good". Figures are over the last 5 s of probes: loss in percent, latency the mean round trip and jitter the mean difference between consecutive round trips, in ms, gauges, -1 when nothing answered. `quality_probe` says what produced them: `"stamp"` gives each direction's loss and jitter too, `"icmp"` the round trip only and its `quality_out_*`/`quality_back_*` are -1. `quality_local_preference` (99 for the best of the demoted paths, 98 for the next) and `quality_prepend` are what a demotion gave its routes, 0 when not demoted. Poll it no faster than every 5 s: the figures are a 5 s window, recomputed every second.
* **Behaviour:** on a box with a measured path, `GetRunning` and `show running-config` never carry the `PQ-` route-maps the box puts in FRR, and `Show` of `show bgp ...` shows a demoted path's lower `localpref`. `ListEvents` gains the kind `"quality"` (a path demoted, restored, or moved in the order of the demoted ones, `reason` the figure and its threshold). `Show` of `show quality` is the measured paths' table. A patch release: the API is down only for the usual upgrade window.

## 0.156.15 - A PPPoE session's interface is not configuration again

* **Contract:** unchanged (`prisma.proto` sha256 `de265adc745fab238a35a1e1a1822e92362014697cbc7bbc172e22f3787f69ef`, the same as 0.156.14). No message, field or number changes.
* **Behaviour** (#634): on a box running PPPoE, 0.156.10 to 0.156.14 put every subscriber session's interface into the running configuration - `GetRunning`, `ShowCandidate` and `Compare` carried `interface pppoe_session<n>` with a `tcp-mss` line, and `GetConfig` area `interfaces` an `InterfaceConfig` per session with `tcp_mss` set - and kept them after `no pppoe`. From this release none of them is there. A client that listed or stored those entries SHOULD drop them. The box's own saved file, if written by one of those releases with subscribers dialled, now loads without them and says so in one note. Sessions are read, as before, from `ListPppoeSessions`. A patch release: the API is down only for the usual upgrade window.

## 0.156.14 - a branch's WAN by DHCP

* **Contract:** additive (`prisma.proto` sha256 `de265adc745fab238a35a1e1a1822e92362014697cbc7bbc172e22f3787f69ef`; 0.156.13's was `d5db49d18441713c1d6474edd0c204da27e2eab884a27b05d859f3850088711a`). New fields and one message only, no number reused or renumbered: `InterfaceConfig` 18-19 (`ipv4_dhcp`, `dhcp_distance`), `TunnelConfig.source_interface` (28), `Tunnel.source_interface` (36), `Interface.dhcp` (11, the new message `DhcpLease`). A client built on 0.156.13's proto keeps working: it does not see the new fields.
* **`InterfaceConfig.ipv4_dhcp`** (#631): `ipv4 address dhcp`, the interface's IPv4 address, default route and the box's resolvers from a DHCP lease. **The leased address is NOT in `InterfaceConfig.ipv4`** - it is the lease's, not configuration, and `GetRunning` never carries it; an interface with `ipv4_dhcp` and an `ipv4` address is refused at `Check`. `dhcp_distance` is `dhcp default-route distance <1-255>`, the distance of the lease's default route against every other route to 0.0.0.0/0; 0 is no statement, which is 254. `SetConfig` with fields `ipv4_dhcp` and `dhcp_distance` stages `ipv4 address dhcp` / `no ipv4 address dhcp` and `dhcp default-route distance <n>` / `no dhcp default-route distance`, the lease before its distance.
* **`ListInterfaces`**: `Interface.dhcp` is set when the interface has a DHCP client - `state` (`"bound"`, `"discover"`, `"request"`), `address` (`"a.b.c.d/m"`, `""` with no lease), `router`, `server`, `dns`, `lease_seconds`, `renewal_seconds`, `expires_in_seconds` (a gauge, counting down from the dataplane's clock), `distance`, `preferred` (its route is the one the leases' would choose: lowest distance) and `followed_by` (the tunnels whose source follows it). The leased address is in `Interface.addresses`, first, as every address the interface holds always was. A lease that changes changes `address` between two reads; nothing else announces it but `show log kind dhcp` (and `GetLog` with kind `"dhcp"`).
* **`TunnelConfig.source_interface`**: `tunnel source <interface>`, the tunnel's source is whatever address that interface holds, for every mode. `source` is then the address it resolved to at the last commit, read only, and an address of 0.0.0.0/8 (or 100::/64) while the interface has none - a placeholder, one per tunnel: the tunnel exists and sends nothing. Written as a line through `Edit`, as every tunnel statement. `Tunnel.source_interface` in `ListTunnels` is the same; a tunnel following a lease is rebuilt when the address changes, so its counters (WireGuard's, IPsec's SAs') start again at 0.
* **Behaviour:** `Check` refuses DHCP on a loopback or a tunnel, DHCP beside a typed IPv4 address, `dhcp default-route distance` without `ipv4 address dhcp`, a tunnel source interface the configuration has no block for or that has no address, a static route carrying tag 3631631631 (the lease routes' own), and `ipv4 address pppoe` (a PPPoE client: measured and refused, docs/sdwan.md 2.3). `GetRunning`'s routing never carries the lease routes FRR holds. A patch release; the API is down only for the usual upgrade window.

## 0.156.13 - BGP over the tunnels, with two hubs

* **Contract:** additive (`prisma.proto` sha256 `d5db49d18441713c1d6474edd0c204da27e2eab884a27b05d859f3850088711a`; 0.156.12's was `b45b5ae3690480f877c59ba16b6d81232c09f594987735a07b356f00bafa73be`). New fields and one new message only, no number reused or renumbered: `BgpConfig.listen_ranges` (9, the new message `BgpListenRange`: `prefix`, `peer_group`), `BgpConfig.listen_limit` (10) and `BgpNeighbor.dynamic` (8). A client built on 0.156.12's proto keeps working: it does not see the new fields.
* **A hub's listen ranges** (#629): `bgp listen range <prefix> peer-group <group>` and `bgp listen limit <1-65535>` inside `router bgp`. `GetConfig` area `bgp` reads them as `listen_ranges` and `listen_limit` (0: not stated, and the routing daemon's default, 100, applies); before this release the same statements, had they been typed, would have been in `BgpConfig.other`. They are written as lines through `Edit` at path `router bgp <asn>`, as every router-level BGP statement is. `commit check` refuses a range into a group that is not declared or has no `remote-as`, a prefix with host bits, and two overlapping ranges; `no neighbor <group>` is refused while a range names the group.
* **`ListBgpNeighbors`** lists a session a range accepted like any other, with `dynamic` true: it has no `neighbor` statement of its own and goes away when the session does, so a client that matches neighbours against `BgpConfig.neighbors` should not report it as unconfigured. Its peer group is the range's.
* **Behaviour:** `Show` of `show bgp summary` marks such a session with `*` before its address, closes with a line `* accepted from a listen range: <n> of at most <limit>` on a box with a range, and its AS column is ten characters wide instead of eight (a private 4-byte ASN is ten digits). A client parsing that text by column should re-read the header. A patch release: the API is down only for the usual upgrade window.

## 0.156.12 - IPsec IKEv2 tunnels

* **Contract:** additive (`prisma.proto` sha256 `b45b5ae3690480f877c59ba16b6d81232c09f594987735a07b356f00bafa73be`; 0.156.11's was `5a61373f6b8ad967e6285ff53caee0b0d848856052fea189aaaef9ec4c37ffb5`). New fields, messages and rpcs only, no number reused or renumbered: `TunnelConfig` 15-27 (`ike_preshared_key_set`, `ike_certificate`, `ike_ca`, `ike_local_id`, `ike_remote_id`, `ike_proposals`, `esp_proposals`, `ike_lifetime`, `sa_lifetime`, `dpd`, `protection`, `ike_local_selectors`, `ike_remote_selectors`), `Tunnel` 27-35 (`ike_state`, `ike_peer`, `ike_peer_behind_nat`, `ike_established_seconds`, `ike_suite`, `child_sas`, `last_failure`, `last_failure_at`, `ike_unreadable`), the messages `IpsecChildSa`, `IpsecPkiItem` and the requests and responses of three new rpcs, `OperationalService.ListIpsecPki`, `ImportIpsecPki` and `DeleteIpsecPki`. A client built on 0.156.11's proto keeps working: it does not see the new fields.
* **`TunnelConfig.mode` can be `"ipsec"`** (#628), and a `"gre"` tunnel can have `protection` `"ipsec"` (GRE over IPsec); `encrypted` is true for both. The statements are lines through `Edit` at path `interface tun<n>`: `tunnel mode ipsec`, `tunnel protection ipsec`, `tunnel ipsec preshared-key|certificate|ca|local-id|remote-id|ike-proposal|esp-proposal|ike-lifetime|sa-lifetime|dpd|ike-version ...`. `destination` MAY be empty on an `"ipsec"` tunnel: any peer that authenticates (a hub). `ike_proposals`/`esp_proposals` empty mean the defaults (AES-256-GCM first); `ike_local_selectors`/`ike_remote_selectors` empty mean everything (0.0.0.0/0 and ::/0), and are set for a policy-based peer; `ike_lifetime`/`sa_lifetime` 0 mean 14400 and 3600; `dpd` -1 means the default, 10 s, and 0 is off.
* **The preshared key is WRITE-ONLY in the typed reads**: `ike_preshared_key_set` only; `Compare`, `Show` and a `SetConfigResponse`'s lines read `tunnel ipsec preshared-key <set, not shown>`. **`GetRunning`/`ShowCandidate` carry it**, as every secret since #597. **A private key is never in any configuration**: certificates live in a store, `ImportIpsecPki{kind "certificate"|"ca", name, pem}` (the certificate and its unencrypted PRIVATE KEY for "certificate"), answered with the item - subject, issuer, `not_after`, `sha256_fingerprint`, `key_held` - and nothing of the key. INVALID_ARGUMENT with the VTY's reason for a PEM that is not what the kind needs or a key that is not the certificate's; PERMISSION_DENIED for an account that is not an administrator. `DeleteIpsecPki` refuses (INVALID_ARGUMENT) a certificate a running tunnel names. A tunnel naming a certificate the store does not hold is refused at `Check`/`Commit`.
* **`ListTunnels`** carries, for an IPsec-protected tunnel: `ike_state` (`"ESTABLISHED"`, `"CONNECTING"`, other charon words, `""` for none), `ike_peer` (`"addr:port"` as IKE sees it - a NAT's), `ike_peer_behind_nat`, `ike_established_seconds` (a gauge; -1 for none), `ike_suite`, `child_sas` (each `spi_in`/`spi_out` in hex, `state`, `age_seconds`, `rekey_in_seconds`, `suite`, and `bytes_in`, `bytes_out`, `packets_in`, `packets_out`: counters of that SA in the dataplane, which a rekey replaces - they start again at 0), `last_failure` and `last_failure_at` (`""` for none since the IKE daemon started). When the IKE daemon's state cannot be read (`ike_unreadable` says why) those fields are empty, not "down". **Two IKE SAs per tunnel is normal** between two Prisma boxes that both have a destination: both initiate, and both SAs are kept. Empty or 0 for GRE, IPIP and WireGuard.
* **Behaviour:** `Check` refuses DES, 3DES, MD5, SHA-1, DH groups below 14, NULL, ChaCha20-Poly1305 and `ike-version 1`, each with its reason in the diagnostics, and an IPsec tunnel with `tunnel underlay vrf`. Changing an IPsec statement does not rebuild the tunnel (its IKE SA is ended and negotiated again); `tunnel protection` on GRE does. A new container, `prisma-ike`, ships in the upgrade artifact; the API is down only for the usual upgrade window.

## 0.156.11 - WireGuard as a tunnel mode

* **Contract:** additive (`prisma.proto` sha256 `5a61373f6b8ad967e6285ff53caee0b0d848856052fea189aaaef9ec4c37ffb5`; 0.156.10's was `e6dda51816a8c03d42224f68af4a464d7dd5540f7550661081efcd9680ff07b4`). New fields only, no number reused or renumbered: `TunnelConfig` 7-14 (`listen_port`, `peer_public_key`, `peer_port`, `allowed_prefixes`, `keepalive`, `private_key_set`, `preshared_key_set`, `public_key`) and `Tunnel` 14-26 (`public_key`, `listen_port`, `peer_public_key`, `peer_endpoint`, `peer_state`, `handshake_age_seconds`, `last_received_seconds`, `rx_bytes`, `tx_bytes`, `rx_packets`, `tx_packets`, `keepalive`, `allowed_prefixes`). A client built on 0.156.10's proto keeps working: it does not see the new fields.
* **`TunnelConfig.mode` can be `"wireguard"`** (#627), a value a client that switches on it has not seen; `encrypted` is true for it. The WireGuard statements are written as lines through `Edit` at path `interface tun<n>`: `tunnel wireguard listen-port|private-key|peer-public-key|peer-port|allowed-prefix|keepalive|preshared-key ...`. `destination` is the peer's endpoint and MAY be empty (learned from the peer's handshake). `listen_port` and `peer_port` 0 mean the default, 51820; `allowed_prefixes` empty means any address.
* **The private key and the preshared key are WRITE-ONLY in the typed reads.** No field of `TunnelConfig` or `Tunnel` carries either; `Compare`, `Show` and a `SetConfigResponse`'s `lines`/`output` read `tunnel wireguard private-key <set, not shown>`. A client learns `private_key_set` / `preshared_key_set` and the derived `public_key`, the one to hand to the peer. **The configuration's text - `GetRunning`, `ShowCandidate` - carries both keys**, as it carries an SNMP community, a BGP password and the RADIUS secrets (unchanged since #597): it is the text the box holds and reloads, and a client that stores it stores the keys - treat it as a secret. `Edit` with `tunnel wireguard private-key generate` makes a key on the box; its public key is then in `TunnelConfig.public_key` - the line's own output is not a channel a client should parse.
* **`ListTunnels`** carries, for a WireGuard tunnel, the peer as the dataplane has it now: `peer_endpoint` (`"addr:port"`, `"[v6]:port"`, or `""` before any), `peer_state` (`"established"`, `"handshaking"`, `"dead"`), `handshake_age_seconds` and `last_received_seconds` (gauges in seconds; **-1** for never, and -1 when the dataplane build cannot be read for them), and `rx_bytes`, `tx_bytes`, `rx_packets`, `tx_packets` (counters of the tunnel interface since it was created - a rebuilt tunnel starts at 0; a keepalive is a packet of no bytes). Empty or 0 for GRE and IPIP.
* **Behaviour:** `commit check` refuses a WireGuard tunnel without source, private key or peer key, with `tunnel underlay vrf`, with an address that is not a /30, /31, /126 or /127, or sharing a port or peer key with another; any change to a WireGuard tunnel's statements rebuilds it (the peer re-handshakes, its counters restart). The dataplane image grows by 9 MB; a patch release, the API down only for the usual upgrade window.

## 0.156.10 - a tunnel is an interface of the product

* **Contract:** additive (`prisma.proto` sha256 `e6dda51816a8c03d42224f68af4a464d7dd5540f7550661081efcd9680ff07b4`; 0.156.9's was `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`). New fields and messages only, no number reused or renumbered: `InterfaceConfig.tcp_mss` (17), `TypedConfig.tunnels` (33, the new message `TunnelConfig`: `name`, `mode`, `source`, `destination`, `underlay_vrf`, `encrypted`), and the rpc `OperationalService.ListTunnels` (`ListTunnelsRequest.name`, `ListTunnelsResponse.tunnels` of the new `Tunnel`). A client built on 0.156.9's proto keeps working: it does not see the new fields.
* **A tunnel is an interface** (#626): `interface tun<n>` (tun0-tun1023) with `tunnel mode gre|ipip`, `tunnel source`, `tunnel destination` and `tunnel underlay vrf <id>`. `InterfaceConfig.kind` is `"tunnel"` for one - a value a client that switches on `kind` has not seen before. Its own statements are `TunnelConfig`, GetConfig area `"tunnels"`, read as fields and written as lines through `Edit` at path `interface tun<n>` (the arrangement `BundleConfig` has); everything else about it - addresses, `vrf` (the overlay's table), `mtu`, `shutdown`, `tcp_mss` - is its `InterfaceConfig`, written by `SetConfig` as for any interface. `TunnelConfig.encrypted` is read only and false for both modes; the box's screens say `NOT ENCRYPTED`, and a UI showing a tunnel SHOULD say it too. `GetSchema` gains the mode `interface (tunnel)`.
* **`InterfaceConfig.tcp_mss`**: `tcp-mss <n>` on any interface, 536-9000, the IPv4 MSS a TCP handshake crossing it is lowered to both ways (IPv6's is 20 less); 0 is no statement. `SetConfig` with field `tcp_mss` stages `tcp-mss <n>` or `no tcp-mss`.
* **`ListTunnels`** is `show tunnel` typed: per tunnel the mode, ends, `underlay_vrf`, `encrypted`, `state` (`"up"`/`"down"`), `addresses`, `mtu`, `overhead_bytes` (24 for GRE over IPv4, 20 for IPIP, 44 and 40 over IPv6), `tcp_mss` (0 none), `linux_name` (the pair's names, as `ListInterfaces`) and `cgnat_translates` (true on a box with a CGNAT pool: a subscriber's traffic into the tunnel is translated unless the pool has `bypass destination` for the far side). It reads the dataplane: a tunnel the candidate has and the box does not is not listed. `ListInterfaces` lists a tunnel like any interface, unchanged.
* **Behaviour:** `commit check` refuses a tunnel with no mode, source or destination, ends of two families, one address as both ends, or two tunnels of one mode with the same ends and table (`error: interface tun1: a tunnel already made`); it warns when no interface in the underlay table holds the source. A commit that creates a loopback now brings it up unless the block says `shutdown` (before, it stayed down until a second commit, and came back down from `--load`): a client that read `shutdown` under a new loopback in `GetRunning` will not see it. A patch release: the API is down only for the usual upgrade window.

## 0.156.9 - what a tunnel does on this dataplane, measured

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.156.8). No message, field or number changes, and no screen changed: the release carries measurement labs and `docs/sdwan.md` only (#625). This entry was added with 0.156.10, the release that missed it noted.

## 0.156.8 - lending blocks between workers is configuration

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.156.7). No message, field or number changes.
* **`rebalance enable|disable` is a new statement under `nat` > `cgnat`** (#633): whether a dynamic pool's worker whose slice ran out may borrow a block from another worker's. Off by default, and off is said by its absence: `GetRunning` and `ShowCandidate` carry `  rebalance enable` inside the `nat` / `cgnat` block only while it is on. **There is no typed field for it**: `GetConfig`'s area `cgnat_globals` returns it verbatim in `other` (`"cgnat rebalance enable"`), and a client writes it as a line through `ConfigService.Edit` at path `nat`, `cgnat`. A field of its own would be a contract change and is not made in a patch release. `cgnat_globals` is not written by `SetConfig` (it is read as fields and written as lines, as before), so no typed write can drop it.
* **`Show` of `show cgnat blocks` gains a first line** on a box with a dynamic pool: `rebalance off: ...`, `rebalance on: ...` or `rebalance on, and idle: ...` (one worker). A client parsing that text line by line should ignore a line it does not know; the typed reading of the screen is unchanged. A patch release: the API is down only for the usual upgrade window.

## 0.156.7 - the export spill is the log volume it was sold as

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.156.6). No message, field or number changes.
* **`LogStream.spill_cap_bytes` is no longer always 256 MiB** (#616). It is the ceiling in force for that stream: on a box whose spill directory is its own log volume, the volume's size less the larger of 1 GiB and a tenth, divided by the TCP streams enabled, in whole MiB and never below 256 MiB - 28,373,417,984 bytes (27,059 MiB) on the installer's default 30 GB with one stream, half that each with both. Where the spill directory is not a volume of its own (the root filesystem) it stays 268,435,456. It changes when a TCP stream is enabled or disabled, so a client that cached it should read it with the stream. The proto's comment still says "(256 MiB)" and is not changed in a patch release; this entry is the correction. `dropped_over_cap` is unchanged in meaning. `LoggingState.text` (the `show cgnat logging` screen) gains two lines under each TCP stream's `file` line, `ceiling ...` and `~N day(s) of collector outage at 200k subscribers`; a client that parses that text line by line should ignore lines it does not know. A patch release: the API is down only for the usual upgrade window.

## 0.156.6 - VTY advice an operator can follow

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.156.5). No message, field or number changes.
* **Texts a client may show changed wording; none changed meaning** (#617). Refusals and notes no longer name an issue number or a repository file: `radius` under `pppoe` (a `SetConfig`/`Commit` error) now reads "RADIUS is no longer configured under 'pppoe' but under 'aaa' > 'radius': ..."; a `session-limit` above 100000 reads "... is more than was measured working, 100000: every session is an interface in the dataplane, and no dataplane was seen holding more"; `mode dynamic` reads "mode dynamic is now 'mode bpa'"; the reserved-VRF refusal says "prisma-bp is the backplane the box's containers use". In the typed schema, the box-owned `vrf prisma-<name>` reason and the `vrf <name> table` help lose their "#447"/"#540"; `GetTuningAdvice`'s `proxmox_hookscript` loses "(#596)" from its header comment. A client that matches on these strings (it should not) must match the new ones.
* **The commit check warning for an unannounced pool prefix** (#623), in the commit and check output (`CommitResponse.output`): its last advice row was `'ip route <pfx> blackhole' and 'network <pfx>' under the BGP address family` and is now `'<pfx> next-hop blackhole' under 'router static', and 'network <pfx>' under the BGP address family` (`... the BGP IPv6 address family` for a NAT64 prefix); a pool in a VRF gets `'ip route <pfx> blackhole' under 'vrf <name>', and 'network <pfx>' under 'router bgp <asn> vrf <name>'`. Severity, subject and the first two rows are unchanged.

## 0.156.5 - commit check refuses what a PPPoE commit refuses

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.156.4). No message, field or number changes.
* **Behaviour:** the `pppoe` and `aaa` refusals (no gateway, no access interface, an interface the dataplane lacks, a session limit the box cannot hold, a listener with no client, and the rest) are now said by the commit check, so a `Commit` with `check` - and the check SetConfig runs on a staged edit - returns them as FAILED_PRECONDITION with the VTY's words, where before it passed and only the commit refused. Each is `error: pppoe: not applied` (or `error: aaa radius: not applied`) followed by the reason, as the commit already printed. Two refusals are new (#622): a PPPoE `address_pools` range that no CGNAT pool serving VRF 0 or every VRF covers - by its prefix-inside, or by a prefix-list-inside deny that routes it untranslated - is refused, the range not covered named; and a `dynamic_authorization_listen` address the host does not hold, or holds in a VRF management is not in, is refused as `error: dynamic-authorization listen <address>: not on this box` (or `: in vrf <name>`). Removing or shrinking the CGNAT pool that covered an address-pool is refused the same way. A client that wrote an uncovered PPPoE pool before has a box that loads it and warns; the next change to `pppoe`, `aaa` or a CGNAT pool is refused until the pool is covered. A patch release: the API is down only for the usual upgrade window.

## 0.156.4 - the API refuses a root certificate unless told to

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.156.3). No message, field or number changes.
* **Behaviour, breaking for a client that uses root:** a client certificate whose Common Name is root - or any account with uid 0 - is refused on every call with `UNAUTHENTICATED` and "the client certificate names root (uid 0), refused unless 'api permit-root yes'" (#621). The box's new statement `api permit-root yes` (default no) serves it again, read by the server at the next call with no restart; it is configuration written and read as lines (`Edit`, `GetRunning`), and `ApiConfig` has no field for it. A client that acts as root should get an account of its own with the role it needs (`prisma-admin` configures everything); root keeps only the host's root-only file doors (resolv.conf, sshd, snmpd, the SNMPv3 users, another account's keys).
* **Behaviour:** a Common Name that is no account on the box is now refused up front with `UNAUTHENTICATED` and "certificate CN `<name>` names no account on this box". It used to reach a session that could not start and was answered `UNAVAILABLE` with getpwnam's KeyError in the message, which read as the box being at fault. A patch release: the API is down only for the usual upgrade window.

## 0.156.3 - documents that agree with the product

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.156.2). No message, field or number changes.
* **`LookupTranslation`'s `text` says `BPA` where it said `DYNAMIC`** (#619): the screen's second row for a block allocated on demand is now `pool <name>, block <n>, BPA`, as every other screen has said since 0.151.1. `source` is `SOURCE_BPA` as before, and that field, not the text, is what a client should read: a box upgraded to 0.156.3 whose dataplane has not been restarted still prints `DYNAMIC`, and the server reads both. A patch release: the API is down only for the usual upgrade window.

## 0.156.2 - wiki pages for what shipped with none

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.156.1). No message, field or number changes. The public wiki gains a page for integrators of this API (#620); it describes the contract as it is and changes nothing a client sees. A patch release: the API is down only for the usual upgrade window.

## 0.156.1 - the wiki against the product at 0.156.0

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.156.0). No message, field or number changes. The release carries the public wiki's audit (#615) and a fix to the tool that mirrors it; nothing an API client reads changes. A patch release: the API is down only for the usual upgrade window.

## 0.156.0 - the medium installs qemu-guest-agent

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.155.19). No message, field or number changes. The medium installs `qemu-guest-agent` (#614), a host package an API client does not see. A Y release with a new medium; a box upgraded to it keeps the API down only for the usual upgrade window.

## 0.155.19 - management in a VRF takes a card only Linux has

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.155.18). No message, field or number changes. A management card the dataplane does not own (a virtio NIC Linux keeps on a VM) can now be put in the management VRF with `interface <name> / vrf <id>` (#613): GetSystem's management interfaces and the running configuration that GetConfig returns can name such a card, and a SetConfig that gives it anything besides `vrf` is refused with "Linux's, so 'vrf' alone applies". A Linux interface put into a tenant VRF by hand is now read back as configuration, so a rollback to a revision without it takes it out. A patch release: the API is down only for the usual upgrade window.

## 0.155.18 - a sub-interface the dataplane already paired is not reported missing

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.155.17). No message, field or number changes. A commit that creates a sub-interface of a paired card no longer prints `note: <name> has no Linux end` when the dataplane paired it on its own (#612); a client reading a commit's printed lines through Edit sees one note fewer. A patch release: the API is down only for the usual upgrade window.

## 0.155.17 - bpa rebalance lends on refused subscribers, not refused packets

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.155.16). No message, field or number changes. `bpa rebalance` (off by default, and still off) measures demand as distinct subscribers refused in the last five seconds instead of refused packets since boot (#611); `show bpa blocks`' refusal count, and natEvent 12, are unchanged. A patch release: the API is down only for the usual upgrade window.

## 0.155.16 - the PPPoE shapers over SNMP

* **Contract:** unchanged (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`, the same as 0.155.15). No message, field or number changes. The release adds the shapers' box-wide totals to SNMP (`prBngShaper`, PRISMA-ROUTING-MIB) and the Zabbix template, which an API client does not read. A patch release: the API is down only for the usual upgrade window.

## 0.155.15 - a queue per PPPoE session: the plan shaped, not only policed

* **Contract:** additive (`prisma.proto` sha256 `9b298af151af06689e5e694c5b2e5b832d9b154241567f64fa5c1cf303e8ce32`; 0.155.14 was `f9a8eda1...`). New: `PppoeConfig.rate_limit_download` (18) and `rate_limit_upload` (19), each `"shaper"`, `"policer"` or `""` for no statement, which means the default (download `shaper`, upload `policer`); `PppoeSummary.rate_limit_download` (31) and `rate_limit_upload` (32), what enforces each direction now; `PppoeSessionDetail.shapers` (5), one `PppoeShaper` per shaped direction - `rate_kbit`, `queue_ms` (the queue's bound), `queued_packets`/`queued_bytes`/`queued_ms` (gauges, now), `queued_bytes_max` (gauge, since the session began), `passed_packets`, `delayed_packets`, `dropped_queue_packets`, `dropped_codel_packets`, `dropped_box_packets`, `bytes` (counters from the session's start, kept across a CoA), `delay_avg_us` and `delay_max_us`. A direction a policer enforces is in `policers` as before, not in `shapers`.
* **Behaviour:** a SetConfig with an empty `fields` that writes the whole `pppoe` block and leaves both new fields empty does not change the choice - an older client cannot switch a box back to the policer by accident; name them in `fields` to clear them. Changing either field restarts the PPPoE control plane: every session redials.
* **Upgrade:** a box with `pppoe` configured rewrites its PPPoE files at the first load on 0.155.15 (format 7), so its sessions redial once, and from then on their download is shaped. A patch release: the API is down only for the usual upgrade window.

## 0.155.14 - BNG phase 1, RADIUS and IPv6 on PPPoE delivered

* **Contract:** unchanged (`prisma.proto` sha256 `f9a8eda173b07ae71ddcebf2edc8fc704505a7a30a8a38b0422fb39f47b93c8f`, the same as 0.155.13). Nothing a client sees changes: the release carries the roadmap's record that #597, #607 and #609 are delivered, and #610 (per-subscriber shaping) as the next BNG item. A patch release: the API is down only for the usual upgrade window.

## 0.155.13 - a prefix RADIUS delegates is in the session trail

* **Contract:** unchanged (`prisma.proto` sha256 `f9a8eda173b07ae71ddcebf2edc8fc704505a7a30a8a38b0422fb39f47b93c8f`, the same as 0.155.12). No message, field or number changes.
* **Known bug fixed:** on 0.155.12 a prefix delegated from RADIUS's `Delegated-IPv6-Prefix` was routed and shown in `ListPppoeSessions`' `ipv6_delegated_prefix`, but `ListPppoeHistory` with an address inside it returned no entry, and the history entry's `ipv6_delegated_prefix` and `delegated` stayed empty. From 0.155.13 they are filled from when the prefix was routed, as for a pool's. Sessions delegated on 0.155.12 keep their gap. A patch release: the API is down only for the usual upgrade window.

## 0.155.12 - IPv6 on PPPoE sessions: SLAAC and a delegated prefix

* **Contract:** additive (`prisma.proto` sha256 `f9a8eda173b07ae71ddcebf2edc8fc704505a7a30a8a38b0422fb39f47b93c8f`; 0.155.11's was `a3e837230c432d56e82f3b0b9d1385140aeec2746a2b91ac74060f45dd22a8ff`). New fields only, no number reused or renumbered: `PppoeConfig.ipv6_enable` (14), `ipv6_prefix_pools` (15), `ipv6_delegated_pools` (16, the new message `PppoeDelegatedPool` with `prefix` and `length`), `ipv6_dns_servers` (17); the session's `ipv6_prefix` and `ipv6_delegated_prefix`; the summary's `ipv6`, `ipv6_prefix_pools` and `ipv6_delegated_pools`; the history entry's `ipv6_prefix`, `ipv6_delegated_prefix` and `delegated` (a Timestamp). `""` means none - an IPv4-only session has both prefixes empty.
* **`SetConfig` of `pppoe` with an empty `fields` does NOT touch the four IPv6 fields unless the request sets one of them** (#609). This is an exception to the "empty means every field" rule, on purpose: a client built before 0.155.12 that writes the `pppoe` block whole would otherwise turn the box's IPv6 off. To remove IPv6, name the fields (`"ipv6_enable"`, `"ipv6_prefix_pools"`, `"ipv6_delegated_pools"`, `"ipv6_dns_servers"`) with empty values. docs/api.md says the same.
* **`ListPppoeHistory` takes an IPv6 address** in `address`: it names the sessions whose WAN /64 held it, or whose delegated prefix held it from the time it was delegated (`delegated`) - asked before delegation, it names nobody.
* **`GetSchema`** gains the `ipv6` statements under `pppoe`, and the digest changes. A box that configures no `ipv6` behaves as 0.155.11: IPv6CP is refused. A patch release: the API is down only for the usual upgrade window.

## 0.155.11 - the PPPoE session trail's head sent off the box

* **Contract:** unchanged (`prisma.proto` sha256 `a3e837230c432d56e82f3b0b9d1385140aeec2746a2b91ac74060f45dd22a8ff`, the same as 0.155.10). No message, field or number changes.
* **The events carry a new `kind`, `trail`** (#597): `source` `host`, `component` `bng`, `subject` the trail's file (`pppoe-sessions.log`, or a closed month's `pppoe-sessions.log.2026-09`), severity `info` - `warning` when a head is not past the last one said, which means the trail is not the chain that head was of. The text carries the head's seq and sha256; it is written when the head has moved and an hour has passed since the last one, at the watcher's first reading after a start or a boot, and for each month's file when it is closed. `ListEvents` with `kind` `trail` lists them, and `WatchEvents` streams them as they are written. `kind` is extensible: a client that maps it to labels MUST show an unknown value as it is rather than drop the event. A client that keeps the events it streams holds a copy of the head off the box, which is what `VerifyPppoeHistory`'s head is compared with. A patch release: the API is down only for the usual upgrade window.

## 0.155.10 - an administrator configures PPPoE and RADIUS through the API

* **Contract:** unchanged (`prisma.proto` sha256 `a3e837230c432d56e82f3b0b9d1385140aeec2746a2b91ac74060f45dd22a8ff`, the same as 0.155.9). No message, field or number changes.
* **Known bug fixed:** on 0.155.7 to 0.155.9, `Commit` of a candidate that changes `pppoe` or `aaa` fails for every account but root - `FAILED_PRECONDITION`, "pppoe: could not write /etc/prisma-routing/bng/accel-ppp.conf.new: Permission denied" - and a client's certificate is never root, so no API client could configure PPPoE or RADIUS. From 0.155.10 an administrator's commit applies; the box's first boot on it puts the directory right, so the fix holds from the reboot the upgrade asks for.
* **A slow box's boot:** an upgraded box whose disk is slow could come up with only its dataplane container and no API at all (VM 127, 0.155.9: 9 minutes to load the images, then docker-compose's 60 s ran out). The unit waits 30 minutes now. A client that finds the API away for longer than the usual window after an upgrade should keep retrying rather than report the box down. A patch release: the API is down only for the usual upgrade window.

## 0.155.9 - an administrator ends PPPoE sessions through the API

* **Contract:** unchanged (`prisma.proto` sha256 `a3e837230c432d56e82f3b0b9d1385140aeec2746a2b91ac74060f45dd22a8ff`, the same as 0.155.8). No message, field or number changes.
* **Known bug fixed:** on 0.155.7 and 0.155.8, `Clear` with a `TARGET_PPPOE_*` target answers `PERMISSION_DENIED` to every account but root, the administrator included - and a client's certificate is never root. From 0.155.9 an administrator's `Clear` ends the sessions, as 0.155.7's entry said; any other account is still `PERMISSION_DENIED`. A client that hid the PPPoE clears for that refusal can offer them against 0.155.9 and later. A patch release: the API is down only for the usual upgrade window.

## 0.155.8 - PPPoE holds its session limit: 16,000 by default, up to 100,000

* **Contract:** unchanged (`prisma.proto` sha256 `a3e837230c432d56e82f3b0b9d1385140aeec2746a2b91ac74060f45dd22a8ff`, the same as 0.155.7). No message, field or number changes.
* **`session-limit` now always holds** (#597): a `pppoe` block without one holds 16,000 sessions, and a commit (through the VTY or `Commit`) refuses a limit above 100,000 or above what the box's RAM sizes the statistics segment for - the refusal is the usual commit error text. Until the box's next reboot the ceiling is what the running segment holds, and the commit and `show pppoe summary` say so (screen text, also in `GetPppoeSummary.text`; not a contract). A box upgraded with PPPoE configured restarts its PPPoE container once at the first load, so its sessions redial. A patch release: the API is down only for the usual upgrade window.

## 0.155.7 - the BNG in the API, typed

* **Contract:** changed, additive only (`prisma.proto` sha256 `a3e837230c432d56e82f3b0b9d1385140aeec2746a2b91ac74060f45dd22a8ff`; `health.proto` unchanged). No existing message, field, number or enum value changes; a client built from 0.155.6's contract keeps working (lab/api-grpc.sh drives one).
* **New configuration areas `pppoe` and `aaa`** (#597): `TypedConfig.pppoe` (31) and `.aaa` (32), and `SetConfigRequest.pppoe` (16) and `.aaa` (17). `DeleteConfig` areas `pppoe` and `aaa` remove the whole block. `GetConfig` with no areas now also returns them; an old client ignores them. `configured` false means the block is absent. Kbit/s for rates. RADIUS `timeout_seconds`, `retries`, `dead_time_seconds` and `interim_interval_seconds` are `optional`: unset means no statement (the default), and 0 is a value.
* **Secrets are write-only:** `PppoeLocalUser.password`, `RadiusServerConfig.secret` and `RadiusClientConfig.secret`. A read only says `password_set` / `secret_set`; empty on a write keeps the configured secret; a new entry without one is `INVALID_ARGUMENT`. Replies blank them. `GetRunning` / `ShowCandidate` text is unchanged and holds the secrets as it already did for SNMP and BGP - do not display it raw.
* **SetConfig field names:** PppoeConfig's own (`rate_limit_default` covers both rates) and `radius.<field>` for AaaConfig (`radius.dynamic_authorization` is the listener and its port). Empty `fields` sets every field, so an empty list removes entries. A commit of a `pppoe` change restarts the PPPoE control plane and sessions redial; an `aaa` change is a reload and drops nothing.
* **New rpcs in `OperationalService`:** `ListPppoeSessions`, `GetPppoeSession`, `GetPppoeSummary`, `ListPppoeHistory`, `VerifyPppoeHistory`, each with the VTY screen in `text`.
  * PPPoE not running is `running` false with no sessions, not an error.
  * `GetPppoeSession` with an id that is not 16 hex digits is `INVALID_ARGUMENT`; an unknown id is `NOT_FOUND`.
  * History filters use the `show log` time syntax; a filter the VTY refuses is `INVALID_ARGUMENT`, and an unreadable trail is `UNAVAILABLE`. Timestamps are to the millisecond.
  * `rx_bytes` / `tx_bytes` are counters reset with the session; trail and refusal counts are counters since the control plane / dataplane started. A `*_known` false means not read, not zero.
* **`ClearRequest.Target` gains** `TARGET_PPPOE_SESSION` (8), `_USER` (9), `_ADDRESS` (10) and `_ALL` (11). Administrator only (`PERMISSION_DENIED` otherwise); nothing to clear is `FAILED_PRECONDITION`.
* **`GetSchema`** gains the modes `pppoe`, `aaa` and `aaa radius` (38 modes), and the digest changes. `docs/api-coverage.md` lists the PPPoE statements and commands as typed. A patch release: the API is down only for the usual upgrade window.

## 0.155.6 - a crash soon after boot is no longer logged as the boot's start

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.155.5). No message, field or number changes.
* **An event's `cause` is more often right.** A start event in the box's first five minutes used to carry `cause` `boot` even when it was a second start (a restart after a crash); only the first start since the boot carries it now. A patch release: the API is down only for the usual upgrade window.

## 0.155.5 - PPPoE control plane events in the log; PPPoE only on access interfaces

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.155.4). No message, field or number changes.
* **The events log carries new values** (#597): component `bng`, with kinds `start` and `exit` for the PPPoE control plane's container, and kind `radius` for a RADIUS server going failed and becoming active again. `kind` and `component` were documented as extensible: a client that maps them to labels MUST show an unknown value as it is rather than drop the event.
* **PPPoE is answered only on the configured access interfaces**, and a MAC holding a session on one access port is refused on another; `show pppoe summary` gains both refusal counts (screen text, not a contract). A box upgraded with PPPoE configured restarts its PPPoE container once at the first load, so its sessions redial. A patch release: the API is down only for the usual upgrade window.

## 0.155.4 - the PPPoE session trail: who held which inside address, when

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.155.3). No message, field or number changes.
* **Nothing the gRPC API returns changes.** New screens `show pppoe history [...]` and `show pppoe history verify`; `show cgnat translation <pub> <port> at <t>` names the PPPoE session that held the inside address; `show pppoe summary` gains a `session trail` row. These are screen text and MUST NOT be parsed as a contract. A box upgraded with PPPoE configured restarts its PPPoE container once at the first load, so its sessions redial. A patch release: the API is down only for the usual upgrade window.

## 0.155.3 - PPPoE counters in the MIB; SNMP GET of optics and thresholds fixed

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.155.2). No message, field or number changes.
* **Nothing the gRPC API returns changes.** SNMP gains `prBng` (`.1.3.6.1.4.1.67033.1.22`): PPPoE sessions, per-RADIUS-server counters and Disconnect/CoA answers (#597). An `snmpget` of `prTransceiver` (`.20`) and `prSensorThresholdTable` (`.21`) now answers; up to 0.155.2 only a walk did (#608). The upgrade restarts snmpd, a few seconds without SNMP. A patch release: the API is down only for the usual upgrade window.

## 0.155.2 - half a second of policer bucket, so one TCP flow gets its plan

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.155.1). No message, field or number changes.
* **Nothing a client reads changes.** A session's policer bucket is now half a second of its rate, so a single TCP flow (a speedtest) reaches the plan; with 0.155.1's tenth of a second it got half. A box upgraded from 0.155.1 restarts its PPPoE container once at the first load, so its PPPoE sessions redial. A patch release: the API is down only for the usual upgrade window.

## 0.155.1 - a policer's burst in bytes, round-robin a real rotation

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.155.0). No message, field or number changes.
* **Nothing a client reads changes.** Per-session rate limits now hold their plan (the burst was eight times too large), `aaa radius` `mode round-robin` rotates logins across servers, and a crashed PPPoE control plane no longer leaves a policer behind on a session interface. A patch release: the `prisma-bng` image changes, the API is down only for the usual upgrade window.

## 0.155.0 - RADIUS under aaa, failover or round-robin, CoA and per-session rate limits

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.154.0). No message, field or number changes.
* **A new `aaa` block in the configuration, which the typed API does not carry yet** (#607). RADIUS servers, their mode, dynamic authorization (Disconnect/CoA) clients and rate profiles live under `aaa` > `radius`; `pppoe` gains `rate-limit default`. `GetConfig` returns no area for them; they are in the configuration's text. Every secret is blanked (`<set, not shown>`) on every screen and in the API's echoed lines.
* **A box upgraded from 0.154.0 rewrites `pppoe radius ...` as `aaa radius ...`** on its first load. A client that matched on the configuration's text for `pppoe radius` MUST look under `aaa radius` instead. Typing `radius` under `pppoe` is refused.
* **`show pppoe sessions`'s columns changed:** the rate limit takes the column the MAC had; `show pppoe session <id>` has the MAC, traffic and policer counters. These are screen text and MUST NOT be parsed as a contract.
* **This is a Y release**: the `prisma-bng` image and the installer change. The API is down for the usual upgrade window.

## 0.154.0 - PPPoE subscribers, in a container of their own

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.153.8). No message, field or number changes.
* **A new block in the configuration, which the typed API does not carry yet** (#597). A box may now hold a `pppoe` block (PPPoE subscriber termination). `GetConfig` returns no area for it and no field changes; it is in the configuration's text, and `Show` reaches `show pppoe sessions` and `show pppoe summary` as screen text. A client MUST NOT parse those screens as a contract: the typed API for them is a later step of #597. The block's RADIUS secret is blanked (`<set, not shown>`) on every screen, as SNMP's community is.
* **New interfaces the client may see and MUST NOT configure:** `pppoe_session<n>` (one per subscriber session, appearing and going as subscribers dial) and `tap1863` (PPPoE's control-plane TAP) are in the dataplane's interface list on a box with PPPoE. Neither is ever in the configuration; `GetConfig` leaves them out.
* **This is a Y release**: a new container image (`prisma-bng`) in the images the upgrade loads, and an installer change. The API is down for the usual upgrade window.

## 0.153.8 - attaching an interface no longer walks the box; the statistics segment is sized per thread

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.153.7). Nothing in `prisma.v1` changes shape.
* **Attaching or detaching the CGNAT on an interface is faster on a box with many interfaces** (#597): a `Commit` that attaches one no longer walks every interface the box holds. Measured single-threaded at 50,000 interfaces, 15 ms an attach before and 1.3 ms after; a box with a handful of interfaces sees no difference. Nothing a client reads changes.
* **The statistics segment's size can change at the next boot** (#597): the tuner now sizes it per thread and counts the Linux end of each linux_cp pair, so a box with workers and several thousand configured interfaces is given a larger `statseg`. `show system tuning`'s `statistics segment` row (through `Show`) reads the new size after that boot; a box under the threshold keeps VPP's default and reads `VPP default, 32M` as before.
* **Lab box:** not upgraded by this release's preparation.

## 0.153.7 - no false SNMP refusal at boot

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.153.6). Nothing in `prisma.v1` changes.
* **Fewer `settings` events at boot** (#601): `ListEvents` and `WatchEvents`
  no longer carry a `kind` `settings`, `subject` `snmp` warning ("the SNMP
  settings were refused: ...") from a boot or a dataplane restart whose
  `snmp listen-address` was not up yet; the notice "the SNMP settings were
  applied once the interfaces were up" follows alone, as before. A real
  refusal at boot is now one warning, written after the retry gives up (it
  was two), and when an address never came up its `reason` names it. A
  client alarming on that warning stops seeing it at every boot of
  10.40.200.166.
* **Lab box:** not upgraded by this release's preparation.

## 0.153.6 - the lab reads the log rings again; the box always could

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.153.5). Nothing a client of `prisma.v1` sees changes.
* **No API-visible behaviour changes** (#606). `lab/ipfix.sh` had been red since 0.150.0 because the lab's own reader of the block-event segment was stale; the segment, the log container and every stream a client reads (`GetLogging`, `WatchLogging`) were correct throughout, and the box's TCP and syslog export through the log container is now proven by a lab of its own.

## 0.153.5 - a dynamic interleaved pool stays evenly spread after churn

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.153.4). Nothing a client of `prisma.v1` sees changes in shape.
* **Which public address a new subscriber gets** (#603): on a dynamic pool with `policy interleaved`, an arriving subscriber now takes a free block on the public address with the fewest subscribers in the pool (lowest address on a tie) instead of the block the last leaver gave back. Readings a client shows - `show bpa subscriber`, the block records, pool usage - keep their form; only the address and port range a given arrival receives differ, and subscribers per address stay at the most even spread after churn. A client that predicted a subscriber's block from the order of arrivals MUST NOT: it never was a contract. `policy blocked` and deterministic pools are unchanged.

## 0.153.4 - latest/ offers an ISO; show hardware counts the cards the dataplane took

* **Contract:** unchanged (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`, the same as 0.153.3). No message, field or number changes.
* **`GetHardware`'s screen text changes** (#605) on a box whose dataplane already holds cards: the claim note counts every card the box has, not only the ones Linux still lists ("The dataplane claims 2 of this box's 3 cards"), and names the claimed cards under `Claimed by the dataplane:` before `Reserved for Linux:`. The structured fields (`nics`, `dataplane_holds`, `default_route_interface`) are unchanged: `nics` is still what Linux lists. A client that matched "The dataplane claims N of them" MUST match the new sentence.
* **The public releases directory** (#604): `releases/latest/` is now a directory offering the newest ISO and the newest upgrade package, each with its `.sha256`; after a patch release they carry different versions. A client that read the version off `latest/`'s listing should take it from the `-upgrade.tar.gz` name, as the box's `system upgrade` does.

## 0.153.3 - The upgrade's download says how far it is, and resumes

* **Contract:** additive (`prisma.proto` sha256 `9f767af77bcd343f9665a28f4d9ffbb7d195fc93478af065276efe8eca4856b4`).
  #602: `UpgradeProgress` gains `downloaded_bytes` (9, uint64),
  `total_bytes` (10, uint64), `bytes_per_second` (11, uint64) and
  `seconds_left` (12, uint32). Nothing else in the contract changes; no
  message, field or number is moved.
* **`SystemService.Upgrade` now sends several `DOWNLOAD` messages.** It sent
  exactly one (the URL) before `VERIFY`; now the first is still the URL, and
  after it come one every 5 s or so with the download's progress in the four
  new fields, and one with only a `message` for each connection the box
  dropped and resumed (`nothing arrived for 30 s`, `52 KB/s for 30 s, under
  the floor of 125 KB/s`, `the connection ended at 14.1 of 189.0 MB`,
  `resuming at 14.1 MB on a new connection, 2 of 6`) and for a package that
  did not match its sha256 and is downloaded once more. A client that
  expected `STARTED, DOWNLOAD, VERIFY` in fixed positions MUST read the
  phase of each message instead. The numbers are the VTY line's precision:
  bytes to the 0.1 MB (decimal), the rate to the KB/s under 1 MB/s and the
  0.1 MB/s above; `total_bytes` is 0 when the server did not say the size,
  `seconds_left` 0 when it cannot be estimated, and all four are 0 on every
  message that is not a progress one. A progress bar is
  `downloaded_bytes / total_bytes`; it can go back to 0 once, when a server
  answered a resume with the whole file.
* **The stream is live during the download.** The upgrade's output reaches
  the API through a file, and the VTY wrote it a block at a time: on a real
  box, `DOWNLOAD` and `VERIFY` could arrive together at the end. Every line
  is flushed now.
* **`GetUpgradeStatus` during a download** returns the last of those
  `DOWNLOAD`s, numbers included.
* **A failed download** is `FAILED` as before; its `output` can now say
  `6 connections, and the last: <why>`, and a sum that does not match twice
  says `downloaded twice`.

## 0.153.2 - a local three-VM bench for BPA under real traffic

* **Contract:** unchanged (`prisma.proto` sha256 `00b7870c08504f90b96314b2c88fb663ee734f1531fd9935aa8f26371e794456`, the same as 0.153.1). Nothing a client of `prisma.v1` sees changes.
* **Lab and documents only** (#475): `lab/bench3vm.sh` and its numbers in docs/architecture.md. No box, no upgrade artifact and no API behaviour changes; the lab box is not touched.

## 0.153.1 - IPv6 virtual routers, and a NAT64 pool that fails over

* **Contract:** additive (`prisma.proto` sha256 `00b7870c08504f90b96314b2c88fb663ee734f1531fd9935aa8f26371e794456`).
  #485: `HaRouter` gains `family` (8, uint32: 4 or 6). Nothing else in the
  contract changes; no message, field or number is moved.
* **One VRID may now be two routers.** `vrrp <vrid> address` takes IPv6
  addresses (the link-local first, then global ones), and the box builds
  that id's IPv6 virtual router beside its IPv4 one, with the same priority
  and tracking. `GetHaStatus.routers` and `ListVrrp.routers` then carry two
  rows with the same `interface` and `vr_id`: tell them apart by `family`
  (`VrrpRouter.family` already existed and now comes from the router's own
  family rather than from its addresses). Each row has its own `state` -
  the two can differ for a moment during a takeover - and its own
  `virtual_mac`: `00:00:5e:00:01:<vrid>` for IPv4, `00:00:5e:00:02:<vrid>`
  for IPv6. A client that keyed routers by (interface, vr_id) MUST add the
  family. `family` is 0 from a server older than this release.
* **`GetConfig` area `vrrp`:** still one `VrrpConfig` per interface and id;
  its `addresses` now MAY hold IPv6 ones, in the order IPv4, the IPv6
  link-local, the other IPv6 (each family as written). Editing is by lines
  (`vrrp 1 address fe80::1`), as before. `SetConfig`/`Edit` refuse an IPv6
  router with no link-local at `commit check`, and a second link-local at
  the line, each with its own sentence.
* **`commit check` output changes:** the warning about a NAT64 pool in a
  VRRP pair appears only when the pair has no IPv6 virtual router (it was
  printed for every NAT64 pool in a pair), and a new warning names a
  `vrrp <vrid> track <interface>` whose interface has no IPv4 address while
  the router is IPv4.
* **`ListTop` with a NAT64 subscriber** is now proven live by
  lab/nat64.sh (a /56 in `subscriber`, as the field comment already said);
  no change to the call.

## 0.153.0 - the installation medium speaks on the serial port

* **Contract:** unchanged (`prisma.proto` sha256 `ae262f4a79d5e0636d3238ede79aa6426dee258035e461afc18f307c7248b31c`, the same as 0.152.11). Nothing a client of `prisma.v1` sees changes.
* **The ISO only** (#600): every boot entry of the medium now puts the kernel console on `ttyS0` as well as the screen, and GRUB shows its menu on the serial port, so a box racked with only a serial console or IPMI sees the installer. An installed box is unchanged; an upgrade from 0.152.x carries nothing new for a running box.

## 0.152.11 - show cgnat ha peer through the API; Linux's cards and fast flaps in the record

* **Contract:** additive (`prisma.proto` sha256 `ae262f4a79d5e0636d3238ede79aa6426dee258035e461afc18f307c7248b31c`).
  #558: `GetHaStatusRequest` gains `peer_path` (1, string). Nothing else in
  the contract changes; no message, field or number is moved.
* **`GetHaStatus(peer_path)` is `show cgnat ha peer <file>`.** Empty
  `peer_path` is the default peer copy, exactly as before. A non-empty one
  MUST be an absolute path on the box (a relative one, a NUL, or one longer
  than 4096 is `INVALID_ARGUMENT` before anything is read). It is read by the
  calling account's own worker, with that account's file permissions - the
  same reach its VTY session has - and only when it is a regular file of at
  most 1 MiB. Everything that cannot be read is NOT an error status: the
  call answers this box as before, with `peer_read` false and the reason in
  `peer_unread` ("/dev/zero is not a regular file", "<path>: Permission
  denied", "there is no peer configuration at <path>", "<path> names no
  CGNAT pool"), and `agree` false. `peer_path` in the reply echoes the path
  read. `text` is the VTY's `show cgnat ha peer <file>` screen.
* **Coverage:** docs/api-coverage.md now reads typed 778, text 0, none 0,
  n/a 55, and its Summary table always prints the `typed`, `text` and
  `none` rows, a zero included (before, a zero row was left out). The
  per-command tables and the "Entered with ..." lines are unchanged in
  shape; `show cgnat ha peer <file>` is `typed`, API
  `OperationalService.GetHaStatus`. `Show` still answers every screen as
  text for a console.
* **The record of events (#588), no contract change:** `ListEvents` and
  `WatchEvents` carry two new kinds of sentence under the existing `kind`
  values. `kind` `link`, `reason` `flap`, severity `warning`: "interface X:
  link went down and came back between two readings (N time(s)): the wire or
  the far end" (or "... came up and went down again ... ; it is down"); a
  link down or up that took more than one transition ends "(N changes since
  the last reading)". And the cards Linux holds (the management card, a
  spare port): `kind` `link` and `transceiver`, `source` `host` (it was
  only `dataplane` for these kinds), `subject` the Linux card's name,
  sentences naming it "interface <card> (held by Linux)". A client that
  filters link and module events by `source dataplane` misses these; filter
  by `kind`.
* **Lab box:** not upgraded by this release's preparation.

## 0.152.10 - the ports' modules and sensors over SNMP

* **Contract:** unchanged (`prisma.proto` sha256 `066493334a290520b93dce0e1ceb9aeafac7466067a1c601dfe6309d75df63ad`, the same as 0.152.9). Nothing a client of `prisma.v1` sees changes.
* **SNMP only** (#496 phase 5): the box now serves ENTITY-MIB and ENTITY-SENSOR-MIB for its ports and their pluggable modules, with each module's own warning and alarm levels in PRISMA-ROUTING-MIB's `prSensorThresholdTable`, and sends `entConfigChange` when a module is inserted, removed or swapped. A client reading the same data through the API keeps using `show interface <if> transceiver` / the transceiver fields it already reads.
* **Lab box:** 10.40.200.166 takes 0.152.10 after the release; the API is gone for about a minute while the management container is recreated.

## 0.152.9 - each CPU, its place and its load

* **Contract:** additive (`prisma.proto` sha256 `066493334a290520b93dce0e1ceb9aeafac7466067a1c601dfe6309d75df63ad`).
  #598: `SystemInfo` gains `cpu_topology` (31, `CpuTopology`), `cpu_usage`
  (32, repeated `CpuUsage`), `cpu_cores_text` (33) and `cpu_usage_at` (34);
  `GetHistoryRequest` gains `cpus` (7) and `HistorySample` gains `cpus` (6,
  repeated `CpuUsage`). New messages: `CpuTopology`, `CpuSocket`,
  `LogicalCpu`, `CpuUsage`. Nothing existing changes.
* **The topology** is read once a boot, through the reader `show system
  tuning advice` uses. `threads_per_core` is the largest HT sibling group
  (1 on a guest whose vCPUs are presented as cores); `socket_cores` gives
  each socket's physical cores and CPUs. Per `LogicalCpu`: `socket`, `core`
  (its number within the socket) and `numa_node` are -1 where /sys does not
  say; `siblings` are the other threads of its core, itself excluded;
  `plane` is a word - `control-plane`, `main`, `worker`, `none` (isolated at
  boot with no VPP thread on it: the sibling the tuner keeps off a worker's
  core) - and `worker` is the worker's number, -1 for any other plane. The
  CPUs are the online ones, by number. `model` is `""` on a kernel that
  names none (ARM).
* **The usage is the API sampler's last window, not measured for the call.**
  The sampler runs once a minute (the same one GetHistory's samples come
  from), so `cpu_usage` is a gauge over about 60 s, ending at
  `cpu_usage_at`; poll GetSystem as often as you like, it does not start a
  measurement. `cpu_usage` is empty and `cpu_usage_at` unset until the first
  window ends, a minute after the API starts (an upgrade restarts it).
  Per `CpuUsage`: `busy_percent` (user + nice + system + irq + softirq,
  0-100) and `steal_percent` (0-100, 0 on bare metal) are percent of
  `window_ms`. **`polling` true means a VPP thread polls on that CPU: its
  busy_percent is ~100 whatever it forwards and is not its load.** For a
  worker CPU the load is `busy_ratio` (0-1, the same figure as
  `WorkerLoad.busy_ratio`, measured at the sample). The main thread's CPU
  is `polling` only on a box with no workers, and has no busy ratio (0):
  beside workers it sleeps between loops (15% busy measured in the lab). Join on `cpu` with
  `cpu_topology.cpus` for the plane.
* **GetHistory**: `cpus=true` adds every CPU's `CpuUsage` to each sample,
  aligned like `workers`; a CPU missing from a sample was not read then
  (the sampler restarted). A request that sets none of the flags still
  returns the four it always did and **no** CPU rows - ask for them, a day
  of 64 CPUs is 92,160 rows. Asking only `cpus` returns only CPUs. The rows
  survive a restart of the API with the rest of the history.
* **`cpu_cores_text`** is `show system cpu cores`, drawn from the same
  fields; `cpu_text` (`show system cpu`) is unchanged.
* **Also in this release, not in the contract (#599):** GetTuningAdvice no
  longer has a `queues:<card>` finding, nor its recommendations, for the
  management card, a card shut down, or a card with no address and no
  CGNAT side; `checked` says `queues: <card> not judged, <reason>` for
  each instead.

## 0.152.8 - the box suggests its own tuning

* **Contract:** additive (`prisma.proto` sha256 `9cca693d617b3febafa0b99427966e8769dcf6623e6968152cd871c92abee317`).
  #596: `OperationalService.GetTuningAdvice(GetTuningAdviceRequest)` returns
  `TuningAdvice` - `show system tuning advice` typed, with the screen in
  `text`. New messages: `GetTuningAdviceRequest`, `TuningAdvice`,
  `TuningFacts`, `TuningCard`, `TuningThread`, `TuningFinding`,
  `TuningRecommendation`, `TuningSnippets`, `TuningSizingRow`. Nothing
  existing changes.
* **It takes its window to answer.** `seconds` is 1-60 (0 is 5); the call
  answers after that many seconds, so a client sets its deadline above it.
  Over 60 is INVALID_ARGUMENT before anything is measured. Any account.
  Not a call to poll: each measures afresh.
* **Units and sentinels.** `TuningThread.loops_per_second` is the polling
  input nodes' calls over the window, per second (measured from two
  `show runtime` readings - the box never clears a counter for it);
  `vectors_per_call` packets per poll; `steal_percent` percent of the window.
  `worker` -1 is the main thread; `cpu`, `main_cpu` and
  `TuningCard.numa_node` are -1 when not read or not declared;
  `queue_threads[i]` is the worker polling queue i, -1 the main thread.
  CPU lists (`worker_cpus`, `control_plane_cpus`) are strings like `3-7`.
* **Findings** carry a stable `key` to key on (`uneven-workers`, `steal`,
  `hugepages`, `ht-siblings`, `main-idle`, `main-busy`, `isolation`,
  `queues:<card>`, `queues-main:<card>`, `queues-uneven:<card>`,
  `numa:<card>`), a `severity` (`warn` or `info`) and the box's words for
  what was measured, the threshold and why. A healthy box has no finding;
  `checked` lists what was looked at. Each `TuningRecommendation` names the
  finding it answers in `evidence`, its `side` (`box` or `hypervisor`), and
  `restart` (`none`, `dataplane` or `reboot`).
* **`snippets` is unset on bare metal**, or when the dataplane's threads
  could not be read. On a VM it carries a Proxmox hookscript, the `qm set`
  lines and a libvirt block as text; host CPUs are `HOST_*` placeholders
  unless `host_topology` (the host's `lscpu -e=CPU,NODE,SOCKET,CORE` and a
  `nic-node <n>` line) was given, which `host_topology_used` says.
  `host_kernel` is the Proxmox host's kernel command line for the VM
  (isolcpus, nohz_full and rcu_nocbs on its host CPUs, 1G hugepages on the
  NIC's node), `isolation` and `memory_binding` the box's reasons. A
  hypervisor step's `restart` is `host-reboot` or `vm-restart`.
* **`host_topology` may also carry `numastat -p <the VM's qemu pid>`**: the
  VM's memory by host node then becomes a `vm-memory` finding - `warn` when
  some of it is on another node than the NIC's, `info` when it is local but
  only by first touch.

## 0.152.7 - a VRF given back keeps its IPv6 default

* **Contract:** unchanged since 0.152.4 (`prisma.proto` sha256 `b74cba12f9a5fb0887c465adc56a72dbb90b595d1a7ca72ef0b73b77566ae55b`).
* Nothing a client sends or reads changes. What a client sees (#595): after
  a `commit confirmed` that moved management into its VRF expires and a
  later commit moves it in again, the API answers on the IPv6 management
  address. Before, on a busy box, that address could stay unreachable until
  a dataplane restart, while IPv4 answered.
* **A commit that moves an interface between VRFs, or removes a VRF, can
  take longer:** the box waits for FRR's zebra on each move - milliseconds
  normally, about a second per move with zebra held a second in the lab,
  at most 10 s. A client's SetConfig/Edit deadline should allow for it. A
  wait that runs out does not fail the commit; it is a `warning` event of
  kind `vrf-settle` in `show log` (ListEvents).

## 0.152.6 - an interface moved to another VRF answers for its IPv6

* **Contract:** unchanged since 0.152.4 (`prisma.proto` sha256 `b74cba12f9a5fb0887c465adc56a72dbb90b595d1a7ca72ef0b73b77566ae55b`).
* Nothing a client sends or reads changes. What a client sees (#594): right
  after `system management vrf` - or any `vrf <id>` - moves the management
  card, the API answers on the IPv6 management address at once. Before, the
  box's IPv6 could stay unresolvable by the gateway for more than 20 s
  (lab/mgmt-vrf.sh measured over 30 s), so a client reconnecting over IPv6
  after such a commit could time out where one over IPv4 did not.

## 0.152.5 - SSH listens on a list of addresses, IPv4 and IPv6

* **Contract:** unchanged since 0.152.4 (`prisma.proto` sha256 `b74cba12f9a5fb0887c465adc56a72dbb90b595d1a7ca72ef0b73b77566ae55b`).
* **`SystemConfig.ssh.listen_address`** (#593) may hold several addresses,
  space-separated, as `api`'s and `snmp`'s have since 0.151.8: SetConfig and
  Edit take `10.40.200.166 2804:4ed4:1000:6::166`; GetConfig reads IPv6
  bracketed, as sshd prints it (`10.40.200.166 [2804:4ed4:1000:6::166]`).
  One address reads and writes as before.
* **A box with no `ssh listen-address` now reads `0.0.0.0 [::]`** - sshd's
  default, both families - where it read `[::]` (the first address alone)
  or `0.0.0.0`. An empty `listen_address` in SetConfig is `no ssh
  listen-address`, a statement the VTY now has, and means that default;
  before, the line went to FRR as one it does not know.
* **Refusals:** an address the box does not have, or one on an interface in
  a VRF other than management's, fails SetConfig/Edit's commit in the VTY's
  words (`ssh listen-address <a>: not an address of this box`); so does a
  wildcard beside an address of its family. Nothing is written to sshd.
* **GetSchema:** the hint of `ssh`, `snmp` and `api listen-address` is
  `<A.B.C.D|X:X::X:X>...` - the argument's `many` is true - so a running
  line with two addresses matches its statement; `no ssh listen-address` is
  one statement more.

## 0.152.4 - management in a VRF of its own

* **Contract:** additive (`prisma.proto` sha256 `b74cba12f9a5fb0887c465adc56a72dbb90b595d1a7ca72ef0b73b77566ae55b`).
  #580: `SystemConfig.management` (12) - `system` > `management`'s
  statements as KeyValue, today `vrf` = the VRF's name, absent for the main
  table (11 stays `log_destinations`); `SystemInfo.management` (29) of the
  new `ManagementState`, and `SystemInfo.management_text` (30), `show system
  management`. `GetSchema` has one mode more, `system management` (path
  `["system","management"]`; `vrf <name>`, `no vrf`), 35 in all.
* **Set it** with Edit at `["system","management"]`: `vrf <name>`, a `vrf
  <name> table <id>` of the box with an interface in it - `commit check`
  refuses either missing, in the VTY's words.
* **ManagementState**: `vrf` and `table` as configured ("" and 0: the main
  table); `ipv4_table`/`ipv6_table`, the table the box's own traffic goes to
  per family (0: main); `known` false when the host's settings could not be
  read; `listeners_answer_on_vrf`, `listeners_bind_vrf_address`,
  `ipv6_addresses_kept`; `interfaces`, the host's interfaces in the VRF;
  `in_effect` false while configured and in effect disagree.
* **Where the API listens does not change**, and a client reaches it on the
  management addresses as before. A commit that moves management into or out
  of the VRF may end streams and sessions opened over it: taking management
  out of the VRF ends the connections made through it.

## 0.152.3 - BFD notifications

* **Contract:** unchanged since 0.152.2 (`prisma.proto` sha256 `c6816ee42302484e720bc0cf32ade22650f4e2c55d219298928627e96524ecdd`).
* Nothing a client sees changes. The BFD session events in ListEvents and
  WatchEvents (`kind` `bfd`) and WatchBfd are as they were.
* **Notifications** (for an NMS, not the API): `bfdSessDown` and `bfdSessUp`
  (BFD-STD-MIB, RFC 7331, `1.3.6.1.2.1.222.0.2` and `.0.1`) are sent to
  every `snmp trap-host` (#559), naming the session by the `bfdSessTable`
  index the agent serves; `bfdNotificationsEnable` reads true(1) while they
  are sent. The Zabbix template from `show snmp zabbix-template` has an item
  for each and a problem on `bfdSessDown`.

## 0.152.2 - show log, phase 3: what stands, where it goes, how it is followed

* **Contract:** additive (`prisma.proto` sha256 `c6816ee42302484e720bc0cf32ade22650f4e2c55d219298928627e96524ecdd`).
  #588 phase 3: `OperationalService.WatchEvents(ListEventsRequest) returns
  (stream BoxEvent)`; `SystemConfig.log_destinations` (11) of the new
  `LoggingDestination`; `SystemInfo.logging` (27) of the new
  `LoggingDestinationState`, and `SystemInfo.logging_text` (28).
* **WatchEvents** streams the box's record as it is written, one BoxEvent
  each, until the call is cancelled. `severity`, `source` and `kind` select
  what is streamed; `last` and `since` what is sent first, oldest first.
  **With neither, nothing is sent first** - the stream starts now - which is
  not ListEvents' "last 50". The record is read again every second over its
  last 15 minutes, so an event appended after its own time (a `start`, a
  `login`) arrives when it is written, not in time order: sort by `time` if
  the order matters. INVALID_ARGUMENT, in the VTY's words, for a filter
  ListEvents refuses. Any account, like ListEvents.
* **ListEvents and WatchEvents carry "standing at start" events**: the first
  reading of each boot says what already stands - `kind` `link`,
  `transceiver`, `bgp`, `bfd`, `pool` or `collector`, the same `subject`,
  `severity` and `reason` a change of that kind has, and `text` beginning
  "standing at start: ". Once a boot; a box upgraded onto 0.152.2 says them
  once at its first reading, although it did not reboot.
* **The record's remote syslog destinations** (`system` > `logging`): set
  with Edit at path `["system","logging"]` - `host <address> [port <n>]
  [protocol udp|tcp] [severity <level>] [source-address <address>] [vrf
  <name>]`, `no host <address>` - and read typed in GetConfig's
  `SystemConfig.log_destinations` (`port` is the effective one: 514 udp, 601
  tcp; `severity` defaults to `info`). Not `TypedConfig.logging`, which
  stays the CGNAT's connection records. A commit of them is a ListEvents
  `settings` event with `subject` `logging`.
* **GetSystem's `logging`**: each destination and the watcher's word on it -
  `known` false when the watcher has not said within a minute; `state`
  "ready", "sending" or "not reached" (with `error`); `sent` since the
  watcher started; `last_sent`. `logging_text` is `show system logging`.
* **Notifications** (for an NMS, not the API): `poolExhausted` and
  `transceiverStateChange` are new mteTriggerFired names.

## 0.152.1 - the default MTU is 1500

* **Contract:** unchanged since 0.152.0 (`prisma.proto` sha256 `eaf45c412fecadb2e7d4abaeeec722f998c5a9cbf3461d217a46447b462ccce5`).
* **The box's default MTU is 1500, not 9000** (#592). `InterfaceConfig.mtu`
  0 still means "no `mtu` statement, the box's default"; that default is now
  1500 (lower on a card that cannot carry it). Clearing `mtu` in SetConfig
  sets the interface to 1500. GetConfig and the running configuration go on
  naming the device's MTU for every interface, so a client that wants "no
  explicit MTU" compares against 1500 now, not 9000. An interface SetConfig
  creates with no `mtu` - a sub-interface, a loopback, a bundle - comes up at
  1500; a sub-interface used to forward at 9000.
* **A box upgraded onto 0.152.1 keeps 9000 where it had it.** The upgrade
  writes `mtu 9000` into every interface of the saved configuration that had
  none, so GetConfig there reads `mtu: 9000` on those interfaces, as an
  explicit statement. ListEvents carries one `host`/`notice` event, "interfaces
  with no mtu pinned at 9000, the default before 0.152.1: <names>".
* **GetSchema:** the `mtu` statement's hint reads "MTU, on both the dataplane
  interface and its TAP; unset is 1500". Its range is unchanged.
* **`tcp-mss auto`** is derived from the CGNAT interfaces' MTUs as before, so
  on a box at 1500 a pool's resolved clamp reads 1460.
## 0.152.0 - show log, phase 2: what the box sees happen

* **Contract:** additive (`prisma.proto` sha256 `eaf45c412fecadb2e7d4abaeeec722f998c5a9cbf3461d217a46447b462ccce5`).
  Three fields (#588, phase 2): `ListEventsRequest.kind` (5),
  `BoxEvent.subject` (10) and `BoxEvent.reason` (11).
* **ListEvents has new events**, from a watcher on the box that compares
  readings of its state every 10 s. New `kind`s: `link` (an interface's link
  or administrative state; source `dataplane`), `transceiver` (a module in,
  out, swapped, or its RX power or temperature past a threshold and back),
  `bgp` and `bfd` (a session up or down; source `routing`), `pool` (a CGNAT
  pool out of blocks, and with blocks again), `collector` (the CGNAT log
  export lost or reached its collector), `login` (a login, a logout at
  severity `info`, a failed login at `warning`; source `host`, `account` the
  one who logged in, `origin` `ssh <address>` or `the console (tty1)`),
  `settings` (the SNMP or API settings a commit applied or was refused;
  source `vty` or `api`, by the commit's account) and `gave-up` (the
  dataplane given up on, the cards given back to Linux, or a `system
  dataplane restart` that did not finish; severity `error`). **Sources are
  unchanged** - `vty`, `api`, `host`, `dataplane`, `routing`; filter on
  `kind` for what an event is. Show `text` for any kind you do not know.
* **`ListEventsRequest.kind`**: one kind, as `show log kind <kind>`; `""` is
  all. INVALID_ARGUMENT, in the VTY's words, for a kind the box has not got.
* **`BoxEvent.subject`**: what the event is about - an interface
  (`GigabitEthernet0/8/0.100`), a module's port, a BGP or BFD peer's
  address, a pool, a log stream (`syslog`, `ipfix-tcp`, `ipfix-udp`), an
  account (for a failed login, the name typed, which may not exist), `snmp`
  or `api`; `""` for phase 1's events.
* **`BoxEvent.reason`**: why, when the box knows - FRR's last reset of a BGP
  session ("BGP Notification received: Cease/Administrative Shutdown
  ('maintenance')"), bfdd's diagnostic ("control detection time expired"),
  `administrative` or `link` for an interface, the level a module crossed
  (`rx power low-warning`), `authentication failed`, a pool's refusals, a
  flapping subject's count. The same is in `text`; `""` when not known.
* **Flapping is held:** a subject changing more than 4 times in 5 minutes
  is written as one event per 5 minutes, "... flapped 37 times in 5 min, not
  each recorded; it is now link up" (same `kind` and `subject`). A client
  counting events per subject undercounts a flap by design.
* **Within a minute of a restart** of the dataplane or of FRR, links,
  modules, pools and sessions are not compared: the restart is already an
  event (`start`), and the links coming back are not separate events.

## 0.151.17 - a box comes up whatever snmpd says

* **Contract:** unchanged (`prisma.proto` sha256 `4e80a06cf449690c7347efa451ae2e43791b7920c5b4aef2e4ae8648a350133e`).
* **Nothing changes through the API** (#591): a box whose `snmp
  listen-address` names one of its interfaces came up with no address at
  all; it now comes up, with SNMP applied once the interfaces are. A
  SetConfig of an SNMP setting snmpd refuses is still refused whole.
* **Also** (#590): between an upgrade and the dataplane's restart,
  `show interface transceiver` no longer adds "no port of this box has a
  module to read" under the older-plugin note.
* **Lab box:** .166 is on 0.151.16, dataplane restarted: transceiver
  readings live (its enp1s0 receives -15.06 dBm, a low alarm).

## 0.151.16 - an older dataplane plugin, said as one

* **Contract:** unchanged (`prisma.proto` sha256 `4e80a06cf449690c7347efa451ae2e43791b7920c5b4aef2e4ae8648a350133e`).
* **ListTransceivers between an upgrade and the dataplane's restart** (#590):
  `dataplane_answered` is true and no dataplane port is listed - the plugin
  the dataplane runs predates 0.151.15 and cannot read modules; a card Linux
  holds is still listed. `system dataplane restart` (or the next reboot)
  loads the new plugin.
* **Lab box:** .166 is on 0.151.15 (VTY; dataplane images 0.151.4 until its
  next restart).

## 0.151.15 - a port's transceiver: its optical levels

* **Contract:** additive (`prisma.proto` sha256 `4e80a06cf449690c7347efa451ae2e43791b7920c5b4aef2e4ae8648a350133e`).
  One rpc and six messages (#590).
* **`OperationalService.ListTransceivers(ListTransceiversRequest) returns
  (Transceivers)`**: `show interface transceiver` - each port's module, and
  `names` narrows it as `show interface <name> transceiver` does (a port of
  the dataplane, or a card Linux owns such as the management card); a name
  that is neither comes back in `missing`, not as an error. Any account.
  `dataplane_answered` false means the dataplane's ports are absent and the
  Linux cards are still there; `text` is the VTY's screen.
* **`Transceiver`**: `name`, `source` (`dpdk`, `linux`, or `stand-in` - a
  lab's bytes, never on a box), `device` (a PCI address or a Linux card),
  `map` (`sff-8472`, `sff-8079`, `sff-8636`, `sff-8436`), `status`
  (`STATUS_DDM` with levels; `STATUS_NO_DDM`, `STATUS_COPPER`,
  `STATUS_ABSENT`, `STATUS_UNREADABLE` without, `why` saying it in the
  box's words), the identity (`identifier`, `connector`, `vendor`, `oui`,
  `part_number`, `revision`, `serial_number`, `date_code` as `YYYY-MM-DD`,
  `wavelength_nm`, 0 for copper), `calibration` and `rx_power_average`;
  `temperature_c` and `voltage_v`, and `lanes` - one for an SFP, four for a
  QSFP - each with `bias_ma`, `tx_power_mw` and `rx_power_mw`.
* **`TransceiverLevel`** (every level): `value` in the field's unit, the
  module's own `high_alarm`, `low_alarm`, `high_warning`, `low_warning`,
  and `level` (`LEVEL_NORMAL`, `_HIGH_WARNING`, `_LOW_WARNING`,
  `_HIGH_ALARM`, `_LOW_ALARM`, `_UNKNOWN`). **0 is not absent:** read
  `known` before `value` (a QSFP+ that does not measure TX power) and
  `thresholds_known` before the four (a module that carries none, or a
  flat-memory QSFP) - `LEVEL_UNKNOWN` then, never an alarm. Powers carry
  `dbm` and the four `*_dbm` too; **`no_light`** is a power of 0 mW, which
  has no dBm (`dbm` is then 0): show "no light", not 0 dBm.
* **Polling:** a call reads each module over I2C. The dataplane answers a
  second call within 2 s from its last read and keeps identity and
  thresholds a minute, so polling every minute is cheap; every second is
  not what it is for. The same readings are in SNMP (`prTransceiver`).
* **`show interface` has two new notes** under its table - in the text
  `Show` returns for it, with no field of their own: an RX power past its
  warning thresholds, and a CRC error ratio above 0.01% of the frames
  received. `ListInterfaces` is unchanged.

## 0.151.14 - show log: what happened on the box

* **Contract:** additive (`prisma.proto` sha256 `4a495aa2af8217b138a20a364611114576addf3db0cb0f3b272e9b74adb25834`).
  One rpc, three messages and two fields (#588, phase 1).
* **`OperationalService.ListEvents(ListEventsRequest) returns
  (ListEventsResponse)`**: `show log` - the box's record of what happened on
  it, oldest first and newest last. The request takes `show log`'s filters:
  `last` (0 with no `since` is the VTY's default, the last 50; 0 with a
  `since` is every one since), `since` (`"30m"`, `"1h"`, `"2d"`, `"1w"`, or
  an ISO date or time; no zone is the box's), `severity` (`error`,
  `warning`, `notice`, `info`: that level and above) and `source` (`vty`,
  `api`, `host`, `dataplane`, `routing`); `""` is no filter. Each `BoxEvent`
  (not `Event`, which stays ConfigService's change stream):
  `time`, `severity`, `source`, `text` (one sentence, show it as is),
  `account` (the account, as the host's kernel reported it; `""` for the box
  itself), `origin` (`ssh <address>`, `the API`, `the box`, or `""`), `kind`
  (`commit`, `rollback`, `confirm`, `confirm-expired`, `asked`, `start`,
  `boot`, `upgraded` - more may come; unknown kinds are shown by `text`),
  and for a start `component` (`dataplane` or `routing`) and `cause`. `text`
  in the response is `show log`'s screen for the same filters.
  INVALID_ARGUMENT, in the VTY's words, for a `since` that is not a time or
  a severity or source the box has not got. Any account.
* **`SystemInfo.dataplane_start_cause` (25) / `control_plane_start_cause`
  (26)**: why each last started, as the box recorded it - `boot`,
  `operator` (`system dataplane restart`, from the VTY or RestartDataplane),
  `upgrade`, or `unexpected` (nothing on the box asked for it); `""` when
  the box has not recorded that start (a start under a release before
  0.151.14, or the host's apply has not run since). **The Uptime card can
  stop guessing:** with `dataplane_restarted` true, say "restarted by
  itself" only for `unexpected`, and the cause otherwise; `""` is "not
  recorded", not "by itself".
* **What the API's own actions add to it:** a commit, rollback or Confirm
  through ConfigService is an event of source `api`, origin `the API`, the
  certificate's account; RestartDataplane, Upgrade, Reboot and Shutdown are
  recorded as asked, by that account, before the box acts. A refused call
  records nothing.
* **Nothing else changes:** `GetRoutingLogging` and `show logging` are still
  FRR's per-daemon logging configuration.

## 0.151.13 - replace pattern and rename in configuration mode

* **Contract:** unchanged (`prisma.proto` sha256 `98c0792a12131f8918bdc7a0c87a96e6e0e446da03f1f3f44bd4e3442bc9ba69`).
  No rpc was added (#585).
* **Two new lines Edit takes** (#585), at any `EditRequest.path`, as the
  prompt takes them: `replace pattern <regex> with <replacement> [upto <n>]
  [| compare]` and `rename <path> <name> to <new-name>`. Each edits the
  candidate as a whole - at the level `path` names - and is refused whole,
  with the first failing line and why in the Diagnostics, leaving the
  candidate as it was; `| compare` returns the difference in `output` and
  stages nothing. SetConfig needs nothing new: it already takes a whole
  candidate, which is what a client computing the same edit sends.
* **GetSchema does not list them.** They are edits of the candidate, not
  statements in it, and docs/api-coverage.md marks them n/a for that reason;
  a form that offers them builds the line itself.
* **What the box refuses in them**, as Diagnostics on Edit: a regex Python
  cannot compile, a match of an empty string, a replacement that breaks a
  statement in two, a result the prompt or FRR refuses at its line, a result
  the commit check refuses for what the edit caused, a name already taken,
  and - for `rename` - a routing statement naming the old name where the VTY
  cannot tell what it is.

## 0.151.12 - a CGNAT pool's sides can be prefix-lists

* **Contract:** additive (`prisma.proto` sha256 `98c0792a12131f8918bdc7a0c87a96e6e0e446da03f1f3f44bd4e3442bc9ba69`).
* **`PoolConfig.prefix_list_inside` (27) / `prefix_list_outside` (28)**
  (#589): the `ip prefix-list` a side is given by, `""` when the side is
  typed in `prefix_inside` / `prefix_outside`. A side is one or the other:
  SetConfig with both on one side is refused at commit, with a diagnostic
  naming the pool and the side (`pool '<name>': prefix-inside and
  prefix-list-inside both given`). Setting a name writes `prefix-list-inside
  <name>`; `""` writes `no prefix-list-inside`. `Nat64PoolConfig` has
  neither: a NAT64 pool takes no prefix-list.
* **`PrefixListEntry.description` (6)**: an entry's own description, kept by
  the box (FRR has none on an entry), `""` when there is none. Written
  through Edit at the end of the entry's line:
  `ip prefix-list L seq 5 deny 100.64.1.0/24 description "management"`. The
  quotes are not part of the text; at most 63 bytes.
* **ListPools' `Pool`**: `prefix_list_inside` (14), `prefix_list_outside`
  (15), `untranslated` (16, the sources the inside list denies - routed with
  their own address) and `outside_excluded` (17, public addresses the outside
  list's denies took out). With a list, `prefixes_inside` /
  `prefixes_outside` are what it resolved to - permits less denies - which is
  what the dataplane maps; before this they were always the typed prefixes.
* **How a pool reads a list:** as addresses. An entry with neither `ge` nor
  `le` covers its whole prefix; with either, an address counts as a /32 and
  the entry covers its prefix when 32 is in the window. An entry that can
  match no address (`le 24`) is refused at commit for a pool using the list.
  The same list keeps FRR's route rule for BGP and route-maps.
* **New Edit lines** (no new rpc): `ip prefix-list <list> insert seq <n>
  before|after seq <m>` and `ip prefix-list <list> resequence`; GetSchema's
  `ip prefix-list` hint names both and the entry's `[description <text>]`.
* **New refusals at commit**, each a diagnostic on SetConfig/Commit: a list
  that does not exist or has no entry, an inside list that translates
  nothing, an outside deny that leaves no public address, a deny another
  pool translates, more than 255 prefixes in one message.
* **A list change re-applies the pools using it:** a SetConfig/Edit that
  only changes `ip prefix-list` lines can now rebuild pools (every session on
  them ends, and a deterministic pool re-maps), and `show configuration
  compare` shows `! <pool> translates ...` lines under the pools it moves.

## 0.151.11 - make test reaches no mirror

* **Contract:** unchanged (`prisma.proto` sha256 `708fcb4d476ace72a6b6035153637239a5bd279a492843e500ea9a02471c96c6`).
* **Nothing changes for a client** (#583): a fix to this repository's own
  test suite and release gate.
* **Lab box:** .166 is on 0.151.10.

## 0.151.10 - snmpd restarts after a VTY commit; no BPA export warning

* **Contract:** unchanged (`prisma.proto` sha256 `708fcb4d476ace72a6b6035153637239a5bd279a492843e500ea9a02471c96c6`).
* **SetConfig's diagnostics lose a warning** (#586): a bpa pool with no
  exporter no longer yields `warning: bpa, and nothing exports its block
  events ...` at commit. A client that displayed it has nothing to change.
* **SNMP settings applied from the VTY now take effect** (#587): before, the
  file was written and snmpd kept the old one, with a note "systemd is not
  managing this system".
* **Lab box:** .166 is on 0.151.10.

## 0.151.9 - SNMP over IPv6, and a running API's address can change

* **Contract:** unchanged (`prisma.proto` sha256 `708fcb4d476ace72a6b6035153637239a5bd279a492843e500ea9a02471c96c6`).
* **Nothing changes through the API** (#584): SNMP now answers IPv6 clients
  on an IPv6 listen-address, and changing `api.listen-address` on a running
  API takes effect instead of rolling back. To reach the API over IPv6 a
  client keeps the certificate's name (`prisma-api`) as its target name.
* **Lab box:** .166 is on 0.151.8.

## 0.151.8 - SNMP and the API listen on IPv4 and IPv6

* **Contract:** unchanged (`prisma.proto` sha256 `708fcb4d476ace72a6b6035153637239a5bd279a492843e500ea9a02471c96c6`).
* **`SystemConfig` `api.listen-address` / `snmp.listen-address`** (#582) may
  hold several addresses, space-separated (`10.40.200.166
  2804:4ed4:1000:6::166`); one address reads as before. SetConfig and Edit
  take the list. The API then answers on each address, IPv6 included.
* **Lab box:** .166 is on 0.151.7.

## 0.151.7 - FRR's `ip address` is refused in an interface block

* **Contract:** unchanged (`prisma.proto` sha256 `708fcb4d476ace72a6b6035153637239a5bd279a492843e500ea9a02471c96c6`).
* **`ip address` in an interface block** (#579): refused at the VTY with
  words naming `ipv4 address <prefix>`, where it was staged as an FRR
  statement that matched no statement of GetSchema. `no ip address` still
  passes. Typed config (InterfaceConfig) is unaffected.
* **Lab box:** .166 is on 0.151.6.

## 0.151.6 - a login during an upgrade waits instead of failing

* **Contract:** unchanged (`prisma.proto` sha256 `708fcb4d476ace72a6b6035153637239a5bd279a492843e500ea9a02471c96c6`).
* **Nothing changes through the API** (#581): an SSH login to the VTY in the
  seconds an upgrade recreates the management container now waits for it,
  rather than printing a traceback and dropping to a shell.
* **Lab box:** .166 is on 0.151.5.

## 0.151.5 - a card missing at boot no longer takes the configuration down

* **Contract:** additive (`prisma.proto` sha256 `708fcb4d476ace72a6b6035153637239a5bd279a492843e500ea9a02471c96c6`).
* **What the boot left out (#575):** `OperationalService.GetPendingConfiguration`
  answers `pending`, the `cards` the saved file names and the box did not
  have, the statements `left_out` (the file's own rows, in order), `since`
  (Unix seconds), `path`, and `held_for_a_commit` (a card came back after a
  commit, so the statements wait for the operator). The health service
  `prisma.v1.Configuration` is NOT_SERVING exactly while `pending` is true;
  no other service changes. `Clear` with `TARGET_CONFIGURATION_PENDING` (7)
  gives the statements up, so `save` writes again. While anything is
  pending, `ConfigService.Save` is refused with the VTY's words.
* **Lab box:** .166 is on 0.151.4.

## 0.151.4 - a dataplane restart keeps its cards

* **Contract:** unchanged (`prisma.proto` sha256 `e2c8775ff68e9937fe092aa4102792786d248e6ef1fefa1850ac9fa88a7041e2`).
* **Nothing changes through the API** (#576): `RestartDataplane` (and
  `system dataplane restart`) now brings back every card the dataplane held,
  a hot card under its own name and the management card included, where on
  0.151.1 a box with an AF_XDP hot card could come back without its
  management card.
* **Lab box:** .166 is on 0.151.3.

## 0.151.3 - a VLAN with a CGNAT side loads at boot; the VTY's words say bpa

* **Contract:** unchanged (`prisma.proto` sha256 `e2c8775ff68e9937fe092aa4102792786d248e6ef1fefa1850ac9fa88a7041e2`).
* **A VLAN and its CGNAT side in one commit** (#578): SetConfig/Edit
  creating a sub-interface together with its `cgnat inside`/`outside` now
  commits; it failed with "the dataplane does not have it", and a box saved
  that way came up with nothing at boot.
* **Nothing else changes through the API** (#577): commit-check warnings and
  refusals that a client relays from `Diagnostic.message` say "bpa" where
  0.151.2 still said "dynamic" for the pool's mode.
* **Lab box:** .166 is on 0.151.2.

## 0.151.2 - SFP+ modules ixgbe does not list, opt-in

* **Contract:** additive (`prisma.proto` sha256 `e2c8775ff68e9937fe092aa4102792786d248e6ef1fefa1850ac9fa88a7041e2`).
* **`SystemConfig.hardware`** (10, KeyValue, read as fields, written as lines
  through Edit under `["system","hardware"]`): `unsupported-sfp allow`, or
  absent for ixgbe's default, refuse. In effect from the next boot.
* **`SystemInfo`** gains `unsupported_sfp_configured` (21),
  `unsupported_sfp_booted` (22), `unsupported_sfp_booted_known` (23, false
  when the kernel command line could not be read) and `hardware_text` (24,
  `show system hardware`). GetSchema adds the `system hardware` mode.
* **Lab box:** .166 is on 0.151.1.

## 0.151.1 - the screens say bpa too

* **Contract:** unchanged (`prisma.proto` sha256 `d804c1426273155583621247c0e43bc7f04896523e560f14a214dce07a3966c8`).
* **Nothing changes through the API** (#573): `Show` of `show cgnat pool`
  now reads `[bpa / interleaved]` where 0.151.0 still printed
  `[dynamic / ...]`; the typed reads already said "bpa".
* **Lab box:** .166 is on 0.151.0.

## 0.151.0 - NAT64 in its own hierarchy, and mode bpa

* **Contract:** BREAKING (`prisma.proto` sha256 `d804c1426273155583621247c0e43bc7f04896523e560f14a214dce07a3966c8`).
* **NAT64 pools moved (#572), breaking:** written under `nat` > `nat64`,
  they are `Nat64PoolConfig` - in `TypedConfig.nat64_pools`, set with
  `SetConfigRequest.nat64_pool`, removed with DeleteConfig area `nat64`.
  `PoolConfig` no longer has `subscriber_length` / `nat64_prefix` (25 and 26
  reserved) and area `pools` holds the CGNAT pools only. A pool name is one
  pool across both areas: a `PoolConfig` named for a NAT64 pool is
  INVALID_ARGUMENT ("is a pool under 'nat64'"). Edit lines for a NAT64 pool
  use path `["nat","nat64","pool <name>"]`; the old path is refused at
  commit check. `ListPools` adds `level` ("cgnat" / "nat64"). GetSchema adds
  the `nat64` and `nat64 pool` modes.
* **`mode bpa` (#573), breaking:** `PoolConfig.mode` and
  `Nat64PoolConfig.mode` are "deterministic" or "bpa"; "dynamic" is refused.
  `Translation.Source` `SOURCE_DYNAMIC` is renamed `SOURCE_BPA` (same
  number, 3). A box upgraded with a saved `mode dynamic` pool migrates it on
  load and reads "bpa" from then on.
* **Choosing the path by release:** a box on 0.150.x answers the old shapes;
  `GetVersion.release` 0.151.0 or later answers these.
* **Lab box:** .166 is on 0.150.12.

## 0.150.12 - BFD's configuration as fields

* **Contract:** additive (`prisma.proto` sha256 `89101b5086029a0be8983270a06a07e407c83e5683df3a392dbbf7e1abf9792b`).
* **ConfigService, BFD (#559 phase 3):** GetConfig area `bfd` answers
  `bfd_peers` (BfdPeerConfig) and `bfd_profiles` (BfdProfileConfig), their
  timers as BfdTimers (0 / false: not stated, FRR's default applies).
  SetConfig takes `bfd_peer` (found by address, multihop, local_address,
  interface, vrf) or `bfd_profile` (by name); `fields` names timers as
  `timers` or `timers.<field>`. DeleteConfig area `bfd` removes the
  profile `name`, the session `bfd_peer`, or - neither given - the whole
  block. GetSchema has the `bfd`, `bfd peer` and `bfd profile` modes.
* **Changed reads, additive:** `BgpNeighborConfig.bfd_profile` (15), read
  where it was dropped before; `StaticRouteConfig.bfd`, `bfd_multihop`,
  `bfd_source`, `bfd_profile` (10-13) - a static route's BFD words are no
  longer in its `extra`, so a client that read them there reads them here.
* **Coming, breaking:** NAT64 moves to `nat > nat64` with its own API area
  (#572), and a pool's `mode dynamic` becomes `mode bpa` (#573), in one
  release after this one.
* **Lab box:** .166 is on 0.150.11.

## 0.150.11 - BFD-STD-MIB answers on a real box

* **Contract:** unchanged (`prisma.proto` sha256 `3c758e3cf29cdcf8cc738e973502cd69fcb07ec93969d83a99bdf26a0c1c5305`).
* **Nothing changes through the API** (#571). SNMP's BFD-STD-MIB, which
  answered nothing on a box running the containers, now reads bfdd through
  the host's doors.
* **Lab box:** .166 is on 0.150.10.

## 0.150.10 - BFD's sessions typed and streamed, and in SNMP

* **Contract:** additive (`prisma.proto` sha256 `3c758e3cf29cdcf8cc738e973502cd69fcb07ec93969d83a99bdf26a0c1c5305`).
* **OperationalService** gains `ListBfdSessions` (`show bfd peers`, or one
  `peer`, as fields: state, seconds in it, diagnostics, both ends' timers in
  ms, five counters; the screen in `text`; INVALID_ARGUMENT for a peer that
  is not an address) and `WatchBfd` (a stream: each session as it is, then
  CHANGED / APPEARED / GONE / UNANSWERED events; `interval_seconds` 1-60, 0 is
  2; a down-and-up between two readings is a CHANGED with the down counter
  moved). BFD configuration stays lines through Edit.
* **SNMP:** BFD-STD-MIB (RFC 7331) is served; traps are not
  (`bfdNotificationsEnable` reads false).
* **Lab box:** .166 is on 0.150.9.

## 0.150.9 - BFD configuration can be removed

* **Contract:** unchanged (`prisma.proto` sha256 `8cc49ae67f9d8279a77b0d443d7ad5f6d016ae0518c6b96c000b32256973efa1`).
* **Removing BFD commits (#570):** on 0.150.8 a `no bfd`, or a `no peer`
  inside `bfd`, failed `commit check` with "routing validation failed".
  A `no` of any block now removes its body with it, so removing a peer, a
  profile, a neighbour's `bfd`, a static route's `bfd` or the whole block
  commits, through Edit as at the VTY. The BFD config added on .166 to find
  this was removed; it has none.
* **Lab box:** .166 is on 0.150.8.

## 0.150.8 - BFD, phase 1

* **Contract:** unchanged (`prisma.proto` sha256 `8cc49ae67f9d8279a77b0d443d7ad5f6d016ae0518c6b96c000b32256973efa1`).
* **BFD at the VTY (#559, phase 1):** a `bfd` block (`peer` sessions and
  `profile` timer sets), `neighbor X bfd [profile]` under `router bgp` and
  `bfd [multi-hop] [source] [profile]` on a static route; `show bfd peers`
  and `show bfd peer <address>`. Through the API they are text for now:
  the statements as lines through Edit, the screens through `Show`. Typed BFD reads, typed config and a
  session-state event are phase 2.
* **bfdd starts with the routing container:** a box upgraded to this
  release refuses BFD statements at commit until the routing container
  restarts (a reboot), and says so.
* **Lab box:** .166 is on 0.150.7.

## 0.150.7 - old container images are removed

* **Contract:** unchanged (`prisma.proto` sha256 `8cc49ae67f9d8279a77b0d443d7ad5f6d016ae0518c6b96c000b32256973efa1`).
* **Nothing changes through the API** (#569). A box now removes the
  `prisma-*` images no container uses, keeping the release it is and the
  one before it, after an upgrade and at every boot. The first upgrade to
  this release on a box with many old images takes a little longer.
* **Lab box:** .166 is on 0.150.6.

## 0.150.6 - the rest of the screens typed, the probes streamed

* **Contract:** additive (`prisma.proto` sha256 `8cc49ae67f9d8279a77b0d443d7ad5f6d016ae0518c6b96c000b32256973efa1`).
* **OperationalService** gains (#558, phase 7), each with the VTY's screen
  in `text`: `ListOspfInterfaces` (`show ospf interface`: area, state,
  cost, neighbours, the MTU ospfd advertises beside the dataplane's -
  `dataplane_mtu_known` false for an interface the dataplane has none for -
  and `mtu_stall`), `ListIsisInterfaces` (the circuits, `silent` ones, and
  `punt_known`/`punting`/`osi_drops`), `GetHardware` (the NICs Linux has,
  `default_route` marked, `dataplane_holds`; `dataplane_answered` false
  when that could not be asked), `GetRoutingLogging` (`show logging`: FRR's
  logging per daemon - not GetLogging, the CGNAT log export) and
  `GetSnmpFile` (`KIND_MIB` / `KIND_ZABBIX_TEMPLATE`: the file with the
  box's enterprise number in it, a filename and media type to save it as;
  FAILED_PRECONDITION with the VTY's words when it cannot be made).
  `answered` false is the daemon not answering, never an empty box; FRR's
  `-` reads -1 for a cost or metric and 0 for an MTU.
* **`Ping`, `Traceroute`, `Mtr`** (`ProbeRequest {host, count, source}`)
  stream a `ProbeEvent` per line the tool prints: `line` verbatim, with
  `reply`, `hop` or `mtr_hop` when the line is one (mtr prints its report
  at the end of the run), then a last event with `end` (exit status,
  `stopped_at_deadline`, ping's summary). The VTY's own rules: a host,
  count or source it refuses is INVALID_ARGUMENT in its words; a tool the
  box lacks is FAILED_PRECONDITION naming the package; count 1-100, 0 is
  5; the box stops a tool after 300 s. Cancelling the call stops the probe.
  One probe at a time per account; the other reads answer while it runs.
  `Show` still answers the three as text.
* **Coverage:** `show cgnat ha peer <file>` is the only screen left as
  text (it names a file on the box); docs/api-coverage.md counts 658
  typed and 1 text.
* **Lab box:** .166 is on 0.150.5.

## 0.150.5 - a line FRR refuses fails the VTY batch

* **Contract:** unchanged (`prisma.proto` sha256 `e872dea7d1a4fa7c9377183ff2be01bef1b2617f6f5369a78a6579a1d2782f5c`).
* **Nothing changes through the API** (#568): `prismash -c` on the box now
  exits non-zero when FRR refuses the line it relays (`% Unknown command`),
  which matters only to a client running the VTY over ssh and trusting the
  exit status.
* **Lab box:** .166 is on 0.150.4.

## 0.150.4 - the VTY's exit status trusts good screens

* **Contract:** unchanged (`prisma.proto` sha256 `e872dea7d1a4fa7c9377183ff2be01bef1b2617f6f5369a78a6579a1d2782f5c`).
* **Nothing changes through the API** (#567): `Show` returns the screen
  text, which was always right. What changed is the exit status of
  `prismash -c` on the box, which read 1 for the correct `show cgnat
  identity` and `show cgnat history verify` screens; a client that runs
  the VTY over ssh and trusts that status is the one affected.
* **Lab box:** .166 is on 0.150.3.

## 0.150.3 - the rest of show cgnat, typed; SetConfig on an interface works again

* **Contract:** additive (`prisma.proto` sha256 `e872dea7d1a4fa7c9377183ff2be01bef1b2617f6f5369a78a6579a1d2782f5c`).
* **OperationalService** gains ten reads (#558, phase 6), each the VTY's
  screen as fields, with the screen in `text`: `LookupTranslation`
  (public address and port to its subscriber - IPv4, or a NAT64 /56 -
  pool, block, `source` FORMULA/RESERVE/DYNAMIC/OUTSIDE_RANGE and
  `now_only`; INVALID_ARGUMENT for a bad address or port, NOT_FOUND for
  an address no pool owns), `ListTop` (`count`, 0 = 10), `GetDrops`,
  `GetCgnatMemory` (bytes; `sessions_known`, `given`), `ListBlocks` (per
  worker and total), `GetIdentity` (never an identity), `VerifyHistory`
  (a `Verdict` enum), `ListAlgs`, `ListForwards` (`pool` filter) and
  `GetHaStatus` (`agree` only when the peer copy was read and nothing
  diverges). Units and counter/gauge per field in the contract. An
  account gets what the VTY gives it: one that cannot reach the
  dataplane is UNAVAILABLE, as at the prompt. `show cgnat ha peer <file>`
  stays text through `Show`: it names a path on the box's disk.
* **Fixed, both visible to a client:** `SetConfig` with an
  `interface` failed with UNKNOWN on 0.150.2 (pref64 could not be
  pickled) - it works again; `GetSubscriber.blocks` was always empty -
  it now lists the subscriber's blocks.
* **Lab box:** .166 is on 0.150.2.

## 0.150.2 - PREF64: a subscriber's CLAT learns the NAT64 prefix

* **Contract:** additive (`prisma.proto` sha256 `658df1eabeb46a8ea8ce45dc5baab0f238f9266f74dc0eca797c8c20dda96714`).
* **`InterfaceConfig.pref64`** (field 16, repeated string): the NAT64
  prefixes the interface's router advertisements carry as PREF64 (RFC 8781),
  `ipv6 nd nat64 <prefix>` at the VTY, RFC 5952 form, sorted. An empty list
  is no PREF64. SetConfig refuses one on an interface whose
  `router_advertisements` is false, and a prefix no NAT64 pool on the box
  translates, with the VTY's commit-check sentence. GetSchema offers the
  statement; docs/api-coverage.md lists it.
* **What the box does with it:** on such an interface FRR sends the
  advertisements (VPP's own has no PREF64); a UI shows nothing different,
  and `show running-config` keeps the lines under the interface.
* **Lab box:** .166 is on 0.150.1.

## 0.150.1 - FTP through a NAT64 pool

* **Contract:** unchanged (`prisma.proto` sha256 `7905cf993bf993f40ec0d2026697ac216719ff16861cdc41e232d7cbec357ea2`).
* **An ALG on a NAT64 pool (#485, phase 5):** SetConfig now accepts
  `alg ftp on` on a pool whose `prefix_inside` is IPv6 (FTP64, RFC 6384; off
  by default there). `rtsp`, `sip`, `pptp` and `esp` on such a pool are
  refused for good, each with its own commit-check sentence, which replaces
  0.150.0's "an ALG (for now)". A UI offering the ALG toggles on a NAT64 pool
  should offer only FTP; the refusal text is the VTY's and can be shown as is.
* **Lab box:** .166 is on 0.150.0.

## 0.150.0 - NAT64, and the 0.149.x patches proved by a fresh install

* **Contract:** additive (`prisma.proto` sha256 `7905cf993bf993f40ec0d2026697ac216719ff16861cdc41e232d7cbec357ea2`): the NAT64 fields below.
* **`operator` on a fresh install:** a box installed from the 0.150.0 medium
  has the `prisma-operator` group from the start, so granting `operator`
  works the same on a new box as on one upgraded by patches. Nothing for a
  client to change.
* **Proved on a fresh install:** the 0.150.0 gate installs from the ISO and
  checks that `system dataplane restart` (the same path as
  `RestartDataplane`) and a killed dataplane both come back configured, and
  that the log container runs.
* **Lab box:** .166 is on 0.149.33.

### NAT64 (#485), phases 1-4, new in 0.150.0

* **Contract:** additive. `prisma.proto` sha256 `7905cf993bf993f40ec0d2026697ac216719ff16861cdc41e232d7cbec357ea2`.
* **`PoolConfig`** gains 25 `subscriber_length` (0 on an IPv4 pool) and 26
  `nat64_prefix` ("" is the well-known `64:ff9b::/96`). A pool whose
  `prefix_inside` is IPv6 is a NAT64 pool; GetSchema offers both statements,
  and `prefix-inside` takes either family. `mode` may be `dynamic` on one.
  Every other pool field works on one; SetConfig refuses `bypass` (for good)
  and an ALG (for now) with the VTY's own commit-check sentence.
* **`PortForwardConfig.private_address`** on a NAT64 pool is an IPv6 host of
  one of its subscribers' prefixes; on an IPv4 pool it is IPv4 as before.
* **`LogEvent.subscriber`** (WatchLogging) is a NAT64 subscriber's delegated
  prefix, `2001:db8:1200:ab00::/56`, where it was always an IPv4 address: a
  client that parses it as one must take either form.
  `WatchLoggingRequest.subscriber` may be any IPv6 address inside such a
  prefix. No field moved; the comments say it.
* **`Clear`** with `TARGET_CGNAT_SUBSCRIBER` takes an IPv6 address: a NAT64
  subscriber, by any address in its prefix.
* **Dataplane API:** `bpa.api` 0.19.0 adds two messages,
  `bpa_nat64_pool_add` (with its VRFs and reserve) and
  `bpa_nat64_forward_add_del`; no existing layout moves.

## 0.149.33 - a restart that came back is reported as one

* **Contract:** unchanged (`prisma.proto` sha256 `3f8ac0fc80f46252af5a36829b142201d6054af82f0ac0254993f2bd7e4268c8`).
* **Known bug on 0.149.32:** `RestartDataplane` can answer
  `FAILED_PRECONDITION`, `REASON_APPLY_FAILED` ("the saved configuration did
  not load onto the restarted dataplane") while the box actually came back
  whole - the load only failed while FRR was still starting, and loaded a
  few seconds later. **Client workaround on 0.149.32:** after such an
  answer, confirm with `GetVersion` / `GetSystem` (and `GetRunning`) before
  showing a failure.
* **Fixed (#564):** from 0.149.33 the restart waits for the configuration to
  load, retrying for up to 180 s, and reports failure only when it never
  does. `RestartDataplane` can therefore take up to about four minutes to
  answer; set the call's deadline accordingly (the server's own wait is
  300 s).
* **Lab box:** .166 is on 0.149.32.

## 0.149.32 - a dataplane restart keeps the cards' names

* **Contract:** unchanged (`prisma.proto` sha256 `3f8ac0fc80f46252af5a36829b142201d6054af82f0ac0254993f2bd7e4268c8`).
* **Fixed (#564):** on 0.149.30, `RestartDataplane` ran to the end but could
  bring the cards back under kernel names (eth0...), leaving the box with no
  configuration - unreachable when it is managed through a dataplane
  interface. From 0.149.32 the cards keep their names across the restart.
* **The answer says when the configuration did not load:** a restart whose
  saved configuration is refused afterwards now ends `FAILED_PRECONDITION`,
  `REASON_APPLY_FAILED`, its output naming it ("the saved configuration did
  not load onto the restarted dataplane"), instead of success.
* **Do not call RestartDataplane before 0.149.32** on a box managed through a
  dataplane interface.

## 0.149.31 - a test suite cleans up after itself

* **Contract:** unchanged (`prisma.proto` sha256 `3f8ac0fc...68c8`).
* **Behaviour:** none an API client sees: a build-machine fix (#566).
* **Lab box:** .166 is on 0.149.30.

## 0.149.30 - the system actions, proved through the host's door

* **Contract:** unchanged (`prisma.proto` sha256 `3f8ac0fc80f46252af5a36829b142201d6054af82f0ac0254993f2bd7e4268c8`).
* **No behaviour change for a client** on a box running one release
  throughout: 0.149.29's shapes were already the door's. What changes is the
  proof - the lab now sends Reboot, Shutdown, RestartDataplane and Upgrade
  through the real doors daemon.
* **During an upgrade** (#564): between the host's door being upgraded and
  the management container being recreated - about a minute - the previous
  release's API may still answer, and its system actions can be refused by
  the new door (`FAILED_PRECONDITION`, "the host would not start it"),
  as measured on 10.40.200.166 going to 0.149.29. Nothing is changed by such
  a refusal; retry once GetVersion reports the new release. A client already
  shows a maintenance state for that window (UpgradeProgress.api_away_seconds).
* **Lab box:** .166 is on 0.149.29.

## 0.149.29 - RestartDataplane and Upgrade run on a freshly rebooted box

* **Contract:** unchanged (`prisma.proto` sha256 `3f8ac0fc80f46252af5a36829b142201d6054af82f0ac0254993f2bd7e4268c8`).
* **Fixed (#564):** on 0.149.28 a box rebooted since its last API history
  save had no `/run/prisma-routing/api`; `RestartDataplane` then hung until
  the deadline (`DEADLINE_EXCEEDED` after 180 s) and `Upgrade` streamed
  nothing, with nothing changed on the box. From 0.149.29 they run.
* **Fail fast:** a detached run that has written nothing 20 s after it was
  started now answers at once - `RestartDataplane` with
  `FAILED_PRECONDITION`, `REASON_APPLY_FAILED`, and `Upgrade` with a
  `FAILED` progress - naming the unit whose journal says why.
* **Client note:** before 0.149.29 a `RestartDataplane` result could be a
  previous run's; it is now always the run just started.
* **Lab box:** .166 is on 0.149.28.

## 0.149.28 - RestartDataplane works on a box

* **Contract:** unchanged (`prisma.proto` sha256 `3f8ac0fc80f46252af5a36829b142201d6054af82f0ac0254993f2bd7e4268c8`).
* **Fixed (#564):** on 0.149.27, `SystemService.RestartDataplane` (and the
  VTY's `system dataplane restart` from the management plane) was refused on
  a box with `FAILED_PRECONDITION` "the dataplane restart could not be
  started ... the host's door: not an operation the VTY is allowed on the
  host" - nothing was stopped. From 0.149.28 it runs. **Client note:** on
  0.149.25-0.149.26 the call was unsafe (it could leave the box without a
  dataplane), on 0.149.27 it is refused; only 0.149.28 and later run it.
* **Lab box:** .166 is on 0.149.14.

## 0.149.27 - a dataplane restart that always comes back, and rights that follow the account

* **Contract:** unchanged (`prisma.proto` sha256 `3f8ac0fc80f46252af5a36829b142201d6054af82f0ac0254993f2bd7e4268c8`).
* **Unsafe on 0.149.25 and 0.149.26 (#564):** `SystemService.RestartDataplane`
  could stop the containers and never start them - measured on
  10.95.200.198, dark until a reboot because its management is a dataplane
  interface. **Do not call RestartDataplane on those releases.** From 0.149.27
  the restart runs as a host unit of its own; the call returns its output
  as before. While the dataplane is down the API is away too; it comes back
  with the containers (its socket is reset after the restart).
* **Rights follow the account (#565):** a role or `operator` given or taken
  reaches the account's API calls at once - WhoAmI's `can_operate` and the
  calls it gates included - with no API restart. A candidate opened before
  such a change is closed and answers `NOT_FOUND` / `CANDIDATE_EXPIRED`;
  open a new one.
* **Lab box:** .166 is on 0.149.14.

## 0.149.26 - an operator may upgrade and reboot without root (#563)

* **Contract:** additive. `prisma.proto` sha256 `3f8ac0fc80f46252af5a36829b142201d6054af82f0ac0254993f2bd7e4268c8`.
* **`WhoAmIResponse.can_operate`** (5): the account may run SystemService's
  Upgrade, Reboot, Shutdown and RestartDataplane - root, or a member of
  `prisma-operator`. Independent of `role` and of `can_configure`.
* **`UserConfig.operator`** (5) in GetConfig's accounts: the account has
  `operator` in its user block.
* **How prisma-web's account gets it:** the box's administrator (root) adds
  `operator` to the account's user block and commits:
  `user prisma-web` / `role administrator` / `operator` / `exit`. From then
  on SystemService no longer answers that account `PERMISSION_DENIED`.
  An account without it still gets `PERMISSION_DENIED` with
  `REASON_PERMISSION`, and the message names `prisma-operator`.
* **The Upgrade CHECK** (`UpgradeRequest` with no version) is now every
  account's and works: it is read by the host, because the management plane
  cannot reach the releases. **Client workaround before 0.149.26:** none; on
  0.149.25 the check failed with "the newest release could not be read" for
  every account, root included.
* **Lab box:** .166 is on 0.149.14.

## 0.149.25 - nothing out of the API's reach: the clears, the log live, the box (#558, phase 5)

* **Contract:** additive. `prisma.proto` sha256 `7c924ccf4d961baaa7cea9f4d9fcf2ccea5b6773fff30a93ce8e698bde8db60f`.
* **`OperationalService.Clear`** (`ClearRequest` 1 `target`, 2 `name`, 3
  `bgp`; `ClearResponse` 1 `output`, 2 `command`): the VTY's `clear` lines.
  Targets `TARGET_INTERFACE_COUNTERS` (`name` one interface, empty every
  one), `TARGET_CGNAT_SUBSCRIBER` (an inside address), `TARGET_BGP` (a
  neighbour; `bgp` hard, soft, soft in, soft out), `TARGET_OSPF_PROCESS`,
  `TARGET_OSPF_NEIGHBOR`, `TARGET_ISIS_ADJACENCY` (a system id, or every
  adjacency). A name that is not one word is `INVALID_ARGUMENT` with
  `REASON_USAGE`; the role is the VTY's (`REASON_PERMISSION`); what the
  dataplane or FRR refuses is `FAILED_PRECONDITION` with its text. A
  subscriber clear ends sessions only: the block follows after the box's
  hold-down, as an expiry's would. Clearing interface counters restarts every
  count the telemetry and the history read for them.
* **`TelemetryService.WatchLogging`** (`WatchLoggingRequest` 1-8: `subscriber`,
  `public_address`, `port`, `event`, `pool`, `seconds`, `raw`,
  `no_deliveries`) streams `LogEvent` (1 `kind`, 2 `at`, 3 `subscriber`, 4
  `public_address`, 5 `port_first`, 6 `port_last`, 7 `pool`, 8 `pool_id`, 9
  `identity`, 10 `stream`, 11 `collector`, 12 `carrier`, 13 `connection`, 14
  `sent`, 15 `lost`, 16 `pending_bytes`, 17 `boot_time`, 18 `exported`, 19
  `from_watch_ring`, 20 `pools_named`, 21 `text`). Kinds: `STARTED` first,
  `BOOT`, `ALLOC`, `RELEASE`, `EXHAUSTED`, `DELIVERY` (every 10 s per stream
  that moved, and per box-wide loss that grew, its `stream` naming
  exhaustion_repeats / queue_dropped / export_dropped / transmit_failed),
  `LOST` (events this reader fell behind on; `lost` is how many). `at` is the
  time the exported record carries. `pool` is the configured name, `#<id>`
  when the dataplane did not say. A filter the VTY monitor would refuse is
  `INVALID_ARGUMENT`. `seconds` 0 runs until the client cancels.
* **`SystemService`** (new): `Reboot`, `Shutdown` and `RestartDataplane`
  take `SystemActionRequest` (1 `force`) and answer `SystemActionResponse` (1
  `output`); `Upgrade` takes `UpgradeRequest` (1 `version`) and streams
  `UpgradeProgress` (1 `phase`, 2 `message`, 3 `version`, 4 `newest`, 5
  `api_away_seconds`, 6 `started_at`, 7 `output`, 8 `diagnostics`);
  `GetUpgradeStatus` answers the last run's `UpgradeProgress`.
  - Reboot/Shutdown: `FAILED_PRECONDITION` with `REASON_UNSAVED` (new, 15)
    while the running configuration differs from what the next boot loads,
    `REASON_CONFIRM_PENDING` inside a confirm window - unless `force`. The
    reply comes before the box goes down.
  - A second upgrade or dataplane restart while one runs: `REASON_BUSY`
    (new, 16).
  - **The maintenance flow:** `Upgrade` streams `STARTED`, `DOWNLOAD`,
    `VERIFY`, `INSTALL` per row, `INSTALLED`, then `API_RESTART` with
    `api_away_seconds` (60) - and the stream ENDS there, before the API
    restarts. Show the box as "in maintenance" from `STARTED`, keep it so
    for `api_away_seconds` after `API_RESTART`, then reconnect and read
    `GetVersion`; `GetUpgradeStatus` reads the run back from the host if the
    client lost the stream. A `FAILED` carries the run's output and its
    reason. An empty `version` installs nothing: one `CHECKED` with `newest`.
  - **Who may:** the VTY's rule - the host's doors for these are root's, so
    an account that is not root (prisma-web's certificate is `prisma-web`)
    gets `PERMISSION_DENIED`, `REASON_PERMISSION`, as it would at the prompt.
    Granting it is a decision for the maintainer (#212 recorded why it is
    not today).
* **Health:** `prisma.v1.SystemService` answers `SERVING`.
* **Coverage:** [api-coverage.md](api-coverage.md) lists no path as `none`
  (630 typed, 19 text: the `show` screens without an rpc and the probes).
* **Lab box:** .166 is on 0.149.14.

## 0.149.24 - the rest of the configuration as fields (#558, phase 4)

prisma-web's ask (c) on #558: system, users/SNMP and policies typed, and
with it every other configuration area - after this release no
configuration statement is reachable only as text.

* **Contract:** additive. `prisma.proto` sha256 `4403c9c2813624c4dc9135821388512de1c74be78450315cff1256ce1f0fe883`.
* **GetConfig's new areas** (TypedConfig 14-25): `system` (`SystemConfig`:
  hostname, dns_servers, ssh, api, snmp, dataplane_interface,
  cgnat_memory_gb, cpu and memory as `KeyValue` pairs), `users`
  (`UserConfig`), `snmp_users` (`SnmpUserConfig`), `policy`
  (`PolicyConfig`: named lists, statements, terms - `PolicyTermConfig.from`
  is a list of `PolicyMatchConfig` by kind, `sets` of `PolicySetConfig`,
  `then`; `unread` for a line the parser could not read), `route_maps`,
  `frr_lists`, `rpki`, `routing_attachments`, `vrfs`, `vrrp`, `bundles`,
  `cgnat_globals`. No area named is still every area, these included.
* **Settings:** `BgpConfig`, `BgpFamilyConfig`, `BgpNeighborConfig`,
  `BgpNeighborFamilyConfig`, `OspfConfig` and `IsisConfig` gain `settings`
  (`KeyValue`): the knobs phase 3 kept in `other` - `bgp
  log-neighbor-changes`, `maximum-prefix`, `auto-cost reference-bandwidth`,
  `set-overload-bit`... - key the statement's keywords, value the rest (`""`
  a flag). **Moved:** such a statement is no longer in `other`; read both
  if you showed `other`.
* **Sentinels and secrets:** 0 / `""` is "not stated" throughout (a port 0,
  an identity source `""`); `role` `""` is a read-only account. **No secret
  is ever read:** `password_set`, `ssh_keys` (a count), `snmp.communities`
  (a count), a trap host without its community, an SNMP user's protocols
  only, an IS-IS password as `"<set>"`, `identity_radius_secret_set`.
* **Edits:** `SetConfigRequest.system` (8) and `.vrf_device` (9);
  `DeleteConfigRequest.area` `"vrfs"`. System fields are named by block and
  key (`ssh.port`, `api.listen_address`, `snmp.enterprise_number`) - **name
  them**: an empty `fields` applies every field, and an unset `dns_servers`
  removes the resolvers. A secret is never a typed field: naming one is
  `INVALID_ARGUMENT`; set it as a line.
* **GetSchema:** `SchemaStatement.read_typed` (8) - GetConfig reads it as a
  field - beside `typed` (SetConfig writes it too). `SchemaMode.typed_area`
  now names the area of the routing, system, account and policy modes.
* **GetSchema fixes (your three reports on 0.149.22):**
  - `words` are literal keywords only. A placeholder is an argument with
    `position` (8): how many words come before it. router static's statement
    is words `["next-hop"]` with `<prefix>` at 0; `neighbor <address>
    remote-as` is words `["neighbor", "remote-as"]` with `<address>` at 1.
  - A `|` between a placeholder and words is one FORM per kind: `remote-as`
    has a form with an integer 1-4294967295 and one with the choice
    `internal`/`external`. No choice value holds `<` or `>`, none is empty;
    a compound pattern (`rt|soo:<asn>:<value>...`) is one `word` argument.
  - Order: a keyword-led part has a `group` (10) and is `unordered` (9) -
    match such parts in any order after the words; the other arguments keep
    theirs (`[seq <n>] permit|deny <prefix>`: `seq <n>` a part, the choice
    and prefix positional). `many` (11): one or more values to the end.
  - Lines that matched nothing now match: the hints of `snmp trap-host`
    (`<address> community <string> [inform]`), `ssh-key` (`[<comment>...]`,
    not the keyword `comment`), `vrrp` (the VRID in every form), a
    neighbour's `route-map`/`prefix-list` (`<name> in|out`), an OSPF `area`
    (`stub`, `nssa`, `range`, `authentication`, `default-cost`) and the FRR
    lists at the configuration level give their whole syntax, and `vrf
    <name> table <id>` and `route-map <name> permit|deny <seq>` are
    described, and so is an operator VRF's FRR block (`vrf <name>`, its
    `ip route`/`ipv6 route`: mode `vrf`, 27 modes). 412 statements (from 407). Every line of the lab box's
    GetRunning matches one; `typedcfg.unmatched_lines` is the matcher.
* **docs/api-coverage.md:** 611 command paths typed (from 278), 0
  configuration statements text-only; what stays text is operational. Its
  format is unchanged; some rows read longer because those hints now give
  the whole syntax (`ip prefix-list <prefix-list> [seq <1-4294967295>]
  permit|deny ...`), and IPv6 rows already said `<X:X::X:X/M>` since
  0.149.19.

## 0.149.23 - `no neighbor X` removes a BGP neighbour cleanly (#562)

* **Contract:** unchanged (`prisma.proto` sha256 `11163ea9328b3a12c8cf90d28af4e75ce9972b3c45a9f06842de62544b8a4d01`).
* **Behaviour:** an Edit carrying `no neighbor X` at a `router bgp` path now
  removes the neighbour and every statement naming it, as DeleteConfig has
  since 0.149.22, and commits clean. Before, that commit reported statements
  FRR "did not keep" or rolled back on frr-reload. A peer-group that a member
  still names is refused (`GRAMMAR`, nothing staged), its message naming the
  members. A `no <statement>` removes the statement in the block of the path
  it is sent at - the same neighbour in the default router and a VRF's are two.
* **Lab box:** .166 is on 0.149.14.

## 0.149.22 - the routing configuration as fields (#558, phase 3)

prisma-web's ask (b) on #558: the BGP and OSPF forms stop parsing running text.

* **Contract:** additive. `prisma.proto` sha256 `11163ea9328b3a12c8cf90d28af4e75ce9972b3c45a9f06842de62544b8a4d01`.
* **GetConfig's routing areas:** `static`, `bgp`, `ospf`, `ospf6`, `isis`,
  `interface_routing` - new `TypedConfig` fields 8-13 (`static_routes`,
  `bgp`, `ospf`, `ospf6`, `isis`, `interface_routing`) with
  `StaticRouteConfig`, `BgpConfig`, `BgpNeighborConfig`, `BgpFamilyConfig`,
  `BgpAggregateConfig`, `BgpNeighborFamilyConfig`, `RedistributeConfig`,
  `OspfConfig`, `OspfNetworkConfig`, `OspfAreaConfig`, `IsisConfig` and
  `InterfaceRoutingConfig`. **No area named is now every area**, the routing
  ones included (in 0.149.20 it was the three of phase 2); name the areas you
  want to keep a read small.
* **Where it comes from:** the FRR statements the configuration holds - the
  routing half IS FRR's text on this box - read block by block through the
  VTY's own block reader, so a field is in the block `show running-config`
  shows it in. Every block keeps what no field takes in `other`, verbatim:
  show it read only; nothing is dropped.
* **Sentinels:** `distance` 0 / `tag` 0 not stated; `remote_as` "" when a
  peer-group gives it, else a number or `internal`/`external`; `asn` is a
  string (asdot is legal); `keepalive`/`holdtime` 0/0 the defaults;
  `ebgp_multihop` 0 not stated; `area_type` "normal" for an area with no type
  statement; `is_type` "" not stated; `default_information` "" absent. A
  route-map named `PO-...` is a routing policy's compiled map. **A BGP
  password is never read**: `password_set` only.
* **Typed edits:** `SetConfigRequest.static_route` (6) and `.bgp_neighbor`
  (7, `BgpNeighborEdit`: asn, vrf, neighbor, write-only `password`,
  `families` of `BgpNeighborFamilyEdit`). A static route is retyped whole
  (description included), the fields not named kept from the candidate; a
  VRF's route is refused with `REASON_USAGE` (edit it as a line in its `vrf`
  block). A BGP neighbour edit writes only what differs; **a family listed is
  set whole** (a route-map it does not name is removed); `fields` for a
  neighbour are `remote_as`, `description`, `update_source`, `timers`
  (keepalive + holdtime), `password`, `peer_group`, `ebgp_multihop`,
  `shutdown`, `bfd`, `families`; a `password` not given is never cleared.
  `DeleteConfigRequest` gains `prefix` (5), `next_hop` (6), `asn` (7), `vrf`
  (8): `area` "static" with prefix and next_hop, or "bgp" with `name` (the
  neighbour) and asn/vrf. A neighbour is removed **statement by statement**
  (each family's, then the router level's, `remote-as` last): a bare `no
  neighbor X` is staged by this VTY as a statement of its own, and with a
  family statement frr-reload refuses it. **Replies never echo a BGP
  password**: `lines` and `output` show `password <set, not shown>`, as
  `show running-config` does.
* **`BgpConfig.default_ipv4_unicast` (7):** FRR's default is on, and then a
  neighbour is active in ipv4 unicast with NO `activate` line (FRR does not
  print one). A family's `activate` is what is stated; read it with this. OSPF, OSPF6 and IS-IS are written as lines through
  Edit (GetSchema describes them).
* **Coverage:** docs/api-coverage.md now classes 278 command paths typed (169
  in 0.149.20); its format is unchanged.

## 0.149.21 - `no mtu` goes back to the default, and read-only reads are fast

* **Contract:** unchanged (`prisma.proto` sha256 `4cdfee65edf97ae1239d5c4a18648250b04a0d08ff4d4b6106b117e47ea86c09`).
* **Fixed (#561):** an account with no configuration role waited about 90 s
  for any read of the running configuration - `GetRunning`, `GetConfig` and
  `Show running-config` alike. It is as fast as an administrator's now: 0.42 s
  against 0.39 s in the lab, from 90.6 s, with the same content. **Client
  workaround before 0.149.21:** a deadline of at least 120 s on those calls
  for such an account.
* **Fixed (#560):** removing an interface's MTU (`SetConfig` clearing `mtu`,
  or the line `no mtu`) now sets the interface back to the box's default MTU;
  before, the dataplane kept the old value and `GetConfig` went on reporting
  it. The running configuration still names an MTU for every interface - the
  device's, which after the removal is the default (9000 unless the tuner set
  `ethernet { default-mtu }`; 1500 since 0.152.1, #592). A client that wants "no explicit MTU" compares
  against that default; it is not a separate field.
* **Lab box:** .166 is on 0.149.14.

## 0.149.20 - the configuration as fields (#558, phase 2)

prisma-web's items 4 and 5: interfaces, CGNAT pools and the CGNAT log export
read and written as fields.

* **Contract:** additive. `prisma.proto` sha256 `4cdfee65edf97ae1239d5c4a18648250b04a0d08ff4d4b6106b117e47ea86c09`.
* **New rpcs (ConfigService):** `GetConfig`, `SetConfig`, `DeleteConfig`,
  `GetSchema`, `ValidateLines`, with `InterfaceConfig`, `PoolConfig`,
  `PortForwardConfig`, `LogCollectorConfig`, `LoggingConfig`, `TypedConfig`
  and the schema messages. Field numbers and meanings are in the proto and in
  docs/api.md, "The configuration as fields".
* **Defaults and sentinels:** a field at its default is a statement the block
  does not have - `mtu` 0, `vrf` 0, `cgnat_role` "", `linux_name` "" (the
  interface's own name), `port_first`/`port_last` 0/0 (the device's range),
  `max_blocks` 1, `tcp_mss` "" (off); a pool's `vrf`/`outside_vrf` UNSET is
  every VRF, which is not VRF 0 (check `HasField`); a syslog collector's
  `facility`/`severity` unset are the box's defaults. `LoggingConfig` always
  lists the three collectors, udp, tcp, syslog, in that order, on a read.
* **Replacing front/src/lib/vty.ts's line building:** send the object to
  `SetConfig` instead of building lines - the server writes them from the
  candidate's current state, stages them as `Edit` does, and answers them
  in `SetConfigResponse.lines` (show them as the preview). Name the
  `fields` you mean: an empty mask sets EVERY field to the value sent, so a
  partial object with an empty mask clears what it leaves out. Refusals
  carry the 0.149.18 reason codes; a request whose fields cannot become a
  line is `INVALID_ARGUMENT` / `REASON_USAGE`.
* **Every configuration area editable from the web, as lines checked
  against the grammar:** `GetSchema` is the whole configuration grammar,
  generated from the VTY's own tree - 26 modes (CGNAT, interfaces, system,
  users, SNMP users, policies, router static/bgp/ospf/ospf6/isis, rpki,
  route-maps) with about 400 statements: the `path` to type each mode's
  statements at, each statement's forms, each argument's kind (`integer`
  with its range, `ipv4_prefix`/`ipv6_prefix`/`prefix`, `ipv4_address`/
  `address`, `choice` with its values, `text`), `optional`, `repeatable`,
  the `no` words, the `source` the VTY completes it from (`interfaces`,
  `neighbours`, `next_hops`, `prefix_lists`, ...), and `typed` where
  GetConfig/SetConfig carry it as a field. Cache it by `digest` (it changes
  only with the grammar; `release` says whose); `with_values` adds each
  source's values now. `ValidateLines` then asks the VTY itself, line by
  line, in a candidate nobody sees, with the reason of each refusal; `Edit`
  stages them. Typed reads of the routing configuration (static, BGP
  neighbours and address families, OSPF, IS-IS) are the next phase.
* **The box's own lines, read only on purpose:** `TypedConfig.box_owned`
  lists the running configuration's lines that are the box's, not the
  operator's - `log syslog <level>`, `service integrated-vtysh-config`, a
  `vrf prisma-*` block and its `exit-vrf` (on .166, 4 of its 30 lines) -
  each with why; `ConfigSchema.box_owned` lists their patterns. No grammar
  takes them and the VTY marks them "not checked": show them read only, not
  as unknown. An operator's own VRF block is not among them.
* **IPv6 placeholders:** docs/api-coverage.md printed `ipv6 address
  <A.B.C.D/M>` (and its `no`) through 0.149.18. The VTY's own hint was
  wrong; 0.149.19 (#557) corrected it to `<X:X::X:X/M>` and the document,
  generated from that hint, followed. A sweep of every statement finds no
  other IPv6 argument labelled IPv4 (an OSPFv3 `router-id` is a dotted quad
  by the protocol). This is a correction within the same syntax, not a
  change of the format the next item keeps.
* **docs/api-coverage.md stays a contract** until you have moved to
  GetSchema: its statement syntax (`<A.B.C.D/M>`, `<1-N>`, `a|b`,
  `[optional]`) and its "Entered with ... `EditRequest.path` ... changed by"
  lines keep their shape; a change to either is announced here first.
* **Replacing the 0.149.8 guard's diff parsing:** `GetConfig(areas:
  ["logging"])` says which collectors are configured, typed. The guard itself
  is not needed on a box at 0.149.8 or later: disabling a syslog that was
  never enabled is harmless there (#551). For boxes before 0.149.8, keep it,
  reading `configured` from GetConfig instead of the diff.
* **What is not typed yet:** an interface's VRRP, IS-IS and OSPF statements,
  a bundle's members and LACP, and the rest of the configuration stay lines
  through `Edit`; docs/api-coverage.md lists each (169 commands typed now).
* **Lab box:** .166 is on 0.149.14.

## 0.149.19 - TAB completion that helps remove, finish and address (#557)

* **Contract:** unchanged since 0.149.18 (`prisma.proto` sha256
  `8fdfa497...50ed5d`).
* **Behaviour:** the VTY only. Completion after `no` offers what is
  configured; optional words after a positional argument complete; `?` on a
  complete statement prints an `<Enter>` line; next hops and listen addresses
  complete from the box. A client that runs `?`-style help through `Show` has
  none - `?` is a terminal key, not a command - so nothing an API client reads
  changes. The `logging syslog` hint now spells its options, which a client
  that shows the VTY's own help text would see.

## 0.149.18 - why a change was refused, the confirm window, the candidates (#558, phase 1)

Phase 1 of #558, ordered by prisma-web's own list (items 1-3).

* **Contract:** additive. `prisma.proto` sha256 `8fdfa4978201d4fa54fe5d0b8b368bc3ae95d6ca163d23c2bb0ac303c550ed5d`.
* **Refusal reasons:** every refused ConfigService call carries
  `Diagnostics.reason` in the `prisma-diagnostics-bin` trailer:
  - `STALE_BASE` (`FAILED_PRECONDITION`) with `running_revision`, the revision
    GetRunning answers now;
  - `PERMISSION` (`PERMISSION_DENIED`);
  - `CANDIDATE_EXPIRED` and `CANDIDATE_UNKNOWN` (both `NOT_FOUND`);
  - `LIMIT` (`INVALID_ARGUMENT` at entry, `FAILED_PRECONDITION` at a commit)
    with `limit_field`, `limit` and `limit_size`,
    all in bytes (e.g. `cgnat identity file`, 255, 256);
  - `GATE_REMAP`, `GATE_DIVERGE`, `GATE_CUTOFF` with `gate_items`;
  - `CONFIRM_PENDING`, `GRAMMAR`, `VALIDATION`, `APPLY_FAILED`, `USAGE` and
    `OTHER`.

  `CheckResponse.reason` (7) is the code a Commit would meet, so a gate is
  known before committing. The human message is unchanged.
* **Replacing the stale workaround:** `routes/config.rs is_stale` compares
  the candidate's base with GetRunning. Read `REASON_STALE_BASE` and
  `running_revision` instead; the comparison is no longer needed.
* **GetPendingConfirm** (ConfigService): `pending`, `revision` (the running
  revision the box would revert from), `deadline`, `account`, `comment`,
  `committed_at`, `minutes`, `revert_attempts` and `overdue`. It is read from
  the box's own state: the same after an API server or a back-end restart,
  and for any account. A read-only account gets `minutes` 0 because it
  cannot read the window file, but `deadline` is still right. Replace the
  in-memory banner with this call at start and on every
  `confirm-pending`/`confirmed` event.
* **Candidate lifecycle:**
  - `ListCandidates` gives the calling account's candidates, oldest first,
    each with `base_revision`, `created_at`, `last_activity`, `expires_at`
    and `staged_lines`, plus the server's `idle_seconds` (1800 on a box).
    Listing does not count as activity.
  - `OpenCandidateResponse` gains `expires_at` (4) and `idle_seconds` (5).
  - `EditResponse` gains `last_activity` (3) and `expires_at` (4).

  Replace the 25-minute guess and the "NOT_FOUND means expired" mapping with
  `expires_at` and `REASON_CANDIDATE_EXPIRED`.
* **Lab box:** .166 is on 0.149.14.

## 0.149.17 - what the API reaches, command by command

* **Contract:** unchanged (`prisma.proto` sha256 `b08a5a08...0c3e7a`).
* **New:** [docs/api-coverage.md](api-coverage.md), generated from the VTY's
  own grammar: every command (672 paths) classified as typed, text (the
  screen through `Show`, or a configuration line through `Edit`), none, or
  not applicable, with the rpc that serves it. A test keeps it current. The
  17 paths with no API yet (`monitor cgnat logging`, `clear bgp/ospf/isis`,
  `system reboot/shutdown/upgrade/dataplane restart`) and the phases that
  will type the rest, in prisma-web's priority order, are listed there (#558).
* **Lab box:** .166 is on 0.149.14.

## 0.149.16 - monitor cgnat logging

* **Contract:** unchanged (`prisma.proto` sha256 `b08a5a08...0c3e7a`).
* **New, VTY only (#556):** `monitor cgnat logging` prints the block events
  the box exports, live. It is not reachable through the API: `Show` takes
  `show`, `ping`, `traceroute` and `mtr` only, and refuses `monitor` as it
  always has - GetLogging (0.149.15) remains the API's view of the export,
  and a client that wants the records themselves reads them at its collector.
* **New dataplane command:** `show bpa pool index` (`<index> <name>` per
  pool), which maps the `natPoolId` / `pool=` a record carries to the pool's
  name; the monitor uses it. Not an API addition.
* **Segment:** the shared segment gains a watch ring after the export ring;
  its layout version stays 3.
* **Lab box:** .166 is on 0.149.14.

## 0.149.15 - the CGNAT log export in the API

* **Contract:** additions only. `prisma.proto` sha256 `b08a5a089ff29ecc6c4d44f4cad3f51864d225d3ed210726953eee7a480c3e7a`
  (was `269fb5c9...106f`).
* **New rpc `OperationalService.GetLogging`** -> `LoggingState`:
  * `streams` - always three, in this order: `syslog`, `ipfix-tcp`,
    `ipfix-udp`. Each a `LogStream`: `configured`; `collector`
    ("address:port"); `source` (UDP only); `carrier` ("log-container" or
    "dataplane", empty when not configured) and `carrier_reason`;
    `connection` (TCP: "connected" / "connecting" / "disconnected"; empty for
    UDP); counters `records`, `bytes_sent` (TCP), `packets_sent` (UDP from
    the log container; 0 when the dataplane sends), `dropped_over_cap`,
    `send_failures`, `dropped`; gauges `pending_bytes`, `spill_bytes`, and
    `spill_cap_bytes` (256 MiB); the verdict `delivering`, `stalled_reason`
    and `last_progress`.
  * box-wide: `carrier` and `logger_pid` (who carries the TCP streams),
    counters `export_ring_dropped`, `worker_queue_dropped`,
    `exhaustion_repeats_not_reported` (expected under exhaustion, not a
    loss), `transmit_failed` (every sender on that interface) with
    `transmit_interface`; `rings_shared`; and `text`, the `show cgnat
    logging` screen as read.
  * Counters count from the dataplane's start and are the CURRENT carrier's:
    a stream moving between the container and the dataplane can make one
    jump or restart - take a decrease as a reset. Not configured: every
    field empty or 0.
* **Health:** `Check(service="prisma.v1.LogExport")` is `NOT_SERVING` while
  any configured stream has had something to send and got nothing out for
  60 s, or the dataplane does not answer; `SERVING` otherwise (also with
  nothing configured). `""` and `OperationalService` are not affected by it.
* **Events:** `SubscribeRequest.logging_events = 6` adds `Event`s of kinds
  `log-connected`, `log-disconnected`, `log-carrier`, `log-spill`,
  `log-spill-full`, `log-stalled`, `log-delivering`, `text` naming the
  stream. Up to 10 s late (the server reads every 10 s).
* **Lab box:** .166 is on 0.149.14 (upgraded and rebooted on 2026-10-02; it has
  no log export configured, so its GetLogging shows three unconfigured streams).

## 0.149.14 - UDP IPFIX sent by the log container too

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **Behaviour:** the RFC 8158 export over UDP is sent by the log container
  when it runs, from the same source address and port, with the same
  templates and fields; nothing an API client calls changes. What
  `OperationalService.Show` returns for `show cgnat logging` gains one line
  under the IPFIX section: `sender      the log container: N records, N
  packets, N templates, N send failures, N dropped`, or `sender      the
  dataplane`, with a reason after a colon when the container is up and does
  not send it. A client parsing that text should not assume the old line
  count.
* **Not yet:** the logging counters are still not in the API (they are only
  in `show cgnat logging`).

## 0.149.13 - the SNMP MIB under the product's own number, 67033

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **SNMP, for a client that also polls it:** with no `snmp enterprise-number`
  configured, PRISMA-ROUTING-MIB and its notifications are rooted at
  `.1.3.6.1.4.1.67033` (the product's IANA Private Enterprise Number) instead
  of `.1.3.6.1.4.1.32473`. Object numbers below the root are unchanged; only
  the prefix moves. A box that named its own number keeps it.
* **Lab box:** .166 is on 0.149.12 since 2026-10-02 (upgraded from 0.149.4,
  a reboot; the API was away a few minutes).

## 0.149.12 - the TCP log streams in a log container of their own

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **Behaviour:** syslog over TCP and IPFIX over TCP are carried by a new
  `logger` container (prisma-logd) instead of the dataplane, so replaying a
  large spill or a stalled collector no longer costs forwarding (measured: 0
  packets lost in the lab, against 60-72% with the old path). Nothing an API
  client calls changes. What `OperationalService.Show` returns for `show cgnat
  logging` gains two lines - `TCP streams carried by the log container (pid
  N)` or `... by the dataplane: no log container is running`, and `export
  N event(s) dropped with the log container's ring full (65536)` - and its
  stream counters are the container's while it carries the streams. A client
  parsing that text should not assume the old line count.
* **Health:** unchanged. The log container is not a gRPC service and its
  state is not in Health yet.
* **Lab box:** the log container arrives with this patch: an upgrade brings
  it up with the VTY's container (about a minute without the API, as every
  upgrade).

## 0.149.11 - the log rings in a segment of their own (#550, step 1)

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **Behaviour:** none an API client sees. Each worker's queue of CGNAT block
  events moves out of the dataplane's heap into a shared-memory segment of
  its own (`/dev/shm/prisma-bpa-log`); the dataplane still sends the log
  itself. `show cgnat logging` gains a `rings` line (where the segment is, or
  why the box fell back to the heap). The counters stay on the VTY only.
* **Lab box:** .166 is on 0.149.4.

## 0.149.10 - an identity path is refused at 256, where it always failed

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **Behaviour (#553):** a candidate line `cgnat identity file <path>` or
  `cgnat identity dhcp-leases <path>` with a path of 256 characters or more is
  refused by the commit before anything is sent, naming the limit of 255 (a
  `FAILED_PRECONDITION` with that text over the API). Before, the commit of a
  256-character path failed later with "cannot be sent over the binary API".
  A client that bounds the field in a form should use 255.
* **Lab box:** .166 is on 0.149.4.

## 0.149.9 - a clean exit nobody asked for is started again

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **Behaviour (#552):** a dataplane that exits with status 0 while nothing on
  the box stopped it is started again and its configuration put back, like a
  crash since 0.149.5 - within about 10 s plus the time the dataplane takes to
  start. Before, the box stayed without a dataplane until a reboot. An API
  client sees the same window as for a crash: Health `NOT_SERVING` for
  `OperationalService` and `TelemetryService` while the statistics segment
  does not answer, and the dataplane's counters starting again from zero.
  Five such restarts a boot; after that the box gives the card back and
  stays down, as before.
* **Lab box:** .166 is on 0.149.4.

## 0.149.8 - disabling a syslog never enabled no longer stops the dataplane

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **Fixed (#551):** on 0.149.7 and before, `logging syslog disable` on a box
  whose syslog had never been enabled closed the dataplane's stdin, and the
  next operation stopped the dataplane (clean exit, not restarted). An API
  client saw it as Health `NOT_SERVING` for `OperationalService` and
  `TelemetryService`, `UNAVAILABLE` on reads that need the dataplane, and no
  recovery until the box was rebooted. **Client workaround before 0.149.8:**
  none on the client side; a commit that disables syslog should not be sent
  to a box whose syslog was never enabled.
* **Lab box:** .166 is on 0.149.4.

## 0.149.7 - CGNAT log export stops endangering the dataplane

Fixes #547 and #549.

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`). No field,
  rpc or event was added or changed.
* **Behaviour:** a stalled or absent syslog collector no longer grows the
  dataplane's memory (a 200 MB spill replays with the main heap moving 2 MB)
  and no longer delays workers. A slow collector keeps its connection. The
  boot marker goes into a TCP log stream once per boot. Exhaustion
  (natEvent 12) is reported once per subscriber per 10 s per worker, not
  once per refused packet. Nothing a client reads over the API changes.
* **New counters: `show cgnat logging` only.** None is in `SystemInfo`, the
  telemetry stream or any rpc (that waits for #550, announced above). All
  are cumulative since the dataplane started (a dataplane restart zeroes
  them), except the spill file's size, which is a gauge read when asked.
  - `exhaustion` - repeats not reported: one figure for the box, all
    workers summed; it is IPFIX and syslog together (the event is held back
    before either transport sees it).
  - `queue` - events dropped because a worker's queue was full: one figure
    for all workers, before either transport (not split by transport).
  - `transmit` - packets the egress interface toward the IPFIX collector
    failed to send, since its counters were last cleared, **from every
    sender on that interface**, not only the log.
  - `file`, once per TCP stream (the IPFIX-over-TCP stream and the syslog
    stream, **counted apart**): bytes in the spill now (gauge), the 256 MB
    ceiling, bytes dropped over it, bytes skipped to find a message, stalls.
    Bytes dropped over the ceiling are also added to that stream's existing
    `dropped` figure, which the statistics segment already published.
* **Lab box:** .166 is upgraded after the release; announced to the
  prisma-web session before it runs.

## 0.149.6 - this file

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **New:** docs/clients.md, the per-release notes for API clients, with the
  releases since 0.149.2 written back into it.
* **Lab box:** .166 is on 0.149.4.

## 0.149.5 - a dataplane that restarts after a crash comes back configured

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **Behaviour:** if the dataplane container restarts after a crash, the box
  puts the running configuration back by itself within about 10 seconds
  (10.8 s measured). Before, it stayed with its interfaces down and no pool
  until someone re-applied. The API runs in the management container and does
  not restart with the dataplane; during those seconds `GetSystem` and the
  telemetry read the restarted dataplane (its counters start again from
  zero), and Health
  answers `NOT_SERVING` for `OperationalService` and `TelemetryService` while
  the dataplane's statistics segment does not answer.
* **Lab box:** .166 is on 0.149.4; it moves to 0.149.5 or later with the next
  announced upgrade.

## 0.149.4 - the API comes back after an upgrade recreates the VTY's container

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **Fixed (#546):** after an upgrade the API could stay unreachable for about
  ten minutes: the backplane kept a stale route to the old container. Since
  0.149.4 the API answers again as soon as the new container is up.
  **Client workaround before 0.149.4:** a connection refused right after an
  upgrade can persist; retry with backoff for up to 15 minutes.

## 0.149.3 - an unknown link speed is 0, not 4.3 Tbps

* **Contract:** unchanged (`prisma.proto` sha256 `269fb5c9...106f`).
* **Fixed (#545):** `Interface.speed_bps` was 4294967295000 for an interface
  whose speed the dataplane does not know (VPP's 0xFFFFFFFF kbps, seen on
  virtio). It is 0 now, as the contract says. **Client workaround on 0.149.2:**
  treat 4294967295000 as unknown, like 0.

## 0.149.2 - routes, history, worker load and who a client is (#533)

* **Contract:** `prisma.proto` sha256 `269fb5c94a754c7c44719c6983a58860e69fbbc9bcff8abce58f26aaace3106f`,
  plus `api/health/v1/health.proto` (gRPC's own `grpc.health.v1`). All
  additive: no field renumbered.
* **`SystemInfo`** 17-20: `memory_total_bytes`, `memory_used_bytes` (MemTotal
  less MemAvailable), `memory_hugepages_bytes` - gauges, bytes - and
  `repeated WorkerLoad worker_load`.
* **`WorkerLoad`**: `cpu`, `vectors_per_call`, `busy_ratio`,
  `loops_per_second`, `busy_window_ms`, sampled every 10 s. `busy_ratio` is
  the share of node clocks over the window: **a saturated worker reads about
  0.5, not 1.0** (receive work inside the input node is not counted). Scale a
  load display to that.
* **`Interface.speed_bps`** (10): bits per second, 0 when the dataplane
  reports none (a link that is down, a virtual one) - see 0.149.3.
* **`Event`** 4-5: `revision` and `comment`. The revision is read as the
  subscriber's own account, so it equals that account's
  `CommitResponse.revision` and `GetRunning` revision; it is empty when another
  commit landed during the read. A read-only account sees a different id for
  the same configuration.
* **`TelemetryService.GetHistory`**: a stream of `HistorySample`, one a
  minute, the last 24 hours (interfaces capped at 256). Kept in the host's
  `/run`: it survives upgrades and the container being recreated, **not a
  reboot**.
* **`RouteService.ListRoutes`**: paged from one snapshot; filters vrf,
  family, prefix (and what is inside it), protocol, selected. A snapshot
  nobody pages for 10 minutes is dropped (its token then answers
  `FAILED_PRECONDITION`: start again); four snapshots per routes process at
  most; a page waits up to 60 s for the snapshot, then `UNAVAILABLE`.
  Measured: 200,001 routes in 5000-route pages, first page 1.0 s, all 12.4 s.
  `GetRouteSummary` gives the counts.
* **`SessionService.WhoAmI`**: `account` (the certificate's CN), `role`,
  `can_configure`, `can_configure_cgnat`.
* **Health:** `SERVING` for `""` and each service; `NOT_SERVING` for
  `OperationalService` and `TelemetryService` while the dataplane's
  statistics segment does not answer. Needs a CA-signed client certificate,
  not one naming a box account.
* **Fixed:** `Event.account` was always empty, and an expired `commit
  confirmed` sent no rolled-back event.
