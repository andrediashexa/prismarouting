#!/usr/bin/env python3
"""Drive a RouterOS CHR guest over its serial console, for lab/sdwan-chr.sh (#625).

    python3 sdwan_chr.py <unix socket> login
    python3 sdwan_chr.py <unix socket> run '<command>' ['<command>' ...]

`login` waits for the first boot's login prompt, logs in as admin with the
empty password the image ships with, declines the licence text and sets the
password the CHR then demands. `run` logs in again (the console session ends
with each call) and prints every command with what RouterOS answered.

The login name is "admin+ct": +c turns colours off and +t turns terminal
detection off, which is what makes RouterOS write plain lines to a socket that
answers no terminal queries.
"""
import re
import socket
import sys
import time

import pexpect
from pexpect import fdpexpect

PASSWORD = "sdwan-lab-625"
PROMPT = re.compile(r"\[admin@[^\]]+\] > ")


def connect(path):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(path)
    return s, fdpexpect.fdspawn(s.fileno(), timeout=30, encoding="utf-8",
                                codec_errors="replace")


def login(c, first):
    deadline = time.time() + (240 if first else 60)
    while time.time() < deadline:
        c.send("\r")
        i = c.expect([r"Login: ", PROMPT, pexpect.TIMEOUT], timeout=5)
        if i == 1:
            return
        if i == 0:
            break
    else:
        raise SystemExit("no login prompt on the CHR console")
    c.send("admin+ct\r")
    c.expect(r"Password: ")
    c.send(("" if first else PASSWORD) + "\r")
    while True:
        i = c.expect([r"software license\? \[Y/n\]: ", r"new password> ",
                      r"repeat new password> ", PROMPT, r"Login failed",
                      pexpect.TIMEOUT], timeout=30)
        if i == 0:
            c.send("n")
        elif i in (1, 2):
            c.send(PASSWORD + "\r")
        elif i == 3:
            return
        elif i == 4:
            raise SystemExit("CHR refused the login")
        else:
            raise SystemExit("CHR console stopped answering during login")


ESC = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b.")


def run(c, cmd, n):
    """One command, its output read up to a marker the next command prints.

    Waiting for the prompt alone was measured to be wrong: RouterOS redraws
    the prompt with the echoed command before the output, so each command's
    output was printed under the NEXT command."""
    marker = "@@%d@@" % n
    c.send(cmd + "\r")
    c.send(':put "%s"\r' % marker)
    # The marker line arrives as "\n\r@@n@@\r\n" (read off the socket).
    c.expect(r"\n\r?%s\r" % re.escape(marker), timeout=90)
    out = ESC.sub("", c.before).replace("\r", "")
    print("chr> " + cmd)
    for line in out.split("\n"):
        if not line.strip() or PROMPT.search(line) or marker in line:
            continue
        print("     " + line.rstrip())


# not a unit: talks to a CHR guest over a socket; lab/sdwan-chr.sh is its only caller
def main():
    path, verb = sys.argv[1], sys.argv[2]
    s, c = connect(path)
    try:
        login(c, first=(verb == "login"))
        for n, cmd in enumerate(sys.argv[3:]):
            run(c, cmd, n)
        c.send("/quit\r")
    finally:
        s.close()


if __name__ == "__main__":
    main()
