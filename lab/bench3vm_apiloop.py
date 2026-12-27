#!/usr/bin/env python3
"""One binary-API question in a loop, each call timed (#728). Runs ON THE BOX,
pushed there by lab/bench3vm.sh barrier, beside bench3vm_clilat.sh.

  python3 bench3vm_apiloop.py <tag> <seconds> <gap>

The question is sw_interface_dump, the one the VTY already asks for every
interface's name, link, speed and MAC, over the same vpp_papi connection the
VTY keeps (/usr/lib/prisma-routing/vppapi.py). The clock is the loop's own and
starts after the connection is made, so what is in each figure is the call
and nothing of Python or the definitions loading. One figure a line, in
microseconds, to /tmp/lat-<tag>.txt, as bench3vm_clilat.sh writes them.
"""
import json
import sys
import time

sys.path.insert(0, "/usr/lib/prisma-routing")


def main(argv):
    """Loop the dump for the seconds asked; 1 when the dataplane does not answer."""
    if len(argv) != 4:
        print(__doc__)
        return 2
    tag, secs, gap = argv[1], float(argv[2]), float(argv[3])
    import vppapi
    c = vppapi.client()
    args = {"sw_if_index": 0xFFFFFFFF, "name_filter_valid": False,
            "name_filter": ""}
    first = c.dump("sw_interface_dump", args)
    if first.state != vppapi.OK:
        print(f"sw_interface_dump: {first.reason}", file=sys.stderr)
        return 1
    # What the dump says of the first interfaces, once: the fields a replacement
    # for `show hardware-interfaces` has to find (link, speed, MAC).
    with open(f"/tmp/apiloop-{tag}.first.json", "w") as f:
        json.dump(first.fields.get("rows", [])[:2], f, default=str, indent=1)
    end = time.time() + secs
    with open(f"/tmp/lat-{tag}.txt", "w") as out:
        while time.time() < end:
            t0 = time.perf_counter()
            c.dump("sw_interface_dump", args)
            out.write(f"{int((time.perf_counter() - t0) * 1e6)}\n")
            out.flush()
            time.sleep(gap)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
