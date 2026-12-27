#!/usr/bin/env python3
"""
RSVP-TE in the VTY (#740): src/prismash/trafficeng.py, the statements under
`mpls traffic-eng`, the rule a saved file is read by, the commit's refusals,
the file the service reads and the screen.

Each behaviour, shown red by a mutation:

  * the prompt and the saved file go through one rule (mutation: a refresh of
    0 taken, which the service would read as "refresh never");
  * a path that does not end at the destination is refused at commit, not
    per statement, so the two can be typed in either order (mutation: check()
    comparing the first hop);
  * a tunnel with no path is not written for the service to signal (mutation:
    document() listing every tunnel);
  * removing the last statement removes the file (mutation: write_conf()
    leaving an empty one, which a stopped service reads as "tear all down"
    when the box has no RSVP at all);
  * `no mpls traffic-eng tunnel X` takes the tunnel and its prefixes out
    (mutation: stage() clearing only the destination).
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "prismash"))
import io  # noqa: E402
import contextlib  # noqa: E402
import prismash  # noqa: E402
import trafficeng as te  # noqa: E402
from config import Config  # noqa: E402

FAILED = []


def check(name, ok, detail=""):
    print(f"  [{' ok ' if ok else 'FAIL'}] {name}")
    if not ok:
        FAILED.append(name)
        if detail:
            print(f"         {detail}")


def put(held, *statements):
    """Stage each statement; the first refusal, or None."""
    for s in statements:
        why = te.stage(held, s.split())
        if why:
            return why
    return None


def built():
    held = te.empty()
    why = put(held, "mpls traffic-eng router-id 10.0.0.1",
              "mpls traffic-eng tunnel to-tail destination 10.0.1.2",
              "mpls traffic-eng tunnel to-tail path 10.0.0.2 10.0.1.2",
              "mpls traffic-eng tunnel to-tail steer 10.8.8.8",
              "mpls traffic-eng tunnel to-tail refresh 9")
    assert why is None, why
    return held


def main():
    print("the statements")
    h = built()
    t = h["tunnels"]["to-tail"]
    check("a host address is steered as a /32", t["steer"] == ["10.8.8.8/32"])
    check("the refresh is held as a number", t["refresh"] == 9)
    check("a clean model has nothing to refuse", te.check(h) == [])
    check("the file's lines read back to the same model", _roundtrip(h))

    print("refusals, one rule for the prompt and the file")
    for text, word in (
            ("mpls traffic-eng router-id 10.0.0", "router-id"),
            ("mpls traffic-eng router-id", "router-id"),
            ("mpls traffic-eng tunnel bad/name destination 10.0.0.1", "name"),
            ("mpls traffic-eng tunnel t destination x", "destination"),
            ("mpls traffic-eng tunnel t path 10.0.0.2 nope", "path"),
            ("mpls traffic-eng tunnel t steer 10.0.0.0/33", "steer"),
            ("mpls traffic-eng tunnel t refresh 0", "refresh"),
            ("mpls traffic-eng tunnel t refresh 99999", "refresh"),
            ("mpls traffic-eng tunnel t refresh x", "refresh"),
            ("mpls traffic-eng tunnel", "tunnel"),
            ("mpls traffic-eng bogus", "tunnel"),
            ("mpls traffic-eng", "tunnel"),
            ("no mpls traffic-eng tunnel ghost", "ghost")):
        why = te.stage(te.empty(), text.split())
        check(f"'{text}' is refused", bool(why) and word in why, str(why))
    probe = te.empty()
    te.stage(probe, "mpls traffic-eng tunnel t refresh 0".split())
    check("a refused statement leaves no empty tunnel behind", not probe["tunnels"])
    long = " ".join(f"10.0.0.{n}" for n in range(1, te.HOPS_MAX + 2))
    check("a path of too many hops is refused",
          "hops" in (te.stage(te.empty(), f"mpls traffic-eng tunnel t path {long}".split()) or ""))
    full = te.empty()
    for n in range(te.TUNNELS_MAX):
        full["tunnels"][f"t{n}"] = te.new_tunnel()
    check("a box signals a limited number of tunnels",
          "at most" in (te.stage(full, "mpls traffic-eng tunnel more refresh 5".split()) or ""))
    crowd = te.empty()
    put(crowd, "mpls traffic-eng tunnel t refresh 5")
    crowd["tunnels"]["t"]["steer"] = [f"10.{n}.0.0/16" for n in range(te.STEER_MAX)]
    check("a tunnel steers a limited number of prefixes",
          "at most" in (te.stage(crowd, "mpls traffic-eng tunnel t steer 10.250.0.0/16".split()) or ""))

    print("removal")
    h = built()
    check("no steer takes that prefix out",
          put(h, "no mpls traffic-eng tunnel to-tail steer 10.8.8.8") is None
          and h["tunnels"]["to-tail"]["steer"] == [])
    check("no steer of one not steered says so",
          "not steered" in (te.stage(h, "no mpls traffic-eng tunnel to-tail steer 1.1.1.1".split()) or ""))
    for what, key in (("destination", "destination"), ("path", "path")):
        put(h, f"no mpls traffic-eng tunnel to-tail {what}")
        check(f"no {what} empties it", not h["tunnels"]["to-tail"][key])
    put(h, "no mpls traffic-eng tunnel to-tail refresh")
    check("no refresh is the default", h["tunnels"]["to-tail"]["refresh"] == te.REFRESH)
    h = built()
    check("no tunnel takes the whole tunnel",
          put(h, "no mpls traffic-eng tunnel to-tail") is None and not h["tunnels"])
    put(h, "no mpls traffic-eng router-id")
    check("no router-id empties it", h["router-id"] == "")
    h = built()
    check("no mpls traffic-eng takes everything", put(h, "no mpls traffic-eng") is None
          and te.is_empty(h))

    print("what a commit refuses")
    h = te.empty()
    put(h, "mpls traffic-eng tunnel t destination 10.0.1.2")
    why = te.check(h)
    check("a tunnel without a router-id", any("router-id" in w for w in why), str(why))
    check("a tunnel without a path", any("no path" in w for w in why), str(why))
    put(h, "mpls traffic-eng router-id 10.0.0.1", "mpls traffic-eng tunnel t path 10.0.0.2")
    why = te.check(h)
    check("a path that ends elsewhere than the destination",
          any("ends at 10.0.0.2" in w for w in why), str(why))
    h2 = te.empty()
    put(h2, "mpls traffic-eng router-id 10.0.0.1", "mpls traffic-eng tunnel t path 10.0.1.2")
    check("a tunnel without a destination", any("no destination" in w for w in te.check(h2)))

    print("the file the service reads")
    h = built()
    put(h, "mpls traffic-eng tunnel half destination 10.0.9.9")
    doc = te.document(h)
    check("only a whole tunnel is handed to the service",
          [x["name"] for x in doc["tunnels"]] == ["to-tail"], str(doc))
    check("its fields are the service's own words",
          doc["tunnels"][0] == {"name": "to-tail", "destination": "10.0.1.2",
                                "hops": ["10.0.0.2", "10.0.1.2"],
                                "prefixes": ["10.8.8.8/32"], "refresh": 9}
          and doc["router-id"] == "10.0.0.1", str(doc))
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "etc", "rsvp.json")
        ok, said = te.write_conf(h, path)
        with open(path) as f:
            on_disk = json.load(f)
        check("write_conf writes it, creating the directory", ok and on_disk == doc, said)
        check("no temporary file is left", os.listdir(os.path.dirname(path)) == ["rsvp.json"])
        check("read_conf reads back what write_conf wrote", te.read_conf(path) == h
              or te.read_conf(path) == {**h, "tunnels": {k: v for k, v in h["tunnels"].items()
                                                         if v["destination"] and v["path"]}})
        with open(path, "w") as f:
            f.write("[1, 2")
        check("a file that is not JSON is no configuration", te.read_conf(path) == te.empty())
        with open(path, "w") as f:
            f.write('{"tunnels": [{"nonsense": 1}]}')
        check("a file of another shape is no configuration", te.read_conf(path) == te.empty())
        te.write_conf(h, path)
        ok, said = te.write_conf(te.empty(), path)
        check("an empty model removes the file", ok and not os.path.exists(path), said)
        ok, said = te.write_conf(te.empty(), path)
        check("and removing it again is not an error", ok, said)
        ok, said = te.write_conf(h, "/proc/nope/rsvp.json")
        check("a directory that cannot be written says so", not ok and "could not write" in said, said)

    print("the screen")
    check("no state is an empty list",
          te.state("/nonexistent/state.json") == [])
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "state.json")
        with open(path, "w") as f:
            f.write("not json")
        check("a state file that is not JSON is an empty list", te.state(path) == [])
        with open(path, "w") as f:
            json.dump({"a": 1}, f)
        check("a state file that is not a list is an empty list", te.state(path) == [])
        rows = [{"name": "to-tail", "role": "ingress", "state": "up",
                 "destination": "10.0.1.2", "in": None, "out": 1000,
                 "next": "10.0.0.2"},
                {"name": "x", "role": "transit", "state": "up",
                 "destination": "10.0.1.2", "in": 1000, "out": 3, "next": None}]
        with open(path, "w") as f:
            json.dump(rows, f)
        check("a state file is read", te.state(path) == rows)
    check("a label is '-' for none and 'pop' for implicit null",
          (te.label(None), te.label(3), te.label(1000)) == ("-", "pop", "1000"))
    out = te.show_lines(rows)
    check("a row for each LSP and a header", len(out) == 3 and out[0].startswith("name"))
    check("the head's row names its out label and next hop",
          "1000" in out[1] and "10.0.0.2" in out[1], out[1])
    check("the transit's row shows the pop", " pop " in out[2] + " ", out[2])
    check("every row fits a 79-column console", all(len(x) <= 79 for x in out))
    check("none is said in words", te.show_lines([]) == ["no label switched path"])

    print("the unit of what is a prefix and a tunnel statement")
    check("_prefix4: a host is a /32, a prefix is itself, a mask is refused",
          (te._prefix4("10.1.1.1"), te._prefix4("10.1.0.0/16"),
           te._prefix4("10.1.0.0/33")) == ("10.1.1.1/32", "10.1.0.0/16", None))
    t0 = te.new_tunnel()
    check("_tunnel_statement: one statement on one tunnel",
          te._tunnel_statement(t0, "t", "refresh", ["7"], False) is None
          and t0["refresh"] == 7
          and te._tunnel_statement(t0, "t", "ttl", ["7"], False) == te.TUNNEL_SAYS)

    print("the VTY: the prompt, the commit, the screen")
    sh = prismash.Shell()
    sh.caps = {prismash.CAP_ALL}
    sh.booting = False
    sh.mode = "config"
    sh.candidate = Config.parse("")
    for line in ("mpls traffic-eng router-id 10.0.0.1",
                 "mpls traffic-eng tunnel to-tail destination 10.0.1.2",
                 "mpls traffic-eng tunnel to-tail path 10.0.0.2 10.0.1.2",
                 "mpls traffic-eng tunnel to-tail steer 10.8.8.8/32"):
        sh.feed(line)
    check("typed at the prompt it is held", sh.candidate.te == built_without_refresh(),
          str(sh.candidate.te))
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        sh.feed("mpls traffic-eng tunnel to-tail refresh 0")
    check("a refusal at the prompt says what it is", "not taken" in out.getvalue()
          and "refresh" in out.getvalue(), out.getvalue())
    saved = "\n".join(sh.candidate.render_lines()
                      if hasattr(sh.candidate, "render_lines") else te.lines(sh.candidate.te))
    check("it is in what a configuration carries", "mpls traffic-eng router-id 10.0.0.1" in saved)
    back = Config.parse("\n".join(te.lines(sh.candidate.te)) + "\n")
    check("and a file with it reads back whole", not back.unknown and back.te == sh.candidate.te,
          str(back.unknown))
    bad_file = Config.parse("mpls traffic-eng tunnel t refresh 0\n")
    check("a file that says what the prompt refuses is not read",
          bool(bad_file.unknown) and not bad_file.te["tunnels"], str(bad_file.unknown))
    d = Config.parse("").delta_to(back)
    check("a delta that adds a tunnel is te_changed, an administrator's",
          d["te_changed"] and "te_changed" in prismash.DELTA_ADMIN)
    check("the same twice is no change", not back.delta_to(back)["te_changed"])
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        good = sh.check_te(back)
        half = Config.parse("mpls traffic-eng tunnel t destination 10.0.1.2\n")
        bad = sh.check_te(half)
    check("commit check: a whole tunnel passes and a half one is refused, saying why",
          good is True and bad is False and "router-id" in out.getvalue(), out.getvalue())
    with tempfile.TemporaryDirectory() as tdir:
        te.PATH = os.path.join(tdir, "rsvp.json")
        te.STATE_PATH = os.path.join(tdir, "state.json")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            wrote = sh.apply_te(back)
            shown = io.StringIO()
        check("apply_te writes the file the service reads",
              wrote is True and json.load(open(te.PATH))["tunnels"][0]["name"] == "to-tail",
              out.getvalue())
        with contextlib.redirect_stdout(shown):
            sh.show_te()
        check("show mpls traffic-eng tunnel with no service state says none",
              shown.getvalue() == "no label switched path\n", shown.getvalue())
        with open(te.STATE_PATH, "w") as f:
            json.dump([{"name": "to-tail", "role": "ingress", "state": "up",
                        "destination": "10.0.1.2", "in": None, "out": 1000,
                        "next": "10.0.0.2"}], f)
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            sh.feed("show mpls traffic-eng tunnel")
        check("and with it, a row", "to-tail" in shown.getvalue() and "1000" in shown.getvalue(),
              shown.getvalue())
        te.PATH = "/proc/nope/rsvp.json"
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            failed = sh.apply_te(back)
        check("a file that cannot be written refuses the commit", failed is False
              and "not applied" in out.getvalue(), out.getvalue())

    print("the API's reading")
    import apiserver  # noqa: E402
    with tempfile.TemporaryDirectory() as tdir:
        te.STATE_PATH = os.path.join(tdir, "state.json")
        with open(te.STATE_PATH, "w") as f:
            json.dump(rows, f)
        got = apiserver.rsvp_of(None)
    check("rsvp_of: labels as numbers, 0 for none, the hops as strings",
          got[0]["label_out"] == 1000 and got[0]["label_in"] == 0
          and got[1]["label_out"] == 3 and got[1]["next_hop"] == ""
          and got[0]["next_hop"] == "10.0.0.2", str(got))

    print()
    if FAILED:
        print(f"{len(FAILED)} FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


def built_without_refresh():
    """What the four statements typed at the prompt make."""
    held = built()
    held["tunnels"]["to-tail"]["refresh"] = te.REFRESH
    return held


def _roundtrip(held):
    back = te.empty()
    for line in te.lines(held):
        if te.stage(back, line.split()):
            return False
    return back == held


if __name__ == "__main__":
    sys.exit(main())
