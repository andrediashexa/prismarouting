#!/usr/bin/env python3
"""
No tracked file names a customer: a trade name, an AS number, a management
network or a public range (#710), CHANGELOG.md included.

WHY. `appliance/build-iso.sh` copies docs/ into the medium, so a customer's
addresses in a document are published inside every ISO an operator downloads,
and the repository is the place a contributor pastes from.

This skipped CHANGELOG.md until 0.162.10, and an AS number stood there in
public for that reason. The history was rewritten to take it out.

THE VALUES ARE NOT HERE: tools/private_values.py says where they are and why
hashes of them were not enough. Without the list the tree is NOT checked, and
this says so rather than passing in silence; the detector is tested always.
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import private_values as pv  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print("  FAIL:", msg)
    else:
        print("  [ ok ]", msg)


print("=== the detector itself, on values of its own ===")
tmp = tempfile.mkdtemp()
lst = os.path.join(tmp, "values")
with open(lst, "w") as f:
    f.write("# a comment\nno tab here\na name\tExampleco\n"
            "an AS\t64511\na range\t203.0.\n")
vals = pv.load(lst)
check([k for k, _ in vals] == ["a name", "an AS", "a range"],
      "the list is read, comments and malformed lines left out")
check(pv.load(os.path.join(tmp, "none")) == [], "no list is an empty list")
check(pv.found(b"the EXAMPLECO box, _exampleco", vals) == ["a name"],
      "a name is found in any case and after an underscore")
check(pv.found(b"router bgp 64511\n203.0.113.9/28", vals)
      == ["a range", "an AS"], "an AS number and an address are found")
check(pv.found(b"164511 645110 1.203.0.113 203.0.x examplecorp", vals) == [],
      "a longer number, address or word is not")
os.environ["PRISMA_PRIVATE_VALUES"] = lst
check(pv.path() == lst, "PRISMA_PRIVATE_VALUES names the list")

print("=== a push, in a repository of its own ===")
env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
env.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
           GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com",
           GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")
for k in [k for k in os.environ if k.startswith("GIT_")]:
    del os.environ[k]
bare, work = os.path.join(tmp, "o.git"), os.path.join(tmp, "w")


def g(*a):
    return subprocess.run(["git", "-C", work, *a], env=env, check=True,
                          capture_output=True).stdout.decode().strip()


def commit(text, msg):
    with open(os.path.join(work, "f"), "w") as f:
        f.write(text)
    g("add", "f")
    g("commit", "-qm", msg)
    return g("rev-parse", "HEAD")


subprocess.run(["git", "init", "-q", "--bare", bare], env=env, check=True)
subprocess.run(["git", "init", "-q", work], env=env, check=True)
g("remote", "add", "origin", bare)
hook = os.path.join(work, ".git", "hooks", "pre-push")
os.makedirs(os.path.dirname(hook), exist_ok=True)
with open(hook, "w") as f:
    f.write(f'#!/bin/sh\nexec python3 "{ROOT}/tools/private_values.py" push\n')
os.chmod(hook, 0o755)


def pushed(*a):
    r = subprocess.run(["git", "-C", work, "push", "-q", "origin", *a],
                       env=env, capture_output=True)
    return r.returncode, r.stderr.decode()


commit("clean\n", "one")
rc, err = pushed("HEAD:refs/heads/a")
check(rc == 0, "a clean push goes through")
sha = commit("AS 64511\n", "two")
commit("clean again\n", "three")
rc, err = pushed("HEAD:refs/heads/a")
check(rc != 0 and "an AS" in err, "a value a later commit removed is refused")
check("64511" not in err, "the refusal does not print the value")
os.chdir(work)
objs = pv.objects([g("rev-parse", "HEAD")])
check(any(s == sha for s, _ in objs) and len(objs) == 6,
      "a push adds the removed commit too: two commits, two trees, two files")
check(list(pv.scan(objs, vals).values()) == [["an AS"]],
      "one object of them holds the value")
check(len(pv.scan(objs, [("any", pv.re.compile(b"."))], limit=1)) == 1,
      "the scan stops at its limit")
check(pv.git("rev-parse", "HEAD").decode().strip() == g("rev-parse", "HEAD"),
      "git() is git's own answer")
g("reset", "-q", "--hard", "HEAD~2")
g("tag", "-a", "v1", "-m", "for Exampleco")
rc, err = pushed("v1")
check(rc != 0 and "tag" in err, "a value in a tag's message is refused")
check(pv.push(["(delete) " + "0" * 40 + " refs/heads/a " + "1" * 40], vals)
      == {}, "deleting a branch publishes nothing")
env["PRISMA_PRIVATE_VALUES"] = os.path.join(tmp, "none")
rc, err = pushed("v1")
check(rc == 0 and "NOT checked" in err, "with no list a push is let by, and says so")
check(pv.main(["x"]) == 2, "a wrong call is told how")
os.chdir(ROOT)

print("=== the tracked files ===")
del os.environ["PRISMA_PRIVATE_VALUES"]
real = pv.load()
if not real:
    print(f"  NOT CHECKED: {pv.path()} is not on this machine")
else:
    bad = {}
    for f in pv.git("ls-files", "-z", cwd=ROOT).decode().split("\0"):
        try:
            with open(os.path.join(ROOT, f), "rb") as h:
                kinds = pv.found(h.read(), real)
        except (FileNotFoundError, IsADirectoryError):
            continue
        if kinds:
            bad[f] = kinds
    check(not bad, "no tracked file carries a private value"
          + ("" if not bad else ": " + "; ".join(
              f"{f} ({', '.join(k)})" for f, k in sorted(bad.items()))))

subprocess.run(["rm", "-rf", tmp])
print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
