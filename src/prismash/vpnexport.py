"""
What FRR 10.7.1 does to a VRF's VPN routes behind the configuration's back, and
what the box does about it (#742). Both were measured with bgpd's own log, and
in both the running configuration ends up reading as if nothing had happened,
or as if the operator had typed something else.

1. THE EXPORT ROUTE TARGET BECOMES THE RD. A VRF whose BGP instance has no
   `bgp router-id` takes one from the first IPv4 address the VRF gets. If it had
   none until then (an IPv6-only VRF; an instance read before its interfaces),
   vpn_handle_router_id_update() frees the export RT and puts the RD in its
   place, configured or not. The routes go out with an RT nobody imports, and
   `show running-config` shows that RT. Fixed in FRR's development branch, not in
   10.7. An explicit router-id is never replaced, so with_router_id() gives the
   VRF the box's own.

2. SAYING THE SAME RD TWICE WITHDRAWS THE ROUTES. `rd vpn export X` with the X
   already there takes the VRF's routes out of the VPN table and returns before
   putting them back, and frr-reload sends every line it adds twice. Whether the
   label arrives before or after the second time decides if they come back.
   The RT statement always ends by exporting again, so nudges() is that
   statement said once more after a reload that changed the VRF's instance.
"""
_RT = ("rt vpn export ", "rt vpn both ", "route-target vpn export ",
       "route-target vpn both ")


def instances(lines):
    """
    [(first line's index, header, [statements above the families],
    {family header: [statements]})] for each `router bgp <AS> vrf <name>`.
    """
    out, cur, af = [], None, None
    for i, raw in enumerate(lines):
        s = raw.strip()
        if not raw[:1].isspace() and s.startswith("router "):
            w = s.split()
            cur = (i, s, [], {}) if w[1:2] == ["bgp"] and "vrf" in w else None
            af = None
            if cur:
                out.append(cur)
        elif cur is None or not s or s == "!":
            continue
        elif s.startswith("address-family "):
            af = cur[3].setdefault(s, [])
        elif s == "exit-address-family":
            af = None
        elif s == "exit":
            if af is None:
                cur = None
            af = None
        else:
            (cur[2] if af is None else af).append(s)
    return out


def router_id(lines):
    """The `bgp router-id` statement of the default instance, or None."""
    inside = False
    for raw in lines:
        s = raw.strip()
        if s.startswith("router "):
            w = s.split()
            inside = w[1:2] == ["bgp"] and "vrf" not in w and "view" not in w
        elif inside and s.startswith("bgp router-id "):
            return s
    return None


def with_router_id(lines):
    """
    `lines` with the default instance's router-id in each VRF instance that
    exports to the VPN and names none. Without one to give, as they were.
    """
    rid = router_id(lines)
    out = list(lines)
    if rid is None:
        return out
    for i, _head, above, families in reversed(instances(lines)):
        if any(s.startswith("bgp router-id ") for s in above):
            continue
        if any("export vpn" in body for body in families.values()):
            out.insert(i + 1, " " + rid)
    return out


def nudges(before, after):
    """
    [[command, ...]]: for each family of `after` that exports with an RT, in an
    instance that `before` did not hold exactly so, what makes bgpd export again.
    """
    had = {head: (above, fams) for _i, head, above, fams in instances(before)}
    out = []
    for _i, head, above, families in instances(after):
        old = had.get(head)
        if old and sorted(old[0]) == sorted(above) and \
                {k: sorted(v) for k, v in old[1].items()} == \
                {k: sorted(v) for k, v in families.items()}:
            continue
        for af, body in families.items():
            rt = [s for s in body if s.startswith(_RT)]
            if "export vpn" in body and rt:
                out.append(["configure terminal", head, af] + rt)
    return out
