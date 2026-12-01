#!/usr/bin/env python3
"""
The adapter's missing half for lab/sdwan-sswan.sh (#628): VPP's
extras/strongswan/vpp_sswan installs SAs and binds them to nothing, so this
protects tun0 with what the dataplane holds - the newest outbound SA (the
adapter numbers its SAs upwards) and the newest four inbound ones - every
half second. The same rule src/ike/ikesync.py applies to the kernel's SAs,
so the two candidates differ only in who installs the SAs.

    python3 sdwan_sswan_bind.py <api socket> <interface>
"""
import glob
import sys
import time

import vpp_papi

INBOUND = 64


def main():
    sock, ifname = sys.argv[1], sys.argv[2]
    c = vpp_papi.VPPApiClient(
        apifiles=glob.glob("/usr/share/vpp/api/core/*.api.json"),
        use_socket=True, server_address=sock)
    c.connect("sswan-bind")
    idx = [r.sw_if_index for r in c.api.sw_interface_dump()
           if r.interface_name == ifname][0]
    last = None
    while True:
        sas = c.api.ipsec_sa_v5_dump(sa_id=0xFFFFFFFF)
        ins = sorted((r.entry.sad_id for r in sas
                      if int(r.entry.flags) & INBOUND), reverse=True)[:4]
        outs = sorted((r.entry.sad_id for r in sas
                       if not int(r.entry.flags) & INBOUND), reverse=True)
        want = (outs[0], tuple(sorted(ins))) if outs and ins else None
        if want and want != last:
            r = c.api.ipsec_tunnel_protect_update(tunnel={
                "sw_if_index": idx, "nh": "0.0.0.0", "sa_out": want[0],
                "n_sa_in": len(want[1]), "sa_in": list(want[1])})
            print(f"{time.strftime('%T')} bound out {want[0]} in "
                  f"{list(want[1])}: retval {r.retval}", flush=True)
            last = want
        time.sleep(0.5)


if __name__ == "__main__":
    main()
