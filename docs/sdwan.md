# Prisma Routing - SD-WAN (headquarters and branches)

## TL;DR

Built: every sub-issue delivered by 0.156.16, and the medium carrying it all
from 0.157.0 ([#635](https://github.com/andrediashexa/hexarouting/issues/635)).
The plan, built one sub-issue at a time
([#624](https://github.com/andrediashexa/hexarouting/issues/624), asked for on
2026-11-30): the tunnel as an interface - GRE and IPIP, its underlay table
and its pair into Linux - shipped in 0.156.10
([#626](https://github.com/andrediashexa/hexarouting/issues/626),
docs/routing.md *Tunnels*), **WireGuard** as its third mode in 0.156.11
([#627](https://github.com/andrediashexa/hexarouting/issues/627)), with the
crypto engines in the dataplane image, and **IPsec IKEv2** as its fourth in
0.156.12 ([#628](https://github.com/andrediashexa/hexarouting/issues/628)):
strongSwan negotiates in a container of its own and a daemon of this
product mirrors its SAs into the dataplane, chosen over VPP's own adapter by
the table in section 2.1. **eBGP over the tunnels with two hubs** followed in
0.156.13 ([#629](https://github.com/andrediashexa/hexarouting/issues/629)):
a hub accepts its branches from a `bgp listen range`, and section 5.1 is the
worked design - BFD moved traffic off a cut tunnel or a dead hub in under a
second - with the policy that keeps overlay and underlay apart. A branch's
WANs take their addresses by DHCP, ranked by a distance, and its tunnels
follow an address that changes (0.156.14,
[#631](https://github.com/andrediashexa/hexarouting/issues/631), section
2.3); a PPPoE client, measured and refused there, was built on a second
measurement - the session carried in the dataplane, pppd dialling through
the PPPoE guard ([#643](https://github.com/andrediashexa/hexarouting/issues/643),
section 2.5). **Path
selection by measured quality** followed in 0.156.16
([#630](https://github.com/andrediashexa/hexarouting/issues/630), section 6):
STAMP between Prisma boxes and ICMP toward third parties, a path past its
thresholds for the hold time demoted by local preference, AS-path prepend
and the graceful-shutdown community, through FRR route-maps the box makes.
**Steering by prefix and DSCP** followed in 0.157.4
([#642](https://github.com/andrediashexa/hexarouting/issues/642), sections
2.4 and 6.2): a LAN's traffic sent over a named tunnel by its destination,
its DSCP or both, through the classifier and policy tables, back to the
routing table when the tunnel is down, demoted or its BFD session is.
Prisma Routing will connect a company's headquarters and branches
with **route-based IPsec IKEv2** (any vendor) and **WireGuard**, run **eBGP**
inside the tunnels with BFD, and move traffic off a link whose measured loss,
latency or jitter breaks a threshold. Each box is configured on its own; there
is no central controller. The measurements this rests on are in section 2.1
([#625](https://github.com/andrediashexa/hexarouting/issues/625)): without
the `vpp-crypto-engines` package nothing encrypted forwards at all, and with
it one core carried 8.2-9.6 Gbit/s of 1400-byte packets through ESP
AES-256-GCM and 5.2-5.5 through WireGuard; eBGP and BFD come up over every
tunnel type through `linux_cp`; VPP's own IKE loses the tunnel whenever the
peer rekeys an SA that VPP initiated, so strongSwan is recommended for IKE;
and the CGNAT translates overlay traffic unless its bypass list exempts it.

The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** in this document
are to be interpreted as described in
[RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | Encrypted overlays between sites over two or more WAN links, dynamic routing inside them, and path selection by link quality. |
| **Why** | Headquarters-to-branch interconnection is a corporate need the box cannot serve: the VTY has no tunnel of any kind. |
| **Who** | Whoever runs the company's network. An ISP MAY run it, and the design does not require one. |
| **Where** | `prismash`, the dataplane image, the control-plane container, SNMP, the API, `docs/` and the wiki. |
| **When** | In the order of section 9. The slot against the rest of [roadmap.md](roadmap.md) is the maintainer's. |
| **How** | Section 3 onwards. |
| **How much** | Seven sub-issues. No hour estimate: the first one decides the size of two others. |

## 1. Decisions taken

Answered by the maintainer on 2026-11-30.

| Question | Answer | What it forces |
|---|---|---|
| Use case | Generic corporate headquarters/branch | One organisation per deployment. VRFs segment it; multi-tenancy is not a requirement |
| Peers | Prisma and third-party | IPsec IKEv2 is mandatory, and the routing protocol is one everybody speaks |
| Management | Per box, VTY and the existing API | No orchestrator, no zero-touch. Keys are exchanged by the operator |
| Path selection | By link quality | An active prober, not only failure detection |

## 2. What exists today, measured

Taken on 2026-11-30 at 0.156.6.

| Finding | How it was taken |
|---|---|
| The shipped dataplane has the `wireguard`, `ikev2`, `gre`, `linux_cp`, `linux_nl`, `dhcp`, `abf`, `acl`, `mss_clamp` and `ping` plugins | plugin directory of the `prisma-vpp:0.156.6` image |
| It has **no `vpp_crypto_engines` directory**; the packages installed are `vpp`, `vpp-plugin-core`, `vpp-plugin-dpdk` and `libvppinfra` | same image |
| A VPP 26.06 instance without that package lists one engine, `sw_scheduler` (asynchronous); the synchronous columns of the handlers listed were empty | `show crypto engines`, `show crypto handlers` in the development image |
| `vpp-crypto-engines=26.06-release` installs (12827 KiB) and adds `native`, `ipsecmb` and `openssl` | installed in a throwaway container, engines listed again |
| IPIP, GRE and WireGuard interfaces pair with Linux **in `tun` mode**; without that word the pairing fails with error -73 | `linux_cp` in the development image |
| The VTY has no tunnel, no DHCP client on a dataplane interface, no PPPoE client and no BGP listen range | search of `src/prismash` |
| It already has VRFs, BGP with peer groups, OSPF, IS-IS and BFD | `docs/routing.md` |

### 2.1 Measured for #625, on 2026-12-01

[#625](https://github.com/andrediashexa/hexarouting/issues/625) measured
what the plan could not be designed without, with no product change. Every
figure below comes from a script under `lab/` that anybody can run again
(`sh tools/lab.sh <name>`); none of them is in the release suite, because
each is a measurement and not a pass or fail. Conditions common to all of
them: VPP 26.06-release and FRR 10.7.1 from the `prisma-routing-dev:26.06`
image, in a container on the shared build host (Xeon E5-2680 v4, 16 vCPUs:
AES-NI and AVX2, no VAES, no AVX-512), each "box" one VPP in its own network
namespace with its main thread pinned to one core and no workers.
`vpp-crypto-engines=26.06-release` was installed **in the lab container
only**; nothing here changed an image.

| Lab | Asks |
|---|---|
| `lab/sdwan-engines.sh` | Do WireGuard and ESP forward without the engines package; Gbit/s and clocks per packet per engine |
| `lab/sdwan-ike.sh` | VPP's `ikev2` plugin against strongSwan 5.9.8: PSK, certificates, proposals, rekey, DPD, NAT-T, a peer whose address changes |
| `lab/sdwan-chr.sh` | The same against MikroTik RouterOS 7.25.2 (CHR), and WireGuard against it |
| `lab/sdwan-routing.sh` | BGP, BFD and OSPF over WireGuard, IPIP, GRE and IPsec-protected IPIP through `linux_cp`, underlay in the main table and in a VRF |
| `lab/sdwan-cgnat.sh` | A tunnel on a box whose WAN is also the CGNAT's outside |

#### Encryption engines (`lab/sdwan-engines.sh`)

Two boxes joined by `memif`, VPP's packet generator on box a sending UDP to
a prefix routed into the tunnel, box b routing the decrypted packets to a
drop. One main thread per box, pinned to cores 2 and 4. The rate is the
packets box b's tunnel interface received over 10 s (after 2 s of warm-up)
times the inner IP packet size; "enc" and "dec" are VPP's own clocks per
packet for the encrypting node on box a (`wg4-output-tun`,
`esp4-encrypt-tun`) and the decrypting one on box b (`wg4-input`,
`esp4-decrypt-tun`). Two runs, the second on a quieter host (load average
2.3-3.2 in the first, 0.9-2.0 in the second); each cell gives both.

**Without the package nothing forwards.** With only `sw_scheduler`, every
tunnel failed the ping that precedes the measurement, synchronous and
asynchronous (`set wireguard async mode on`, `set ipsec async mode on`)
alike:

| Tunnel | Synchronous | Asynchronous |
|---|---|---|
| WireGuard | 0/5; "Keypair error" in `wg4-output-tun`: the handshake never completes | the same |
| ESP, AES-256-GCM, on IPIP | 0/5; "crypto engine error (packet dropped)" in `esp4-encrypt-tun` | 0/5; "engine-err" in `crypto-deq` |
| ESP, AES-256-CBC + HMAC-SHA-256-128 | the same as GCM | the same as GCM |

`sw_scheduler` hands work to the synchronous engines; with none installed it
has nothing to hand it to. **The release that ships a tunnel MUST ship
`vpp-crypto-engines`** (12827 KiB installed).

With `vpp-crypto-engines=26.06-release`, each engine that offers the cipher
(`native` has neither ChaCha20-Poly1305 nor HMAC):

| Tunnel, cipher | Engine | 64 B: Mpps (Gbit/s) | 64 B: enc / dec clocks | 1400 B: Mpps (Gbit/s) | 1400 B: enc / dec clocks |
|---|---|---|---|---|---|
| WireGuard, ChaCha20-Poly1305 | ipsecmb | 1.68-1.97 (0.86-1.01) | 901-912 / 1030 | 0.46-0.49 (5.2-5.5) | 3670-3690 / 3870-3950 |
| WireGuard, ChaCha20-Poly1305 | openssl | 1.70-1.96 (0.87-1.00) | 900-906 / 1000-1010 | 0.46-0.48 (5.2-5.4) | 3680-3700 / 3880-3920 |
| ESP, AES-256-GCM | native | 2.76-2.97 (1.41-1.52) | 344-349 / 371-378 | 0.74-0.77 (8.3-8.6) | 1770-1810 / 1890-1960 |
| ESP, AES-256-GCM | ipsecmb | 2.78-3.40 (1.42-1.74) | 337-340 / 374-376 | 0.73-0.85 (8.2-9.6) | 1730-1780 / 1810-1930 |
| ESP, AES-256-GCM | openssl | 2.77-3.55 (1.42-1.82) | 336-342 / 371-375 | 0.73-0.82 (8.2-9.2) | 1760-1820 / 1860 |
| ESP, AES-256-CBC + HMAC-SHA-256 | ipsecmb | 1.69-1.77 (0.87-0.91) | 890-931 / 931-971 | 0.37-0.38 (4.1-4.2) | 4930-4970 / 5260 |
| ESP, AES-256-CBC + HMAC-SHA-256 | openssl | 0.61-0.66 (0.31-0.34) | 3290-3380 / 3010-3060 | 0.11-0.12 (1.3) | 19100-19900 / 12800-13700 |

What the figures are and are not:

* **The clocks are the stable figure**: most moved by under 3 % between the
  two runs and none by more than 7 %, while the rates moved by up to 28 % at
  the same clocks - the frequency a shared host gives a core, which this lab
  does not control.
* **What limits the rate is box a's one core**, which runs the packet
  generator, the lookup and the encryption: the lab also sums every node's
  clocks on box a, and that sum times the rate came to 2.4-2.9 GHz - one
  core, busy - on every row but one. The exception, openssl CBC at 1400 B,
  summed to more than a core can have and is not used. It is a per-core figure on
  this CPU, through memif, and says nothing about a NIC.
* **On this CPU the three engines tie for AES-GCM**: their clocks differ by
  less than each one's own spread between the two runs. On a CPU with VAES or
  AVX-512 they may not; that is not measured.
* **For AES-CBC with HMAC-SHA-256, openssl's encrypting node costs 3.6
  times what ipsecmb's does at 64 B and 3.9 times at 1400 B.** WireGuard costs about 2.6 times
  ESP AES-GCM per packet at 64 B and 2 times at 1400 B.
* VPP's own default choice, as listed before any change (`native` for
  AES-GCM, `ipsecmb` for ChaCha20-Poly1305 and for AES-CBC with SHA-2), is
  the cheapest or tied on every row. **Recommendation: ship the whole
  package and keep the default handlers; offer AES-256-GCM as the first IPsec
  proposal.**
* Measured on the way: `set crypto handler all <engine>` changed nothing and
  said nothing, `... all openssl simple` answered "failed to set crypto
  engine!", and a handler moved once was not moved again; naming the cipher
  on a freshly started box, `simple` and then `chained`, did. Each row reads
  the handlers back.

#### Routing over tunnels (`lab/sdwan-routing.sh`)

Two boxes, FRR on each (eBGP between the tunnel addresses with BFD, OSPF
point-to-point with BFD on the tunnel), every tunnel paired to Linux with
`lcp create <tunnel> host-if tun0 tun`. BGP carries one loopback's prefix and
OSPF another's, and "traffic" is a ping between the loopbacks **sent by VPP**,
so a route that FRR has and the dataplane does not counts as a failure.

| Tunnel | BGP | BFD | OSPF | Routes in VPP's FIB (via `linux_nl`) | Traffic over BGP / OSPF routes |
|---|---|---|---|---|---|
| WireGuard | Established | up | **no neighbour** | BGP's after 2 s; OSPF's never | 5/5 / 0/5 |
| WireGuard, OSPF `point-to-multipoint non-broadcast` with a `neighbor` | Established | up | Full | 2 s / 6 s | 5/5 / 5/5 |
| IPIP | Established | up | Full | 2 s / 6 s | 5/5 / 5/5 |
| GRE | Established | up | Full | 2 s / 6 s | 5/5 / 5/5 |
| IPIP protected by ESP (static SAs, AES-256-GCM) | Established | up | Full | 2 s / 6 s | 5/5 / 5/5 |

* **OSPF's multicast hellos do not cross VPP's WireGuard**: a WireGuard peer
  is chosen by allowed-ips, 224.0.0.5 belongs to none, and the hellos were
  counted by `null-node` as blackholed. Unicast hellos to a configured
  neighbour form the adjacency. That is one more reason for eBGP, which
  section 5 already chose.
* **VPP's WireGuard needs a route "via the peer"**: the `/30` an address on
  `wg0` installs sends to a glean that a point-to-point interface does not
  have, and pings across it were blackholed. The labs add
  `ip route add <peer>/32 via <peer> wg0`; routes FRR learns arrive "via the
  peer" through `linux_nl` and work.
* **Address after pairing**: an address configured in VPP before
  `lcp create` never reached the Linux side (only `fe80::` did), one added
  after it did.
* The IPsec row used static SAs, so it says nothing about IKE; the IKE
  results are below.

#### Underlay in a VRF (`lab/sdwan-routing.sh`)

The WAN interface in table 10 and the tunnel and the overlay in table 0, the
rest as above.

| Tunnel | How the outer table is given | Result |
|---|---|---|
| IPIP | `create ipip tunnel ... outer-table-id 10` | **Works**: BGP, BFD, OSPF and traffic as in table 0 |
| GRE | `create gre tunnel ... outer-table-id 10` | **Works**, the same |
| IPIP protected by ESP | `outer-table-id 10` on the IPIP | **Works**, the same |
| WireGuard | VPP 26.06's `wireguard create` has no table option | **Does not work**: the tunnel pinged 0/5 and BGP stayed in Connect. A WireGuard underlay in a VRF needs code in VPP, or the WAN in the main table |

#### The CGNAT on the same WAN (`lab/sdwan-cgnat.sh`)

One box with the CGNAT (pool inside 100.64.0.0/22, outside 198.18.0.0/28,
`in2out` on the subscriber side and `out2in` on the WAN) and a tunnel to a
second box over that WAN; the second box routes 100.64.0.0/22 back through
the tunnel. The same for WireGuard, GRE and ESP-protected IPIP, with a
deterministic pool and with a BPA pool: **every one of the twelve rows gave
the same answer**.

| Question | Result |
|---|---|
| The tunnel's own outer packets, arriving on the WAN where `out2in` runs | **Unaffected**: 5/5 across the tunnel. `bpa-out2in` counts them as "destination outside public pools" and passes them on |
| A subscriber reaching the internet over the WAN (the control) | Translated, a session created |
| A subscriber reaching the far LAN **through the tunnel** | **Translated**: the far LAN saw the pool address (198.18.0.10 deterministic, 198.18.0.0 BPA), not 100.64.0.10. 2 of 3 pings were answered, and only because the far end routes the pool back over the WAN |
| The far LAN reaching the subscriber through the tunnel | **Fails**, 0/3. The reply crosses `in2out` like the row above; that it is translated there is inferred, not traced |
| The same with `bpa bypass <pool> destination 10.2.0.0/24` | **Correct** both ways (3/3 and 3/3), the far LAN sees 100.64.0.10 |
| A pool whose outside is the WAN address itself | **Refused** by the plugin: "public address 192.0.2.1 is configured on host-a-u" |

So a box that is both CGNAT and SD-WAN branch MUST exempt the overlay
prefixes from translation, and the bypass list the plugin already has does
it. The tunnel's endpoint needs nothing. IKE's UDP 500/4500 arriving on a
WAN with `out2in` was not measured; it is the same "to the box, not to a
pool" path the WireGuard and ESP rows took.

#### IKE: VPP's `ikev2` plugin against strongSwan and RouterOS

VPP route-based (an IPIP interface protected through the IKE profile's
`tunnel`), the peer as each one is usually set up: strongSwan 5.9.8
(Debian 12) on an XFRM interface with 0.0.0.0/0 selectors, RouterOS 7.25.2
(MikroTik's CHR image from download.mikrotik.com, SHA-256 checked, under
qemu/KVM, unlicensed and so capped at 1 Mbit/s per interface) policy-based
with 10.20.0.0/24 <-> 10.1.0.0/24. "Yes" means pings crossed the tunnel in
both directions; an SA both ends call established that carries nothing is a
"no".

| Row | strongSwan 5.9.8 | RouterOS 7.25.2 | IOS-XE | FortiOS |
|---|---|---|---|---|
| PSK, VPP initiates | yes | yes | not tested - needs equipment | not tested - needs equipment |
| PSK, the peer initiates | yes | yes | not tested - needs equipment | not tested - needs equipment |
| Certificates (RSA, a lab CA), VPP initiates | **no** with strongSwan's default RFC 7427 signatures (VPP: "authentication failed, no matching profile found!"; the peer's SA up, no traffic); **yes** with `signature_authentication = no` | yes | not tested - needs equipment | not tested - needs equipment |
| Certificates, the peer initiates | yes | yes | not tested - needs equipment | not tested - needs equipment |
| DH group 14, 15 (MODP 2048, 3072) | yes | yes (14) | not tested - needs equipment | not tested - needs equipment |
| DH group 19, 20 (ECP 256, 384) | **no**, either side initiating: "integrity check failed" on the first encrypted message | not tried | not tested - needs equipment | not tested - needs equipment |
| CHILD SA rekeyed by the peer, VPP the IKE initiator | **no**: VPP never answers the peer's CREATE_CHILD_SA; the peer gives up after 3 retransmits and deletes the IKE SA. 39 % of 60 s of pings lost. In a separate 80 s debugging run, VPP's liveness brought the SA back 85 s after the peer had deleted it | **no**, the same: RouterOS logged "IPsec-SA expired before finishing rekey" and killed the IKE SA; 174 and 177 of 240 pings lost in two runs (73-74 %), nothing back within the 240 s | not tested - needs equipment | not tested - needs equipment |
| CHILD SA rekeyed by the peer, VPP the responder | yes, 0 of 600 pings lost over 4 rekeys | yes: the CHILD SA (1 min) and the IKE SA (3 min) rekeyed, the SPIs changed, 0 of 240 pings lost | not tested - needs equipment | not tested - needs equipment |
| IKE SA rekeyed by the peer, VPP the IKE initiator | **no**, the same: "rekeying IKE_SA failed, peer not responding" | see the row above | not tested - needs equipment | not tested - needs equipment |
| IKE SA rekeyed by the peer, VPP the responder | yes, 0 of 600 lost | see the row above | not tested - needs equipment | not tested - needs equipment |
| CHILD SA rekeyed by VPP (`sa-lifetime 20 2 5 0`) | **no**: the CREATE_CHILD_SA succeeds, but VPP never deletes the old CHILD SA and drops its own copy of it; the peer goes on sending on the first SPI (620 packets on it, 0 on the new ones) and 50 % of the pings are lost. Later "received message ID 9, expected 8": two requests in flight | not tried | not tested - needs equipment | not tested - needs equipment |
| The peer's DPD, answered by VPP | yes (every 5 s, 25 s) | yes (every 8 s, 40 s) | not tested - needs equipment | not tested - needs equipment |
| The peer notices a dead VPP | yes, ~29 s with DPD 5 s | not tried | not tested - needs equipment | not tested - needs equipment |
| VPP's liveness (`ikev2 set liveness 5 2`) notices a dead peer, and re-initiates when the path returns | yes: SA removed after ~9 s, back 1 s after the path returned | not tried | not tested - needs equipment | not tested - needs equipment |
| NAT-T, VPP behind a masquerading NAT | yes, UDP 4500; the mapping survived 50 s idle under a 20 s UDP timeout | yes | not tested - needs equipment | not tested - needs equipment |
| A peer whose address changes, VPP responding | profile bound to `ipip0`: **no** traffic from the new address (ipip0's destination is fixed); no tunnel in the profile: **yes**, the plugin makes its own IPIP per SA, which nothing routes to until something does | not tried | not tested - needs equipment | not tested - needs equipment |
| WireGuard (not IKE), VPP and the peer | not tried (strongSwan is IPsec only) | yes, both ways; behind a NAT too, and with VPP's keepalive at 10 s the mapping held through 40 s idle | not tested - needs equipment | not tested - needs equipment |

Also measured on the way, and each one is a requirement on whatever is built:

* VPP has **no PRF setting** and proposes PRF_HMAC_SHA2_256 every time, and
  offers **no Curve25519** (`ike-dh curve25519` is a parse error).
* VPP sends **no CERT payload** and is given the peer's own certificate
  file, not a CA: the peers here authenticated VPP only because they had its
  certificate loaded beforehand. As initiator it accepted the peer's RSA
  signature only when strongSwan signed with auth method 1 (RSA PKCS#1 v1.5,
  which RFC 7296 defines over SHA-1, the hash section 4 refuses) and refused
  strongSwan's default RFC 7427 signatures. Which method VPP signs with was
  not read off the wire.
* VPP sends a liveness INFORMATIONAL every 30 s by default, which both peers
  answered.
* With no tunnel in the profile and an `ipip0` of the same endpoints present,
  the plugin's own tunnel fails: "installing ipip tunnel failed!".

**The adapter that the plan said was not found exists**: VPP's source tree
carries `extras/strongswan/vpp_sswan`, a strongSwan "kernel-vpp" plugin that
installs strongSwan's SAs, policies and routes into VPP through its API,
with IKE itself reaching strongSwan through `linux_cp`. It is packaged
neither by fd.io's repository nor by Debian 12 (`apt-cache search`), it is
compiled against strongSwan's source, and its README says only strongSwan
5.9.5 and 5.9.6 were tested. It was **not built or run here**; whether it can
drive a route-based tunnel rather than VPP's policy database is the first
thing to measure.

### 2.2 Measured for #628, on 2026-12-01: strongSwan driving the dataplane

#625 recommended strongSwan for IKE and named VPP's adapter,
`extras/strongswan/vpp_sswan`, as the first thing to measure. `lab/sdwan-sswan.sh`
measures it beside the alternative the issue named - this product's own glue
- with the same peer, the same rows and the same conditions as section 2.1:
VPP 26.06-release with `vpp-crypto-engines`, strongSwan 5.9.8 (Debian 12) on
both ends, the box's end route-based on VPP's IPsec interface (`ipsec itf`,
renamed `tun0`, whose tunnel-mode SAs carry the outer addresses), the peer
on an XFRM interface; 0.0.0.0/0 selectors both sides; IKE reaching charon
through `linux_cp` (VPP punts UDP 500 as an unknown port, and the SPI-0
packets of 4500 by the punt reason `ipsec4-spi-o-udp-0`, which linux_cp
registers for). "Yes" means pings crossed both ways.

| Candidate | What installs the SAs | What binds them to the tunnel |
|---|---|---|
| **adapter** | `vpp_sswan` (strongSwan's kernel interface replaced by VPP's API), built from VPP 26.06's tree against Debian 12's strongSwan 5.9.8 source | nothing in it: the adapter installs an SPD on the WAN and knows no tunnel interface. The lab binds with `lab/sdwan_sswan_bind.py`, the same rule as the glue, polling every 0.5 s |
| **glue** | strongSwan's own `kernel-netlink`: the SAs go into Linux's XFRM table, where nothing uses them (no policy, `policies = no`) | `src/ike/ikesync.py`: reads the XFRM table (a dump on every XFRM event), puts each SA into VPP (`ipsec_sad_entry_add_v2`) and protects the interface of its `if_id` (`ipsec_tunnel_protect_update`) |

| Row | adapter | glue |
|---|---|---|
| Built and loaded as shipped | **no**: `vac_create()` calls `clib_mem_init_thread_safe()`, which 26.06's libvppinfra no longer exports; the plugin links with it undefined. Patched to `clib_mem_init()` for the rows below | n/a (Debian's packages) |
| PSK, either end initiating | yes | yes |
| Certificates (RSA, a lab CA, strongSwan's default RFC 7427 signatures), either end initiating | yes | yes |
| Proposals: AES-256-GCM with ECP-384, ECP-256, Curve25519; AES-256-CBC with SHA-256, SHA-384, SHA-512 and MODP-2048, ECP-384, ECP-521/MODP-4096 PFS; AES-128-GCM with MODP-3072 | yes, all seven | yes, all seven |
| CHILD SA rekeyed every 15 s by the peer / by the box, 60 s of 0.1 s pings | 2 % / 3 % lost (the 0.5 s binder) | **1 % / 1 %** lost (bound on the XFRM event) |
| CHILD rekeyed by the peer, the box responder; IKE SA rekeyed by either | 2 %; 0 %; 0 % | 0 %; 0 %; 0 % |
| The peer's DPD (5 s) answered for 30 s | yes | yes |
| The box's DPD: path cut, then back | dead after 24 s, traffic 1 s after the path returned | dead after 23 s, traffic 3 s after |
| The peer restarted (charon killed, SAs flushed), the box initiator / responder | back after 4 s / 2 s | back after 3 s / 0 s |
| NAT-T, the box behind a NAT whose UDP timeout is 20 s, idle 50 s | yes, **with charon's keepalive at 10 s**; with its default 20 s both candidates lost the mapping (0/5) | yes, the same |
| The peer behind NAT, the box the hub (no destination) | **no**, 0/5: `add_sa` sends every UDP-encapsulated SA to port 4500, not the NAT's port (40384) | yes |
| The peer's NAT mapping moves to another port | **no**: charon follows (`remote endpoint changed`), the adapter answers "update sa not supported" and the SA keeps the old port | yes: the SA updated in place (`ipsec_sad_entry_update`) |
| A peer whose address changes, the box responding | yes | yes |

Measured on the way, and each one is in the product:

* **MOBIKE off.** charon updates a peer's address from its IKE messages
  only without MOBIKE (`task_manager_v2.c`, "only do implicit updates without
  MOBIKE"); with MOBIKE the trigger is the kernel's `XFRM_MSG_MAPPING`, sent
  when ESP arrives from a new port - and here ESP never reaches the kernel.
  Measured: with MOBIKE on, the hub answered the peer's DPD at its new port
  and kept sending ESP to the old one, 0/5 both ways.
* **A NAT keepalive of 10 s**, not charon's 20 s (the row above).
* **The XFRM table needs no policy and sees no packet.** Its byte counters
  stay at zero, so charon cannot tell idle from busy and sends a DPD every
  interval regardless; harmless, and the counters the screens show are the
  dataplane's.
* The adapter is unpackaged, compiled against strongSwan's private headers
  (`config.h` and libcharon's), tested upstream with 5.9.5 and 5.9.6 only,
  and still needs a binder of its own to protect an interface.

**Chosen: the glue** - Debian's strongSwan unmodified, and one daemon of
this product (`src/ike/ikesync.py` and its vici client, 1,330 lines, held
by 510 lines of tests) that reads
the kernel's record and writes VPP's. The adapter fails the two rows a hub
lives on (a branch behind NAT, a NAT mapping that moves) for two causes in
its code, each a fork of VPP's tree to fix, and was not loadable as shipped.

#### The product against other implementations (0.156.12)

#625's table above, repeated for what ships: the VTY's `tunnel mode ipsec`,
strongSwan in the `prisma-ike` container's configuration and
`prisma-ike-sync`, against strongSwan 5.9.8 (`lab/ipsec.sh`, a peer on an
XFRM interface behind a NAT; and `lab/sdwan-sswan.sh`'s glue rows) and
against RouterOS 7.25.2 (`lab/ipsec-chr.sh`, MikroTik's CHR image from
download.mikrotik.com, SHA-256 checked, unlicensed: 1 Mbit/s), RouterOS
policy-based with 10.20.0.0/24 <-> 10.1.0.0/24 as it is usually set up.

| Row | strongSwan 5.9.8 | RouterOS 7.25.2 | IOS-XE 17.3.8a | FortiOS 7.2.4 |
|---|---|---|---|---|
| PSK, the box initiates | yes | **with the default selectors (everything) no**: RouterOS "no policy found/generated", TS_UNACCEPTABLE to charon; **yes** with `local-selector 10.1.0.0/24`, `remote-selector 10.20.0.0/24` | yes: a VTI (`tunnel mode ipsec ipv4`), selectors any; IKE AES-256-GCM, PRF SHA-384, ECP-384; ESP AES-256-GCM | no: unlicensed, see below |
| PSK, the peer initiates, the box with no destination | yes | yes (charon narrows to RouterOS's selectors) | yes: the CSR initiates and the box answers; after the CSR cleared its SA, back in 37.5 s, when the CSR initiated again (IOS-XE's own delay: the box has no address to start it from) | no: unlicensed, see below |
| Certificates (RSA, a lab CA), either end initiating | yes | yes | yes, either end: RSA signatures both ways, FQDN identities (`local-id`, `remote-id`), the CSR's key and certificate imported as PEM | no: unlicensed, see below |
| ESP AES-256-GCM | yes, agreed first | **no**: RouterOS answered "no policy found/generated" to `aes-256-gcm` (with `auth-algorithms` sha256 and null); AES-256-CBC with SHA-256 is agreed instead | yes, agreed first | no: unlicensed, see below |
| CHILD SA rekeyed by the peer | yes: every 20 s, 597/600 pings | yes: CHILD 1 min, IKE 3 min, 240/240 | yes: the CSR's CHILD lifetime 120 s, the box's 3600 s: 3997/4000 at 10/s over 400 s, at most one packet per rekey | no: unlicensed, see below |
| CHILD SA rekeyed by the box | yes: every 30 s, 600/600 (box to box) | yes: every 60 s, 240/240 | yes after 0.157.9: every 120 s, 3597/3600, one packet per rekey. 0.157.8 lost 326 in one gap after an IKE collision (#650) | no: unlicensed, see below |
| The peer's DPD answered | yes (5 s, 30 s) | yes (8 s, 40 s) | yes: `dpd 10 3 periodic`, the IKE SA kept | no: unlicensed, see below |
| The box's DPD: path cut 60 s, then back | yes: dead in 21 s, back 3 s after | yes: dead in 18 s, back 2 s after | yes: BFD down 11 s after the cut, the IKE SA gone within 41 s; back 6 s after the path returned | no: unlicensed, see below |
| The peer restarted | yes, 0 s | yes (7.24.5 on EVE-NG): 6.4 s without traffic across its reboot | yes: back as soon as the CSR's IPsec was up - 189 s without traffic, all of it the CSR's reload | no: unlicensed, see below |
| NAT-T, the box behind NAT | yes (keepalive 10 s held a 20 s NAT through 50 s idle) | yes | yes: the box initiates through a source NAT, UDP 4500, the CSR saw "NAT-T is detected outside"; 300/300 | no: unlicensed, see below |
| The peer behind NAT: its port, then its address, changes | yes: 12 s, 45 s | yes after 0.158.2 (7.24.5 on EVE-NG): port 2.8 s, address 5.1 and 9.6 s; before it, the address change was never recovered (#655) | yes: port 6.6 s, address 1.9 and 11.3 s after 0.158.2, at the CSR's next NAT keepalive (10 s) | no: unlicensed, see below |
| The peer deletes its IKE SA, the box with a destination | not tried | not tried | yes after 0.158.1: 3.1 s (PSK), 5.0 s (certificates); 34.3 s before, back only when the CSR initiated - the box's restart was refused as INVALID_SYNTAX (#654) | no: unlicensed, see below |
| Prisma to Prisma | PSK and GRE over IPsec, both ends initiating (two IKE SAs kept), rekeys, an IKE daemon restarted, save and load: yes. On EVE-NG, both initiating at boot: two IKE SAs and two CHILD lineages per tunnel; CHILD lifetime 120 s, 3598/3600 across two tunnels - the duplicate costs nothing at a rekey | - | - | - |

IOS-XE is a Cisco CSR1000v (17.3.8a) on EVE-NG, on a direct link to a hub
on 0.157.9: a VTI with eBGP and BFD inside, both ends initiating, the CHILD
lifetime 120 s on the hub, pings at 10/s from the hub's loopback to the
CSR's LAN. The rows it had not tried were measured on 2026-12-10 and 11
([#652](https://github.com/andrediashexa/hexarouting/issues/652)) in a
second EVE-NG lab, on its 101-R640 satellite: a box installed from the
0.158.0 medium and upgraded through 0.158.1 and 0.158.2 by their artifacts,
the CSR, and a RouterOS 7.24.5 between them as the internet - its source
NAT, the path cut by disabling its port - with a second RouterOS 7.24.5 as a
policy-based peer for the RouterOS rows it had not tried; pings at 10/s
from the box's loopback. Two defects of the box were found there and fixed:
a tunnel the box started again was IKE-only, which IOS-XE refuses (#654,
0.158.1), and a peer back from another address was given a new outbound SA
whose sequence the peer's anti-replay dropped (#655, 0.158.2). On the CSR,
an IPsec profile's `set ikev2-profile` changed on a tunnel that is up takes
effect only once `tunnel protection` is applied again: until then it
refused every CHILD SA (NO_PROPOSAL_CHOSEN). Seen once and not since: after
the CSR's first reload, an IKE SA it held with a 300 s lifetime was deleted
at 300 s and the tunnel was down 35 s - not reproduced in a second reload,
three collisions and two path cuts. The same box dialled a PPPoE WAN against
RouterOS's PPPoE server at its commit and again at boot, as installed from
the medium (#644). FortiOS is a FortiGate-VM 7.2.4 on the same EVE-NG
without a licence: its IKE offers DES only, which the box refuses, and
nothing further can be measured on it.

### 2.3 Measured for #631, on 2026-12-01: a branch's WAN links

[#631](https://github.com/andrediashexa/hexarouting/issues/631) asked for
the addressing a branch's links come with: an address, a default route and
resolvers by DHCP, two WANs ranked against each other, a tunnel that follows
an address that changes - and a PPPoE client designed or refused with the
measurement. Same conditions as section 2.1; `lab/branch-wan.sh` (in the
suite) and `lab/wan-pppoe-study.sh` (a measurement, not in it). What
shipped is docs/routing.md, *A branch's WAN*.

#### DHCP: the dataplane's client, the route through FRR

| Candidate | Measured | Verdict |
|---|---|---|
| VPP's `dhcp` client on the dataplane interface (`dhcp_client_config`) | took a lease from dnsmasq in 4.4-4.6 s, put the address on the interface, and lcp-sync put it on the Linux end; on a lease refused at renewal (NAK) it dropped the address, asked again and took the new one, 3.1 s without an address, Linux following; a lease left to expire was taken away at its end (107-113 s for two-minute leases) | **taken**, for the address |
| Its own default route | installed straight into the FIB as source DHCP, nothing in Linux or FRR; two leases were two equal paths (`pref=0` each), no way to prefer one | **not used to rank**: it stands behind FRR's routes |
| A static route per lease handed to FRR, at the interface's distance, tagged | zebra chose by distance (`[10/0]` selected, `[20/0]` standing by); linux_nl brought the winner in as source `lcp-rt-dynamic`, which outranks DHCP (0x11 against 0xb0 in `fib_source.h` and `lcp_router.c`): that path forwarded, the DHCP paths stood behind it; a lease lost took its connected prefix and the route through it went inactive in the same instant | **taken**, for the route |
| dhclient or dhcpcd on the Linux end of the pair | not run, read in VPP 26.06's source: the OFFER arrives at the dataplane, whose interface has no address yet and so no ip4 path (`ip4-not-enabled`); the only node that takes UDP port 68 before that is `ip4-dhcp-client-detect`, enabled for VPP's own client, which hands it to that client - nothing hands it to Linux | not taken: a dataplane change to make work, for what the dataplane's client already does |

A tunnel follows its source's address by being made again from it (GRE,
IPIP and WireGuard have no update message; IPsec's strongSwan configuration
is rewritten). From the moment the branch's dataplane held its new address,
across a hub reached through a third network:

| Tunnel | Traffic again | What the hub needed |
|---|---|---|
| GRE | 3.5-5.0 s | its `tunnel destination` changed (done 1.2 s after): the far end keys a GRE tunnel by both ends and is told nothing |
| IPIP | 3.5-5.0 s | the same |
| WireGuard | 5.0 s | nothing: the hub learns the endpoint from the branch's next handshake (`wg_peer_update_endpoint` on an initiation) |
| IPsec | 9.5-11.0 s | nothing, with no destination at the hub: the branch's IKE daemon ends the old IKE SA when its configuration changes and initiates from the new address |

The branch's own re-point (the GRE tunnel's source in the dataplane) came
1.4-2.0 s after the change: the watcher reads the leases every second and the
follow is a process of its own. So the modes for a WAN whose address moves
are WireGuard and IPsec, and `commit check` says so for GRE and IPIP.

#### A PPPoE client: refused, measured

*History: what follows is #631's measurement and its verdict, and it
stands as a measurement. #643 asked again, measured another arrangement -
the dataplane carrying the session itself on an interface of this
product's own, the PPPoE guard dispatching the WAN's frames - and built
it: section 2.5.*

VPP ships no PPPoE client: its `pppoe` plugin is the server's data path,
loaded on every box for #597, and it takes both PPPoE ethertypes for the
whole box at init (docs/bng.md 1.5). The one client there is is pppd with
rp-pppoe on the Linux end of the WAN's linux_cp pair. `lab/wan-pppoe-study.sh`
dialled rp-pppoe 3.15's `pppoe-server` from it with pppd 2.4.9 (3 PADIs a
try) in six arrangements of the box:

| Arrangement | PADIs at the server | Session | Where the client's frames went |
|---|---|---|---|
| 1. As every box ships: the plugin loaded, no control-plane interface | 0 | none | the plugin's `pppoe-input` took them from the TAP as a subscriber's ("good packets decapsulated" 3) and sent them to its control-plane interface, unset ("local0-output: interface is down" 3) |
| 2. The plugin's control-plane interface laid on the WAN's own pair, as `prisma-bng-entrypoint` lays it on the access card's | 0 | none | `pppoe-cp-dispatch`: "no such sessions" 3, "bad version and type" 7 - read as the server's own output |
| 3. As (2), with the BNG's PPPoE guard naming another interface as access | 0 | none | the same |
| 4. The plugin disabled | 0 | none | `null-node`: blackholed 3 - linux_cp cross-connects IP and ARP from the TAP, not other ethertypes |
| 5. The plugin loaded, linux_cp asked to cross-connect 0x8863 and 0x8864 (`lcp ethertype enable`) | 0 | none | linux_cp refused both, -31: the plugin owns them (as 1) |
| 6. The plugin disabled, linux_cp cross-connecting both | 1 of 1 | **up in Linux**: ppp0 100.64.0.11, 3/3 pings over it | ppp0 is no dataplane interface (0 named `ppp*`), and a route through it (`198.18.0.0/24 dev ppp0`) never reached the FIB: the lookup fell to the default drop |

**Refused.** The only arrangement that dials is the one with no PPPoE server
on the box, and what it dials is a link for Linux alone: the dataplane -
the CGNAT, the tunnels, the subscribers' traffic - cannot route through
ppp0. Building one would be a PPPoE client in the dataplane (discovery and
LCP/PAP/CHAP/IPCP in a control plane, a session's encapsulation on the WAN
in VPP) sharing two ethertypes with the server's plugin on the same box,
which the plugin's box-wide registration does not allow today; that is a
plugin of this product's own, not a patch release. Until #643, `ipv4
address pppoe` was taken at the prompt and refused at `commit check` with
the reason, and a branch whose link is PPPoE put a modem or a router in
front of the box and took its address from it by DHCP.

### 2.5 Measured for #643, on 2026-12-04: a PPPoE client, the session in the dataplane

Section 2.3 found two things standing in the way: the server's `pppoe`
plugin takes both PPPoE ethertypes for the whole box, and a session pppd
holds in Linux is a link the dataplane cannot route through. The second is
the question that matters; the first had already been answered by #609's
PPPoE guard, which stands in front of the plugin's nodes on every
interface (docs/bng.md 0.3 item 7). `lab/wan-pppoe-client-study.sh`
measured the client side in three steps, against rp-pppoe 3.15's
`pppoe-server` with pppd 2.4.9, VPP 26.06, the WAN an af_packet interface
paired into Linux:

| Arrangement | Measured |
|---|---|
| 1. pppd dialling on the WAN's Linux device, the session handed to **VPP's own session object** (`create pppoe session` with the concentrator's MAC) | 5 of 5 pings sent and answered by VPP through the session, the frames right on the wire. But the plugin makes a session only for a MAC its link table learned from discovery that passed through its own `pppoe-cp-dispatch` - refused -2 otherwise - and learning it there would hand the concentrator's PADO and PADS to the BNG's control plane and list the WAN's session among the subscribers'. Not taken |
| 2. pppd on the WAN's **linux_cp pair**, the guard dispatching the WAN's frames (`set bpa pppoe-client`, an interface of the bpa plugin's, `pppoe-client<n>`) | pppd dialled through the guard in 1-4 s; 5 of 5 pings sent by VPP over pppoe-client0, the frames right on the wire. Taken |
| 3. As 2, the BNG's guard naming another interface as access | the same, 5 of 5; LCP held through the guard for 40 s; the concentrator gone, pppd out in 6 s and the route through the interface a drop once the session is taken down |

The interface's rewrite is the session's Ethernet and PPPoE headers, a
midchain stacked on the WAN's tx as the pppoe plugin builds a server
session's; the guard sends the session's IP from the concentrator into
`ip4-input`/`ip6-input` as the session interface's, and everything else -
discovery, LCP and its echoes, PAP, CHAP, IPCP, IPV6CP, another session's
frames - to pppd on the pair, and what pppd sends on the pair out of the
WAN. Two things found on the way, both in the study's notes and the
plugin's comments: a device class with a tx function swallowed the
midchain's packets (5 pings, none on the wire), and rebuilding one
adjacency by index with none given took VPP down, so every adjacency of the
interface is walked.

**Built** (docs/routing.md, *A WAN that dials by PPPoE*): pppd runs in a
`pppoe-client` service of the prisma-ike image - the host has no `ppp`
package and its packages are a medium's - with rp-pppoe on the WAN's pair;
the host's watcher hands the dataplane each session pppd agrees and FRR the
default route through it at `pppoe default-route distance`, as it does a
lease's. `lab/pppoe-client.sh` (in the suite), a branch typed only at its
VTY with WAN1 by PPPoE and WAN2 by DHCP:

| What | Measured |
|---|---|
| From the commit to the dataplane carrying the session | 9.0-11.0 s |
| From pppd's ip-up to the session in the dataplane, and to FRR's default in the FIB | 1.7-4.0 s, 3.1-5.4 s |
| The concentrator restarted: traffic through the new session | 8.9-12.0 s after it went |
| A WireGuard tunnel sourced from the session's address, eBGP over it | Established; 5/5 between the loopbacks |
| The concentrator gone: the default on WAN2, the hub reached over it | 0.2-1.6 s, 2.5 s - once the plugin took the session's routes out of the FIB as the session ended (docs/routing.md, *Measured*: Linux deletes them and tells linux_nl nothing) |
| The concentrator back (CHAP this time): the default on the session again | 3.9-21.2 s, by where pppd was in its discovery retries |
| The BNG on the same box, a subscriber dialling it on another interface | the subscriber's session up; WAN1's session carried traffic beside it |

### 2.4 Measured for #642, on 2026-12-04: steering by prefix and DSCP

[#642](https://github.com/andrediashexa/hexarouting/issues/642) asked for
traffic matched by prefix and DSCP to be sent over a named tunnel, and to
fall back to the routing table when that tunnel cannot carry it.
`lab/sdwan-steer-study.sh` (a measurement, not in the suite) measured VPP
26.06's two candidates on one dataplane: a LAN (`pg0`, frames into
`ethernet-input`), two GRE tunnels to a Linux peer, a default route over
`tun0`, and which tunnel carried 1000 packets of each stream, read off the
tunnels' counters. Same image and host as section 2.1.

| Row | `abf` (ACL-based forwarding) | The classifier into a policy table |
|---|---|---|
| Matches a destination prefix | yes | as a route in the table (below) |
| Matches DSCP | **no**: VPP 26.06's `acl_rule` has no DSCP field | yes, `set-ip4-fib-id`/`set-ip6-fib-id` from a hex mask on the frame |
| ECN bits set on an EF packet (TOS 185) | - | missed with the `l3 ip4 tos` mask (the whole byte); **matched with a mask of `0xfc`** |
| The steered tunnel admin down, a lower-preference path "lookup in table 0" | back to the table's tunnel | back to the table's tunnel |
| The same with **no** fallback path | **dropped**: 0 of 1000 on either tunnel | - |
| The far end dead, the tunnel still up | blackholed, as anything routed over it is; removing the steered path from the policy took 6 ms at the CLI | blackholed; removing its three routes took 17-20 ms |
| Both on one interface, a packet both match | `abf` decides: it runs after `ip4-inacl` on `ip4-unicast` | - |
| IPv6 | **the preference is ignored**: both paths became ECMP buckets (`buckets:2`), so no fallback by preference | yes, mask `0x0fc0` over bytes 14-15 |
| A policy naming an ACL that does not exist | accepted, silently | - |
| A "permit dst" IPv6 ACL with no `src` | an ACL of **no** rules, silently | - |
| Cost per packet (clocks, 100-byte frames, one core) | `abf-input-ip4` 270-320, the same with 1 or 101 prefixes | `ip4-inacl` 120-160 |

Measured on the way, each one a requirement on the build:

* **The classifier reads the frame, not the packet.** Its `l3` masks start
  14 bytes into the frame; a stream sent straight into `ip4-input`, with no
  Ethernet header, missed every packet. A LAN delivers frames, so this binds
  the lab and not the product.
* **A policy table with a default over a tunnel takes the box's own
  traffic.** A packet to the LAN address of the box itself, EF, went into the
  tunnel. The box's own and connected prefixes MUST be routes in every policy
  table that look up table 0; with them, it was delivered locally.
* **An interface holds one input classifier table per family**: attaching a
  second left the first in place.
* **A mask of nothing is refused** (`-7`), so "any DSCP" is a second table
  chained on a miss, matching the IP version nibble.

**Chosen: one mechanism, the classifier and the FIB.** Table A matches the
DSCP bits (`0xfc`), one session per DSCP a rule names, each sending to that
DSCP's policy table; a miss chains to table B, which matches every packet of
the family and sends it to the "any DSCP" policy table. A rule's prefix is a
route in the policy table of its DSCP (and a rule for any DSCP is a route in
all of them), so **the most specific prefix decides between rules**, as it
does everywhere else on a router. Every steered path is followed by the same
prefix "lookup in table 0" at preference 1, and every table ends in a
default that looks up table 0 - so a tunnel that goes down falls back to the
routing table, and a demotion or a BFD failure removes the steered paths.
Measured with three overlapping rules:

| Stream | Rule | Tunnel |
|---|---|---|
| plain to 198.51.100.10 | none | tun0, the table's |
| plain to 203.0.113.10 | R1: 203.0.113.0/24, any DSCP, via tun1 | tun1 |
| EF to 198.51.100.10 | R2: EF, any destination, via tun1 | tun1 |
| EF to 198.51.100.200 | R3: 198.51.100.128/25 and EF, via tun0 (more specific than R2) | tun0 |
| EF with ECT(1) to 198.51.100.10 | R2 | tun1 |
| AF41 to 203.0.113.10 | R1 | tun1 |
| EF to the box's own address | none: a connected route in the table | delivered locally |
| tun1 admin down: EF, and plain to 203.0.113.10 | fallback | tun0 |
| IPv6: EF, and EF with ECT(1) | R2's IPv6 twin | tun1 |

`abf` was rejected: it cannot match DSCP, it overrides the classifier on any
packet both match, its preference does not hold for IPv6, and with no fallback
path it drops.

## 3. Topology

Hub-and-spoke with up to two hubs. Each site has one or more WAN links, and a
path is one tunnel between one WAN of a branch and one WAN of a hub. Traffic
between branches passes through the hub.

```mermaid
flowchart TB
    subgraph HQ["Headquarters"]
        H1["Hub A"]
        H2["Hub B (optional)"]
    end
    subgraph B1["Branch 1: Prisma"]
        P["WAN 1 and WAN 2"]
    end
    subgraph B2["Branch 2: third-party"]
        T["one or two WANs"]
    end
    P ==>|"tunnel per path, eBGP + BFD"| H1
    P ==> H2
    T ==>|"IPsec IKEv2, eBGP"| H1
    T ==> H2
```

* The **underlay** (WAN addresses, the provider's default route) SHOULD live in
  a VRF of its own, so that a default route learned through a tunnel cannot
  become the route to the tunnel's own endpoint. Measured (section 2.1): IPIP,
  GRE and IPsec-protected IPIP honour it with `outer-table-id`; VPP's
  WireGuard has no such option and does not.
* The **overlay** (the LANs and the tunnels) lives in the main table or in
  VRFs the operator names.

Rejected for now: full mesh and dynamic spoke-to-spoke tunnels (DMVPN/NHRP).
They are one vendor's design on the third-party side and a second protocol to
test, for a benefit only branch-to-branch traffic sees.

## 4. VPNs

| VPN | Support | For | Notes |
|---|---|---|---|
| **IPsec IKEv2, route-based** | MUST | Any vendor | A tunnel interface protected by IPsec, so that a routing protocol runs inside it. PSK and certificates; NAT traversal; dynamic peer address |
| **WireGuard** | MUST | Prisma, RouterOS 7, Linux | Public keys, optional preshared key, keepalive behind NAT |
| GRE over IPsec | SHOULD | Peers that expect GRE | Same IKE, different encapsulation |
| GRE or IPIP without encryption | MAY | Private circuits such as MPLS | The screen MUST say it is not encrypted |

Cipher suites for IPsec MUST be AES-GCM, or AES-CBC with SHA-2, with DH group
14, 19 or 20 and above. DES, 3DES, MD5 and SHA-1 MUST be refused.

| Rejected | Why |
|---|---|
| IKEv1 | Deprecated by [RFC 9395](https://www.rfc-editor.org/rfc/rfc9395) |
| Policy-based IPsec (traffic selectors as the route) | No interface for a routing protocol to run on |
| L2TP, PPTP | Carry PPP, for remote users rather than sites; PPTP is broken cryptography |
| OpenVPN, SSL VPN | A user-space data path beside the dataplane |
| VXLAN or any L2 extension | Stretches broadcast domains across the WAN; not part of the SD-WAN. Asked for as a service of its own on 2026-12-28 ([#746](https://github.com/andrediashexa/hexarouting/issues/746)); its first stage is `segment` in [routing.md](routing.md) (#758), apart from the overlay |

### The IKE implementation: strongSwan, recommended from the table

| Candidate | For | Against, measured (section 2.1) |
|---|---|---|
| VPP's `ikev2` plugin | Already in the image; PSK, NAT-T and answering the peer's DPD worked against strongSwan and RouterOS, and its own liveness and re-initiation against strongSwan (not tried against RouterOS) | **Every rekey the peer starts while VPP is the IKE initiator is never answered**, against both peers, and the peer then deletes the SA: an outage at every rekey the peer starts. Its own CHILD rekey never deletes the old SA and loses half the traffic. ECP groups 19 and 20 fail; no Curve25519; no PRF choice; as initiator it accepts only auth method 1 RSA signatures (SHA-1), sends no CERT payload, and pins the peer's certificate instead of trusting a CA. A peer whose address changes needs the plugin's own per-SA tunnel |
| strongSwan, programming the dataplane's SAs | The reference implementation the table above was read against: its RFC 7427 signatures, ECP groups and rekeys were all exercised here as the peer. Curve25519 it has (measured in 2.2) | A second daemon to ship and upgrade. Its SAs reach VPP through this product's glue - VPP's adapter, `vpp_sswan`, measured in 2.2, failed a hub's two NAT rows |

**Recommendation: strongSwan as the IKE daemon, with VPP carrying ESP.**
Rekeying is not an edge case: an SA with an hour's lifetime is rekeyed every
hour, by whichever end's timer fires first, and a third-party peer is the one
the plan cannot configure. Against the two peers measured, VPP lost the
tunnel every time the peer rekeyed while VPP had initiated - which is the
normal case for a branch dialling a hub - and nothing about VPP's own rekey
makes up for it. The plugin's defects are four separate ones (the peer's
CREATE_CHILD_SA unanswered, the old CHILD SA never deleted, ECP groups 19
and 20 failing, RFC 7427 signatures refused), and carrying fixes for all of
them would make this project the maintainer of a fork of VPP's IKE.

What [#628](https://github.com/andrediashexa/hexarouting/issues/628) MUST
measure first, before anything is built on it: `vpp_sswan` built against the
strongSwan version the image would ship, driving a route-based tunnel (an
IPIP or IPsec interface paired through `linux_cp`, so that section 5 still
holds), and the same interop rows as above. If it cannot drive a route-based
tunnel, the fallback to be weighed is the `ikev2` plugin with those four
defects fixed and offered upstream - not shipping it as measured.

Measured and decided by #628 (section 2.2): `vpp_sswan` does not drive a
route-based tunnel by itself and fails a hub behind which branches sit
behind NAT; strongSwan's own kernel interface with this product's glue
(`src/ike/ikesync.py`) passed every row. The `ikev2` plugin stays in the
image, unused - it binds UDP 500 and 4500 only while a profile exists
(`ikev2_bind()` in ikev2.c), and this product makes none.

## 5. Routing inside the tunnels

**eBGP, one private ASN per site** ([RFC 6996](https://www.rfc-editor.org/rfc/rfc6996),
the 4200000000 range), with BFD on every session.

* Every third-party platform in scope speaks it.
* It is unicast TCP, so it does not depend on a tunnel carrying multicast -
  which VPP's WireGuard measurably does not.
* Policy is per neighbour, which is how section 6 moves traffic without a
  second forwarding mechanism.
* One ASN per site gives loop prevention for free through the hubs.
* FRR already runs it here, with peer groups. The hub additionally needs to
  accept neighbours from a configured range, which the VTY has since
  0.156.13 (section 5.1).
* The documented policy MUST keep overlay prefixes out of the underlay and
  underlay prefixes out of the overlay.

| Alternative | Verdict |
|---|---|
| iBGP with the hubs as route reflectors | Rejected as the default: next-hop and reflection rules to explain to whoever configures the third-party end, for no gain in a hub-and-spoke |
| OSPF | MAY be supported for a customer who requires it. Measured (section 2.1): the adjacency forms over IPIP, GRE and IPsec-protected IPIP, and over WireGuard only with unicast hellos to a configured neighbour. Floods every change across the WAN and has no per-neighbour policy to steer with |
| IS-IS | Rejected: it runs directly on layer 2, which of the tunnels here only GRE could carry |
| RIP, EIGRP, Babel | Rejected: absent from the VTY, and weak or vendor-bound on third-party gear |
| Static routes with BFD | Stays available for a peer with no dynamic routing |

### 5.1 Two hubs and their branches, worked ([#629](https://github.com/andrediashexa/hexarouting/issues/629))

Delivered in 0.156.13 and run end to end by `lab/sdwan-hubs.sh`: two hubs,
two branches - one a Prisma, one a plain FRR on Linux GRE and IPIP standing
in for a third party - and an ISP on hub A's WAN.

| Site | ASN | Overlay LAN | Tunnels |
|---|---|---|---|
| Hub A | 4200000001 | 10.1.0.0/24 | 10.255.1.0/24, a /30 per branch; WAN in table 0, eBGP to the ISP |
| Hub B | 4200000002 | 10.2.0.0/24 | 10.255.2.0/24; WAN in `vrf 10` (`tunnel underlay vrf 10`) |
| Branch 1 (Prisma) | 4200000011 | 10.11.0.0/24 | GRE to each hub; WAN in `vrf 10` |
| Branch 2 (third party) | 4200000012 | 10.12.0.0/24 | GRE to hub A, IPIP to hub B |

**One private ASN per site, eBGP, BFD on every session.** Each hub accepts its
branches from a range and names none of them (docs/routing.md, *Dynamic
neighbours*); each branch names both hubs:

```
router bgp 4200000001
  bgp router-id 10.1.0.1
  neighbor SPOKES peer-group
  neighbor SPOKES remote-as external
  neighbor SPOKES bfd
  neighbor SPOKES timers 3 9
  bgp listen range 10.255.1.0/24 peer-group SPOKES
  bgp listen limit 10
  neighbor 192.0.2.254 remote-as 64500
  address-family ipv4 unicast
    network 10.1.0.0/24
    neighbor SPOKES maximum-prefix 100
    neighbor SPOKES import OVERLAY-IN
    neighbor SPOKES export OVERLAY-OUT
    neighbor 192.0.2.254 maximum-prefix 1000
    neighbor 192.0.2.254 import UNDERLAY-IN
    neighbor 192.0.2.254 export UNDERLAY-OUT
  exit-address-family
  exit
```

```
router bgp 4200000011
  bgp router-id 10.11.0.1
  neighbor HUBS peer-group
  neighbor HUBS remote-as external
  neighbor HUBS bfd
  neighbor HUBS timers 3 9
  neighbor HUBS timers connect 5
  neighbor 10.255.1.1 peer-group HUBS
  neighbor 10.255.2.1 peer-group HUBS
  address-family ipv4 unicast
    network 10.11.0.0/24
    neighbor HUBS maximum-prefix 100
    neighbor HUBS import OVERLAY-IN
    neighbor HUBS export OVERLAY-OUT
  exit-address-family
  exit
```

`timers connect 5` is on the branch because only the branch opens the
session: FRR's default retry is 120 s, and a hub that came back would wait
that long for its branches.

**Branch to branch passes through the hub, and needs nothing for it.** A hub
learns branch 1's LAN from branch 1 and, being eBGP to branch 2, re-advertises
it with itself as the next hop - eBGP sets the next hop to its own address on
the session unless the two peers share the subnet, and each tunnel is a /30 of
its own. So `next-hop-self` is **not** needed on a hub of distinct-ASN eBGP
spokes; it is an iBGP knob. The AS path the third-party branch received for
branch 1's LAN was `4200000001 4200000011`, its route `via 10.255.1.5 dev
gre-a` (hub A's end), and 100 pings from branch 2's LAN to branch 1's moved
hub A's tunnel counters by at least 100 in and 100 out. Two things change that and are
written down here because they are the usual mistakes:

* **Branches that share one ASN** would each drop the others' routes as an AS
  loop. Then the hub needs `neighbor SPOKES as-override` in the family (it
  replaces the branch AS with its own on the way out), or every branch
  `allowas-in 1`. One ASN per site makes both unnecessary, which is why the
  plan chose it.
* **A branch must export only what it originates.** Without that, the first
  run of the lab had hub A holding hub B's LAN through branch 1 (path
  `4200000011 4200000002`): a branch as transit between the hubs, and the path
  a cut tunnel would send traffic down. `from as-path LOCAL` (`^$`, an empty
  path: routes this box originated) in the branch's export is the guard.

**Hub A is the primary.** Hub B exports with its own AS prepended once, so
both branches prefer hub A in both directions and hub B carries traffic only
when hub A cannot; without it the choice between two equal paths falls to
FRR's tie-breakers, and the two directions can take different hubs.

#### The policy that keeps the overlay and the underlay apart

The requirement: **overlay prefixes MUST NOT reach the underlay, and underlay
prefixes MUST NOT reach the overlay.** A route to a tunnel's own far end
learned through the tunnel is the classic failure (the tunnel then routes into
itself), and a default route learned from a branch would pull the hub's
internet traffic into a tunnel. On every Prisma box, under `policy-options`:

```
policy-options
  as-path LOCAL ^$
  prefix-list UNDERLAY
    0.0.0.0/0
    192.0.2.0/24
    exit
  policy-statement OVERLAY-IN
    term underlay
      from prefix-list UNDERLAY
      then reject
      exit
    term tunnels
      from route-filter 10.255.0.0/16 orlonger
      then reject
      exit
    term lans
      from route-filter 10.0.0.0/8 upto /24
      then accept
      exit
    default-action reject
    exit
  policy-statement OVERLAY-OUT
    term tunnels
      from route-filter 10.255.0.0/16 orlonger
      then reject
      exit
    term lans
      from route-filter 10.0.0.0/8 upto /24
      then accept
      exit
    default-action reject
    exit
  policy-statement UNDERLAY-IN
    term overlay
      from route-filter 10.0.0.0/8 orlonger
      then reject
      exit
    default-action accept
    exit
  policy-statement UNDERLAY-OUT
    term overlay
      from route-filter 10.0.0.0/8 orlonger
      then reject
      exit
    default-action reject
    exit
  exit
```

`OVERLAY-IN`/`OVERLAY-OUT` go on the tunnel sessions (the hub's `SPOKES`
group, the branch's `HUBS`), `UNDERLAY-IN`/`UNDERLAY-OUT` on the session to
the provider. On a branch the `lans` term of `OVERLAY-OUT` also carries
`from as-path LOCAL`; on hub B it carries `set as-path-prepend 4200000002`.
Read in words: from a tunnel, accept the overlay's LANs and nothing else - not
a default, not a WAN prefix, not a tunnel subnet; to a tunnel, send the same
set; from the provider, take anything but the overlay's space; to the
provider, send no overlay prefix (a hub with a public prefix of its own adds
a term accepting exactly it). `default-action reject` is what makes it a
guarantee and not a list of known leaks: a prefix nobody thought of is
dropped. FRR's own `bgp ebgp-requires-policy`, on by default and left on, is
the second line: an eBGP session with no policy exchanges nothing.

Where the underlay is in a VRF of its own (hub B, branch 1), the tables are
apart by construction and the policy is the second guard; where it cannot be
- **VPP's WireGuard has no underlay table** (section 2.1), and a hub with an
eBGP session to its provider in the main table, like hub A - the policy is the
only one.

The lab's third-party branch is written to leak, as one may: `redistribute
connected` (its WAN 192.0.2.0/24 and its tunnel subnets) and a default route to
both hubs. With the policy, asserted before and after a save and restart:
neither hub took its WAN prefix, its default or a tunnel subnet (hub A's
default stayed the ISP's), branch 1 received no default, no WAN prefix and
not the ISP's 203.0.113.0/24, the ISP received no 10.x prefix, and the
underlay table (`vrf 10`) of hub B and of branch 1 holds no overlay LAN. The
off run (`sh tools/lab.sh sdwan-hubs off`) types no policy and turns
`ebgp-requires-policy` off, and those checks go red - 16 of them, both
rounds; the same tunnel cut then cost 3496 ms instead of under one second,
with the branches passing each hub's routes to the other.

#### Failover, measured

A ping from branch 2's LAN to branch 1's at 100 a second, for 25 s, the
failure 5 s in; the outage is the packets lost times the interval achieved.
BFD at FRR's defaults (300 ms, multiplier 3: 900 ms to declare a peer dead),
BGP hold time 9 s. On the shared build host, VPP 26.06 and FRR 10.7.1:

| Failure | What did it | Traffic lost |
|---|---|---|
| Branch 1's tunnel to hub A cut (its GRE packets dropped on the WAN both ways) | BFD down on both ends; branch 1 moved to hub B's tunnel, hub A withdrew branch 1's LAN from branch 2, which moved to hub B | 819, 866 and 956 ms, three runs |
| Hub A dead (its dataplane and FRR stopped) | BFD down on both branches; both moved to hub B | 946, 874 and 960 ms, three runs |

Both are BFD's detection time plus the route change, an order of magnitude
under the 9 s hold time that would otherwise decide it. When hub A came back
(loaded from its saved file) both branches returned to it without anything
being typed.

#### OSPF over a tunnel

Supported only where section 2.1 measured it working: over GRE, IPIP and
IPsec-protected IPIP, point-to-point. **Over WireGuard it is not supported**
as an ordinary broadcast or point-to-point network: VPP's WireGuard does not
carry OSPF's multicast hellos, and the adjacency formed only as
`point-to-multipoint non-broadcast` with a configured unicast `neighbor`.
eBGP, above, is the design.

## 6. Path selection by quality

```mermaid
flowchart LR
    P["probes on every path"] --> M["loss, latency, jitter"]
    M --> J{"inside the<br/>thresholds?"}
    J -- no, for the hold time --> D["lower preference of<br/>routes over this path"]
    J -- yes, for the hold time --> R["restore preference"]
    D --> C["communities ask the<br/>far end to do the same"]
    BFD["BFD: path dead"] --> D
```

* Between Prisma boxes the probe MUST be STAMP
  ([RFC 8762](https://www.rfc-editor.org/rfc/rfc8762)). Toward a third party it
  falls back to ICMP, which gives round trip only, and the screen MUST say
  which one produced a figure. Whether to answer third parties' STAMP or TWAMP
  Light is decided in the sub-issue.
* Thresholds MUST have hysteresis and a hold time.
* With every path outside its thresholds the box MUST keep forwarding on the
  best one.
* Each end chooses its own outbound path. A community asks the far end to
  prefer the same one; a third party that ignores it MAY return traffic by
  another path, and the documentation MUST say so.
* Load sharing over equal paths uses BGP multipath.
* Steering by prefix or DSCP MAY follow - **delivered in 0.157.4**
  ([#642](https://github.com/andrediashexa/hexarouting/issues/642), section
  6.2), by the classifier and the FIB rather than `abf` (section 2.4).
  Steering by application is **out of scope**: it needs the deep packet inspection that
  [roadmap.md](roadmap.md) section 4 refuses.

### 6.1 As built in 0.156.16 ([#630](https://github.com/andrediashexa/hexarouting/issues/630))

docs/routing.md, *A path chosen by its measured quality*, has the statements,
the screens and the lab's table; this is the design and why.

| Question | Decided | Why, measured |
|---|---|---|
| Where the prober runs | A process on the host (`prismash --watch-quality`, a child of the watcher of events), sending through each tunnel's linux_cp pair, receive times the kernel's | Against VPP's own `ping` over the same tunnel, the probe through the pair read within 2.1 ms of it in four runs on the shared lab host (up to 2.0 ms more, once 1.0 ms less) - the punt into Linux and back at both ends, inside the host's noise - against thresholds of tens of ms; 0.9-1.0 % of a core for three paths at 10 probes a second. A dataplane node would be C, a graph node and a clock source to maintain for that millisecond. A child of the existing watcher, not a unit of its own: a patch release cannot install a unit on a box it upgrades without changing the medium's installer |
| What is measured | Loss, the mean round trip and the mean difference between consecutive round trips over the last 5 s of probes every 100 ms; STAMP adds each direction's loss and jitter | 50 probes a window: one lost is 2 %. One-way delay is not shown - it needs the clocks agreed to better than the delay - but one-way jitter is, since the difference of two one-way delays cancels the offset |
| Answering third parties' STAMP and TWAMP Light | **Yes, on a tunnel, and nowhere else**: a reflector on UDP 862 of every tunnel's Linux side, unauthenticated mode | A Prisma far end is then measured whether or not it measures back, and a third party that speaks either is answered (TWAMP Light's unauthenticated packet is STAMP's). Never on a WAN: a reflector there would answer the internet |
| Hold and hysteresis | Per path: `quality hold` (default 10 s), `quality hysteresis` (default 20 %) | Held at the threshold for 90 s (the figure over it 95 times and under it 85; 167 and 13 in a second run), the route changed path once; with neither (the lab's off run), 7 times |
| The action | BGP: the routes learned over a demoted path take local-preference 99, 98, ... by its place in the order of demoted paths; what is announced over it is prepended (once, twice, ...) and carries `65535:0`, RFC 8326's GRACEFUL_SHUTDOWN | Under the default 100, so a good path wins and among bad ones the best; with every path bad the traffic stays on the best one (measured, the branch's LAN reached the hub's 5/5 with both paths bad). FRR lowers a route carrying `65535:0` from an eBGP neighbour to local-preference 0 by itself (measured), and other vendors with one line of policy; a far end that ignores it sees the longer path |
| How it reaches FRR | Route-maps the box makes, named `PQ-`: `PQ-IN`, called by a first clause of every import map, holds `match peer` and `set local-preference` per neighbour over a demoted path; a named neighbour over a demoted path gets its own export map, `PQ-OUT-<address>`, calling the export it had and then prepending | FRR 10.7.1 measured: `match peer` on an export did not match the neighbour the route is sent to, so the outbound half is per neighbour; the call comes before the prepend because a branch's export that accepts only `as-path ^$` (5.1) rejected the branch's own LAN otherwise. Changes applied with `clear bgp ... soft in`: 0.6 s, against up to 3.8 s waiting for FRR's route-map delay timer |
| Visible | `show tunnel`, `show quality`, `show bgp` (the local preference), FRR's `show route-map PQ-IN`, `show log kind quality`, `prPathQualityTable`, `ListTunnels` | The reason is the figure and the threshold: "latency 92.6 ms over 60 ms" |
| Persistence | The statements in the configuration; the demotions in `/run` only. A commit's reload carries them, a restarted prober keeps them, a reboot measures every path afresh from good | A demotion is a measurement: `save` never writes one |

**What it does not do.** A hub that accepts its branches from a listen range
cannot prepend toward one of them - FRR has no per-neighbour statement for a
dynamic neighbour - so it steers what it sends by what it learns, and the
branch's own prober steers what the hub sends back (each end chooses its own
outbound path, as planned). **A third party that ignores the community and
the prepend MAY return traffic by the demoted path**; a third-party branch
measured by ICMP is demoted on this box's side only. Steering by prefix or
DSCP was not built in that release; section 6.2 is how it was.

Measured, `lab/sdwan-quality.sh` (docs/routing.md has the table): with a hold
of 5 s, +80 ms on one WAN moved the traffic in 10.7 s - 4.8 s for the 5 s
window's figure to cross 60 ms, the hold, and 0.9 s for FRR and the FIB - and
back 9.6 s after the WAN recovered (10.5 s and 9.7 s in a second run); 10 %
loss moved it in 19.1 s and 8.7 s (the 5 s figure of 10 % loss can dip under
5 % and the hold restarts); two bad paths whose order swapped, 10.2 s.

### 6.2 As built in 0.157.4 ([#642](https://github.com/andrediashexa/hexarouting/issues/642))

docs/routing.md, *Steering by prefix and DSCP*, has the statements, the
screen and the lab's table; this is the design and why. It is section 2.4's
chosen design, built over the binary API.

| Question | Decided | Why, measured |
|---|---|---|
| The mechanism | The classifier on the LAN's input into policy tables, per family: table A on the DSCP bits (`0xfc` at frame offset 15, `0x0fc0` over 14-15), one session per DSCP a rule names; on a miss table B on the IP version nibble, into the "any DSCP" table | Section 2.4: `abf` cannot match DSCP, overrides the classifier, ignores preference for IPv6 and drops with no fallback; ECN missed with a mask of the whole byte |
| How rules combine | A rule's prefix is a route in its DSCP's table, and a rule for any DSCP is one in every table; candidates for one prefix by preference, the DSCP's rule first, then the lookup in the interfaces' table | The most specific prefix decides, as everywhere on a router; with three overlapping rules every stream landed where section 2.4's table says, in `lab/sdwan-steer.sh` as in the study |
| The box's own traffic | Every address network of the interfaces' table - the configuration's and, at the commit, a lease's - a lookup there from every policy table | Without them a rule for any destination tunnelled a packet to the box's own address (2.4) |
| The table ids | 2147483000 + the DSCP, and 2147483064 for any; a VRF in 2147483000-2147483646 refused at `commit check` | Under 2^31: VPP 26.06's CLI reads a table id as a signed int, and `show ip fib table 4294967046` printed every table instead of that one |
| A rebuild | Every commit that changes the plan takes the classifier out and refills the policy tables; the tables are never deleted | Measured: a table deleted and made again at the same index forwarded nothing - its mtrie held no leaf for the default route that `show ip fib` showed |
| A tunnel down | The dataplane's own fallback, by preference | Section 2.4; measured again here, both families |
| Demoted, or BFD down | The path prober takes the tunnel's steered paths out of the policy tables, reading them back first, and puts them back; a commit builds without them | The prober already decides the demotion (6.1), so one process owns both; a tunnel whose BFD session has never come up is not steered over |
| Where the interface may be | A port or a bundle, untagged; not a tunnel, a loopback, a VLAN sub-interface or an interface with CGNAT | The classifier reads the frame at fixed offsets, and a VLAN tag moves the IP header 4 bytes; CGNAT and the classifier on one interface were not measured together. Choosing the conservative answer where 2.4 measured nothing |
| Visible | `show traffic-steering`, `show log kind steering`, `prSteeringRuleTable`, `ListSteeringRules`, GetConfig area `steering` | A rule's state is the tunnel's reason: down, demoted with its figure, or BFD |

Measured in `lab/sdwan-steer.sh`, three runs: +100 ms on the steered
tunnel's WAN removed its paths in 7.5-7.7 s with a 3 s hold, and recovery
put them back in 7.0-8.1 s; the far end's BFD silent removed them in
0.5-1.3 s (0.3 s of BFD, then up to the prober's next second) and back in
1.5-1.8 s. The prober used 4.7 % of a core keeping three rules and probing
one path, most of it a vtysh run each second for BFD's state.

## 7. What every part must carry

These bind each sub-issue and are not a phase of their own.

* Configuration MUST go through the VTY's candidate, commit, rollback and save,
  with `?`, TAB and refusals that fit 79 columns.
* Private keys and preshared keys MUST be masked on every screen, write-only in
  the API and absent from the medium.
* State MUST be readable on a screen, in SNMP, in the API and in `show log`.
* Tunnel overhead MUST be answered for: MTU on the tunnel and MSS clamping.
* The dataplane image changes (encryption engines), so the release that carries
  it ships images, not only code.
* English documentation here, operator pages in Portuguese in the wiki.

## 8. Open, and the maintainer's to decide

| Question | This plan assumes | Consequence |
|---|---|---|
| Local internet breakout at a branch (NAT and a stateful firewall)? | **Out** | A branch sends internet traffic through the headquarters, or keeps another device for it. The VTY has no firewall, and the CGNAT is not designed for one dynamic address |
| Is the appliance's minimum acceptable at a branch? | **Yes** | 6 GB of RAM and SSE4.2 ([appliance.md](appliance.md)) |
| High availability of tunnels | Two hubs, no state replication | A hub failure renegotiates on the other one |

## 9. Order of work

| # | Issue | Delivers | After |
|---|---|---|---|
| 1 | [#625](https://github.com/andrediashexa/hexarouting/issues/625) | Measurements: engines, IKE choice, routing and VRFs over tunnels, CGNAT interaction | - |
| 2 | [#626](https://github.com/andrediashexa/hexarouting/issues/626) | Tunnel interfaces and underlay/overlay VRFs - **delivered in 0.156.10** (GRE and IPIP; docs/routing.md, *Tunnels*) | 1 |
| 3 | [#627](https://github.com/andrediashexa/hexarouting/issues/627) | WireGuard - **delivered in 0.156.11** (`tunnel mode wireguard`, one peer per tunnel, keys made on the box and masked everywhere, the handshake on `show tunnel`, SNMP and the API; `vpp-crypto-engines` in the dataplane image; docs/routing.md, *WireGuard*) | 2 |
| 4 | [#628](https://github.com/andrediashexa/hexarouting/issues/628) | IPsec IKEv2 - **delivered in 0.156.12** (`tunnel mode ipsec`, and `tunnel protection ipsec` on GRE; strongSwan in the `prisma-ike` container, its SAs mirrored into the dataplane by `src/ike/ikesync.py`, section 2.2; PSK made on the box or certificates imported into a store outside the configuration; weak suites refused; `show tunnel`, `show ipsec`, `show log`, `prIpsecTunnelTable` and `ListTunnels`; docs/routing.md, *IPsec*) | 2 |
| 5 | [#629](https://github.com/andrediashexa/hexarouting/issues/629) | BGP over tunnels, BFD, two hubs - **delivered in 0.156.13** (`bgp listen range` and `bgp listen limit` on the hub; the design, the anti-leak policy and the failover times in section 5.1; `lab/sdwan-hubs.sh`) | 3 or 4 |
| 6 | [#630](https://github.com/andrediashexa/hexarouting/issues/630) | Path selection by quality - **delivered in 0.156.16** (`quality probe stamp\|icmp`, thresholds, hold and hysteresis under `interface tun<n>`; a STAMP reflector on every tunnel; demotion by local preference, prepend and `65535:0` through `PQ-` route-maps; `show quality`, `show tunnel`, `show log`, `prPathQualityTable`, `ListTunnels`; section 6.1, `lab/sdwan-quality.sh`) | 5 |
| 7 | [#631](https://github.com/andrediashexa/hexarouting/issues/631) | DHCP client; PPPoE client study - **delivered in 0.156.14** (`ipv4 address dhcp` with `dhcp default-route distance`, `tunnel source <interface>` followed by the host's watcher, `show dhcp client`; a PPPoE client measured and refused, section 2.3; docs/routing.md, *A branch's WAN*) | 1 |
| 9 | [#642](https://github.com/andrediashexa/hexarouting/issues/642) | Steering by prefix and DSCP - **delivered in 0.157.4** (`traffic-steering` with its interfaces and `rule <name>`: `match destination`, `match dscp`, `via tun<n>`; the classifier into policy tables, fallback by preference, the prober taking a demoted or BFD-down tunnel's paths off; `show traffic-steering`, `show log kind steering`, `prSteeringRuleTable`, `ListSteeringRules`; sections 2.4 and 6.2, `lab/sdwan-steer.sh`) | 6 |
| 8 | [#635](https://github.com/andrediashexa/hexarouting/issues/635) | The medium: `vpp-crypto-engines` on the host, `prisma-ike` among its images, the IKE directories in `install.sh` - **delivered in 0.157.0** | 1-7 |
| 9 | [#643](https://github.com/andrediashexa/hexarouting/issues/643) | A PPPoE client on a branch's WAN - **delivered in 0.157.5** (`ipv4 address pppoe` with `pppoe username`, `password`, `service-name` and `default-route distance`; the session carried in the dataplane on `pppoe-client<n>`, pppd in the `pppoe-client` container; `show pppoe client`, `show log kind pppoe-client`, `prPppoeClientTable`, `Interface.pppoe`; section 2.5) | 7 |

```mermaid
flowchart LR
    S1["1 measure"] --> S2["2 tunnels, VRFs"]
    S2 --> S3["3 WireGuard"]
    S2 --> S4["4 IPsec"]
    S3 --> S5["5 BGP, two hubs"]
    S4 --> S5
    S5 --> S6["6 path quality"]
    S1 --> S7["7 branch WAN"]
```

WireGuard goes before IPsec if both cannot be worked at once: it exercises the
tunnel object and the routing with the least negotiation in the way.
