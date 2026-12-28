#!/usr/bin/env python3
"""
What a commit hands FRR for a VRF that exports to the VPN, and says again after
(#742): src/prismash/vpnexport.py. lab/mpls-vpn6.sh is where the two defects of
FRR 10.7.1 it answers were measured; here is the text it makes of a
configuration. Shown red by a mutation:

  * a router-id given to an instance that has one, or that exports nothing;
  * the statement said again for an instance the reload did not touch;
  * a family's `exit` taken for the instance's, so what follows is lost.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "prismash"))
import vpnexport as v  # noqa: E402

FAILED = []


def check(name, ok, detail=""):
    print(f"  [{' ok ' if ok else 'FAIL'}] {name}")
    if not ok:
        FAILED.append(name)
        if detail:
            print("        " + str(detail))


CONF = """router bgp 65001
 bgp router-id 10.0.0.1
 neighbor 2001:db8:ff::2 remote-as 65001
 !
 address-family ipv6 vpn
  neighbor 2001:db8:ff::2 activate
 exit-address-family
exit
!
router bgp 65001 vrf red
 !
 address-family ipv4 unicast
  redistribute connected
  rd vpn export 65001:1
  rt vpn both 65001:10
  export vpn
 exit-address-family
 address-family ipv6 unicast
  rt vpn import 65001:20
  rt vpn export 65001:10
  export vpn
 exit-address-family
exit
!
router bgp 65001 vrf blue
 address-family ipv4 unicast
  redistribute connected
 exit-address-family
exit
router ospf
 ospf router-id 10.0.0.9
exit
""".splitlines()
RED, V4, V6 = "router bgp 65001 vrf red", "address-family ipv4 unicast", "address-family ipv6 unicast"


def main():
    got = v.instances(CONF)
    check("instances: the VRFs' and not the box's own", [g[1] for g in got]
          == [RED, "router bgp 65001 vrf blue"], got)
    check("instances: each family with its statements",
          list(got[0][3]) == [V4, V6] and "rt vpn export 65001:10" in got[0][3][V6]
          and got[1][3][V4] == ["redistribute connected"], got[0])
    flat = [x.strip().replace("exit-address-family", "exit") for x in CONF if x.strip() != "!"]
    check("instances: typed flat, with `exit` for both levels, reads the same",
          [(g[1], g[3]) for g in v.instances(flat)] == [(g[1], g[3]) for g in got])
    check("router_id: the default instance's, not a VRF's nor OSPF's",
          v.router_id(CONF) == "bgp router-id 10.0.0.1" and v.router_id(CONF[8:]) is None)

    out = v.with_router_id(CONF)
    check("with_router_id: given to the VRF that exports, right under its header",
          out[out.index(RED) + 1] == " bgp router-id 10.0.0.1" and len(out) == len(CONF) + 1, out)
    check("with_router_id: said once is enough", v.with_router_id(out) == out)
    own = list(out)
    own[own.index(RED) + 1] = " bgp router-id 10.7.7.7"
    check("with_router_id: an operator's own is kept", v.with_router_id(own) == own)
    check("with_router_id: none to give changes nothing",
          v.with_router_id(CONF[8:]) == CONF[8:])

    want = [["configure terminal", RED, V4, "rt vpn both 65001:10"],
            ["configure terminal", RED, V6, "rt vpn export 65001:10"]]
    check("nudges: a VRF that was not there exports each family again",
          v.nudges([], CONF) == want, v.nudges([], CONF))
    check("nudges: nothing changed, nothing said", v.nudges(CONF, CONF) == [])
    moved = [x for x in CONF if "redistribute" not in x]
    check("nudges: a statement gone from one family is the instance changed",
          v.nudges(CONF, moved) == want)
    check("nudges: no RT or no export, nothing to say",
          v.nudges([], [x for x in CONF if "rt vpn" not in x]) == []
          and v.nudges([], [x for x in CONF if "export vpn" not in x]) == [])

    print()
    if FAILED:
        print(f"{len(FAILED)} FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
