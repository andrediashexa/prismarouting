//! WireGuard's keys (#627): read one, generate one, and derive the public key
//! an operator hands to the far end. Port of src/prismash/wgkeys.py.
//!
//! X25519 here, as in the original, is RFC 7748 section 5's Montgomery ladder
//! over big integers. It is not constant time and does not need to be: it
//! runs once per key an operator asks for, on the box that owns the key.

use base64::alphabet::STANDARD;
use base64::engine::{DecodePaddingMode, GeneralPurpose, GeneralPurposeConfig};
use base64::Engine;
use num_bigint::BigUint;
use std::io::Read;

/// A WireGuard key is 32 bytes; base64 makes that 44 characters ending in '='.
pub const KEY_BYTES: usize = 32;
/// The curve constant a24 = (486662 - 2) / 4.
pub const A24: u32 = 121665;

/// Python's `base64.b64decode(..., validate=True)`: the standard alphabet,
/// padding required, trailing bits not checked.
const PY_B64: GeneralPurpose = GeneralPurpose::new(
    &STANDARD,
    GeneralPurposeConfig::new()
        .with_decode_allow_trailing_bits(true)
        .with_decode_padding_mode(DecodePaddingMode::RequireCanonical),
);

/// The field prime 2^255 - 19.
pub fn p() -> BigUint {
    (BigUint::from(1u8) << 255u32) - BigUint::from(19u8)
}

/// The scalar `k` as RFC 7748 section 5 decodes it: little-endian, the three
/// low bits cleared, bit 255 cleared and bit 254 set.
pub fn clamp(k: &[u8; KEY_BYTES]) -> BigUint {
    let mut b = *k;
    b[0] &= 248;
    b[31] &= 127;
    b[31] |= 64;
    BigUint::from_bytes_le(&b)
}

fn sub_mod(a: &BigUint, b: &BigUint, p: &BigUint) -> BigUint {
    ((a % p) + p - (b % p)) % p
}

/// RFC 7748's X25519(k, u). Both arguments and the result are 32 bytes.
pub fn x25519(k: &[u8], u: &[u8]) -> Result<[u8; KEY_BYTES], &'static str> {
    if k.len() != KEY_BYTES || u.len() != KEY_BYTES {
        return Err("X25519 takes 32-byte scalars and coordinates");
    }
    let p = p();
    let scalar = clamp(k.try_into().unwrap());
    let mask = (BigUint::from(1u8) << 255u32) - BigUint::from(1u8);
    let x1 = BigUint::from_bytes_le(u) & mask;
    let one = BigUint::from(1u8);
    let (mut x2, mut z2, mut x3, mut z3) = (one.clone(), BigUint::ZERO, x1.clone(), one);
    let mut swap = false;
    for t in (0..=254u64).rev() {
        let bit = scalar.bit(t);
        swap ^= bit;
        if swap {
            std::mem::swap(&mut x2, &mut x3);
            std::mem::swap(&mut z2, &mut z3);
        }
        swap = bit;
        let a = (&x2 + &z2) % &p;
        let b = sub_mod(&x2, &z2, &p);
        let aa = &a * &a % &p;
        let bb = &b * &b % &p;
        let e = sub_mod(&aa, &bb, &p);
        let c = (&x3 + &z3) % &p;
        let d = sub_mod(&x3, &z3, &p);
        let da = &d * &a % &p;
        let cb = &c * &b % &p;
        let s = (&da + &cb) % &p;
        x3 = &s * &s % &p;
        let m = sub_mod(&da, &cb, &p);
        z3 = &x1 * (&m * &m) % &p;
        x2 = &aa * &bb % &p;
        z2 = &e * ((&aa + BigUint::from(A24) * &e) % &p) % &p;
    }
    if swap {
        x2 = x3;
        z2 = z3;
    }
    let r = x2 * z2.modpow(&(&p - BigUint::from(2u8)), &p) % &p;
    let mut out = [0u8; KEY_BYTES];
    let bytes = r.to_bytes_le();
    out[..bytes.len()].copy_from_slice(&bytes);
    Ok(out)
}

/// `text` as a WireGuard key in its canonical spelling - the base64 of 32
/// bytes, 44 characters - or None.
pub fn key_from_text(text: &str) -> Option<String> {
    let raw = PY_B64.decode(crate::pyval::strip(text)).ok()?;
    if raw.len() != KEY_BYTES {
        return None;
    }
    Some(base64::engine::general_purpose::STANDARD.encode(raw))
}

fn urandom() -> [u8; KEY_BYTES] {
    let mut b = [0u8; KEY_BYTES];
    std::fs::File::open("/dev/urandom")
        .and_then(|mut f| f.read_exact(&mut b))
        .expect("the kernel's CSPRNG is readable");
    b
}

/// A new private key, clamped as `wg genkey` clamps it, in base64.
pub fn generate_private() -> String {
    let mut b = urandom();
    b[0] &= 248;
    b[31] &= 127;
    b[31] |= 64;
    base64::engine::general_purpose::STANDARD.encode(b)
}

/// A new preshared key: 32 random bytes, unclamped, as `wg genpsk`.
pub fn generate_preshared() -> String {
    base64::engine::general_purpose::STANDARD.encode(urandom())
}

/// The public key of `private` (base64), or "" when it is not a key.
pub fn public_key(private: &str) -> String {
    let Some(key) = key_from_text(private) else {
        return String::new();
    };
    let raw = base64::engine::general_purpose::STANDARD
        .decode(key)
        .unwrap();
    let mut base = [0u8; KEY_BYTES];
    base[0] = 9;
    base64::engine::general_purpose::STANDARD.encode(x25519(&raw, &base).unwrap())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hex(s: &str) -> Vec<u8> {
        (0..s.len())
            .step_by(2)
            .map(|i| u8::from_str_radix(&s[i..i + 2], 16).unwrap())
            .collect()
    }

    #[test]
    fn rfc7748_section_5_2() {
        let k = hex("a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4");
        let u = hex("e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c");
        assert_eq!(
            x25519(&k, &u).unwrap().to_vec(),
            hex("c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552")
        );
    }

    #[test]
    fn rfc7748_section_6_1() {
        let b64 = |h: &str| base64::engine::general_purpose::STANDARD.encode(hex(h));
        let alice = b64("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a");
        assert_eq!(
            public_key(&alice),
            b64(
                "8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eb a4a98eaa9b4e6a"
                    .replace(' ', "")
                    .as_str()
            )
        );
    }

    #[test]
    fn key_text() {
        let k = generate_private();
        assert_eq!(
            key_from_text(&format!("  {k}\n")).as_deref(),
            Some(k.as_str())
        );
        assert_eq!(key_from_text("abc"), None);
        assert_eq!(key_from_text(&k[..43]), None);
        assert_eq!(public_key("nope"), "");
        assert_eq!(generate_preshared().len(), 44);
    }
}
