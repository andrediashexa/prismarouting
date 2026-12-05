#!/usr/bin/env python3
"""
The PPPoE client's daemon (#643, src/ike/pppoed.py): what it reads out of
pppd's lines, which files are a WAN's, when a pppd must start again, the
pppd it runs, and what pppd's ip-up and ip-down write - each with input
built by hand. What it does with processes, lab/pppoe-client.sh measures.

Every box was watched red against a mutation of the rule it reads, named
beside it, before the mutation was taken back out.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "ike"))
import pppoed as D  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if cond:
        print(f"  [ ok ] {msg}")
    else:
        print(f"  FAIL: {msg}")
        fail += 1


print("=== read_line_state: pppd's lines ===")
# Mutations shown red: "Connection terminated" taken over the reason it
# follows; the session read as hex.
st = {}
for line in ("Plugin rp-pppoe.so loaded.",
             "PPP session is 1234",
             "Connected to 02:FE:4C:1A:2B:3C via interface host-w1",
             "Using interface ppp0"):
    st = D.read_line_state(st, line, 10)
check(st == {"session": 1234, "phase": "dialling",
             "concentrator": "02:fe:4c:1a:2b:3c"},
      f"the session and the concentrator, as pppd says them: {st}")
st = D.read_line_state(st, "PAP authentication failed", 20)
st = D.read_line_state(st, "Connection terminated.", 21)
check(st["phase"] == "failed" and st["reason"] == "PAP authentication failed"
      and st["reason_at"] == 20,
      "a refusal, and the line after it is not the reason")
st = D.read_line_state(st, "PPP session is 1235", 30)
check(st["phase"] == "dialling" and st["reason"] == "PAP authentication "
      "failed", "a new session: dialling, the last failure kept")
for line, want in (("Timeout waiting for PADO packets",
                    "Timeout waiting for PADO packets"),
                   ("CHAP authentication failed: Access denied",
                    "CHAP authentication failed: Access denied"),
                   ("No response to 3 echo-requests",
                    "No response to 3 echo-requests"),
                   ("LCP terminated by peer", "LCP terminated by peer")):
    check(D.read_line_state({}, line, 1).get("reason") == want, want)
check(D.read_line_state({}, "Connection terminated.", 1)["reason"]
      == "Connection terminated", "terminated with nothing before it")
check("reason" not in D.read_line_state({}, "local  IP address 1.2.3.4", 1),
      "an ordinary line is no failure")

print("\n=== wan_of, fingerprint ===")
# Mutation shown red: another user's password in this WAN's fingerprint.
check(D.wan_of("ens19.options") == "ens19"
      and D.wan_of("ens20.100.options") == "ens20.100"
      and D.wan_of("secrets") is None and D.wan_of(".options") is None
      and D.wan_of(".x.options") is None, "wan_of")
opt = 'plugin rp-pppoe.so\nnic-ens19\nuser "bob"\n'
sec = '# x\n"bob" * "pw" *\n"amy" * "a" *\n'
f0 = D.fingerprint(opt, sec)
check(D.fingerprint(opt, sec.replace('"a"', '"b"')) == f0,
      "another WAN's password is not this one's business")
check(D.fingerprint(opt, sec.replace('"pw"', '"pw2"')) != f0,
      "its own password is")
check(D.fingerprint(opt + "holdoff 9\n", sec) != f0, "and its options")

print("\n=== pppd_argv, hook_script, hook_record ===")
argv = D.pppd_argv("/usr/sbin/pppd", "/c", "ens19", "/r/.hooks")
check(argv[:4] == ["/usr/sbin/pppd", "file", "/c/ens19.options", "nodetach"]
      and argv[argv.index("ipparam") + 1] == "ens19"
      and argv[argv.index("ip-up-script") + 1] == "/r/.hooks/ip-up"
      and not any("pw" in a for a in argv), "pppd's argv: no credential")
hs = D.hook_script("/usr/bin/python3", "/x/pppoed.py", "/r", "up")
check(hs.startswith("#!/bin/sh\n") and "hook up --state-dir /r" in hs,
      "the hook knows its directory")
# #645: pppd runs its scripts with an environment of its own, and the hook
# runs `ip`. Mutation shown red: no PATH in the script.
check("PATH=/usr/sbin:/usr/bin:/sbin:/bin" in hs and "export PATH" in hs,
      "the hook brings its own PATH")

print("\n=== hooks_unrunnable (#645) ===")
# The host's /run, bind-mounted, is noexec on Debian: pppd's ip-up there was
# refused and no session reached the dataplane. /proc is mounted noexec
# everywhere this suite runs, and a directory of this suite's own is not.
import tempfile as _tf
check(D.hooks_unrunnable("/proc") is True, "a noexec mount is seen as one")
check(D.hooks_unrunnable(_tf.mkdtemp()) is False, "an ordinary one is not")
check(D.hooks_unrunnable("/nonexistent/x") is False,
      "a path that is not there is not called noexec")
env = {"IPLOCAL": "100.64.0.10", "IPREMOTE": "100.64.0.1",
       "DNS1": "192.0.2.53", "MACREMOTE": "02:FE:4C:1A:2B:3C",
       "IFNAME": "ppp0", "PPPD_PID": "40"}
r = D.hook_record("up", env, 5)
check(r == {"up": True, "at": 5, "pid": 40, "ifname": "ppp0",
            "local": "100.64.0.10", "remote": "100.64.0.1",
            "dns": ["192.0.2.53"], "peer_mac": "02:fe:4c:1a:2b:3c"},
      f"ip-up: {r}")
r = D.hook_record("down", {"PPPD_PID": "x"}, 6)
check(r == {"up": False, "at": 6, "pid": 0, "ifname": ""}, f"ip-down: {r}")

print("\n=== write_json ===")
d = tempfile.mkdtemp(prefix="test-pppoed-")
p = os.path.join(d, "w.state")
D.write_json(p, {"a": 1})
check(json.load(open(p)) == {"a": 1} and os.listdir(d) == ["w.state"],
      "written whole, nothing left beside it")

print("\n=== main: what it refuses ===")
check(D.main([]) == 2 and D.main(["run", "--weather", "x"]) == 2,
      "no verb, or a word it does not take")

print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
