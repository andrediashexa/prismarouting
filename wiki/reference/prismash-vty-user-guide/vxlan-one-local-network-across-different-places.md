# VXLAN: one local network across different places

A VXLAN segment joins ports in different places into one local network, over an IP network. For whoever has to deliver a LAN between two or more sites. It needs version 0.163.3 or newer.

## Before you start

* **VXLAN does not encrypt.** If the path crosses a network that is not yours, put it inside IPsec or WireGuard.
* **The network underneath needs a larger MTU**: 50 bytes more than the local network's, or 70 if it is IPv6. With less, traffic crosses in fragments, at twice the packets. The `commit` warns you.
* **The CGNAT does not translate** what crosses a segment.

## Configure

```
interface enp2s0.7
 vlan 7
 no shutdown
 exit
segment office vni 100
segment office source 10.0.0.1
segment office remote 10.0.0.2
segment office remote 10.0.0.3
segment office interface enp2s0.7
commit
```

| Line | What it is |
|------|------------|
| `vni` | The segment's number. It must be the same at both ends. |
| `source` | The address of this box the tunnels leave from. |
| `remote` | The address of each far end. One line for each. |
| `interface` | The port that joins the local network: a whole card or a VLAN. |
| `mac-limit` | How many MACs the segment learns. Without the line, 4096. |

The VLAN need not be the same at each end. The tag comes off on the way in and goes back on the way out.

Each end must list **all** the others. What arrives from one far end is never passed on to another.

## Check

```
prisma> show segment
  segment office: vni 100, source 10.0.0.1, NOT ENCRYPTED
    port   enp2s0.7                 in the dataplane
    remote 10.0.0.2                 rx 4 packets, tx 5
    remote 10.0.0.3                 rx 1 packets, tx 2
```

`NOT IN THE DATAPLANE` means that port or far end is configured and not working. The screen does not say whether the far end answers: VXLAN cannot know. If `rx` does not grow, start with the route to it and with UDP port 4789.

```
prisma> show segment office mac
  mac                behind
  3e:82:23:f8:29:7d  remote 10.0.0.2
  ea:23:fb:cf:8f:de  enp2s0.7
```

`behind` says which port, or which far end, each MAC was heard behind. A MAC silent for 5 minutes leaves the list.

## If the commit refuses

| The refusal says | What to do |
|------------------|------------|
| `it has an address` | Take the address off the port. A port is part of the segment or it is routed. |
| `it is in a VRF` | Take the port out of the VRF. |
| `it has a side of the CGNAT` | Use another port, or take `cgnat` off it. |
| `a remote needs a source` | The `source` line is missing. |

## Mind the loops

The segment has no spanning tree. If two boxes join the same LAN to the same segment, traffic goes round without end.

## Limits

A box has 256 segments, each with up to 64 far ends and 32 ports. The far ends are typed by hand: EVPN, which finds them by itself, does not exist yet. It was tested against Linux, and not against another vendor's equipment.

To delete it: `no segment office`.
