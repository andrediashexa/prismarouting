#!/usr/bin/env python3
"""
WireGuard's keys (#627), held to RFC 7748's own vectors.

X25519 is the one piece of the WireGuard tunnel the VTY computes itself -
the public key `show tunnel` prints for the operator to hand to the far end -
and a wrong ladder is not an error anywhere: it is a peer that is given the
wrong key and never completes a handshake. Section 5.2's two scalar
multiplications and section 6.1's key pair are what RFC 7748 publishes for
exactly this, and they are not anybody's real key.
"""
import base64
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import wgkeys as W  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if cond:
        print(f"  [ ok ] {msg}")
    else:
        print(f"  FAIL: {msg}")
        fail += 1


def h(s):
    return bytes.fromhex(s)


def b64(s):
    return base64.b64encode(h(s)).decode()


print("=== X25519, RFC 7748 section 5.2 ===")
check(W.x25519(
    h("a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4"),
    h("e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c"))
    == h("c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552"),
    "the first vector")

check(W.x25519(
    h("4b66e9d4d1b4673c5ad22691957d6af5c11b6421e0ea01d42ca4169e7918ba0d"),
    h("e5210f12786811d3f4b7959d0538ae2c31dbe7106fc03c3efc4cd549c715a493"))
    == h("95cbde9476e8907d7aade45cb4b873f88b595a68799fa152e6f8f7647aac7957"),
    "the second vector")
try:
    W.x25519(b"\0" * 31, b"\0" * 32)
    check(False, "a 31-byte scalar is refused")
except ValueError:
    check(True, "a 31-byte scalar is refused")

print("\n=== the section 6.1 key pair, through public_key() ===")
ALICE = "77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a"
ALICE_PUB = "8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eba4a98eaa9b4e6a"
BOB = "5dab087e624a8a4b79e17f8b83800ee66f3bb1292618b6fd1c2f8b27ff88e0eb"
BOB_PUB = "de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f"
check(W.public_key(b64(ALICE)) == b64(ALICE_PUB), "Alice's public key")
check(W.public_key(b64(BOB)) == b64(BOB_PUB), "Bob's public key")
check(W.x25519(h(ALICE), h(BOB_PUB)) == W.x25519(h(BOB), h(ALICE_PUB)),
      "and the shared secret both derive is one")
check(W.public_key("not a key") == "", "a non-key has no public key")
check(W.public_key("") == "", "nor does nothing")

print("\n=== key_from_text ===")
k = b64(ALICE)
check(W.key_from_text(k) == k, "a key reads as itself")
check(W.key_from_text(f"  {k}\n") == k, "stray whitespace is not part of it")
check(W.key_from_text(k[:-2]) is None, "a truncated key is not one")
check(W.key_from_text(base64.b64encode(b"x" * 31).decode()) is None,
      "nor 31 bytes")
check(W.key_from_text("!!!!") is None, "nor what is not base64")
check(W.key_from_text(None) is None, "nor nothing")

print("\n=== generate_private, generate_preshared ===")
a, b = W.generate_private(), W.generate_private()
check(a != b, "two keys are two keys")
raw = base64.b64decode(a)
check(len(raw) == 32 and raw[0] & 7 == 0 and raw[31] & 128 == 0
      and raw[31] & 64, "clamped as RFC 7748 section 5 says")
check(len(W.public_key(a)) == 44, "and it has a public key")
p = W.generate_preshared()
check(W.key_from_text(p) == p and p != W.generate_preshared(),
      "a preshared key is 32 random bytes, in base64")

print("\n=== _clamp ===")
check(W._clamp(b"\xff" * 32) == int.from_bytes(
    b"\xf8" + b"\xff" * 30 + b"\x7f", "little"), "the bits RFC 7748 names")

print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
