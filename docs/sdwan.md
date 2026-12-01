# Prisma Routing - SD-WAN (headquarters and branches)

## TL;DR

A plan, not a feature: **nothing described here is built**
([#624](https://github.com/andrediashexa/hexarouting/issues/624), asked for on
2026-11-30). Prisma Routing will connect a company's headquarters and branches
with **route-based IPsec IKEv2** (any vendor) and **WireGuard**, run **eBGP**
inside the tunnels with BFD, and move traffic off a link whose measured loss,
latency or jitter breaks a threshold. Each box is configured on its own; there
is no central controller. Work starts with measurements, because the shipped
dataplane image carries no synchronous encryption engine and no tunnel has
passed traffic on this product yet.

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

**Not measured, and MUST NOT be assumed:** that traffic crosses any of these
tunnels, that a routing adjacency forms over them, throughput, and what the
`ikev2` plugin interoperates with.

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
  become the route to the tunnel's own endpoint. Whether each tunnel type
  honours that is measured first.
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
| VXLAN or any L2 extension | Stretches broadcast domains across the WAN; not asked for |

### The IKE implementation is not chosen

| Candidate | For | Against, to be measured |
|---|---|---|
| VPP's `ikev2` plugin | Already in the image; its API has profiles, authentication, identities, transforms, lifetimes, UDP encapsulation, liveness and a tunnel interface | Interoperability is unmeasured here |
| strongSwan in the control-plane side, programming the dataplane's SAs | Widely deployed against third parties | Needs an adapter to the dataplane that the package search done here did not find; a second daemon to ship and upgrade |

The choice MUST come from an interop table
([#625](https://github.com/andrediashexa/hexarouting/issues/625)), not from
reputation.

## 5. Routing inside the tunnels

**eBGP, one private ASN per site** ([RFC 6996](https://www.rfc-editor.org/rfc/rfc6996),
the 4200000000 range), with BFD on every session.

* Every third-party platform in scope speaks it.
* It is unicast TCP, so it does not depend on a tunnel carrying multicast.
* Policy is per neighbour, which is how section 6 moves traffic without a
  second forwarding mechanism.
* One ASN per site gives loop prevention for free through the hubs.
* FRR already runs it here, with peer groups. The hub additionally needs to
  accept neighbours from a configured range, which the VTY lacks.
* The documented policy MUST keep overlay prefixes out of the underlay and
  underlay prefixes out of the overlay.

| Alternative | Verdict |
|---|---|
| iBGP with the hubs as route reflectors | Rejected as the default: next-hop and reflection rules to explain to whoever configures the third-party end, for no gain in a hub-and-spoke |
| OSPF | MAY be supported for a customer who requires it, only on tunnel types where a lab shows the adjacency forming. Floods every change across the WAN and has no per-neighbour policy to steer with |
| IS-IS | Rejected: it runs directly on layer 2, which of the tunnels here only GRE could carry |
| RIP, EIGRP, Babel | Rejected: absent from the VTY, and weak or vendor-bound on third-party gear |
| Static routes with BFD | Stays available for a peer with no dynamic routing |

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
* Steering by prefix or DSCP MAY follow (`abf` is in the image). Steering by
  application is **out of scope**: it needs the deep packet inspection that
  [roadmap.md](roadmap.md) section 4 refuses.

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
| 2 | [#626](https://github.com/andrediashexa/hexarouting/issues/626) | Tunnel interfaces and underlay/overlay VRFs | 1 |
| 3 | [#627](https://github.com/andrediashexa/hexarouting/issues/627) | WireGuard | 2 |
| 4 | [#628](https://github.com/andrediashexa/hexarouting/issues/628) | IPsec IKEv2 | 2 |
| 5 | [#629](https://github.com/andrediashexa/hexarouting/issues/629) | BGP over tunnels, BFD, two hubs | 3 or 4 |
| 6 | [#630](https://github.com/andrediashexa/hexarouting/issues/630) | Path selection by quality | 5 |
| 7 | [#631](https://github.com/andrediashexa/hexarouting/issues/631) | DHCP client; PPPoE client study | 1 |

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
