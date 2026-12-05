#!/usr/bin/env python3
"""
prisma-pppoe-client: one pppd per WAN that dials by PPPoE (#643), in the
pppoe-client container, and what each says, written where the host's
watcher reads it.

WHAT IT IS. The VTY writes <wan>.options (pppd's options) and `secrets`
(the credentials, mode 0600) into the configuration directory the container
mounts read-only. This daemon runs `pppd file <wan>.options nodetach` for
each, with rp-pppoe on the WAN's Linux pair; starts one again when its
options or its credentials change, and stops one whose WAN no longer dials
(pppd sends PADT on its way out). pppd's own `persist` redials a session
that ends; this only restarts a pppd that exited.

WHAT IT WRITES, in the state directory, each file by one writer:

  <wan>.state   this daemon's: the pppd running (pid), the session id and
                the concentrator's MAC as pppd said them ("PPP session is
                N", "Connected to <mac> via interface ..."), and the last
                failure pppd reported, with when - rewritten every
                DAEMON_TICK, so a reader can tell a daemon that stopped;
  <wan>.ipcp    pppd's ip-up and ip-down (`hook`): up with the addresses
                and the resolvers IPCP agreed, or down. ip-up also takes
                the address off Linux's own ppp<n>, which keeps the link
                (LCP) and routes nothing: the dataplane carries the session
                (bpa_pppoe_client.c, lab/wan-pppoe-client-study.sh).

pppd's lines go to LOG_DIR/<wan>.log, each under the time it was read:
pppd's own logfile has no times, and "when did it last fail" is a question.

Every function that decides is pure and held by test/test_pppoed.py.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import select
import signal
import subprocess
import sys
import time

#: How often the daemon rereads its configuration and rewrites the states.
DAEMON_TICK = 1.0
#: A log larger than this keeps its newer half.
LOG_MAX = 512 * 1024
#: Seconds a pppd is given to send PADT and go, after SIGTERM.
STOP_GRACE = 5
#: A pppd that exits is started again after this (pppd's own holdoff is
#: for a session that ends; this is for a pppd that gave up).
RESTART_AFTER = 5

#: What pppd says, read for the state. The failures are what an operator
#: reads on `show pppoe client` as the last failure, in pppd's words.
_SESSION = re.compile(r"PPP session is (\d+)")
_CONNECTED = re.compile(r"Connected to ([0-9A-Fa-f:]{17}) via interface")
FAILURES = (
    re.compile(r"(PAP authentication failed)"),
    re.compile(r"(CHAP authentication failed(?:: .*)?)"),
    re.compile(r"(Timeout waiting for PAD[OS] packets)"),
    re.compile(r"(Unable to complete PPPoE Discovery)"),
    re.compile(r"(No response to \d+ echo-requests)"),
    re.compile(r"(LCP: timeout sending Config-Requests)"),
    re.compile(r"(LCP terminated by peer(?: \(.*\))?)"),
    # rp-pppoe's word for a PADT from the concentrator.
    re.compile(r"(Modem hangup)"),
    re.compile(r"(Received bad configure-rej, configure-nak or "
               r"configure-ack)"),
    re.compile(r"(PADS: Service-Name-Error.*)"),
    re.compile(r"(PADO: Service-Name-Error.*)"),
    re.compile(r"(Peer refused to agree to our IP address)"),
    re.compile(r"(Connection terminated)"),
)


def read_line_state(state: dict, line: str, now: float) -> dict:
    """`state` with what pppd's `line` says: the session, the concentrator,
    a failure (phase "failed", its reason and when). A new session clears
    the failure's phase, not its reason: the last failure stays the last
    failure until another comes."""
    out = dict(state)
    m = _SESSION.search(line)
    if m:
        out["session"] = int(m.group(1))
        out["phase"] = "dialling"
    m = _CONNECTED.search(line)
    if m:
        out["concentrator"] = m.group(1).lower()
    for rx in FAILURES:
        m = rx.search(line)
        if m:
            # "Connection terminated" follows every failure and every
            # ending: it is the reason only when nothing better was said
            # for this attempt.
            if m.group(1) == "Connection terminated" \
                    and out.get("phase") == "failed":
                break
            out["phase"] = "failed"
            out["reason"] = m.group(1).strip()
            out["reason_at"] = round(now, 3)
            break
    return out


def wan_of(filename: str):
    """The WAN a configuration file `filename` is for, or None."""
    if filename.endswith(".options") and len(filename) > 8 \
            and "/" not in filename and not filename.startswith("."):
        return filename[:-8]
    return None


_USER = re.compile(r'^user\s+"?([^"\s]+)"?\s*$', re.M)
_SECRET = re.compile(r'^"([^"]+)"\s+\*\s+"[^"]*"\s+\*\s*$', re.M)


def fingerprint(options: str, secrets: str) -> str:
    """What decides whether a WAN's pppd must start again: its options and
    the secrets line of its user - another WAN's password changing is not
    this one's business."""
    m = _USER.search(options or "")
    user = m.group(1) if m else ""
    line = ""
    for s in (secrets or "").splitlines():
        sm = _SECRET.match(s.strip())
        if sm and sm.group(1) == user:
            line = s.strip()
    return hashlib.sha256((options + "\0" + line).encode()).hexdigest()


def pppd_argv(pppd: str, conf_dir: str, wan: str, hooks: str) -> list:
    """The pppd a WAN runs: its options file, in the foreground (its lines
    on stdout, which this reads), ip-up and ip-down as this daemon's
    hooks, the WAN as ipparam and linkname. No credential: pppd reads them
    from the secrets the daemon copied to /etc/ppp."""
    return [pppd, "file", os.path.join(conf_dir, f"{wan}.options"),
            "nodetach", "ipparam", wan, "linkname", wan,
            "ip-up-script", os.path.join(hooks, "ip-up"),
            "ip-down-script", os.path.join(hooks, "ip-down")]


def hook_record(direction: str, env: dict, now: float) -> dict:
    """What the ip-up (`direction` "up") or ip-down hook writes to
    <wan>.ipcp, from pppd's environment: IPLOCAL, IPREMOTE, DNS1, DNS2,
    MACREMOTE (rp-pppoe's), IFNAME, PPPD_PID."""
    out = {"up": direction == "up", "at": round(now, 3),
           "pid": int(env.get("PPPD_PID") or 0) if str(
               env.get("PPPD_PID") or "").isdigit() else 0,
           "ifname": env.get("IFNAME", "")}
    if direction == "up":
        out.update(local=env.get("IPLOCAL", ""),
                   remote=env.get("IPREMOTE", ""),
                   dns=[d for d in (env.get("DNS1"), env.get("DNS2")) if d],
                   peer_mac=(env.get("MACREMOTE") or "").lower())
    return out


def write_json(path: str, data: dict):
    """`data` into `path` whole, by a rename, so a reader never sees half."""
    tmp = f"{path}.{os.getpid()}.new"
    with open(tmp, "w") as f:
        json.dump(data, f, sort_keys=True)
    os.replace(tmp, path)


def hook_script(python: str, me: str, state_dir: str, direction: str) -> str:
    """The script pppd runs as ip-up or ip-down: this file's `hook`, with
    the directory baked in - pppd runs its scripts with an environment of
    its own and nothing of this daemon's, a PATH included, and the hook
    runs `ip` (#645)."""
    return ("#!/bin/sh\nPATH=/usr/sbin:/usr/bin:/sbin:/bin\nexport PATH\n"
            f"exec {python} {me} hook {direction} "
            f"--state-dir {state_dir} \"$@\"\n")


def hooks_unrunnable(path: str) -> bool:
    """Is `path` on a mount the kernel will not execute from (#645)?"""
    try:
        return bool(os.statvfs(path).f_flag & os.ST_NOEXEC)
    except OSError:
        return False


# not a unit: it runs `ip` on a Linux interface; lab/pppoe-client.sh
# reads the address gone off ppp<n> after a session comes up
def flush_linux(ifname: str):
    """Linux's ppp<n> without its address: the link is pppd's, the routing
    the dataplane's, and the same address on two interfaces of the box
    would answer from Linux what the dataplane should."""
    if re.match(r"^ppp\d+$", ifname or ""):
        subprocess.run(["ip", "addr", "flush", "dev", ifname],
                       capture_output=True, timeout=10)


# not a unit: what pppd runs as ip-up and ip-down, reading its environment
# and writing a file; hook_record() is the decision, held by the suite
def hook_main(direction: str, state_dir: str, argv: list) -> int:
    """pppd's ip-up or ip-down: <wan>.ipcp written (the WAN is ipparam,
    pppd's sixth argument), and on up the address taken off ppp<n>."""
    wan = argv[5] if len(argv) >= 6 else ""
    if not wan or "/" in wan:
        return 1
    rec = hook_record(direction, dict(os.environ), time.time())
    if direction == "up":
        flush_linux(rec["ifname"])
    write_json(os.path.join(state_dir, f"{wan}.ipcp"), rec)
    return 0


class Daemon:
    """The pppds, one per WAN, and their states."""

    # not a unit: it holds the daemon's directories; driven by
    # lab/pppoe-client.sh, as every method below that starts a process
    def __init__(self, conf_dir, state_dir, log_dir, pppd, ppp_etc,
                 hooks_dir):
        self.conf_dir, self.state_dir = conf_dir, state_dir
        self.log_dir, self.pppd, self.ppp_etc = log_dir, pppd, ppp_etc
        self.runs = {}       # wan -> {"proc", "fp", "state", "buf"}
        self.waiting = {}    # wan -> when its pppd may start again
        # NOT UNDER THE STATE DIRECTORY (#645): that is the host's /run,
        # bind-mounted, and Debian mounts /run noexec. pppd executes its
        # ip-up directly, the kernel refused it ("Permission denied"), pppd
        # logged nothing, and on an installed box no session ever reached
        # the dataplane - measured against RouterOS 7.24.5 on 0.157.5.
        self.hooks = hooks_dir
        self.stopping = False

    # not a unit: it writes files the container's pppd runs
    def setup(self):
        """The directories, and the two hook scripts pppd runs."""
        for d in (self.state_dir, self.log_dir, self.hooks, self.ppp_etc):
            os.makedirs(d, exist_ok=True)
        for direction in ("up", "down"):
            path = os.path.join(self.hooks, f"ip-{direction}")
            with open(path, "w") as f:
                f.write(hook_script(sys.executable, os.path.abspath(__file__),
                                    self.state_dir, direction))
            os.chmod(path, 0o755)
        if hooks_unrunnable(self.hooks):
            print(f"pppoed: {self.hooks} is on a noexec mount: pppd cannot "
                  "run its ip-up, and no session will reach the dataplane",
                  file=sys.stderr, flush=True)

    # not a unit: it reads the mounted directory
    def wanted(self) -> dict:
        """{wan: fingerprint} of the configuration directory, and the
        secrets copied where pppd reads them (pap- and chap-secrets, 0600)
        when they changed."""
        try:
            names = sorted(os.listdir(self.conf_dir))
        except OSError:
            return {}
        try:
            with open(os.path.join(self.conf_dir, "secrets")) as f:
                secrets = f.read()
        except OSError:
            secrets = ""
        for name in ("pap-secrets", "chap-secrets"):
            path = os.path.join(self.ppp_etc, name)
            try:
                with open(path) as f:
                    same = f.read() == secrets
            except OSError:
                same = False
            if not same:
                fd = os.open(path + ".new", os.O_WRONLY | os.O_CREAT
                             | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w") as f:
                    f.write(secrets)
                os.replace(path + ".new", path)
        out = {}
        for name in names:
            wan = wan_of(name)
            if wan is None:
                continue
            try:
                with open(os.path.join(self.conf_dir, name)) as f:
                    out[wan] = fingerprint(f.read(), secrets)
            except OSError:
                continue
        return out

    # not a unit: it starts pppd
    def start(self, wan, fp):
        """A pppd for `wan`, its lines piped to this daemon."""
        state = {"phase": "dialling", "session": 0, "concentrator": ""}
        old = self.runs.get(wan)
        if old:
            state.update(reason=old["state"].get("reason", ""),
                         reason_at=old["state"].get("reason_at", 0))
        try:
            os.unlink(os.path.join(self.state_dir, f"{wan}.ipcp"))
        except OSError:
            pass
        proc = subprocess.Popen(
            pppd_argv(self.pppd, self.conf_dir, wan, self.hooks),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL)
        os.set_blocking(proc.stdout.fileno(), False)
        self.runs[wan] = {"proc": proc, "fp": fp, "state": state, "buf": b""}
        self.log(wan, f"== pppd {proc.pid} started")

    # not a unit: it signals pppd and waits for it
    def stop(self, wan):
        """`wan`'s pppd told to go (PADT), and killed if it will not."""
        run = self.runs.pop(wan, None)
        if not run:
            return
        proc = run["proc"]
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(STOP_GRACE)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        self.drain(wan, run)
        self.log(wan, f"== pppd {proc.pid} stopped")
        try:
            os.unlink(os.path.join(self.state_dir, f"{wan}.ipcp"))
        except OSError:
            pass

    # not a unit: it appends to the WAN's log file
    def log(self, wan, line):
        """One line of `wan`'s log, under the time it came; the newer half
        kept when the file grows past LOG_MAX."""
        path = os.path.join(self.log_dir, f"{wan}.log")
        try:
            if os.path.getsize(path) > LOG_MAX:
                with open(path, "rb") as f:
                    f.seek(-LOG_MAX // 2, os.SEEK_END)
                    tail = f.read()
                with open(path, "wb") as f:
                    f.write(tail[tail.find(b"\n") + 1:])
        except OSError:
            pass
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())
        with open(path, "a") as f:
            f.write(f"{stamp} {line}\n")

    # not a unit: it reads a pipe
    def drain(self, wan, run):
        """What `wan`'s pppd printed since the last read, logged and read
        into its state."""
        try:
            chunk = run["proc"].stdout.read() or b""
        except (OSError, ValueError):
            chunk = b""
        buf = run["buf"] + chunk
        *lines, run["buf"] = buf.split(b"\n")
        before = dict(run["state"])
        for raw in lines:
            line = raw.decode("utf-8", "replace").rstrip()
            if not line:
                continue
            self.log(wan, line)
            run["state"] = read_line_state(run["state"], line, time.time())
        # What changed is written now, not at the next tick: pppd's ip-up
        # writes its file at once, and a reader must not find the session
        # up before this file says which session it is.
        if run["state"] != before and wan in self.runs:
            self.write_states()

    # not a unit: it writes the state files
    def write_states(self):
        """Every WAN's <wan>.state, rewritten now."""
        now = round(time.time(), 3)
        for wan, run in self.runs.items():
            st = dict(run["state"])
            st.update(wan=wan, pid=run["proc"].pid
                      if run["proc"].poll() is None else 0, written=now)
            write_json(os.path.join(self.state_dir, f"{wan}.state"), st)

    # not a unit: the daemon's loop, for as long as the container runs
    def loop(self):
        """Read pppd's lines as they come, and every DAEMON_TICK what is
        configured: start, restart and stop to match it."""
        last = 0.0
        while not self.stopping:
            fds = {r["proc"].stdout.fileno(): w for w, r in self.runs.items()
                   if r["proc"].poll() is None}
            try:
                ready, _, _ = select.select(list(fds), [], [], 0.2)
            except (OSError, ValueError):
                ready = []
            for fd in ready:
                wan = fds[fd]
                if wan in self.runs:
                    self.drain(wan, self.runs[wan])
            now = time.time()
            if now - last < DAEMON_TICK:
                continue
            last = now
            want = self.wanted()
            for wan in sorted(set(self.runs) - set(want)):
                self.stop(wan)
                for ext in ("state", "ipcp"):
                    try:
                        os.unlink(os.path.join(self.state_dir,
                                               f"{wan}.{ext}"))
                    except OSError:
                        pass
            for wan, fp in sorted(want.items()):
                run = self.runs.get(wan)
                if run and run["fp"] != fp:
                    self.stop(wan)
                    run = None
                if run and run["proc"].poll() is not None:
                    self.drain(wan, run)
                    if wan not in self.waiting:
                        self.log(wan, f"== pppd {run['proc'].pid} exited "
                                 f"{run['proc'].returncode}")
                        self.waiting[wan] = now + RESTART_AFTER
                    if now < self.waiting[wan]:
                        continue
                    run = None
                if run is None:
                    self.waiting.pop(wan, None)
                    self.start(wan, fp)
            self.write_states()
        for wan in list(self.runs):
            self.stop(wan)


# not a unit: the process's entry; the daemon is driven by
# lab/pppoe-client.sh, the decisions by test/test_pppoed.py
def main(argv) -> int:
    """`pppoed.py run [--conf-dir D] [--state-dir D] [--log-dir D] [--pppd
    P]`, or `pppoed.py hook up|down --state-dir D <pppd's arguments>`."""
    opts = {"--conf-dir": "/etc/prisma-routing/pppoe-client",
            "--state-dir": "/run/prisma-routing/pppoe",
            "--log-dir": "/var/log/prisma-routing/pppoe-client",
            "--pppd": "/usr/sbin/pppd", "--ppp-etc": "/etc/ppp",
            "--hooks-dir": "/usr/local/lib/prisma-pppoe/hooks"}
    if argv[:1] == ["hook"] and len(argv) >= 4 and argv[2] == "--state-dir":
        return hook_main(argv[1], argv[3], argv[4:])
    if argv[:1] != ["run"]:
        print("usage: pppoed.py run [--conf-dir D] [--state-dir D] "
              "[--log-dir D] [--pppd P] | hook up|down --state-dir D ...",
              file=sys.stderr)
        return 2
    rest = argv[1:]
    while rest:
        if rest[0] in opts and len(rest) > 1:
            opts[rest[0]] = rest[1]
            rest = rest[2:]
        else:
            print(f"pppoed: unknown argument {rest[0]}", file=sys.stderr)
            return 2
    d = Daemon(opts["--conf-dir"], opts["--state-dir"], opts["--log-dir"],
               opts["--pppd"], opts["--ppp-etc"], opts["--hooks-dir"])
    d.setup()

    # not a unit: the SIGTERM handler, one assignment; lab/pppoe-client.sh
    # stops the daemon by it at every save/stop/load
    def _stop(*_):
        d.stopping = True
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    d.loop()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
