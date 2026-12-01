#!/usr/bin/env python3
"""
WireGuard's keys (#627): read one, generate one, and derive the public key
an operator hands to the far end.

WHY HERE AND NOT `wg genkey`. The box has no wireguard-tools - the dataplane
image carries VPP and the management image the VTY, and neither installs
them - and VPP's own `generate-key` keeps the key it made inside the
dataplane, where only a dump asked with show_private_key gets it back. The
VTY is what writes the key into the configuration, so it is the VTY that
makes it: 32 bytes from the kernel's CSPRNG, clamped as RFC 7748 section 5
says, and the public half by X25519 against the base point 9.

X25519 IN PYTHON, and the cost of that is measured, not guessed: one scalar
multiplication of 255 ladder steps over Python's integers is a few
milliseconds, done once per key an operator asks for. It is not constant
time, and does not need to be: it runs on the box that owns the key, once,
on the operator's request - there is no oracle for anybody to time. The test
holds it to RFC 7748's own vectors (section 5.2 and the section 6.1 key
pair), so a mistake in the ladder is red in `make test`, not a peer that
never completes a handshake.
"""
import base64
import binascii
import os

#: The field prime 2^255 - 19 and the curve constant a24 = (486662 - 2) / 4.
_P = 2 ** 255 - 19
_A24 = 121665
#: A WireGuard key is 32 bytes; base64 makes that 44 characters ending in '='.
KEY_BYTES = 32


def _clamp(k: bytes) -> int:
    """The scalar `k` as RFC 7748 section 5 decodes it: little-endian, the
    three low bits cleared, bit 255 cleared and bit 254 set."""
    b = bytearray(k)
    b[0] &= 248
    b[31] &= 127
    b[31] |= 64
    return int.from_bytes(bytes(b), "little")


def x25519(k: bytes, u: bytes) -> bytes:
    """
    RFC 7748's X25519(k, u): the Montgomery ladder of section 5, with the
    u-coordinate's top bit masked as the RFC requires. Both arguments and
    the result are 32 bytes.
    """
    if len(k) != KEY_BYTES or len(u) != KEY_BYTES:
        raise ValueError("X25519 takes 32-byte scalars and coordinates")
    scalar = _clamp(k)
    x1 = int.from_bytes(u, "little") & ((1 << 255) - 1)
    x2, z2, x3, z3, swap = 1, 0, x1, 1, 0
    for t in range(254, -1, -1):
        bit = (scalar >> t) & 1
        swap ^= bit
        if swap:
            x2, x3, z2, z3 = x3, x2, z3, z2
        swap = bit
        a, b = (x2 + z2) % _P, (x2 - z2) % _P
        aa, bb = a * a % _P, b * b % _P
        e = (aa - bb) % _P
        c, d = (x3 + z3) % _P, (x3 - z3) % _P
        da, cb = d * a % _P, c * b % _P
        x3 = (da + cb) ** 2 % _P
        z3 = x1 * (da - cb) ** 2 % _P
        x2 = aa * bb % _P
        z2 = e * (aa + _A24 * e) % _P
    if swap:
        x2, z2 = x3, z3
    return (x2 * pow(z2, _P - 2, _P) % _P).to_bytes(KEY_BYTES, "little")


def key_from_text(text: str):
    """
    `text` as a WireGuard key in its canonical spelling - the base64 of 32
    bytes, 44 characters - or None. Canonical because the dataplane's dump
    gives the key back as bytes and the configuration compares text: a key
    typed with stray whitespace would otherwise differ from the running
    configuration on every commit.
    """
    try:
        raw = base64.b64decode(text.strip(), validate=True)
    except (binascii.Error, ValueError, AttributeError):
        return None
    if len(raw) != KEY_BYTES:
        return None
    return base64.b64encode(raw).decode()


def generate_private() -> str:
    """A new private key, clamped as `wg genkey` clamps it, in base64."""
    b = bytearray(os.urandom(KEY_BYTES))
    b[0] &= 248
    b[31] &= 127
    b[31] |= 64
    return base64.b64encode(bytes(b)).decode()


def generate_preshared() -> str:
    """A new preshared key: 32 random bytes, unclamped, as `wg genpsk`."""
    return base64.b64encode(os.urandom(KEY_BYTES)).decode()


def public_key(private: str) -> str:
    """The public key of `private` (base64), or "" when it is not a key."""
    key = key_from_text(private or "")
    if key is None:
        return ""
    base = (9).to_bytes(KEY_BYTES, "little")
    return base64.b64encode(x25519(base64.b64decode(key), base)).decode()
