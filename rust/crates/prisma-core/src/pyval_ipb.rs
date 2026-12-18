//! A reading of Python's `ipaddress` that config_b ported on its own (#679),
//! beside pyval's (config_a's) and policy's `ip_network_p`. Three readings of
//! one module is two too many; making them one is #696.
#![allow(dead_code)]

use crate::pyval::*;
use std::fmt;

/// Why `ipaddress` refused a text, by the class it raised. All three are
/// ValueError to a caller that catches ValueError, which is every caller
/// the port has; the class matters inside the module, where `ip_network`
/// catches the first two and lets the third (host bits) through.
#[derive(Debug, Clone, PartialEq)]
pub enum IpErr {
    /// `ipaddress.AddressValueError`
    Address(String),
    /// `ipaddress.NetmaskValueError`
    Netmask(String),
    /// a plain ValueError (`... has host bits set`)
    Value(String),
}

impl IpErr {
    /// The message, whatever the class.
    pub fn message(&self) -> &str {
        match self {
            IpErr::Address(s) | IpErr::Netmask(s) | IpErr::Value(s) => s,
        }
    }
}

impl From<IpErr> for PyErrKind {
    fn from(e: IpErr) -> Self {
        PyErrKind::Value(e.message().to_string())
    }
}

/// An `IPv4Address` or `IPv6Address` as Python 3.11 holds one: the family,
/// the integer, and an IPv6 scope id (`fe80::1%eth0`), which Python keeps,
/// prints and compares.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PyIp {
    pub v6: bool,
    pub ip: u128,
    pub scope: Option<String>,
}

impl PyIp {
    /// An unscoped address of the family.
    pub fn new(v6: bool, ip: u128) -> PyIp {
        PyIp {
            v6,
            ip,
            scope: None,
        }
    }

    /// `.version`
    pub fn version(&self) -> u8 {
        if self.v6 {
            6
        } else {
            4
        }
    }

    /// `.max_prefixlen`
    pub fn bits(&self) -> u32 {
        if self.v6 {
            128
        } else {
            32
        }
    }

    /// `.is_multicast`
    pub fn is_multicast(&self) -> bool {
        if self.v6 {
            self.ip >> 120 == 0xff
        } else {
            self.ip >> 28 == 0xe
        }
    }

    /// `.is_unspecified`
    pub fn is_unspecified(&self) -> bool {
        self.ip == 0
    }

    /// `.is_loopback`
    pub fn is_loopback(&self) -> bool {
        if self.v6 {
            self.ip == 1
        } else {
            self.ip >> 24 == 127
        }
    }

    /// `.is_link_local`: fe80::/10, or 169.254.0.0/16.
    pub fn is_link_local(&self) -> bool {
        if self.v6 {
            self.ip >> 118 == 0x3fa
        } else {
            self.ip >> 16 == 0xa9fe
        }
    }

    /// `.ipv4_mapped` of an IPv6 address: the IPv4 address of ::ffff:0:0/96.
    pub fn ipv4_mapped(&self) -> Option<u32> {
        (self.v6 && self.ip >> 32 == 0xffff).then_some(self.ip as u32)
    }

    /// `a == b`: family, integer and scope.
    pub fn same(&self, o: &PyIp) -> bool {
        self == o
    }
}

impl fmt::Display for PyIp {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        if self.v6 {
            let a = std::net::IpAddr::V6(std::net::Ipv6Addr::from(self.ip));
            write!(f, "{}", ip_str(&a))?;
            if let Some(s) = &self.scope {
                write!(f, "%{s}")?;
            }
            Ok(())
        } else {
            write!(f, "{}", std::net::Ipv4Addr::from(self.ip as u32))
        }
    }
}

/// An `IPv4Network` or `IPv6Network`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PyNet {
    pub addr: PyIp,
    pub prefixlen: u32,
}

impl PyNet {
    fn mask(&self) -> u128 {
        let bits = self.addr.bits();
        let all = if bits == 128 {
            u128::MAX
        } else {
            (1u128 << bits) - 1
        };
        if self.prefixlen == 0 {
            0
        } else {
            all & !((1u128 << (bits - self.prefixlen)) - 1) & all
        }
    }

    /// `.network_address`
    pub fn network_address(&self) -> PyIp {
        self.addr.clone()
    }

    /// `.broadcast_address`, unscoped, as Python builds it from the integer.
    pub fn broadcast_address(&self) -> PyIp {
        let bits = self.addr.bits();
        let all = if bits == 128 {
            u128::MAX
        } else {
            (1u128 << bits) - 1
        };
        PyIp::new(self.addr.v6, self.addr.ip | (all & !self.mask()))
    }

    /// `ip in net`: the family and the masked bits; the scope is not asked.
    pub fn contains(&self, ip: &PyIp) -> bool {
        ip.v6 == self.addr.v6 && ip.ip & self.mask() == self.addr.ip
    }

    /// The `n`th address of `list(net)`, unscoped, if the network has one.
    pub fn nth(&self, n: u128) -> Option<PyIp> {
        let size_bits = self.addr.bits() - self.prefixlen;
        if size_bits < 128 && n >= (1u128 << size_bits) {
            return None;
        }
        Some(PyIp::new(self.addr.v6, self.addr.ip + n))
    }

    /// `list(net.hosts())`, for networks small enough to list: every address
    /// but the network and the broadcast, and both for a /31 or /32 (or an
    /// IPv6 /127 or /128); an IPv6 network leaves out only the subnet-router
    /// anycast, its first address.
    pub fn hosts(&self) -> Vec<PyIp> {
        let size_bits = self.addr.bits() - self.prefixlen;
        if size_bits > 16 {
            return Vec::new();
        }
        let size = 1u128 << size_bits;
        let (lo, hi) = if size_bits <= 1 {
            (0, size)
        } else if self.addr.v6 {
            (1, size)
        } else {
            (1, size - 1)
        };
        (lo..hi)
            .map(|i| PyIp::new(self.addr.v6, self.addr.ip + i))
            .collect()
    }
}

impl fmt::Display for PyNet {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}/{}", self.addr, self.prefixlen)
    }
}

fn parse_octet(o: &str) -> Result<u32, String> {
    if o.is_empty() {
        return Err("Empty octet not permitted".into());
    }
    if !o.bytes().all(|b| b.is_ascii_digit()) {
        return Err(format!("Only decimal digits permitted in {}", repr_str(o)));
    }
    if o.len() > 3 {
        return Err(format!("At most 3 characters permitted in {}", repr_str(o)));
    }
    if o != "0" && o.starts_with('0') {
        return Err(format!(
            "Leading zeros are not permitted in {}",
            repr_str(o)
        ));
    }
    let n: u32 = o.parse().unwrap_or(0);
    if n > 255 {
        return Err(format!(
            "Octet {n} (> 255) not permitted in {}",
            repr_str(o)
        ));
    }
    Ok(n)
}

/// `IPv4Address._ip_int_from_string`.
fn ipv4_int(s: &str) -> Result<u32, IpErr> {
    if s.is_empty() {
        return Err(IpErr::Address("Address cannot be empty".into()));
    }
    let octets: Vec<&str> = s.split('.').collect();
    if octets.len() != 4 {
        return Err(IpErr::Address(format!(
            "Expected 4 octets in {}",
            repr_str(s)
        )));
    }
    let mut v = 0u32;
    for o in octets {
        let n = parse_octet(o).map_err(|e| IpErr::Address(format!("{e} in {}", repr_str(s))))?;
        v = (v << 8) | n;
    }
    Ok(v)
}

fn parse_hextet(h: &str) -> Result<u128, String> {
    if !h.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err(format!("Only hex digits permitted in {}", repr_str(h)));
    }
    if h.chars().count() > 4 {
        return Err(format!("At most 4 characters permitted in {}", repr_str(h)));
    }
    u128::from_str_radix(h, 16)
        .map_err(|_| format!("invalid literal for int() with base 16: {}", repr_str(h)))
}

/// `IPv6Address._ip_int_from_string`.
fn ipv6_int(s: &str) -> Result<u128, IpErr> {
    let a = |m: String| IpErr::Address(m);
    if s.is_empty() {
        return Err(a("Address cannot be empty".into()));
    }
    let mut parts: Vec<String> = s.split(':').map(String::from).collect();
    if parts.len() < 3 {
        return Err(a(format!("At least 3 parts expected in {}", repr_str(s))));
    }
    if parts.last().is_some_and(|p| p.contains('.')) {
        let last = parts.pop().unwrap_or_default();
        let v4 = ipv4_address(&last)
            .map_err(|e| a(format!("{} in {}", e.message(), repr_str(s))))?
            .ip;
        parts.push(format!("{:x}", (v4 >> 16) & 0xffff));
        parts.push(format!("{:x}", v4 & 0xffff));
    }
    if parts.len() > 9 {
        return Err(a(format!("At most 8 colons permitted in {}", repr_str(s))));
    }
    let mut skip = None;
    for (i, p) in parts.iter().enumerate().take(parts.len() - 1).skip(1) {
        if p.is_empty() {
            if skip.is_some() {
                return Err(a(format!("At most one '::' permitted in {}", repr_str(s))));
            }
            skip = Some(i);
        }
    }
    let (hi, lo, skipped) = if let Some(k) = skip {
        let mut hi = k;
        let mut lo = parts.len() - k - 1;
        if parts[0].is_empty() {
            hi -= 1;
            if hi > 0 {
                return Err(a(format!(
                    "Leading ':' only permitted as part of '::' in {}",
                    repr_str(s)
                )));
            }
        }
        if parts[parts.len() - 1].is_empty() {
            lo -= 1;
            if lo > 0 {
                return Err(a(format!(
                    "Trailing ':' only permitted as part of '::' in {}",
                    repr_str(s)
                )));
            }
        }
        if hi + lo >= 8 {
            return Err(a(format!(
                "Expected at most 7 other parts with '::' in {}",
                repr_str(s)
            )));
        }
        (hi, lo, 8 - (hi + lo))
    } else {
        if parts.len() != 8 {
            return Err(a(format!(
                "Exactly 8 parts expected without '::' in {}",
                repr_str(s)
            )));
        }
        if parts[0].is_empty() {
            return Err(a(format!(
                "Leading ':' only permitted as part of '::' in {}",
                repr_str(s)
            )));
        }
        if parts[7].is_empty() {
            return Err(a(format!(
                "Trailing ':' only permitted as part of '::' in {}",
                repr_str(s)
            )));
        }
        (8, 0, 0)
    };
    let mut v: u128 = 0;
    let bad = |e: String| a(format!("{e} in {}", repr_str(s)));
    for p in &parts[..hi] {
        v = (v << 16) | parse_hextet(p).map_err(bad)?;
    }
    if skipped > 0 {
        v = if skipped >= 8 { 0 } else { v << (16 * skipped) };
    }
    for p in &parts[parts.len() - lo..] {
        v = (v << 16) | parse_hextet(p).map_err(bad)?;
    }
    Ok(v)
}

/// `ipaddress.IPv4Address(text)`.
pub fn ipv4_address(s: &str) -> Result<PyIp, IpErr> {
    if s.contains('/') {
        return Err(IpErr::Address(format!("Unexpected '/' in {}", repr_str(s))));
    }
    Ok(PyIp::new(false, ipv4_int(s)? as u128))
}

/// `ipaddress.IPv6Address(text)`, scope id and all.
pub fn ipv6_address(s: &str) -> Result<PyIp, IpErr> {
    if s.contains('/') {
        return Err(IpErr::Address(format!("Unexpected '/' in {}", repr_str(s))));
    }
    let (addr, scope) = match s.split_once('%') {
        None => (s, None),
        Some((a, sc)) => {
            if sc.is_empty() || sc.contains('%') {
                return Err(IpErr::Address(format!(
                    "Invalid IPv6 address: \"{}\"",
                    repr_str(s)
                )));
            }
            (a, Some(sc.to_string()))
        }
    };
    Ok(PyIp {
        v6: true,
        ip: ipv6_int(addr)?,
        scope,
    })
}

/// `ipaddress.ip_address(text)`: ValueError with Python's message.
pub fn ip_addr(s: &str) -> PyResult<PyIp> {
    ipv4_address(s).or_else(|_| ipv6_address(s)).map_err(|_| {
        PyErrKind::Value(format!(
            "{} does not appear to be an IPv4 or IPv6 address",
            repr_str(s)
        ))
    })
}

/// `_split_addr_prefix` for text: the address, and the prefix text if any.
fn split_prefix(s: &str) -> Result<(&str, Option<&str>), IpErr> {
    let parts: Vec<&str> = s.split('/').collect();
    match parts.len() {
        1 => Ok((parts[0], None)),
        2 => Ok((parts[0], Some(parts[1]))),
        _ => Err(IpErr::Address(format!(
            "Only one '/' permitted in {}",
            repr_str(s)
        ))),
    }
}

/// `_prefix_from_ip_int`: the length of a netmask, or None.
fn prefix_of_mask(v: u128, bits: u32) -> Option<u32> {
    let tz = if v == 0 {
        bits
    } else {
        bits.min(v.trailing_zeros())
    };
    let len = bits - tz;
    let leading = if tz >= 128 { 0 } else { v >> tz };
    let ones = if len == 0 { 0 } else { (1u128 << len) - 1 };
    (leading == ones).then_some(len)
}

/// `_make_netmask`: a prefix length from its text - digits, or for IPv4 a
/// netmask or a host mask in dotted form.
fn make_netmask(m: &str, v6: bool) -> Result<u32, IpErr> {
    let bits = if v6 { 128 } else { 32 };
    let invalid = || IpErr::Netmask(format!("{} is not a valid netmask", repr_str(m)));
    if !m.is_empty() && m.bytes().all(|b| b.is_ascii_digit()) {
        let t = m.trim_start_matches('0');
        if t.len() <= 3 {
            let n: u32 = if t.is_empty() {
                0
            } else {
                t.parse().unwrap_or(999)
            };
            if n <= bits {
                return Ok(n);
            }
        }
        if v6 {
            return Err(invalid());
        }
    } else if v6 {
        return Err(invalid());
    }
    // IPv4: a netmask, or a host mask
    let ip = ipv4_int(m).map_err(|_| invalid())? as u128;
    if let Some(n) = prefix_of_mask(ip, 32) {
        return Ok(n);
    }
    prefix_of_mask(ip ^ 0xffff_ffff, 32).ok_or_else(invalid)
}

fn network(s: &str, strict: bool, v6: bool) -> Result<PyNet, IpErr> {
    let (a, m) = split_prefix(s)?;
    let addr = if v6 {
        ipv6_address(a)?
    } else {
        ipv4_address(a)?
    };
    let prefixlen = match m {
        None => addr.bits(),
        Some(m) => make_netmask(m, v6)?,
    };
    let mut net = PyNet { addr, prefixlen };
    let masked = net.addr.ip & net.mask();
    if masked != net.addr.ip {
        if strict {
            return Err(IpErr::Value(format!("{net} has host bits set")));
        }
        net.addr = PyIp::new(v6, masked);
    }
    Ok(net)
}

/// `ipaddress.IPv4Network(text, strict)`.
pub fn ipv4_network(s: &str, strict: bool) -> Result<PyNet, IpErr> {
    network(s, strict, false)
}

/// `ipaddress.IPv6Network(text, strict)`.
pub fn ipv6_network(s: &str, strict: bool) -> Result<PyNet, IpErr> {
    network(s, strict, true)
}

/// `ipaddress.ip_network(text, strict)`: the families' address and netmask
/// errors become one ValueError, and host bits go through as they are.
pub fn ip_net(s: &str, strict: bool) -> PyResult<PyNet> {
    let fall = |e: IpErr| match e {
        IpErr::Value(m) => Err(PyErrKind::Value(m)),
        _ => Ok(()),
    };
    match ipv4_network(s, strict) {
        Ok(n) => return Ok(n),
        Err(e) => fall(e)?,
    }
    match ipv6_network(s, strict) {
        Ok(n) => return Ok(n),
        Err(e) => fall(e)?,
    }
    Err(PyErrKind::Value(format!(
        "{} does not appear to be an IPv4 or IPv6 network",
        repr_str(s)
    )))
}

/// `ipaddress.ip_interface(text)`: (`.ip`, `.network`).
///
/// Python 3.11 drops an IPv6 scope from `.ip` and keeps it on `.network`
/// when no host bits were masked off: `fe80::1%eth0/127` is the address
/// `fe80::1` on the network `fe80::/127`, and `fe80::%eth0/127` is on
/// `fe80::%eth0/127`.
pub fn ip_iface(s: &str) -> PyResult<(PyIp, PyNet)> {
    let one = |v6: bool| -> Result<(PyIp, PyNet), IpErr> {
        let (a, m) = split_prefix(s)?;
        let ip = if v6 {
            ipv6_address(a)?
        } else {
            ipv4_address(a)?
        };
        let prefixlen = match m {
            None => ip.bits(),
            Some(m) => make_netmask(m, v6)?,
        };
        let mut net = PyNet {
            addr: ip.clone(),
            prefixlen,
        };
        let masked = net.addr.ip & net.mask();
        if masked != net.addr.ip {
            net.addr = PyIp::new(v6, masked);
        }
        // `.ip` is built from the integer, and so carries no scope; the
        // network keeps the one it was written with, unless it was masked.
        Ok((PyIp::new(v6, ip.ip), net))
    };
    one(false).or_else(|_| one(true)).map_err(|_| {
        PyErrKind::Value(format!(
            "{} does not appear to be an IPv4 or IPv6 interface",
            repr_str(s)
        ))
    })
}

#[cfg(test)]
mod ipaddress_tests {
    use super::*;

    #[test]
    fn addresses_are_pythons() {
        assert_eq!(ip_addr("10.0.0.1").unwrap().to_string(), "10.0.0.1");
        assert_eq!(ip_addr("2001:DB8::0:1").unwrap().to_string(), "2001:db8::1");
        assert_eq!(
            ip_addr("::ffff:1.2.3.4").unwrap().to_string(),
            "::ffff:102:304"
        );
        assert_eq!(ip_addr("fe80::1%eth0").unwrap().to_string(), "fe80::1%eth0");
        assert_eq!(
            ip_addr("1:2:3:4:5:6:7::").unwrap().to_string(),
            "1:2:3:4:5:6:7:0"
        );
        for bad in [
            "",
            "01.2.3.4",
            "1.2.3",
            "1.2.3.256",
            "::1::",
            "1:2:3:4:5:6:7:8:9",
            "1.2.3.4/32",
            "fe80::1%",
            "１.2.3.4",
        ] {
            assert!(ip_addr(bad).is_err(), "{bad}");
        }
        assert_eq!(
            ip_addr("x").unwrap_err(),
            PyErrKind::Value("'x' does not appear to be an IPv4 or IPv6 address".into())
        );
        assert_eq!(
            ipv6_address("1::2::3").unwrap_err(),
            IpErr::Address("At most one '::' permitted in '1::2::3'".into())
        );
        assert_eq!(
            ipv4_address("1.2.3.04").unwrap_err(),
            IpErr::Address("Leading zeros are not permitted in '04' in '1.2.3.04'".into())
        );
        let ll = ip_addr("fe80::1").unwrap();
        assert!(ll.is_link_local() && !ll.is_multicast() && ll.version() == 6);
        assert!(ip_addr("ff02::1").unwrap().is_multicast());
        assert!(ip_addr("224.0.0.5").unwrap().is_multicast());
        assert!(ip_addr("::1").unwrap().is_loopback());
        assert_eq!(
            ip_addr("::ffff:1.2.3.4").unwrap().ipv4_mapped(),
            Some(0x01020304)
        );
        assert_eq!(repr_str("it's"), "\"it's\"");
    }

    #[test]
    fn networks_are_pythons() {
        assert_eq!(
            ip_net("10.1.2.3/8", false).unwrap().to_string(),
            "10.0.0.0/8"
        );
        assert_eq!(
            ip_net("10.1.2.3/8", true).unwrap_err(),
            PyErrKind::Value("10.1.2.3/8 has host bits set".into())
        );
        assert_eq!(
            ip_net("10.0.0.0/255.0.0.0", true).unwrap().to_string(),
            "10.0.0.0/8"
        );
        assert_eq!(
            ip_net("10.0.0.0/0.255.255.255", true).unwrap().to_string(),
            "10.0.0.0/8"
        );
        assert_eq!(
            ip_net("2001:DB8::/032", true).unwrap().to_string(),
            "2001:db8::/32"
        );
        assert!(ip_net("2001:db8::/129", false).is_err());
        assert!(ip_net("10.0.0.0/33", false).is_err());
        assert!(ipv4_network("10.0.0.0/x", true).is_err_and(|e| matches!(e, IpErr::Netmask(_))));
        let n = ip_net("0.0.0.0/8", true).unwrap();
        assert!(n.contains(&ip_addr("0.0.1.2").unwrap()));
        assert!(!n.contains(&ip_addr("1.0.0.0").unwrap()));
        let (ip, net) = ip_iface("10.0.0.5/30").unwrap();
        assert_eq!(
            (ip.to_string(), net.to_string()),
            ("10.0.0.5".into(), "10.0.0.4/30".into())
        );
        assert_eq!(net.hosts().len(), 2);
        assert_eq!(net.broadcast_address().to_string(), "10.0.0.7");
        assert!(ip_iface("10.0.0.5/33").is_err());
        assert_eq!(ip_iface("::1").unwrap().1.prefixlen, 128);
        let (ip, net) = ip_iface("fe80::1%eth0/127").unwrap();
        assert_eq!(
            (ip.to_string(), net.to_string()),
            ("fe80::1".into(), "fe80::/127".into())
        );
        assert_eq!(
            ip_iface("fe80::%eth0/127").unwrap().1.to_string(),
            "fe80::%eth0/127"
        );
    }
}
