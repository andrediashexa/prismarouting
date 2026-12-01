"""
A client of strongSwan's vici protocol, the few requests prisma-ike-sync
makes (#628): `list-sas` (streamed as `list-sa` events), `stats`,
`terminate` and `initiate`.

WHY NOT swanctl --raw. Its output is the message printed with no quoting,
so an identity such as a certificate's "C=BR, O=Lab, CN=a" cannot be told
from two keys; the wire format is length-prefixed and can. Debian 12
packages no Python binding (python3-vici is not in bookworm), and the
protocol is small enough to speak here: strongSwan's
src/libcharon/plugins/vici/README.md is the specification.

    transport   u32 length (network order), then the packet
    packet      u8 type; for a named type a u8 length and the name; the body
    body        SECTION_START u8-len name | SECTION_END
                KEY_VALUE u8-len key, u16-len value
                LIST_START u8-len name | LIST_ITEM u16-len value | LIST_END
"""

from __future__ import annotations

import socket
import struct

CMD_REQUEST, CMD_RESPONSE, CMD_UNKNOWN = 0, 1, 2
EVENT_REGISTER, EVENT_UNREGISTER, EVENT_CONFIRM, EVENT_UNKNOWN, EVENT = \
    3, 4, 5, 6, 7
SECTION_START, SECTION_END, KEY_VALUE = 1, 2, 3
LIST_START, LIST_ITEM, LIST_END = 4, 5, 6
NAMED = (CMD_REQUEST, EVENT_REGISTER, EVENT_UNREGISTER, EVENT)


def encode(message: dict) -> bytes:
    """A message body: a dict of strings, lists of strings and dicts."""
    out = b""
    for k, v in message.items():
        key = k.encode()
        if isinstance(v, dict):
            out += bytes([SECTION_START, len(key)]) + key + encode(v) + \
                bytes([SECTION_END])
        elif isinstance(v, (list, tuple)):
            out += bytes([LIST_START, len(key)]) + key
            for item in v:
                b = str(item).encode()
                out += bytes([LIST_ITEM]) + struct.pack("!H", len(b)) + b
            out += bytes([LIST_END])
        else:
            b = str(v).encode()
            out += bytes([KEY_VALUE, len(key)]) + key + \
                struct.pack("!H", len(b)) + b
    return out


def decode(body: bytes) -> dict:
    """A message body as nested dicts, lists and strings."""
    root = {}
    stack = [root]
    lst = None
    off = 0
    while off < len(body):
        t = body[off]
        off += 1
        if t in (SECTION_START, KEY_VALUE, LIST_START):
            n = body[off]
            name = body[off + 1:off + 1 + n].decode(errors="replace")
            off += 1 + n
        if t == SECTION_START:
            sect = {}
            stack[-1][name] = sect
            stack.append(sect)
        elif t == SECTION_END:
            if len(stack) == 1:
                raise ValueError("vici: unbalanced section end")
            stack.pop()
        elif t == KEY_VALUE:
            n = struct.unpack_from("!H", body, off)[0]
            stack[-1][name] = body[off + 2:off + 2 + n].decode(
                errors="replace")
            off += 2 + n
        elif t == LIST_START:
            lst = []
            stack[-1][name] = lst
        elif t == LIST_ITEM:
            n = struct.unpack_from("!H", body, off)[0]
            if lst is None:
                raise ValueError("vici: list item outside a list")
            lst.append(body[off + 2:off + 2 + n].decode(errors="replace"))
            off += 2 + n
        elif t == LIST_END:
            lst = None
        else:
            raise ValueError(f"vici: element type {t}")
    return root


def packet(ptype: int, name: str = "", body: dict | None = None) -> bytes:
    """One packet with its length prefix."""
    p = bytes([ptype])
    if ptype in NAMED:
        n = name.encode()
        p += bytes([len(n)]) + n
    p += encode(body or {})
    return struct.pack("!I", len(p)) + p


def split_packet(data: bytes):
    """(type, name, body dict) of one packet without its length prefix."""
    ptype, off, name = data[0], 1, ""
    if ptype in NAMED:
        n = data[1]
        name = data[2:2 + n].decode(errors="replace")
        off = 2 + n
    return ptype, name, decode(data[off:])


class Session:
    """One connection to charon's vici socket."""

    def __init__(self, path: str, timeout: float = 10.0):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(timeout)
        self.sock.connect(path)

    def close(self):
        """Close the socket."""
        self.sock.close()

    def _recv_exact(self, n: int) -> bytes:
        """Exactly `n` bytes, or an error when the socket closes first."""
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("vici: closed")
            buf += chunk
        return buf

    def _recv(self):
        """The next packet, split."""
        n = struct.unpack("!I", self._recv_exact(4))[0]
        return split_packet(self._recv_exact(n))

    def request(self, cmd: str, body: dict | None = None) -> dict:
        """A command and its response."""
        self.sock.sendall(packet(CMD_REQUEST, cmd, body))
        ptype, _, resp = self._recv()
        if ptype != CMD_RESPONSE:
            raise ValueError(f"vici: {cmd} unknown")
        return resp

    def streamed(self, cmd: str, event: str, body: dict | None = None):
        """([event bodies], response) of a command that streams events."""
        self.sock.sendall(packet(EVENT_REGISTER, event))
        if self._recv()[0] != EVENT_CONFIRM:
            raise ValueError(f"vici: event {event} refused")
        self.sock.sendall(packet(CMD_REQUEST, cmd, body))
        got = []
        while True:
            ptype, name, b = self._recv()
            if ptype == EVENT and name == event:
                got.append(b)
            elif ptype == CMD_RESPONSE:
                resp = b
                break
            elif ptype == CMD_UNKNOWN:
                raise ValueError(f"vici: {cmd} unknown")
        self.sock.sendall(packet(EVENT_UNREGISTER, event))
        self._recv()
        return got, resp


def list_sas(path: str) -> list:
    """[(connection name, IKE SA section)] of every IKE SA charon holds -
    a list, since during an IKE rekey one connection has two."""
    s = Session(path)
    try:
        events, _ = s.streamed("list-sas", "list-sa")
    finally:
        s.close()
    return [(name, sect) for ev in events for name, sect in ev.items()]
