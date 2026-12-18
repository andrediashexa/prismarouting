//! The module-level functions of src/prismash/config.py, second half (#679):
//! PREF64's read-back, VRRP, the interface names, bundles, tunnels, a WAN's
//! DHCP and PPPoE, and the probes. The classes `Pool` and `Config` stay
//! Python; config_a holds the first half of the functions.
//!
//! Each function is the Python one of the same name, its docstring carried
//! as its doc comment. A dict the Shell holds arrives as a `Value`; a
//! function that changes one in place (`bundle_statement`, `dhcp_statement`
//! ...) decides here and returns the changes as `Op`s, which the PyO3 layer
//! applies to the caller's own dict in the order Python made them - so the
//! objects the caller holds are the ones changed, as with the original.
//!
//! Three helpers of other modules are carried privately, for the functions
//! here that call them: policy.vrf_name_error, and ipsec's new_ipsec,
//! protected, said, ipsec_lines, ipsec_error and proposal_error. They are
//! ports of those, and change with them.

use crate::pyval::{
    int_of, int_str, is_space, key, py_eq, py_re, split_ws, str_value, strip, truthy, PyErrKind,
    PyResult,
};
use crate::pyval_ipb::{ip_addr, ip_iface, ip_net, ipv6_address, ipv6_network, PyIp};
use crate::system::is_number;
use crate::wgkeys;
use num_bigint::BigUint;
use serde_json::{json, Map, Value};
use std::collections::HashMap;

/// A refusal: (verdict, prose).
pub type Refusal = (String, String);

fn refusal(v: impl Into<String>, p: impl Into<String>) -> Refusal {
    (v.into(), p.into())
}

static NULL: Value = Value::Null;

/// `d.get(k)`, None as Null.
fn get<'a>(d: &'a Value, k: &str) -> &'a Value {
    d.get(k).unwrap_or(&NULL)
}

/// `":" in v`: a str's substring, a list's item, a dict's key; TypeError
/// for anything that is not a container, as Python's.
fn has_colon(v: &Value) -> PyResult<bool> {
    match v {
        Value::String(s) => Ok(s.contains(':')),
        Value::Array(a) => Ok(a.iter().any(|x| x == ":")),
        Value::Object(o) => Ok(o.contains_key(":")),
        other => Err(PyErrKind::Type(format!(
            "argument of type '{}' is not iterable",
            crate::pyval::type_name(other)
        ))),
    }
}

/// `s[n:]`, by characters.
fn from_char(s: &str, n: usize) -> &str {
    match s.char_indices().nth(n) {
        Some((i, _)) => &s[i..],
        None => "",
    }
}

/// `int(digits) < bound` for an ASCII run of digits of any length.
fn digits_below(d: &str, bound: u64) -> bool {
    let t = d.trim_start_matches('0');
    t.len() <= 19 && t.parse::<u64>().unwrap_or(0) < bound
}

/// `int(digits)` for an ASCII run of digits, None past u64 (which no bound
/// here reaches).
fn digits_value(d: &str) -> Option<u64> {
    let t = d.trim_start_matches('0');
    if t.is_empty() {
        Some(0)
    } else if t.len() > 19 {
        None
    } else {
        t.parse().ok()
    }
}

/// `lo <= int(digits) <= hi` for an ASCII run of digits.
fn digits_within(d: &str, lo: u64, hi: u64) -> bool {
    digits_value(d).is_some_and(|n| lo <= n && n <= hi)
}

/// Words as Python compares a slice of them: `w[a:b] == [..]`.
fn starts(w: &[String], with: &[&str]) -> bool {
    w.len() >= with.len() && w.iter().zip(with).all(|(a, b)| a == b)
}

fn eq_words(w: &[String], with: &[&str]) -> bool {
    w.len() == with.len() && starts(w, with)
}

/// A change to the caller's dict, by the path of keys to it from the dict
/// the function was given. The PyO3 layer applies each as the Python
/// statement named.
#[derive(Debug, Clone, PartialEq)]
pub enum Key {
    S(String),
    I(i64),
}

#[derive(Debug, Clone, PartialEq)]
pub enum Op {
    /// `d[path] = v`
    Set(Vec<Key>, Value),
    /// `d[path[:-1]].pop(path[-1], None)`
    Pop(Vec<Key>),
    /// `d[path[:-1]].setdefault(path[-1], v)`
    SetDefault(Vec<Key>, Value),
    /// `d[path].append(v)`
    Append(Vec<Key>, Value),
    /// `d[path].remove(v)`
    Remove(Vec<Key>, Value),
}

fn k(s: &str) -> Key {
    Key::S(s.to_string())
}

// ------------------------------------------------------------------ PREF64

/// What FRR advertises for a bare `ipv6 nd nat64` (RFC 6052's well-known
/// prefix), and what it writes back for it - measured on FRR 10.7.1.
pub const PREF64_DEFAULT: &str = "64:ff9b::/96";

/// The statements the box writes into FRR for PREF64 and takes back out of
/// what FRR reads back (#485, phase 6).
pub const PREF64_FRR: [&str; 3] = [
    "ipv6 nd nat64",
    "no ipv6 nd suppress-ra",
    "ipv6 nd suppress-ra",
];

pub const FRR_BLOCK_OPENERS: [&str; 5] = [
    "router ",
    "interface ",
    "vrf ",
    "route-map ",
    "address-family ",
];
pub const FRR_BLOCK_CLOSERS: [&str; 5] = ["exit", "quit", "end", "exit-vrf", "exit-address-family"];
const BFD_BLOCK_WORD: &str = "bfd";
const BFD_SUBBLOCK_OPENERS: [&str; 2] = ["peer ", "profile "];

fn pref64_owned(stmt: &str) -> bool {
    PREF64_FRR
        .iter()
        .any(|k| stmt == *k || stmt.starts_with(&format!("{k} ")))
}

fn bfd_uses_profile(block: &str, line: &str) -> bool {
    strip(block).starts_with("peer ") && strip(line).starts_with("profile ")
}

fn opens_frr_block(line: &str) -> bool {
    let s = strip(line);
    FRR_BLOCK_OPENERS.iter().any(|o| s.starts_with(o))
        || s == "rpki"
        || s == BFD_BLOCK_WORD
        || BFD_SUBBLOCK_OPENERS.iter().any(|o| s.starts_with(o))
}

/// config.block_paths, carried for take_pref64: the block path of every
/// line of `routing`, index for index, None where the line is no statement.
/// config.py's docstring is the design.
fn block_paths(routing: &[String]) -> Vec<Option<Vec<String>>> {
    struct Frame {
        indent: usize,
        stmt: String,
        nested: bool,
    }
    let mut out = Vec::with_capacity(routing.len());
    let mut stack: Vec<Frame> = Vec::new();
    for raw in routing {
        let stmt = strip(raw);
        let indent = raw.chars().count() - raw.trim_start_matches(is_space).chars().count();
        if stmt.is_empty() {
            out.push(None);
            continue;
        }
        if stmt.starts_with('!') {
            if indent == 0 {
                stack.clear();
            }
            out.push(None);
            continue;
        }
        if indent > 0 {
            let closer = FRR_BLOCK_CLOSERS.contains(&stmt);
            while let Some(top) = stack.last() {
                if top.indent > indent
                    || (top.indent == indent && (!closer || !opens_frr_block(&top.stmt)))
                {
                    stack.pop();
                } else {
                    break;
                }
            }
            if let Some(top) = stack.last_mut() {
                top.nested = true;
            }
        } else {
            while stack.last().is_some_and(|t| t.indent > 0 || t.nested) {
                stack.pop();
            }
            while stack.last().is_some_and(|t| !opens_frr_block(&t.stmt)) {
                stack.pop();
            }
        }
        if FRR_BLOCK_CLOSERS.contains(&stmt) {
            stack.pop();
            out.push(None);
            continue;
        }
        let path = |s: &Vec<Frame>| s.iter().map(|f| f.stmt.clone()).collect::<Vec<_>>();
        let top = stack.last().map(|f| f.stmt.as_str()).unwrap_or("");
        if indent == 0 && bfd_uses_profile(top, stmt) {
            out.push(Some(path(&stack)));
            continue;
        }
        if indent == 0 && opens_frr_block(stmt) {
            if stmt.starts_with("address-family ") {
                while stack
                    .last()
                    .is_some_and(|t| t.stmt.starts_with("address-family "))
                {
                    stack.pop();
                }
            } else if BFD_SUBBLOCK_OPENERS.iter().any(|o| stmt.starts_with(o)) {
                while stack
                    .last()
                    .is_some_and(|t| BFD_SUBBLOCK_OPENERS.iter().any(|o| t.stmt.starts_with(o)))
                {
                    stack.pop();
                }
            } else {
                stack.clear();
            }
        }
        out.push(Some(path(&stack)));
        stack.push(Frame {
            indent,
            stmt: stmt.to_string(),
            nested: false,
        });
    }
    out
}

/// config.pref64_sorted, carried for take_pref64: prefixes in one order, by
/// address then length, each once.
fn pref64_sorted(prefixes: &[String]) -> PyResult<Vec<String>> {
    let mut nets = Vec::new();
    for p in prefixes {
        let n = ipv6_network(p, true)?;
        if !nets.contains(&n) {
            nets.push(n);
        }
    }
    nets.sort_by_key(|n| (n.addr.ip, n.prefixlen));
    Ok(nets.iter().map(|n| n.to_string()).collect())
}

/// FRR's running routing split into what the operator typed and what
/// with_pref64() wrote: (routing, pref64, advertising). `pref64` is keyed
/// by the interface's own name, mapped back from the Linux end the stanza
/// is written under; `advertising` the interfaces FRR advertises on. A
/// stanza left with nothing in it once those lines are out was the box's
/// alone, and goes with them.
///
/// `advertising` comes back in the order it was first seen; Python's is a
/// set, which the PyO3 layer makes of it.
#[allow(clippy::type_complexity)]
pub fn take_pref64(
    routing: &[String],
    linux_names: &[(String, String)],
) -> PyResult<(Vec<String>, Vec<(String, Vec<String>)>, Vec<String>)> {
    let mut back: HashMap<&str, &str> = HashMap::new();
    for (k, v) in linux_names {
        back.insert(v, k);
    }
    let mut pref64: Vec<(String, Vec<String>)> = Vec::new();
    let mut advertising: Vec<String> = Vec::new();
    let mut kept: Vec<String> = Vec::new();
    let mut stanza: Option<(usize, String)> = None;
    let mut took = false;
    let paths = block_paths(routing);
    for (path, line) in paths.iter().zip(routing) {
        let stmt = strip(line);
        let w = split_ws(stmt);
        let top = matches!(path, Some(p) if p.is_empty());
        if top && w.len() == 2 && w[0] == "interface" {
            stanza = Some((kept.len(), w[1].to_string()));
            took = false;
            kept.push(line.clone());
            continue;
        }
        if let Some((_, name)) = &stanza {
            let inside = path.as_ref().is_some_and(|p| {
                p.first()
                    .is_some_and(|h| split_ws(h) == ["interface", name.as_str()])
            });
            if inside && pref64_owned(stmt) {
                let iface = back.get(name.as_str()).copied().unwrap_or(name).to_string();
                if w.len() >= 3 && w[..3] == ["ipv6", "nd", "nat64"] {
                    let p = w.get(3).copied().unwrap_or(PREF64_DEFAULT);
                    let c = canonical_prefix(p);
                    match pref64.iter_mut().find(|(i, _)| *i == iface) {
                        Some((_, v)) => v.push(c),
                        None => pref64.push((iface, vec![c])),
                    }
                } else if stmt == "no ipv6 nd suppress-ra" && !advertising.contains(&iface) {
                    advertising.push(iface);
                }
                took = true;
                continue;
            }
        }
        if let Some((at, _)) = &stanza {
            if path.is_none() && FRR_BLOCK_CLOSERS.contains(&stmt) {
                if took && kept.len() == at + 1 {
                    kept.truncate(*at);
                } else {
                    kept.push(line.clone());
                }
                stanza = None;
                continue;
            }
            if top {
                stanza = None;
            }
        }
        kept.push(line.clone());
    }
    let mut sorted = Vec::with_capacity(pref64.len());
    for (k, v) in pref64 {
        let s = pref64_sorted(&v)?;
        sorted.push((k, s));
    }
    Ok((kept, sorted, advertising))
}

/// An IPv6 prefix in RFC 5952's form - the form the dataplane prints it
/// back in - and anything else as it was. Without it `2001:DB8::/32`
/// typed and `2001:db8::/32` read back are a difference on every commit.
pub fn canonical_prefix(value: &str) -> String {
    if !value.contains(':') {
        return value.to_string();
    }
    match ipv6_network(value, true) {
        Ok(n) => n.to_string(),
        Err(_) => value.to_string(),
    }
}

/// `prefix_error` as one sentence, for the file. See `vrrp_why`.
pub fn prefix_why(verdict: &str, prose: &str) -> String {
    if prose.is_empty() {
        verdict.to_string()
    } else {
        format!("{verdict} - {prose}")
    }
}

/// None when the prefix matches the keyword, a sentence when it does not.
///
/// `ipv6 address 10.0.0.1/24` is a typo, not a configuration. VPP would take
/// it - the message carries one prefix field for both families and infers the
/// family from the value - so without this check the box would accept the line
/// and quietly configure something the operator did not write.
pub fn _address_family_error(keyword: &str, prefix: &str) -> Option<String> {
    let is_v6 = prefix.contains(':');
    if keyword == "ipv6" && !is_v6 {
        return Some(format!("'{prefix}' is not an IPv6 prefix"));
    }
    if keyword == "ipv4" && is_v6 {
        return Some(format!("'{prefix}' is not an IPv4 prefix"));
    }
    if !prefix.contains('/') {
        return Some(format!("'{prefix}' has no prefix length"));
    }
    // ip_interface and not ip_network: on an interface the host bits ARE
    // the address (#413).
    if ip_iface(prefix).is_err() {
        return Some(format!("'{prefix}' is not an address with a prefix length"));
    }
    None
}

// -------------------------------------------------------------------- VRRP

pub const VRID_MIN: i64 = 1;
pub const VRID_MAX: i64 = 255;

/// One virtual router as the Shell keeps it: `{"addresses": [...],
/// "priority": n, "track": {interface: decrement}}`. A key the dict lacks
/// is None, so that a function that indexes it raises KeyError as Python's.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Vr {
    pub addresses: Option<Vec<String>>,
    pub priority: Option<Value>,
    pub track: Option<Vec<String>>,
}

/// `{interface: {vrid: Vr}}`, in the dicts' order.
pub type Vrrp = Vec<(String, Vec<(i64, Vr)>)>;

fn ipv6_link_local(a: &str) -> PyResult<bool> {
    Ok(ipv6_address(a)?.is_link_local())
}

/// A router's addresses in the order the dataplane gives them back, sorted
/// in place: IPv4, then the IPv6 link-local, then the other IPv6 - each
/// family in the order it was written.
///
/// Two VPP routers carry one `vrrp <vrid>` (vrrp_take_ipv6), and
/// Shell.device_vrrp reads them back IPv4 first; the IPv6 router is built
/// with its link-local first because RFC 5798 section 5.2.9 requires it.
/// A list in any other order would read back as a change on every commit,
/// and a commit would rebuild a router nobody touched - two elections.
///
/// Here, the order as indexes into `addresses`: the PyO3 layer puts the
/// caller's own list in it. A key that raises leaves the list as it was,
/// as list.sort does.
pub fn vrrp_order(addresses: &[String]) -> PyResult<Vec<usize>> {
    let mut ranked = Vec::with_capacity(addresses.len());
    for (i, a) in addresses.iter().enumerate() {
        let rank = if !a.contains(':') {
            0
        } else if ipv6_link_local(a)? {
            1
        } else {
            2
        };
        ranked.push((rank, i));
    }
    ranked.sort_by_key(|&(r, _)| r);
    Ok(ranked.into_iter().map(|(_, i)| i).collect())
}

/// What keeps one router from being built, as `(verdict, prose)` refusals:
/// nothing to stand for, or IPv6 addresses with no link-local among them.
///
/// Asked by `commit check` and again by set_vrrp, so a check that passes
/// is a commit that applies (the reason is beside the check in prismash).
/// The link-local is not asked at the statement, because the global
/// address is as likely to be typed first: a statement-time refusal would
/// refuse the order an operator writes in, not the router.
pub fn vrrp_problems(vrid: &str, vr: &Vr) -> PyResult<Vec<Refusal>> {
    let addresses = vr
        .addresses
        .as_ref()
        .ok_or_else(|| PyErrKind::Key("'addresses'".into()))?;
    if addresses.is_empty() {
        return Ok(vec![refusal(
            format!("vrrp {vrid} has no address"),
            "a virtual router with nothing to stand for would elect a master that answers for nothing",
        )]);
    }
    let six: Vec<&String> = addresses.iter().filter(|a| a.contains(':')).collect();
    if let Some(first) = six.first() {
        if !ipv6_link_local(first)? {
            return Ok(vec![refusal(
                format!("vrrp {vrid} has no IPv6 link-local address"),
                format!(
                    "RFC 5798 section 5.2.9: an IPv6 virtual router's first address is its \
                     link-local one, the gateway hosts on the link are pointed at. Add one, such \
                     as: vrrp {vrid} address fe80::1"
                ),
            )]);
        }
    }
    Ok(Vec::new())
}

/// Tracking that cannot work, as [(statement, why)]: an IPv4 router told to
/// track an interface with no IPv4 address.
///
/// VPP counts a tracked interface as up for the ROUTER'S family only
/// (vrrp_intf_is_up in VPP's vrrp.c, measured in lab/ha-nat64.sh, #485): an
/// IPv4 router tracking an interface with no IPv4 address advertises its
/// priority less the decrement from the moment it starts, on both boxes, and
/// a cable pulled there changes nothing. That is the IPv4 router of a NAT64
/// pair tracking an IPv6-only subscriber side. The IPv6 half needs no
/// finding: set_vrrp enables IPv6 on what an IPv6 router tracks
/// (Shell.vrrp_track_ip6), and a link-local is all VPP asks for.
///
/// WARNED, not refused: the pair still elects by the configured order, and
/// a box already running such a router must still load its file.
pub fn vrrp_track_findings(
    vrrp: &Vrrp,
    addresses: &HashMap<String, Vec<String>>,
) -> Vec<(String, String)> {
    let mut out = Vec::new();
    let mut names: Vec<&(String, Vec<(i64, Vr)>)> = vrrp.iter().collect();
    names.sort_by(|a, b| a.0.cmp(&b.0));
    for (ifname, routers) in names {
        let mut ids: Vec<&(i64, Vr)> = routers.iter().collect();
        ids.sort_by_key(|r| r.0);
        for (vrid, vr) in ids {
            let mine = vr.addresses.as_deref().unwrap_or(&[]);
            if !mine.iter().any(|a| !a.contains(':')) {
                continue;
            }
            let mut track: Vec<&String> = vr.track.iter().flatten().collect();
            track.sort();
            for t in track {
                let theirs = addresses.get(t).map(|v| v.as_slice()).unwrap_or(&[]);
                if !theirs.iter().any(|a| !a.contains(':')) {
                    out.push((
                        format!("interface {ifname}: vrrp {vrid} track {t}"),
                        format!(
                            "{t} has no IPv4 address, and the dataplane counts an interface with \
                             none as down for an IPv4 router: this box advertises the lower \
                             priority for good, and a cable pulled there moves nothing. Give {t} \
                             an IPv4 address, or track another interface"
                        ),
                    ));
                }
            }
        }
    }
    out
}

/// `int(text)` as Python reads a typed word: whitespace, a sign, underscores
/// between digits, and any Unicode decimal digits. None where it raises (and
/// past i64, where Python's int keeps going).
fn int_word(s: &str) -> Option<i64> {
    if let Some(n) = int_str(s) {
        return Some(n);
    }
    let t = strip(s);
    let (neg, body) = match t.chars().next() {
        Some('-') => (true, &t[1..]),
        Some('+') => (false, &t[1..]),
        _ => (false, t),
    };
    if body.is_empty() || body.starts_with('_') || body.ends_with('_') || body.contains("__") {
        return None;
    }
    let digits: String = body.chars().filter(|&c| c != '_').collect();
    let v = crate::pyval::int_decimal(&digits)?;
    Some(if neg { -v } else { v })
}

/// `no vrrp <vrid>`: the whole virtual router, or `(verdict, prose)`.
///
/// The removal comes back as `Op`s on `vrrp` for the PyO3 layer to apply.
pub fn vrrp_remove(vrrp: &Vrrp, iface: &str, words: &[String]) -> Result<Vec<Op>, Refusal> {
    if words.len() != 2 {
        return Err(refusal("usage: no vrrp <vrid>", ""));
    }
    let Some(vrid) = int_word(&words[1]) else {
        return Err(refusal(
            format!("no vrrp '{}': the virtual router id is a number", words[1]),
            "",
        ));
    };
    let routers = vrrp.iter().find(|(n, _)| n == iface).map(|(_, r)| r);
    let Some(routers) = routers.filter(|r| r.iter().any(|(id, _)| *id == vrid)) else {
        return Err(refusal(format!("{iface} has no virtual router {vrid}"), ""));
    };
    let mut ops = vec![Op::Pop(vec![k(iface), Key::I(vrid)])];
    if routers.len() == 1 {
        ops.push(Op::Pop(vec![k(iface)]));
    }
    Ok(ops)
}

/// What two boxes' virtual routers say about each other, as sentences.
///
/// Keyed by (virtual router id, virtual address) and NOT by interface name:
/// the two boxes stand for the same address under the same id, and what that
/// address is called locally is each box's own business - `ens18` here can
/// be `ens19` there and the pair is still correct.
///
/// Two findings, and both are configuration mistakes with no symptom until
/// the day it matters:
///
/// * **the same priority on both boxes.** RFC 5798 breaks the tie by the
///   higher source address, so the pair works and which box holds the service
///   is decided by something the operator never wrote down. The first
///   failover lands wherever the addressing happens to put it.
/// * **an id one box stands for and the other does not.** There is no
///   standby for that address at all: the box holding it is alone, and the
///   screen that was supposed to say so says nothing, because a comparison
///   keyed by interface name would not have looked.
///
/// A different ADDRESS under the same id is the second finding twice over -
/// each box is alone for its own address - and comes out as two lines, which
/// is what it is.
pub fn vrrp_pair_findings(mine: &Vrrp, theirs: &Vrrp) -> PyResult<Vec<String>> {
    fn by_key(vrrp: &Vrrp) -> PyResult<Vec<((i64, String), Value)>> {
        let mut out: Vec<((i64, String), Value)> = Vec::new();
        for (_, routers) in vrrp {
            for (vrid, vr) in routers {
                let addresses = vr
                    .addresses
                    .as_ref()
                    .ok_or_else(|| PyErrKind::Key("'addresses'".into()))?;
                for addr in addresses {
                    let prio = vr
                        .priority
                        .clone()
                        .ok_or_else(|| PyErrKind::Key("'priority'".into()))?;
                    let key = (*vrid, addr.clone());
                    match out.iter_mut().find(|(k, _)| *k == key) {
                        Some(slot) => slot.1 = prio,
                        None => out.push((key, prio)),
                    }
                }
            }
        }
        Ok(out)
    }
    let here = by_key(mine)?;
    let there = by_key(theirs)?;
    let find = |m: &Vec<((i64, String), Value)>, key: &(i64, String)| {
        m.iter().find(|(k, _)| k == key).map(|(_, v)| v.clone())
    };
    let mut keys: Vec<(i64, String)> = here.iter().chain(&there).map(|(k, _)| k.clone()).collect();
    keys.sort();
    keys.dedup();
    let mut findings = Vec::new();
    for key in keys {
        let (vrid, addr) = &key;
        match (find(&here, &key), find(&there, &key)) {
            (Some(_), None) => findings.push(format!(
                "vrrp {vrid} stands for {addr} on this box and on no interface of the peer's, \
                 so nothing takes that address over"
            )),
            (None, Some(_)) => findings.push(format!(
                "vrrp {vrid} stands for {addr} on the peer and on no interface of this box, so \
                 nothing takes that address over"
            )),
            (Some(a), Some(b)) if py_eq(&a, &b) => findings.push(format!(
                "vrrp {vrid} for {addr} is priority {} on both boxes: RFC 5798 breaks that tie \
                 by the higher address, so which box holds the service is decided by the \
                 addressing and not by the configuration",
                str_value(&a)
            )),
            _ => {}
        }
    }
    Ok(findings)
}

/// A refusal as ONE sentence, for the reader that has no console to fold in.
///
/// `prismash --load` files this under `unknown` with the line number, and a
/// file is read by a person looking at a log rather than at a prompt.
pub fn vrrp_why(verdict: &str, prose: &str) -> String {
    prefix_why(verdict, prose)
}

/// A dotted quad, each octet in range. No prefix length, no name.
pub fn _is_ipv4_address(a: &str) -> bool {
    let parts: Vec<&str> = a.split('.').collect();
    parts.len() == 4
        && parts.iter().all(|p| {
            is_number(p) && digits_within(p, 0, 255) && !(p.len() > 1 && p.starts_with('0'))
        })
}

// --------------------------------------------------------- interface numbers

pub const MTU_MIN: i64 = 576;
pub const MTU_MAX: i64 = 9216;
pub const DEFAULT_MTU: i64 = 1500;

/// The MTU an interface with no `mtu` statement has on this box: the
/// tuner's `ethernet { default-mtu <n> }` in startup.conf - DEFAULT_MTU, or
/// less on a card that cannot carry it (#382) - and DEFAULT_MTU when the
/// file has none (#560, #592).
///
/// NOT VPP'S 9000 WHEN THE FILE HAS NO STANZA, since #592: config.py's
/// docstring says why at length. Read from the file the dataplane started
/// with, not guessed: the tuner lowers it on a card whose maximum is below
/// 9000 (#382), and a box set back to 9000 there would be one the card
/// refuses.
pub fn startup_default_mtu(text: Option<&str>) -> i64 {
    let re = py_re(r"\bethernet\s*\{[^}]*?\bdefault-mtu\s+(\d+)", false);
    if let Some(c) = re.captures(text.unwrap_or("")) {
        if let Some(n) = crate::pyval::int_decimal(&c[1]) {
            if (MTU_MIN..=MTU_MAX).contains(&n) {
                return n;
            }
        }
    }
    DEFAULT_MTU
}

/// The cards the tuner claimed on this boot, by the Linux name it gave each
/// one: the `name` of every `dev <pci> { ... }` stanza in startup.conf, in
/// file order. `dev default` carries no name, so it is no card.
///
/// WHY THE VTY READS THIS AT ALL (#605): a card the dataplane has taken is
/// gone from /sys/class/net, and this file is the tuner's own record of what
/// it claimed, so the screen counts the same cards the tuner did.
pub fn startup_claimed_cards(text: Option<&str>) -> Vec<String> {
    let dev = py_re(r"^\s*dev\s+(\S+)\s*\{([^}]*)\}", true);
    let name = py_re(r"^\s*name\s+(\S+)", true);
    let mut out: Vec<String> = Vec::new();
    for m in dev.captures_iter(text.unwrap_or("")) {
        if let Some(n) = name.captures(&m[2]) {
            let n = n[1].to_string();
            if !out.contains(&n) {
                out.push(n);
            }
        }
    }
    out
}

pub const IFACE_VRF_MIN: u64 = 1;
pub const IFACE_VRF_MAX: u64 = 4294967295;
/// The tables the kernel names for itself (#540).
pub const LINUX_OWN_TABLES: [(u64, &str); 3] = [(253, "default"), (254, "main"), (255, "local")];
/// The VRFs that are the box's own (#447, #537).
pub const VRF_RESERVED_PREFIX: &str = "prisma-";

/// policy.vrf_name_error, carried for vrf_device_error: why `name` cannot
/// be a VRF's name, or None (#537). policy.VRF_NAME is
/// `[A-Za-z0-9][A-Za-z0-9_.-]{0,14}`, matched whole.
fn vrf_name_error(name: &str) -> Option<String> {
    let ok = name.chars().count() <= 15
        && name
            .chars()
            .next()
            .is_some_and(|c| c.is_ascii_alphanumeric())
        && name
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || "_.-".contains(c));
    (!ok).then(|| {
        format!("'{name}' is not a VRF name: letters, digits, '_', '.' and '-', at most 15")
    })
}

/// Why `vrf <name> table <table>` cannot be a statement (#540), or None, as
/// (verdict, prose). One predicate for the prompt, the file and the door.
///
/// The name is FRR's VRF and the Linux device both, so it is what both
/// take: policy.VRF_NAME, the rule `vrf-import` checks a name with (#537),
/// which is a Linux interface name. The table is the interface statement's
/// `vrf <n>`, the number VPP and the kernel key the same FIB by.
///
/// `table` is `str(table)`: Python's takes a number or its text.
pub fn vrf_device_error(name: &str, table: &str) -> Option<Refusal> {
    if let Some(why) = vrf_name_error(name) {
        return Some(refusal(format!("vrf {name}: not a name"), why));
    }
    if name == "default" {
        return Some(refusal(
            "vrf default: the table without a VRF",
            "FRR calls the main table 'default'; a device of that name would be a second VRF \
             answering to it",
        ));
    }
    if name.starts_with(VRF_RESERVED_PREFIX) {
        return Some(refusal(
            format!("vrf {name}: {VRF_RESERVED_PREFIX}* is the box's own"),
            "prisma-bp is the backplane the box's containers use; a VRF of the operator's takes \
             another name",
        ));
    }
    if !is_number(table) || !digits_within(table, IFACE_VRF_MIN, IFACE_VRF_MAX) {
        return Some(refusal(
            format!("vrf {name}: table {table} is not a table"),
            format!("the number an interface's 'vrf' takes, <{IFACE_VRF_MIN}-{IFACE_VRF_MAX}>"),
        ));
    }
    let n = digits_value(table).unwrap_or(0);
    if let Some((_, own)) = LINUX_OWN_TABLES.iter().find(|(t, _)| *t == n) {
        return Some(refusal(
            format!("vrf {name}: table {table} is the kernel's own"),
            format!("Linux calls {table} '{own}'; a VRF routes through a table of its own"),
        ));
    }
    None
}

/// Why `name` cannot take `table` beside `devices` ({name: table}), or
/// None: two devices on one table would be two names FRR gives one FIB.
///
/// Each table here is `str()` of the caller's, which is what Python compares.
pub fn vrf_table_taken(devices: &[(String, String)], name: &str, table: &str) -> Option<Refusal> {
    devices
        .iter()
        .find(|(other, t)| other != name && t == table)
        .map(|(other, _)| {
            refusal(
                format!("vrf {name}: table {table} is vrf {other}'s"),
                "one table, one VRF; 'no vrf <name> table' frees it",
            )
        })
}

pub const VLAN_MIN: u64 = 1;
pub const VLAN_MAX: u64 = 4094;

/// None when `word` is a VLAN tag, a sentence when it is not.
///
/// `what` names the half being refused, because a sub-interface carries two
/// tags and "vlan 4095" and "inner 4095" are different mistakes to have made:
/// the outer one is the tag the sub-interface is NAMED after and the inner
/// one is a Q-in-Q customer tag, and an operator reading a refusal has to
/// know which of the two numbers on the line it is about.
pub fn vlan_tag_error(word: &str, what: &str) -> Option<String> {
    if !is_number(word) {
        return Some(format!(
            "{what} '{word}': expected a VLAN tag <{VLAN_MIN}-{VLAN_MAX}>"
        ));
    }
    // ONE ROW, and short (#252): the number typed and the two ends.
    if !digits_within(word, VLAN_MIN, VLAN_MAX) {
        return Some(format!(
            "{what} {word} out of range ({VLAN_MIN}-{VLAN_MAX}): 802.1Q reserves 0 and 4095"
        ));
    }
    None
}

// ----------------------------------------------------------------- globals

/// Which SETTING a top-level `cgnat ...` statement gives a value to.
///
/// Two statements with the same key are the same setting said twice, and the
/// later one replaces the earlier in the candidate. The first three words
/// answer that for every one of them but the export state: `cgnat logging
/// enable` and `cgnat logging disable` are ONE setting and two values, so
/// keying on the value kept both - and the commit then applied both, in
/// whatever order they had been typed in.
///
/// Keys are compared whole. The candidate used to test the stored line
/// against the key as a PREFIX, which is the same answer for every statement
/// this hierarchy has and is one for reasons that hold by accident.
pub fn global_key(line: &str) -> String {
    let w = split_ws(line);
    let first3: Vec<&str> = w.iter().take(3).copied().collect();
    if first3 == ["cgnat", "logging", "enable"] || first3 == ["cgnat", "logging", "disable"] {
        return "cgnat logging".into();
    }
    // The same shape (#633): `rebalance enable` and `rebalance disable`.
    if w.len() >= 2 && w[..2] == ["cgnat", "rebalance"] {
        return "cgnat rebalance".into();
    }
    first3.join(" ")
}

/// A `cgnat ...` setting whose ABSENCE is a value, and the statement that
/// applies that value (#633).
pub const GLOBAL_DEFAULTS: [(&str, &str); 1] = [("cgnat rebalance", "cgnat rebalance disable")];

/// The statements that put a setting of GLOBAL_DEFAULTS back to its
/// default: stated in `running`, stated nowhere in `target`, and not
/// already at the default in `running`.
pub fn globals_defaulted(running: &[String], target: &[String]) -> Vec<String> {
    let mut have: HashMap<String, &String> = HashMap::new();
    for g in running {
        have.insert(global_key(g), g);
    }
    let want: Vec<String> = target.iter().map(|g| global_key(g)).collect();
    let mut defaults = GLOBAL_DEFAULTS.to_vec();
    defaults.sort();
    defaults
        .into_iter()
        .filter(|(key, off)| {
            have.get(*key).is_some_and(|h| h != off) && !want.iter().any(|w| w == key)
        })
        .map(|(_, off)| off.to_string())
        .collect()
}

/// The `cgnat ...` statements in an order that can be applied as it stands.
///
/// Alphabetical order puts `cgnat logging enable` before `cgnat logging udp
/// <collector> src <source>`, and the dataplane refuses the first while the
/// second has not been applied - so a saved configuration, which is written
/// sorted, refused its own line on reload. That path is the one nobody types
/// by hand: it is what the appliance runs at every boot and what `rollback`
/// replays.
///
/// The export state therefore goes last, and everything else stays
/// alphabetical so that two boxes with the same configuration write the same
/// file.
pub fn ordered_globals(lines: &[String]) -> Vec<String> {
    let mut v: Vec<(bool, &String)> = lines
        .iter()
        .map(|l| (global_key(l) == "cgnat logging", l))
        .collect();
    v.sort();
    v.into_iter().map(|(_, l)| l.clone()).collect()
}

// ------------------------------------------------------------------- names

pub const LINUX_IFNAME_MAX: usize = 15;

/// Why Linux cannot name a netdev `name`, or None when it can.
///
/// One sentence for the prompt and for a file, because the two had their
/// own copies of the 15 and the reason. VPP's own names are full of '/',
/// and copying one across as a `linux-name` is the obvious mistake to make.
pub fn linux_ifname_error(name: &str) -> Option<String> {
    if name.is_empty() || name.chars().count() > LINUX_IFNAME_MAX || name.contains('/') {
        return Some(format!(
            "'{name}' cannot be a Linux interface name ({LINUX_IFNAME_MAX} characters, no '/')"
        ));
    }
    None
}

/// Is this VPP's spelling of a loopback?
///
/// `loop0`, `loop1`. Matched rather than guessed at, because naming an
/// interface is how one gets CREATED here, and a typo that happened to look
/// like a loopback would silently make one instead of being refused as an
/// interface the box does not have.
pub fn _is_loopback(name: &str) -> bool {
    name.starts_with("loop") && name.len() > 4 && is_number(&name[4..])
}

pub const BUNDLE_DEFAULTS: [(&str, &str); 3] =
    [("lacp", "active"), ("rate", "slow"), ("hash", "l34")];
pub const BUNDLE_MAX: u64 = 64;

fn bundle_choices(key: &str) -> &'static [&'static str] {
    match key {
        "lacp" => &["active", "passive"],
        "rate" => &["fast", "slow"],
        _ => &["l2", "l23", "l34"],
    }
}

/// Is `name` an LACP bundle, `ae<n>`? Matched for _is_loopback's reason.
pub fn _is_bundle(name: &str) -> bool {
    name.starts_with("ae")
        && name.len() > 2
        && is_number(&name[2..])
        && digits_below(&name[2..], BUNDLE_MAX)
}

/// A bundle with no members yet and the defaults.
pub fn new_bundle() -> Value {
    let mut m = Map::new();
    m.insert("members".into(), json!([]));
    for (k, v) in BUNDLE_DEFAULTS {
        m.insert(k.into(), json!(v));
    }
    Value::Object(m)
}

/// One statement of an `interface ae<n>` block into `bundle` (#455); why it
/// cannot be taken, or "". The same reader for a file and for the prompt.
///
/// The changes to `bundle` come back as `Op`s.
pub fn bundle_statement(bundle: &Value, w: &[String]) -> PyResult<(String, Vec<Op>)> {
    let neg = w.first().is_some_and(|x| x == "no");
    let w = if neg { &w[1..] } else { w };
    if w.first().is_some_and(|x| x == "member") && w.len() == 2 {
        let members = key(bundle, "members")?;
        let has = match members {
            Value::Array(a) => a.iter().any(|m| m.as_str() == Some(&w[1])),
            Value::String(s) => s.contains(w[1].as_str()),
            _ => {
                return Err(PyErrKind::Type(format!(
                    "argument of type '{}' is not iterable",
                    crate::pyval::type_name(members)
                )))
            }
        };
        let mut ops = Vec::new();
        if neg {
            if has {
                ops.push(Op::Remove(vec![k("members")], json!(w[1])));
            }
        } else if !has {
            ops.push(Op::Append(vec![k("members")], json!(w[1])));
        }
        return Ok((String::new(), ops));
    }
    for (key_, word) in [
        ("lacp", &["lacp", "mode"][..]),
        ("rate", &["lacp", "rate"][..]),
        ("hash", &["load-balance"][..]),
    ] {
        if starts(w, word) {
            if neg {
                let d = BUNDLE_DEFAULTS
                    .iter()
                    .find(|(k, _)| *k == key_)
                    .map(|(_, v)| *v)
                    .unwrap_or("");
                return Ok((String::new(), vec![Op::Set(vec![k(key_)], json!(d))]));
            }
            let val = &w[word.len()..];
            let choices = bundle_choices(key_);
            if val.len() != 1 || !choices.contains(&val[0].as_str()) {
                return Ok((
                    format!("expected: {} <{}>", word.join(" "), choices.join("|")),
                    Vec::new(),
                ));
            }
            return Ok((String::new(), vec![Op::Set(vec![k(key_)], json!(val[0]))]));
        }
    }
    Ok((String::new(), Vec::new())) // not a bundle statement: the caller reads it
}

// ------------------------------------------------------------------ tunnels

pub const TUNNEL_MODES: [&str; 4] = ["gre", "ipip", "wireguard", "ipsec"];
pub const TUNNEL_MAX: u64 = 1024;
pub const TUNNEL_LCP_BASE: u64 = 4096;
pub const IPSEC_TRANSPORT_OVERHEAD: i64 = 45;
/// WireGuard's statements and the key each is kept under, in order.
pub const WG_WORDS: [(&str, &str); 7] = [
    ("listen-port", "port"),
    ("private-key", "private"),
    ("peer-public-key", "peer"),
    ("peer-port", "peer_port"),
    ("allowed-prefix", "allowed"),
    ("keepalive", "keepalive"),
    ("preshared-key", "psk"),
];
pub const WG_PORT_DEFAULT: i64 = 51820;
pub const WG_USAGE: &str = "tunnel wireguard listen-port <1-65535> | private-key <key|generate> \
                            | peer-public-key <key> | peer-port <1-65535> | allowed-prefix \
                            <prefix> | keepalive <1-65535> | preshared-key <key|generate>";

fn tunnel_overhead_of(mode: &str, family: u8) -> i64 {
    match (mode, family) {
        ("gre", 4) => 24,
        ("gre", 6) => 44,
        ("ipip", 4) => 20,
        ("ipip", 6) => 40,
        ("wireguard", 4) => 60,
        ("wireguard", 6) => 80,
        ("ipsec", 4) => 65,
        ("ipsec", 6) => 85,
        _ => 0,
    }
}

/// Is `name` a tunnel, `tun<n>`? Matched for _is_loopback's reason.
pub fn _is_tunnel(name: &str) -> bool {
    name.starts_with("tun")
        && name.len() > 3
        && is_number(&name[3..])
        && digits_below(&name[3..], TUNNEL_MAX)
}

/// ipsec.IPSEC_WORDS: the `tunnel ipsec <word>` statements and their keys.
const IPSEC_WORDS: [(&str, &str); 13] = [
    ("preshared-key", "ike_psk"),
    ("certificate", "ike_cert"),
    ("ca", "ike_ca"),
    ("local-id", "ike_local_id"),
    ("remote-id", "ike_remote_id"),
    ("ike-version", "ike_version"),
    ("ike-proposal", "ike_proposals"),
    ("esp-proposal", "esp_proposals"),
    ("ike-lifetime", "ike_life"),
    ("sa-lifetime", "sa_life"),
    ("dpd", "dpd"),
    ("local-selector", "local_ts"),
    ("remote-selector", "remote_ts"),
];
const IPSEC_LISTS: [&str; 4] = ["ike_proposals", "esp_proposals", "local_ts", "remote_ts"];

/// ipsec.new_ipsec, carried for new_tunnel.
fn new_ipsec() -> Value {
    json!({"ike_psk": "", "ike_cert": "", "ike_ca": "", "ike_local_id": "",
           "ike_remote_id": "", "ike_version": 0, "ike_proposals": [],
           "esp_proposals": [], "ike_life": 0, "sa_life": 0, "dpd": -1,
           "local_ts": [], "remote_ts": [], "protection": ""})
}

/// ipsec.protected: mode ipsec, or GRE with `tunnel protection ipsec`.
fn protected(t: &Value) -> bool {
    get(t, "mode") == "ipsec" || (get(t, "mode") == "gre" && get(t, "protection") == "ipsec")
}

fn dpd_said(v: &Value) -> bool {
    !v.is_null() && !py_eq(v, &json!(-1))
}

/// ipsec.said: the `tunnel ipsec` words `tunnel` carries, in order.
fn said(t: &Value) -> Vec<&'static str> {
    IPSEC_WORDS
        .iter()
        .filter(|(_, k)| {
            let v = get(t, k);
            if *k == "dpd" {
                dpd_said(v)
            } else {
                truthy(v)
            }
        })
        .map(|(w, _)| *w)
        .collect()
}

/// `for p in v or []` over a value: a list's items, a str's characters.
fn items(v: &Value) -> PyResult<Vec<Value>> {
    if !truthy(v) {
        return Ok(Vec::new());
    }
    match v {
        Value::Array(a) => Ok(a.clone()),
        Value::String(s) => Ok(s.chars().map(|c| json!(c.to_string())).collect()),
        Value::Object(o) => Ok(o.keys().map(|k| json!(k)).collect()),
        other => Err(PyErrKind::Type(format!(
            "'{}' object is not iterable",
            crate::pyval::type_name(other)
        ))),
    }
}

/// ipsec.ipsec_lines, carried for tunnel_lines.
fn ipsec_lines(t: &Value) -> PyResult<Vec<String>> {
    let mut out = Vec::new();
    if get(t, "mode") == "gre" && get(t, "protection") == "ipsec" {
        out.push(" tunnel protection ipsec".to_string());
    }
    for (word, key) in IPSEC_WORDS {
        let v = get(t, key);
        if IPSEC_LISTS.contains(&key) {
            for p in items(v)? {
                out.push(format!(" tunnel ipsec {word} {}", str_value(&p)));
            }
        } else if key == "dpd" {
            if dpd_said(v) {
                out.push(format!(" tunnel ipsec dpd {}", str_value(v)));
            }
        } else if truthy(v) {
            out.push(format!(" tunnel ipsec {word} {}", str_value(v)));
        }
    }
    Ok(out)
}

const ENCRYPTION: [&str; 8] = [
    "aes128",
    "aes192",
    "aes256",
    "aes128gcm16",
    "aes192gcm16",
    "aes256gcm16",
    "aes128gcm128",
    "aes256gcm128",
];
const INTEGRITY: [&str; 3] = ["sha256", "sha384", "sha512"];
const DH: [&str; 15] = [
    "modp2048",
    "modp3072",
    "modp4096",
    "modp6144",
    "modp8192",
    "ecp256",
    "ecp384",
    "ecp521",
    "ecp256bp",
    "ecp384bp",
    "ecp512bp",
    "curve25519",
    "x25519",
    "curve448",
    "x448",
];
const ESN: [&str; 2] = ["esn", "noesn"];
const WEAK: [(&str, &str); 18] = [
    ("des", "DES is a 56-bit key: broken (RFC 8221: MUST NOT)"),
    (
        "3des",
        "3DES is a 64-bit block cipher (RFC 8221: SHOULD NOT; refused here)",
    ),
    ("cast128", "CAST is a 64-bit block cipher"),
    ("blowfish", "Blowfish is a 64-bit block cipher"),
    ("null", "NULL encryption carries the traffic in clear"),
    ("md5", "MD5 is broken (RFC 8221: MUST NOT)"),
    (
        "sha1",
        "SHA-1 is refused: docs/sdwan.md 4 allows SHA-2 only",
    ),
    ("sha", "SHA-1 is refused: docs/sdwan.md 4 allows SHA-2 only"),
    (
        "prfsha1",
        "SHA-1 is refused: docs/sdwan.md 4 allows SHA-2 only",
    ),
    ("prfmd5", "MD5 is broken (RFC 8247: MUST NOT)"),
    ("aesxcbc", "AES-XCBC is not SHA-2, which is what is allowed"),
    ("modp768", "DH group 1 is 768 bits (RFC 8247: MUST NOT)"),
    (
        "modp1024",
        "DH group 2 is 1024 bits (RFC 8247: SHOULD NOT; refused here)",
    ),
    (
        "modp1536",
        "DH group 5 is 1536 bits (RFC 8247: SHOULD NOT; refused here)",
    ),
    (
        "modp1024s160",
        "DH group 22 is 1024 bits (RFC 8247: SHOULD NOT)",
    ),
    (
        "modp2048s224",
        "DH group 23 has a 224-bit subgroup (RFC 8247: SHOULD NOT)",
    ),
    (
        "modp2048s256",
        "DH group 24 has a 256-bit subgroup (RFC 8247: SHOULD NOT)",
    ),
    (
        "chacha20poly1305",
        "ChaCha20-Poly1305 is not offered for IPsec here: AES-GCM or AES-CBC with SHA-2 only",
    ),
];

/// ipsec.proposal_error, carried for ipsec_error.
fn proposal_error(text: &str, kind: &str) -> Option<Refusal> {
    let toks: Vec<&str> = text.split('-').collect();
    for t in &toks {
        if let Some((_, why)) = WEAK.iter().find(|(w, _)| w == t) {
            return Some(refusal(
                format!("{t} is refused in an {kind}-proposal"),
                format!("{text}: {why}"),
            ));
        }
    }
    let enc: Vec<&&str> = toks.iter().filter(|t| ENCRYPTION.contains(t)).collect();
    if enc.is_empty() {
        return Some(refusal(
            format!("an {kind}-proposal has no cipher"),
            format!("{text}: AES-GCM (aes256gcm16) or AES-CBC (aes256) with SHA-2"),
        ));
    }
    let cbc = enc.iter().any(|t| !t.contains("gcm"));
    if cbc && !toks.iter().any(|t| INTEGRITY.contains(t)) {
        return Some(refusal(
            format!("an {kind}-proposal has AES-CBC and no integrity"),
            format!("{text}: AES-CBC is offered with SHA-2 only: add sha256, sha384 or sha512"),
        ));
    }
    if kind == "ike" && !toks.iter().any(|t| DH.contains(t)) {
        return Some(refusal(
            "an ike-proposal has no DH group",
            format!(
                "{text}: IKE agrees its keys by Diffie-Hellman: add ecp384, ecp256, curve25519 \
                 or modp2048 (groups 14, 19, 20 and above)"
            ),
        ));
    }
    if kind == "ike" && toks.iter().any(|t| ESN.contains(t)) {
        return Some(refusal(
            "an ike-proposal says esn",
            format!("{text}: extended sequence numbers belong in an esp-proposal"),
        ));
    }
    None
}

/// `int(v or 0)`.
fn int_or0(v: &Value) -> PyResult<i64> {
    if truthy(v) {
        int_of(v)
    } else {
        Ok(0)
    }
}

/// ipsec.ipsec_error, carried for tunnel_error.
fn ipsec_error(t: &Value) -> PyResult<Option<Refusal>> {
    if py_eq(get(t, "ike_version"), &json!(1)) {
        return Ok(Some(refusal(
            "IKEv1 is refused",
            "IKEv1 is deprecated (RFC 9395); this box speaks IKEv2 only",
        )));
    }
    for (key_, kind) in [("ike_proposals", "ike"), ("esp_proposals", "esp")] {
        for p in items(get(t, key_))? {
            let p = p
                .as_str()
                .map(String::from)
                .unwrap_or_else(|| str_value(&p));
            if let Some(why) = proposal_error(&p, kind) {
                return Ok(Some(why));
            }
        }
    }
    let psk = truthy(get(t, "ike_psk"));
    let cert = truthy(get(t, "ike_cert"));
    if !psk && !cert {
        return Ok(Some(refusal(
            "no tunnel ipsec preshared-key or certificate",
            "IKE authenticates this end with a preshared key or a certificate, and this tunnel \
             names neither",
        )));
    }
    if psk && cert {
        return Ok(Some(refusal(
            "both a preshared key and a certificate",
            "one way to authenticate per tunnel: remove one",
        )));
    }
    if cert && !truthy(get(t, "ike_ca")) {
        return Ok(Some(refusal(
            "a certificate and no tunnel ipsec ca",
            "the peer's certificate is checked against a CA, named with 'tunnel ipsec ca <name>'",
        )));
    }
    let gre = get(t, "mode") == "gre";
    if gre && !truthy(get(t, "destination")) {
        return Ok(Some(refusal(
            "GRE over IPsec has no destination",
            "a GRE tunnel's header carries both ends",
        )));
    }
    if gre && (truthy(get(t, "local_ts")) || truthy(get(t, "remote_ts"))) {
        return Ok(Some(refusal(
            "selectors on GRE over IPsec",
            "what IPsec protects there is the GRE between the two ends; the routing decides what \
             crosses the GRE",
        )));
    }
    if int_or0(get(t, "underlay"))? != 0 {
        return Ok(Some(refusal(
            "tunnel underlay vrf on an IPsec tunnel",
            "IKE runs in Linux's default table, where the IKE daemon's sockets are; the WAN must \
             be in the default table",
        )));
    }
    Ok(None)
}

/// A tunnel nothing has been said about: no mode, no ends, table 0, and
/// none of WireGuard's statements (#627) - which a GRE or IPIP tunnel
/// carries empty, so its read-back compares equal.
pub fn new_tunnel() -> Value {
    let mut t = json!({"mode": "", "source": "", "destination": "", "underlay": 0,
                       "port": 0, "private": "", "peer": "", "peer_port": 0,
                       "allowed": [], "keepalive": 0, "psk": "",
                       "source_if": ""});
    // IPsec's (#628), empty the same way on every other tunnel.
    if let (Value::Object(m), Value::Object(i)) = (&mut t, new_ipsec()) {
        m.extend(i);
    }
    t
}

/// `value` as an address in its canonical spelling, or None.
pub fn _tunnel_address(value: &str) -> Option<String> {
    let ip = ip_addr(value).ok()?;
    if ip.is_multicast() || ip.is_unspecified() {
        return None;
    }
    Some(ip.to_string())
}

/// `value` as a prefix in its canonical spelling, or None.
pub fn _wg_prefix(value: &str) -> Option<String> {
    ip_net(value, false).ok().map(|n| n.to_string())
}

/// One `tunnel wireguard <word> ...` statement (#627), its words after
/// `wireguard` in `w`, into `tunnel`; why it cannot be taken, or "".
///
/// `generate` is NOT taken here. This reader is the file's as well as the
/// prompt's, and a file that said `private-key generate` would give the box
/// a new key at every boot - and every peer a key it was never told. The
/// prompt makes the key and hands this reader the key itself
/// (Shell.wireguard_generate); a file carries the key.
///
/// The changes to `tunnel` come back as `Op`s.
pub fn wireguard_statement(tunnel: &Value, w: &[String], neg: bool) -> PyResult<(String, Vec<Op>)> {
    let usage = || Ok((format!("expected: {WG_USAGE}"), Vec::new()));
    let Some((word, key_)) = w
        .first()
        .and_then(|f| WG_WORDS.iter().find(|(x, _)| x == f))
        .copied()
    else {
        return usage();
    };
    let val = &w[1..];
    if neg {
        if word == "allowed-prefix" && !val.is_empty() {
            let p = if val.len() == 1 {
                _wg_prefix(&val[0])
            } else {
                None
            };
            let held = match tunnel.get("allowed") {
                None => Vec::new(),
                Some(v) => match v {
                    Value::Array(a) => a.clone(),
                    other => items(other)?,
                },
            };
            let left: Vec<Value> = held
                .into_iter()
                .filter(|a| p.as_deref().is_none_or(|p| a.as_str() != Some(p)))
                .collect();
            return Ok((
                String::new(),
                vec![Op::Set(vec![k("allowed")], Value::Array(left))],
            ));
        }
        let blank = if key_ == "allowed" {
            json!([])
        } else if ["port", "peer_port", "keepalive"].contains(&key_) {
            json!(0)
        } else {
            json!("")
        };
        return Ok((String::new(), vec![Op::Set(vec![k(key_)], blank)]));
    }
    if val.len() != 1 {
        return usage();
    }
    let v = &val[0];
    if ["listen-port", "peer-port", "keepalive"].contains(&word) {
        if !is_number(v) || !digits_within(v, 1, 65535) {
            return Ok((
                format!("expected: tunnel wireguard {word} <1-65535>"),
                Vec::new(),
            ));
        }
        let n = digits_value(v).unwrap_or(0) as i64;
        let n = if word != "keepalive" && n == WG_PORT_DEFAULT {
            0
        } else {
            n
        };
        return Ok((String::new(), vec![Op::Set(vec![k(key_)], json!(n))]));
    }
    if word == "allowed-prefix" {
        let Some(p) = _wg_prefix(v) else {
            return Ok((
                "expected: tunnel wireguard allowed-prefix <prefix>".into(),
                Vec::new(),
            ));
        };
        let mut ops = vec![Op::SetDefault(vec![k("allowed")], json!([]))];
        let has = match tunnel.get("allowed") {
            None => false,
            Some(Value::String(s)) => s.contains(p.as_str()),
            Some(other) => items(other)?.iter().any(|a| a.as_str() == Some(&p)),
        };
        if !has {
            ops.push(Op::Append(vec![k("allowed")], json!(p)));
        }
        return Ok((String::new(), ops));
    }
    if v == "generate" {
        return Ok((
            format!(
                "'tunnel wireguard {word} generate' is typed at the prompt, which makes the key; \
                 a file carries the key itself"
            ),
            Vec::new(),
        ));
    }
    match wgkeys::key_from_text(v) {
        None => Ok((
            format!("expected: tunnel wireguard {word} <key>, 32 bytes in base64 (44 characters)"),
            Vec::new(),
        )),
        Some(key) => Ok((String::new(), vec![Op::Set(vec![k(key_)], json!(key))])),
    }
}

/// Why `tunnel` cannot be created yet, as (verdict, prose), or None. Asked
/// by `commit check`: the dataplane takes a tunnel whole, with both ends
/// and its kind, so one missing any of them is a statement it cannot hold.
pub fn tunnel_error(tunnel: &Value) -> PyResult<Option<Refusal>> {
    let mode = get(tunnel, "mode");
    let wg = mode == "wireguard";
    let said_wg: Vec<&str> = WG_WORDS
        .iter()
        .filter(|(_, v)| truthy(get(tunnel, v)))
        .map(|(k, _)| *k)
        .collect();
    if !said_wg.is_empty() && truthy(mode) && !wg {
        return Ok(Some(refusal(
            format!(
                "tunnel wireguard {} on a {} tunnel",
                said_wg[0],
                str_value(key(tunnel, "mode")?)
            ),
            "only a tunnel in mode wireguard takes the wireguard statements",
        )));
    }
    if truthy(get(tunnel, "protection")) && !(mode == "" || mode == "gre") {
        return Ok(Some(refusal(
            format!(
                "tunnel protection ipsec on a {} tunnel",
                str_value(key(tunnel, "mode")?)
            ),
            "protection is for GRE; an IPsec tunnel is 'tunnel mode ipsec'",
        )));
    }
    let isaid = said(tunnel);
    if !isaid.is_empty() && truthy(mode) && !protected(tunnel) {
        return Ok(Some(refusal(
            format!(
                "tunnel ipsec {} on a {} tunnel",
                isaid[0],
                str_value(key(tunnel, "mode")?)
            ),
            "only 'tunnel mode ipsec', or a GRE tunnel with 'tunnel protection ipsec', takes the \
             ipsec statements",
        )));
    }
    if wg {
        return wireguard_error(tunnel);
    }
    if mode == "ipsec" {
        // The far end is the SA's, not the interface's: a hub's tunnel to a
        // branch behind NAT or on a dynamic address has no destination.
        if !tunnel_has_source(tunnel) {
            return Ok(Some(refusal(
                "no tunnel source",
                "an IPsec tunnel is created with its source, the address IKE listens on",
            )));
        }
        if truthy(get(tunnel, "destination")) {
            if let Some(why) = _tunnel_ends_error(tunnel)? {
                return Ok(Some(why));
            }
        }
        return ipsec_error(tunnel);
    }
    let missing: Vec<&str> = ["mode", "source", "destination"]
        .into_iter()
        .filter(|w| {
            !(if *w == "source" {
                tunnel_has_source(tunnel)
            } else {
                truthy(get(tunnel, w))
            })
        })
        .collect();
    if !missing.is_empty() {
        return Ok(Some(refusal(
            format!("no tunnel {}", missing[0]),
            format!(
                "a tunnel is created with its mode, its source and its destination, and this one \
                 lacks {}",
                missing.join(", ")
            ),
        )));
    }
    if let Some(why) = _tunnel_ends_error(tunnel)? {
        return Ok(Some(why));
    }
    if protected(tunnel) {
        ipsec_error(tunnel)
    } else {
        Ok(None)
    }
}

/// `ipaddress.ip_address(v)` for a value: its text, or an int as the
/// address it numbers (IPv4 below 2**32).
fn ip_of(v: &Value) -> PyResult<PyIp> {
    match v {
        Value::String(s) => ip_addr(s),
        Value::Number(n) if n.as_u64().is_some() => {
            let n = n.as_u64().unwrap_or(0) as u128;
            Ok(PyIp::new(n >= 1 << 32, n))
        }
        other => Err(PyErrKind::Value(format!(
            "{} does not appear to be an IPv4 or IPv6 address",
            str_value(other)
        ))),
    }
}

/// (verdict, prose) when the two ends cannot be one tunnel, or None.
/// A source that is an interface's and has not resolved yet (#631) has
/// nothing to compare: the commit resolves it first, and says when it
/// cannot.
pub fn _tunnel_ends_error(tunnel: &Value) -> PyResult<Option<Refusal>> {
    if !truthy(get(tunnel, "source")) {
        return Ok(None);
    }
    let src = ip_of(key(tunnel, "source")?)?;
    let dst = ip_of(key(tunnel, "destination")?)?;
    if src.version() != dst.version() {
        return Ok(Some(refusal(
            "source and destination differ in family",
            format!(
                "{src} is IPv{} and {dst} IPv{}; the outer packet has one header",
                src.version(),
                dst.version()
            ),
        )));
    }
    if src == dst {
        return Ok(Some(refusal(
            "source and destination are one address",
            format!("{src} cannot be both ends of a tunnel"),
        )));
    }
    Ok(None)
}

/// Why a WireGuard `tunnel` (#627) cannot be created yet, as (verdict,
/// prose), or None. The destination is NOT required: a hub does not know
/// the address a branch behind NAT will come from, and VPP learns it from
/// the branch's handshake (measured: a peer added with no endpoint was
/// ESTABLISHED at the address the far end sent from).
pub fn wireguard_error(tunnel: &Value) -> PyResult<Option<Refusal>> {
    let missing: Vec<&str> = [
        ("source", "source"),
        ("wireguard private-key", "private"),
        ("wireguard peer-public-key", "peer"),
    ]
    .into_iter()
    .filter(|(_, k)| {
        !(if *k == "source" {
            tunnel_has_source(tunnel)
        } else {
            truthy(get(tunnel, k))
        })
    })
    .map(|(w, _)| w)
    .collect();
    if !missing.is_empty() {
        return Ok(Some(refusal(
            format!("no tunnel {}", missing[0]),
            format!(
                "a WireGuard tunnel is created with its source, its private key and its peer's \
                 public key, and this one lacks {}",
                missing.join(", ")
            ),
        )));
    }
    if int_or0(get(tunnel, "underlay"))? != 0 {
        // Measured for #625: VPP 26.06's WireGuard has no outer-table option.
        return Ok(Some(refusal(
            "tunnel underlay vrf on a WireGuard tunnel",
            "the dataplane's WireGuard sends and receives in table 0 only, so its WAN must be in \
             the default table",
        )));
    }
    if truthy(get(tunnel, "destination")) {
        return _tunnel_ends_error(tunnel);
    }
    Ok(None)
}

/// A tunnel's number as Python's sort key reads it, `int(n[3:])` or 0:
/// digits compared as the number they are, whatever their length.
fn tun_number(n: &str) -> (usize, String) {
    let d = from_char(n, 3);
    if is_number(d) {
        let t = d.trim_start_matches('0');
        (t.len(), t.to_string())
    } else {
        (0, String::new())
    }
}

fn keys_eq(a: &[Value], b: &[Value]) -> bool {
    a.len() == b.len() && a.iter().zip(b).all(|(x, y)| py_eq(x, y))
}

/// `a or b` on two values.
fn or<'a>(a: &'a Value, b: &'a Value) -> &'a Value {
    if truthy(a) {
        a
    } else {
        b
    }
}

/// [(name, the earlier tunnel it repeats)] for each tunnel of `tunnels`
/// ({name: tunnel}) whose mode, ends and underlay table another one has
/// (#626). The dataplane keys a tunnel by those four and refuses the
/// second: measured in lab/tunnel.sh, tun1 made GRE with the ends of the
/// GRE tun0 failed the commit with -79 ("exists"), while a GRE and an IPIP
/// tunnel between the same two addresses coexist.
pub fn tunnel_twins(tunnels: &Map<String, Value>) -> PyResult<Vec<(String, String)>> {
    let mut names: Vec<&String> = tunnels.keys().collect();
    names.sort_by_key(|n| tun_number(n));
    let mut seen: Vec<(Vec<Value>, String)> = Vec::new();
    let mut out = Vec::new();
    for name in names {
        let t = &tunnels[name.as_str()];
        if !truthy(get(t, "mode")) || !tunnel_has_source(t) {
            continue;
        }
        if key(t, "mode")? == "ipsec" {
            // An IPsec interface has no ends in the dataplane (#628).
            continue;
        }
        let mut keys = vec![vec![
            key(t, "mode")?.clone(),
            or(get(t, "source"), get(t, "source_if")).clone(),
            get(t, "destination").clone(),
            json!(int_or0(get(t, "underlay"))?),
        ]];
        if key(t, "mode")? == "wireguard" {
            // Keyed by what the dataplane demultiplexes on: its UDP port and
            // its peer's key (#627).
            let port = get(t, "port");
            let port = if truthy(port) {
                int_of(port)?
            } else {
                WG_PORT_DEFAULT
            };
            keys = vec![vec![json!("wireguard port"), json!(port)]];
            if truthy(get(t, "peer")) {
                keys.push(vec![json!("wireguard peer"), key(t, "peer")?.clone()]);
            }
        }
        for kk in &keys {
            if let Some((_, first)) = seen.iter().find(|(s, _)| keys_eq(s, kk)) {
                out.push((name.clone(), first.clone()));
                break;
            }
        }
        for kk in keys {
            if !seen.iter().any(|(s, _)| keys_eq(s, &kk)) {
                seen.push((kk, name.clone()));
            }
        }
    }
    Ok(out)
}

/// The bytes `tunnel` adds to every packet, 0 while it is incomplete.
/// The family is the source's, else - an interface's source not resolved
/// yet (#631) - the destination's, else IPv4.
pub fn tunnel_overhead(tunnel: &Value) -> PyResult<i64> {
    if !truthy(get(tunnel, "mode")) || !tunnel_has_source(tunnel) {
        return Ok(0);
    }
    // `tunnel.get("source") or tunnel.get("destination") or ""`: a missing
    // or None end is "", which has no colon (#679's review).
    let ends = or(get(tunnel, "source"), get(tunnel, "destination"));
    let family = if truthy(ends) && has_colon(ends)? {
        6
    } else {
        4
    };
    let extra = if get(tunnel, "protection") == "ipsec" {
        IPSEC_TRANSPORT_OVERHEAD
    } else {
        0
    };
    let mode = key(tunnel, "mode")?.as_str().unwrap_or("");
    Ok(tunnel_overhead_of(mode, family) + extra)
}

/// Does `tunnel` encrypt what it carries: its mode does, or it is GRE
/// protected by IPsec (#628)?
pub fn tunnel_encrypted(tunnel: &Value) -> bool {
    let mode = tunnel.get("mode").and_then(|m| m.as_str()).unwrap_or("");
    mode == "wireguard" || mode == "ipsec" || get(tunnel, "protection") == "ipsec"
}

/// The keys of `tunnel` that tunnel_dataplane keeps, in order, and whether
/// its ends are blanked (an `ipsec` tunnel's): what the PyO3 layer builds
/// the caller's dict from, so the values are the caller's own objects as
/// in Python's comprehension.
pub fn tunnel_dataplane_keys(keys: &[String], mode_ipsec: bool) -> (Vec<String>, bool) {
    let kept = keys
        .iter()
        .filter(|k| *k != "source_if" && !IPSEC_WORDS.iter().any(|(_, v)| v == k))
        .cloned()
        .collect();
    (kept, mode_ipsec)
}

/// What of `tunnel` the dataplane holds (#628): every statement but the
/// IPsec ones, which only the IKE daemon reads - so a new preshared key,
/// proposal or identity rewrites strongSwan's configuration and leaves the
/// interface, its addresses and its routing alone. An `ipsec` tunnel is
/// VPP's IPsec interface, which has no ends of its own (its SAs carry
/// them): its source and destination are the IKE daemon's too.
pub fn tunnel_dataplane(tunnel: &Map<String, Value>) -> Map<String, Value> {
    let keys: Vec<String> = tunnel.keys().cloned().collect();
    let ipsec = tunnel.get("mode").is_some_and(|m| m == "ipsec");
    let (kept, blank) = tunnel_dataplane_keys(&keys, ipsec);
    let mut out: Map<String, Value> = kept
        .into_iter()
        .map(|k| {
            let v = tunnel[&k].clone();
            (k, v)
        })
        .collect();
    if blank {
        out.insert("source".into(), json!(""));
        out.insert("destination".into(), json!(""));
    }
    out
}

/// Whether an interface of `cfg` in the tunnel's underlay table holds its
/// source address (#626). The dataplane creates a tunnel from an address it
/// does not have - and sends from it: nothing answers what comes back.
///
/// `cfg` is cfg.addresses, in its order, and cfg.vrfs - or the error
/// reading them raised, which is raised only where Python reads them: a
/// tunnel that follows an interface is answered without `cfg`.
#[allow(clippy::type_complexity)]
pub fn tunnel_source_held(
    cfg: Result<(&[(String, Vec<String>)], &Map<String, Value>), PyErrKind>,
    tunnel: &Value,
) -> PyResult<bool> {
    let src = get(tunnel, "source");
    if truthy(get(tunnel, "source_if")) {
        return Ok(true); // followed, not held: tunnel_source_warnings()
    }
    let (addresses, vrfs) = cfg?;
    for (name, addrs) in addresses {
        let vrf = vrfs.get(name).cloned().unwrap_or(json!(0));
        if !py_eq(&vrf, &json!(int_or0(get(tunnel, "underlay"))?)) {
            continue;
        }
        for a in addrs {
            let host = a.split('/').next().unwrap_or("");
            if src.as_str() == Some(host) {
                return Ok(true);
            }
            let canon = _tunnel_address(host);
            let same = match (&canon, src) {
                (None, Value::Null) => true,
                (Some(c), Value::String(s)) => c == s,
                _ => false,
            };
            if same {
                return Ok(true);
            }
        }
    }
    Ok(false)
}

/// Does `cfg` measure a path (#630)? While it does, every BGP import
/// map begins with the call of PQ-IN (quality.hook_lines).
///
/// `quality` is the values of cfg.quality.
pub fn quality_on(quality: &[Value]) -> bool {
    quality.iter().any(|q| truthy(get(q, "probe")))
}

/// The statements of `tunnel`, in the order a block carries them.
pub fn tunnel_lines(tunnel: &Value) -> PyResult<Vec<String>> {
    let mut out = Vec::new();
    if truthy(get(tunnel, "mode")) {
        out.push(format!(" tunnel mode {}", str_value(key(tunnel, "mode")?)));
    }
    for k_ in ["source", "destination"] {
        let v = if k_ == "source" {
            get(tunnel, "source_if")
        } else {
            &NULL
        };
        if truthy(v) || truthy(get(tunnel, k_)) {
            let shown = if truthy(v) { v } else { key(tunnel, k_)? };
            out.push(format!(" tunnel {k_} {}", str_value(shown)));
        }
    }
    if truthy(get(tunnel, "underlay")) {
        out.push(format!(
            " tunnel underlay vrf {}",
            str_value(key(tunnel, "underlay")?)
        ));
    }
    // WireGuard's (#627), in the order an operator says them; the keys are
    // written whole, and blanked on every screen by system.redact().
    for (word, key_) in WG_WORDS {
        let v = get(tunnel, key_);
        if key_ == "allowed" {
            for p in items(v)? {
                out.push(format!(
                    " tunnel wireguard allowed-prefix {}",
                    str_value(&p)
                ));
            }
        } else if truthy(v) {
            out.push(format!(" tunnel wireguard {word} {}", str_value(v)));
        }
    }
    // IPsec's (#628), the preshared key whole for the same reason.
    out.extend(ipsec_lines(tunnel)?);
    Ok(out)
}

// -------------------------------------------------------------- a WAN (#631)

pub const DHCP_DISTANCE_DEFAULT: i64 = 254;
pub const DHCP_DISTANCE_MIN: u64 = 1;
pub const DHCP_DISTANCE_MAX: u64 = 255;

fn dhcp_usage() -> String {
    format!(
        "ipv4 address dhcp | dhcp default-route distance <{DHCP_DISTANCE_MIN}-{DHCP_DISTANCE_MAX}>"
    )
}

/// `w[1:] if w[:1] == ["no"] else w`, and whether it was.
fn unneg(w: &[String]) -> (bool, &[String]) {
    if w.first().is_some_and(|x| x == "no") {
        (true, &w[1..])
    } else {
        (false, w)
    }
}

/// Is `w` (a statement's words, `no` and all) one of an interface's
/// DHCP statements (#631): `ipv4 address dhcp` or `dhcp ...`?
pub fn is_dhcp_statement(w: &[String]) -> bool {
    let (_, v) = unneg(w);
    starts(v, &["ipv4", "address", "dhcp"]) || starts(v, &["dhcp"])
}

/// One DHCP statement of interface `iface` (#631) into `dhcp` ({interface:
/// distance}); why it cannot be taken, or "". The same reader for a file
/// and for the prompt.
///
/// The distance is the lease's default route's, so it means nothing on an
/// interface that takes no lease: refused there rather than kept for a
/// statement that may never come. `no ipv4 address dhcp` takes both.
///
/// The changes to `dhcp` come back as `Op`s.
pub fn dhcp_statement(dhcp: &Map<String, Value>, iface: &str, w: &[String]) -> (String, Vec<Op>) {
    let (neg, v) = unneg(w);
    let none = |s: String| (s, Vec::new());
    if starts(v, &["ipv4", "address", "dhcp"]) {
        if v.len() != 3 {
            return none(format!("expected: {}", dhcp_usage()));
        }
        let op = if neg {
            Op::Pop(vec![k(iface)])
        } else {
            Op::SetDefault(vec![k(iface)], json!(0))
        };
        return (String::new(), vec![op]);
    }
    let first2: Vec<String> = v.iter().take(2).cloned().collect();
    if neg
        && (eq_words(&first2, &["dhcp"]) || eq_words(&first2, &["dhcp", "default-route"]))
        && (v.len() <= 2 || v[2] == "distance")
    {
        let mut ops = Vec::new();
        if dhcp.contains_key(iface) {
            ops.push(Op::Set(vec![k(iface)], json!(0)));
        }
        return (String::new(), ops);
    }
    if !starts(v, &["dhcp", "default-route", "distance"])
        || v.len() != 4
        || !is_number(&v[3])
        || !digits_within(&v[3], DHCP_DISTANCE_MIN, DHCP_DISTANCE_MAX)
    {
        return none(format!("expected: {}", dhcp_usage()));
    }
    if !dhcp.contains_key(iface) {
        return none(
            "dhcp default-route distance: this interface takes no lease; 'ipv4 address dhcp' \
             comes first"
                .into(),
        );
    }
    let n = digits_value(&v[3]).unwrap_or(0) as i64;
    let n = if n == DHCP_DISTANCE_DEFAULT { 0 } else { n };
    (String::new(), vec![Op::Set(vec![k(iface)], json!(n))])
}

/// The DHCP statements of `iface`'s block, in the order it carries
/// them; a distance at its default is not written, as everywhere here.
pub fn dhcp_lines(dhcp: &Map<String, Value>, iface: &str) -> Vec<String> {
    let Some(d) = dhcp.get(iface) else {
        return Vec::new();
    };
    let mut out = vec![" ipv4 address dhcp".to_string()];
    if truthy(d) {
        out.push(format!(" dhcp default-route distance {}", str_value(d)));
    }
    out
}

/// The distance `iface`'s lease's default route is given.
pub fn dhcp_distance(dhcp: &Map<String, Value>, iface: &str) -> PyResult<i64> {
    match dhcp.get(iface) {
        Some(v) if truthy(v) => int_of(v),
        _ => Ok(DHCP_DISTANCE_DEFAULT),
    }
}

/// [(verdict, prose)] for each interface of `cfg` that cannot take a lease
/// as configured (#631), for `commit check`:
///
/// * a loopback or a tunnel: there is no link to ask on;
/// * an interface that also has an IPv4 address typed: the dataplane's
///   client puts the lease's address BESIDE the others and takes it away
///   at expiry, so which address the box answers from would depend on the
///   lease - an interface's IPv4 address is leased or typed, not both.
///
/// `dhcp`, `loopbacks` and `addresses` are cfg's.
pub fn dhcp_errors(
    dhcp: &[String],
    loopbacks: &[String],
    addresses: &HashMap<String, Vec<String>>,
) -> Vec<Refusal> {
    let mut out = Vec::new();
    let mut names: Vec<&String> = dhcp.iter().collect();
    names.sort();
    for name in names {
        if loopbacks.contains(name) || _is_tunnel(name) || _is_loopback(name) {
            let what = if _is_tunnel(name) {
                "tunnel"
            } else {
                "loopback"
            };
            out.push(refusal(
                format!("interface {name}: ipv4 address dhcp on a {what}"),
                format!("a lease is asked for on a link, and a {what} has none to ask on"),
            ));
            continue;
        }
        let typed: Vec<&String> = addresses
            .get(name)
            .map(|a| a.iter().filter(|a| !a.contains(':')).collect())
            .unwrap_or_default();
        if let Some(first) = typed.first() {
            // The names in the prose, which folds.
            out.push(refusal(
                "an IPv4 address both leased and typed",
                format!(
                    "{name}: ipv4 address dhcp and ipv4 address {first}; an interface's IPv4 \
                     address is leased or typed, not both: the lease's would stand beside the \
                     typed one and go at its expiry"
                ),
            ));
        }
    }
    out
}

// ------------------------------------------------------------- PPPoE (#643)

pub const PPPOE_DISTANCE_DEFAULT: i64 = DHCP_DISTANCE_DEFAULT;
pub const PPPOE_WORDS: [(&str, &str); 3] = [
    ("username", "user"),
    ("password", "password"),
    ("service-name", "service"),
];
pub const PPPOE_NAME_MAX: usize = 64;
pub const PPPOE_PASSWORD_MAX: usize = 128;

fn pppoe_usage() -> String {
    format!(
        "ipv4 address pppoe | pppoe username <name> | pppoe password <password> | pppoe \
         service-name <name> | pppoe default-route distance <{DHCP_DISTANCE_MIN}-{DHCP_DISTANCE_MAX}>"
    )
}

/// What `ipv4 address pppoe` alone says: nothing yet but that it dials.
pub fn new_pppoe_client() -> Value {
    json!({"user": "", "password": "", "service": "", "distance": 0})
}

/// Is `w` (`no` and all) `ipv4 address pppoe` or an interface's
/// `pppoe ...` (#643)?
pub fn is_pppoe_client_statement(w: &[String]) -> bool {
    let (_, v) = unneg(w);
    starts(v, &["ipv4", "address", "pppoe"]) || starts(v, &["pppoe"])
}

/// Why `value` cannot be `pppoe <word>`'s, or None (#643).
pub fn pppoe_value_error(word: &str, value: &str) -> Option<String> {
    if word == "service-name" {
        if !py_re(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$", false).is_match(value) {
            return Some("a service name is 1 to 64 letters, digits, '.', '_' or '-'".into());
        }
        return None;
    }
    let (top, what) = if word == "username" {
        (PPPOE_NAME_MAX, "a username")
    } else {
        (PPPOE_PASSWORD_MAX, "a password")
    };
    let n = value.chars().count();
    if !(1..=top).contains(&n)
        || value
            .chars()
            .any(|c| " \"\\".contains(c) || !(33..=126).contains(&(c as u32)))
    {
        return Some(format!(
            "{what} is 1 to {top} printable characters with no space, quote or backslash"
        ));
    }
    None
}

/// One PPPoE statement of interface `iface` (#643) into `clients`
/// ({interface: new_pppoe_client()'s shape}); why it cannot be taken, or
/// "". The same reader for a file and for the prompt, as DHCP's is.
///
/// `pppoe ...` means nothing on an interface that does not dial, and is
/// refused there; `no ipv4 address pppoe` takes every one of them.
///
/// The changes to `clients` come back as `Op`s.
pub fn pppoe_client_statement(
    clients: &Map<String, Value>,
    iface: &str,
    w: &[String],
) -> (String, Vec<Op>) {
    let (neg, v) = unneg(w);
    let none = |s: String| (s, Vec::new());
    let ok = |op: Op| (String::new(), vec![op]);
    if starts(v, &["ipv4", "address", "pppoe"]) {
        if v.len() != 3 {
            return none(format!("expected: {}", pppoe_usage()));
        }
        return ok(if neg {
            Op::Pop(vec![k(iface)])
        } else {
            Op::SetDefault(vec![k(iface)], new_pppoe_client())
        });
    }
    let word = v.get(1).map(String::as_str).unwrap_or("");
    let held_key = PPPOE_WORDS
        .iter()
        .find(|(w, _)| *w == word)
        .map(|(_, k)| *k);
    if held_key.is_none() && word != "default-route" {
        return none(format!("expected: {}", pppoe_usage()));
    }
    if !clients.contains_key(iface) {
        return none(format!(
            "pppoe {word}: this interface does not dial; 'ipv4 address pppoe' comes first"
        ));
    }
    let at = |key_: &str| vec![k(iface), k(key_)];
    if word == "default-route" {
        let rest = &v[2..];
        if neg
            && (v.len() == 2
                || eq_words(rest, &["distance"])
                || (rest.first().is_some_and(|x| x == "distance") && v.len() == 4))
        {
            return ok(Op::Set(at("distance"), json!(0)));
        }
        if !rest.first().is_some_and(|x| x == "distance")
            || v.len() != 4
            || !is_number(&v[3])
            || !digits_within(&v[3], DHCP_DISTANCE_MIN, DHCP_DISTANCE_MAX)
        {
            return none(format!("expected: {}", pppoe_usage()));
        }
        let n = digits_value(&v[3]).unwrap_or(0) as i64;
        let n = if n == PPPOE_DISTANCE_DEFAULT { 0 } else { n };
        return ok(Op::Set(at("distance"), json!(n)));
    }
    let held_key = held_key.unwrap_or("");
    if neg {
        if v.len() > 3 {
            return none(format!("expected: {}", pppoe_usage()));
        }
        return ok(Op::Set(at(held_key), json!("")));
    }
    if v.len() != 3 {
        return none(format!("expected: {}", pppoe_usage()));
    }
    if let Some(why) = pppoe_value_error(word, &v[2]) {
        return none(why);
    }
    ok(Op::Set(at(held_key), json!(v[2])))
}

/// The PPPoE statements of `iface`'s block (#643), in the order a file
/// carries them; a distance at its default is not written.
pub fn pppoe_client_lines(clients: &Map<String, Value>, iface: &str) -> PyResult<Vec<String>> {
    let held = match clients.get(iface) {
        None | Some(Value::Null) => return Ok(Vec::new()),
        Some(h) => h,
    };
    let mut out = vec![" ipv4 address pppoe".to_string()];
    for (word, key_) in PPPOE_WORDS {
        if truthy(get(held, key_)) {
            out.push(format!(" pppoe {word} {}", str_value(key(held, key_)?)));
        }
    }
    if truthy(get(held, "distance")) {
        out.push(format!(
            " pppoe default-route distance {}",
            str_value(key(held, "distance")?)
        ));
    }
    Ok(out)
}

/// The distance `iface`'s session's default route is given (#643).
pub fn pppoe_distance(clients: &Map<String, Value>, iface: &str) -> PyResult<i64> {
    let held = clients.get(iface).filter(|h| truthy(h)).unwrap_or(&NULL);
    let d = get(held, "distance");
    if truthy(d) {
        int_of(d)
    } else {
        Ok(PPPOE_DISTANCE_DEFAULT)
    }
}

/// What pppoe_client_errors reads of a Config.
#[derive(Debug, Clone, Default)]
pub struct PppoeCfg {
    /// cfg.pppoe["interfaces"], the BNG's access interfaces
    pub access: Vec<String>,
    /// cfg.pppoe_client, in its order
    pub pppoe_client: Map<String, Value>,
    pub loopbacks: Vec<String>,
    pub addresses: HashMap<String, Vec<String>>,
    /// the interfaces of cfg.dhcp
    pub dhcp: Vec<String>,
    /// the interfaces of cfg.linux_names
    pub linux_names: Vec<String>,
    pub vrfs: Map<String, Value>,
}

/// [(verdict, prose)] for each interface of `cfg` that cannot dial as
/// configured (#643), for `commit check`:
///
/// * a loopback or a tunnel: there is no link to dial on;
/// * its IPv4 address typed or leased too: the session gives one, and an
///   interface's IPv4 address comes from one place;
/// * no username or no password: the concentrator asks for both;
/// * a BNG access interface (`pppoe` > `interface`): the guard hands that
///   interface's PPPoE to the subscribers' control plane, and the box would
///   answer its own WAN's discovery as a server (docs/bng.md);
/// * no Linux pair: pppd dials on it, and there is nothing else to dial on;
/// * in a VRF: the session's interface is made in the main table, and the
///   WAN's table is not followed in this release.
pub fn pppoe_client_errors(cfg: &PppoeCfg) -> PyResult<Vec<Refusal>> {
    let mut out = Vec::new();
    let mut names: Vec<&String> = cfg.pppoe_client.keys().collect();
    names.sort();
    for name in names {
        let held = &cfg.pppoe_client[name.as_str()];
        if cfg.loopbacks.contains(name) || _is_tunnel(name) || _is_loopback(name) {
            let what = if _is_tunnel(name) {
                "tunnel"
            } else {
                "loopback"
            };
            out.push(refusal(
                format!("ipv4 address pppoe on a {what}"),
                format!(
                    "interface {name}: a session is dialled on a link, and a {what} has none to \
                     dial on"
                ),
            ));
            continue;
        }
        let typed: Vec<&String> = cfg
            .addresses
            .get(name)
            .map(|a| a.iter().filter(|a| !a.contains(':')).collect())
            .unwrap_or_default();
        if !typed.is_empty() || cfg.dhcp.contains(name) {
            let other = match typed.first() {
                Some(t) => format!("ipv4 address {t}"),
                None => "ipv4 address dhcp".into(),
            };
            out.push(refusal(
                "two ways to the same IPv4 address",
                format!(
                    "{name}: ipv4 address pppoe and {other}; the session gives the interface its \
                     address, and an interface's IPv4 address comes from one place"
                ),
            ));
        }
        for (verdict, word, key_) in [
            ("no pppoe username", "username", "user"),
            ("no pppoe password", "password", "password"),
        ] {
            if !truthy(get(held, key_)) {
                out.push(refusal(
                    verdict,
                    format!(
                        "interface {name}: the concentrator asks for a username and a password; \
                         'pppoe {word} <...>' gives it"
                    ),
                ));
            }
        }
        if cfg.access.contains(name) {
            out.push(refusal(
                "a WAN that is also a PPPoE access interface",
                format!(
                    "{name} dials as a client and is named under 'pppoe' > 'interface' too: the \
                     BNG would take its concentrator's frames as a subscriber's; give the BNG \
                     another interface"
                ),
            ));
        }
        if !cfg.linux_names.contains(name) {
            out.push(refusal(
                "a WAN with no Linux pair",
                format!(
                    "interface {name}: pppd dials on the interface's Linux end, and it has none; \
                     its name may be one Linux cannot take, which 'linux-name' changes"
                ),
            ));
        }
        let vrf = cfg.vrfs.get(name.as_str()).unwrap_or(&NULL);
        if int_or0(vrf)? != 0 {
            out.push(refusal(
                "a PPPoE WAN in a VRF",
                format!(
                    "interface {name} is in table {}; the session's interface is made in the \
                     main table, and a WAN in a VRF does not dial in this release",
                    str_value(vrf)
                ),
            ));
        }
    }
    Ok(out)
}

// ------------------------------------------------- a tunnel's source (#631)

/// The source tunnel `name` (tun<n>) is made from while the interface its
/// source follows has no address (#631): an address of 0.0.0.0/8 (RFC 1122,
/// "this network", never routed) or of 100::/64 (RFC 6666's discard
/// prefix), one per tunnel. Per tunnel, because the dataplane keys a GRE or
/// IPIP tunnel by its ends: measured on VPP 26.06, a second GRE tunnel from
/// 0.0.0.0 to the same destination was refused -79 ("exists"), and from
/// 0.0.0.1 and 0.0.0.2 both were made - two WANs' tunnels to one hub,
/// loaded at boot before either lease, would otherwise fail the load.
pub fn unresolved_source(name: &str, v6: bool) -> String {
    let d = from_char(name, 3);
    let n = if is_number(d) {
        d.parse::<BigUint>().unwrap_or_default()
    } else {
        BigUint::default()
    } + 1u32;
    if v6 {
        format!("100::{n:x}")
    } else {
        format!("0.0.{}.{}", &n >> 8u32, &n & BigUint::from(255u32))
    }
}

/// Is `addr` no source yet: empty, or one unresolved_source() makes?
pub fn is_unresolved_source(addr: &str) -> bool {
    let Ok(ip) = ip_addr(addr) else {
        return true;
    };
    let net = if ip.v6 { "100::/64" } else { "0.0.0.0/8" };
    ip_net(net, true).is_ok_and(|n| n.contains(&ip))
}

/// Does `tunnel` say where its source is: an address, or an interface
/// whose address it follows (#631)?
pub fn tunnel_has_source(tunnel: &Value) -> bool {
    truthy(get(tunnel, "source")) || truthy(get(tunnel, "source_if"))
}

/// Why `name` cannot be the interface a tunnel's source follows (#631), or
/// None. Anything that reads as an address or a prefix was meant as one
/// and is refused as one; a tunnel cannot carry another tunnel's outer
/// packets from its own address.
pub fn tunnel_source_if_error(name: &str) -> Option<String> {
    let usage = "expected: tunnel source <address|interface>, one unicast address or an \
                 interface's name";
    if ip_addr(name).is_ok() {
        return Some(usage.into());
    }
    if ip_net(name, false).is_ok() {
        return Some("expected: tunnel source <address|interface>: a prefix is neither".into());
    }
    if _is_tunnel(name) {
        return Some(format!(
            "tunnel source {name}: a tunnel's source is a port, a VLAN, a bundle or a loopback, \
             never another tunnel"
        ));
    }
    if name.starts_with('<') || name.chars().count() > 64 {
        return Some(usage.into());
    }
    None
}

/// The address `tunnel`'s source resolves to (#631), out of `prefixes`
/// ("a/len" strings, the interface's own): of the destination's family when
/// it has one, else IPv4 before IPv6; never a link-local IPv6 address,
/// which no far end can reach. "" when the interface holds none.
pub fn tunnel_source_address(tunnel: &Value, prefixes: &[String]) -> PyResult<String> {
    let mut want = None;
    if truthy(get(tunnel, "destination")) {
        let d = key(tunnel, "destination")?;
        want = Some(if has_colon(d)? { 6 } else { 4 });
    }
    let (mut four, mut six) = (Vec::new(), Vec::new());
    for p in prefixes {
        let Some(a) = _tunnel_address(p.split('/').next().unwrap_or("")) else {
            continue;
        };
        let ip = ip_addr(&a)?;
        if ip.v6 && ip.is_link_local() {
            continue;
        }
        if ip.v6 {
            six.push(a);
        } else {
            four.push(a);
        }
    }
    let fams: &[u8] = match want {
        Some(4) => &[4],
        Some(_) => &[6],
        None => &[4, 6],
    };
    for f in fams {
        let found = if *f == 4 { &four } else { &six };
        if let Some(a) = found.first() {
            return Ok(a.clone());
        }
    }
    Ok(String::new())
}

/// {tun<n>: interface} for each tunnel of `tunnels` whose source
/// follows an interface (#631): what WAN_PATH keeps of them.
pub fn tunnel_sources(tunnels: &Map<String, Value>) -> PyResult<Map<String, Value>> {
    let mut names: Vec<&String> = tunnels.keys().collect();
    names.sort();
    let mut out = Map::new();
    for n in names {
        let t = &tunnels[n.as_str()];
        if truthy(get(t, "source_if")) {
            out.insert(n.clone(), key(t, "source_if")?.clone());
        }
    }
    Ok(out)
}

/// {tun<n>: destination} for each tunnel of `tunnels` whose source
/// follows an interface and whose far end is a typed IPv4 address (#646):
/// what WAN_PATH keeps so the watcher can pin each one to its WAN.
pub fn tunnel_destinations(tunnels: &Map<String, Value>) -> PyResult<Map<String, Value>> {
    let mut names: Vec<&String> = tunnels.keys().collect();
    names.sort();
    let mut out = Map::new();
    for n in names {
        let t = &tunnels[n.as_str()];
        let d = or(get(t, "destination"), &NULL);
        if truthy(get(t, "source_if")) && truthy(d) && !has_colon(d)? {
            out.insert(n.clone(), d.clone());
        }
    }
    Ok(out)
}

/// (runs, unicast) for interface `ifname` holding `addresses`, read off the
/// FRR configuration `routing` (#627): whether OSPF runs on it - `ip ospf
/// area` under the interface, or a `network` of a `router ospf` covering
/// one of its addresses - and whether it is set up to cross a WireGuard
/// tunnel: a non-broadcast network type with a `neighbor` to send hellos
/// to.
///
/// WHY. Measured for #625 (docs/sdwan.md 2.1): OSPF's hellos go to
/// 224.0.0.5, which no peer's allowed prefixes route to, and VPP's
/// WireGuard dropped every one - no neighbour, ever. Unicast hellos to a
/// configured neighbour formed the adjacency (Full, routes in 6 s).
pub fn ospf_on_interface(routing: &[String], ifname: &str, addresses: &[String]) -> (bool, bool) {
    let (mut runs, mut unicast, mut has_neighbor) = (false, false, false);
    let mut block = String::new();
    let nets: Vec<PyIp> = addresses
        .iter()
        .filter_map(|a| ip_iface(a).ok().map(|(ip, _)| ip))
        .collect();
    let me = format!("interface {ifname}");
    for line in routing {
        if line.chars().next().is_some_and(|c| !is_space(c)) {
            block = strip(line).to_string();
            continue;
        }
        let w = split_ws(line);
        if block == me {
            if w.len() >= 3 && w[..3] == ["ip", "ospf", "area"] {
                runs = true;
            }
            if w.len() >= 3
                && w[..3] == ["ip", "ospf", "network"]
                && w[3..].contains(&"non-broadcast")
            {
                unicast = true;
            }
        } else if block.starts_with("router ospf") {
            if w.first() == Some(&"network") && w.len() >= 2 {
                let Ok(net) = ip_net(w[1], false) else {
                    continue;
                };
                if nets
                    .iter()
                    .any(|ip| ip.v6 == net.addr.v6 && net.contains(ip))
                {
                    runs = true;
                }
            } else if w.first() == Some(&"neighbor") {
                has_neighbor = true;
            }
        }
    }
    (runs, unicast && has_neighbor)
}

/// The one other address of the subnet `address` (an interface's, with its
/// length) is on, for a /30 or /31 and an IPv6 /126 or /127; None for any
/// other length (#627).
///
/// WHY IT IS NEEDED. VPP's WireGuard interface is NBMA (wireguard_if.c,
/// VNET_HW_INTERFACE_CLASS_FLAG_NBMA): a packet reaches a peer through an
/// adjacency to a NEXT HOP that one of the peer's allowed prefixes covers,
/// and the connected prefix an address installs is a glean that has none -
/// measured for #625 and again here, pings to the far end of the /30 went
/// 0/3 until a route `<far>/32 via <far>` existed. The commit adds that
/// route, and only a subnet with one other address says which one it is.
pub fn wireguard_far_end(address: &str) -> Option<String> {
    let (me, net) = ip_iface(address).ok()?;
    let shape = (net.addr.version(), net.prefixlen);
    let others: Vec<PyIp> = if shape == (4, 31) || shape == (6, 127) {
        [net.network_address(), net.broadcast_address()]
            .into_iter()
            .filter(|a| *a != me)
            .collect()
    } else if shape == (4, 30) {
        net.hosts().into_iter().filter(|a| *a != me).collect()
    } else if shape == (6, 126) {
        // Read as a /30 is: ::1 and ::2 are the two ends.
        [net.nth(1), net.nth(2)]
            .into_iter()
            .flatten()
            .filter(|a| *a != me)
            .collect()
    } else {
        return None;
    };
    (others.len() == 1).then(|| others[0].to_string())
}

pub const IFACE_MSS_MIN: u64 = 536;
pub const IFACE_MSS_MAX: u64 = 9000;

/// Why `tcp-mss <value>` cannot be a statement, or None.
pub fn tcp_mss_error(value: &str) -> Option<String> {
    if !is_number(value) || !digits_within(value, IFACE_MSS_MIN, IFACE_MSS_MAX) {
        return Some(format!(
            "expected: tcp-mss <{IFACE_MSS_MIN}-{IFACE_MSS_MAX}>"
        ));
    }
    None
}

/// Is this the LINUX end of a linux_cp pair, as VPP names it?
///
/// `tap4096`, `tap4097`, and the TAP's sub-interfaces, `tap4096.100`
/// (#403) - and the dataplane end of a TUN pair a tunnel is paired with
/// (#626), from TUNNEL_LCP_BASE up only, since `tun3` is the operator's.
/// Matched on the shape, which is VPP's naming convention for an lcp TAP
/// and not something this VTY can ask for. config.py's docstring is the
/// measurement.
pub fn _is_lcp_tap(name: &str) -> bool {
    if name.starts_with("tun") && is_number(&name[3..]) {
        return !digits_below(&name[3..], TUNNEL_LCP_BASE);
    }
    if !name.starts_with("tap") || name.len() <= 3 {
        return false;
    }
    let rest = &name[3..];
    match rest.split_once('.') {
        Some((base, sub)) => is_number(base) && is_number(sub),
        None => is_number(rest),
    }
}

/// Is `name` shaped like a physical port (#575)? A missing card is what
/// `--load` leaves out and applies later; a name of no card's shape - a typo
/// such as `Ten0` - is a statement the file is wrong about, and is still
/// refused whole, as every line this VTY cannot hold is.
pub fn is_card_name(name: &str) -> bool {
    py_re(
        r"^((en|eth|ib)[a-z0-9]+|[A-Za-z]+Ethernet[0-9a-f]+(/[0-9a-f]+)*)$",
        false,
    )
    .is_match(name)
}

// ------------------------------------------------------------------ probes

/// Is `host` something this VTY will hand to a reachability tool (#395)?
///
/// An address of either family, or a hostname in the letters RFC 1123 allows:
/// labels of letters, digits and hyphens, none of them empty, none longer
/// than 63, and 253 characters in all. Nothing else - and in particular
/// nothing carrying a space, a slash, a quote or a shell's punctuation.
///
/// THE VALIDATION IS NOT WHAT KEEPS A SHELL OUT. There is no shell in the
/// path at all: the argument vector goes to execve as it is built. This is
/// the second wall, and it is here for the operator rather than for the
/// attacker - a typo reaching `ping` becomes that tool's own error message
/// about a name it could not resolve, where a refusal at the prompt says
/// which word this box could not read.
pub fn probe_host_ok(host: &str) -> bool {
    if host.is_empty() || host.chars().count() > 253 {
        return false;
    }
    if ip_addr(host).is_ok() {
        return true;
    }
    // A trailing dot is a fully qualified name and resolvers take it.
    let name = host.strip_suffix('.').unwrap_or(host);
    if name.is_empty() {
        return false;
    }
    name.split('.').all(|label| {
        !label.is_empty()
            && label.chars().count() <= 63
            && !label.starts_with('-')
            && !label.ends_with('-')
            && label.chars().all(|c| c.is_ascii_alphanumeric() || c == '-')
    })
}

/// Is `addr` an address a probe may be sent FROM?
///
/// An address and not a prefix, and not a hostname either: this is what goes
/// into the packet's source field, and a name that resolves to two addresses
/// would leave the operator reading a reply about whichever one was picked.
pub fn probe_source_ok(addr: &str) -> bool {
    ip_addr(addr).is_ok()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn s(v: &[&str]) -> Vec<String> {
        v.iter().map(|x| x.to_string()).collect()
    }

    fn obj(v: Value) -> Map<String, Value> {
        match v {
            Value::Object(m) => m,
            _ => panic!("not a dict"),
        }
    }

    #[test]
    fn take_pref64_splits_the_box_s_lines_out() {
        let routing = s(&[
            "interface ens18",
            " ipv6 nd nat64 2001:DB8::/96",
            " no ipv6 nd suppress-ra",
            "exit",
            "interface ens19",
            " ip ospf area 0",
            " ipv6 nd nat64",
            "exit",
            "router bgp 1",
            "exit",
        ]);
        let names = vec![("pg0".to_string(), "ens18".to_string())];
        let (kept, p, adv) = take_pref64(&routing, &names).unwrap();
        assert_eq!(
            kept,
            s(&[
                "interface ens19",
                " ip ospf area 0",
                "exit",
                "router bgp 1",
                "exit"
            ])
        );
        assert_eq!(
            p,
            vec![
                ("pg0".to_string(), s(&["2001:db8::/96"])),
                ("ens19".to_string(), s(&["64:ff9b::/96"]))
            ]
        );
        assert_eq!(adv, s(&["pg0"]));
        let bad = s(&["interface x", " ipv6 nd nat64 2001:db8::1/96", "exit"]);
        assert!(take_pref64(&bad, &[]).is_err());
    }

    #[test]
    fn block_paths_reads_both_shapes() {
        let p = block_paths(&s(&[
            "router bgp 1",
            " address-family ipv4",
            "  network x",
            " exit-address-family",
            "exit",
            "!",
        ]));
        assert_eq!(p[2], Some(s(&["router bgp 1", "address-family ipv4"])));
        assert_eq!(p[3], None);
        assert_eq!(p[5], None);
        let p = block_paths(&s(&["bfd", "peer 1.2.3.4", "profile fast", "exit"]));
        assert_eq!(p[2], Some(s(&["bfd", "peer 1.2.3.4"])));
    }

    #[test]
    fn prefixes_and_refusals() {
        assert_eq!(canonical_prefix("2001:DB8::/32"), "2001:db8::/32");
        assert_eq!(canonical_prefix("2001:db8::1/32"), "2001:db8::1/32");
        assert_eq!(canonical_prefix("10.0.0.0/8"), "10.0.0.0/8");
        assert_eq!(prefix_why("a", ""), "a");
        assert_eq!(vrrp_why("a", "b"), "a - b");
        assert_eq!(_address_family_error("ipv4", "10.0.0.5/8"), None);
        assert_eq!(
            _address_family_error("ipv6", "10.0.0.5/8").unwrap(),
            "'10.0.0.5/8' is not an IPv6 prefix"
        );
        assert!(_address_family_error("ipv4", "999.1.1.1/24").is_some());
        assert!(_address_family_error("ipv4", "10.0.0.1").is_some());
    }

    fn vr(addrs: &[&str], prio: i64, track: &[&str]) -> Vr {
        Vr {
            addresses: Some(s(addrs)),
            priority: Some(json!(prio)),
            track: Some(s(track)),
        }
    }

    #[test]
    fn vrrp_orders_and_problems() {
        let a = s(&["2001:db8::1", "10.0.0.1", "fe80::1"]);
        assert_eq!(vrrp_order(&a).unwrap(), vec![1, 2, 0]);
        assert!(vrrp_order(&s(&["zz:"])).is_err());
        assert!(vrrp_problems("1", &vr(&[], 100, &[])).unwrap()[0]
            .0
            .contains("no address"));
        assert!(
            vrrp_problems("2", &vr(&["2001:db8::1"], 100, &[])).unwrap()[0]
                .0
                .contains("link-local")
        );
        assert!(
            vrrp_problems("2", &vr(&["fe80::1", "2001:db8::1"], 100, &[]))
                .unwrap()
                .is_empty()
        );
        assert!(vrrp_problems("2", &Vr::default()).is_err());
    }

    #[test]
    fn vrrp_findings_and_removal() {
        let v: Vrrp = vec![("pg0".into(), vec![(1, vr(&["10.0.0.1"], 200, &["ge0"]))])];
        let mut addrs = HashMap::new();
        addrs.insert("ge0".to_string(), s(&["2001:db8::2/56"]));
        assert_eq!(vrrp_track_findings(&v, &addrs).len(), 1);
        addrs.insert("ge0".to_string(), s(&["10.1.1.1/24"]));
        assert!(vrrp_track_findings(&v, &addrs).is_empty());
        assert_eq!(
            vrrp_remove(&v, "pg0", &s(&["vrrp", "1"])).unwrap(),
            vec![Op::Pop(vec![k("pg0"), Key::I(1)]), Op::Pop(vec![k("pg0")])]
        );
        assert!(vrrp_remove(&v, "pg0", &s(&["vrrp", "2"])).is_err());
        assert!(vrrp_remove(&v, "pg0", &s(&["vrrp", "x"]))
            .unwrap_err()
            .0
            .contains("is a number"));
        let tie: Vrrp = vec![("ens19".into(), vec![(1, vr(&["10.0.0.1"], 200, &[]))])];
        assert!(vrrp_pair_findings(&v, &tie).unwrap()[0].contains("priority 200 on both"));
        assert_eq!(vrrp_pair_findings(&v, &vec![]).unwrap().len(), 1);
        assert!(_is_ipv4_address("10.0.0.1"));
        assert!(!_is_ipv4_address("10.0.0.01") && !_is_ipv4_address("10.0.0.256"));
    }

    #[test]
    fn startup_file() {
        assert_eq!(
            startup_default_mtu(Some("ethernet {\n default-mtu 1400\n}")),
            1400
        );
        assert_eq!(
            startup_default_mtu(Some("ethernet { default-mtu 99999 }")),
            1500
        );
        assert_eq!(startup_default_mtu(None), 1500);
        let t = "dpdk {\n dev 0000:00:12.0 { name ens18 }\n dev default { num-rx-queues 2 }\n dev 0000:00:13.0 {\n  name ens19\n }\n}";
        assert_eq!(startup_claimed_cards(Some(t)), s(&["ens18", "ens19"]));
    }

    #[test]
    fn vrfs_vlans_globals_names() {
        assert!(vrf_device_error("blue", "10").is_none());
        assert!(vrf_device_error("prisma-bp", "10")
            .unwrap()
            .0
            .contains("box's own"));
        assert!(vrf_device_error("blue", "254")
            .unwrap()
            .1
            .contains("'main'"));
        assert!(vrf_device_error("blue", "0").is_some());
        assert!(vrf_device_error("a b", "1")
            .unwrap()
            .1
            .contains("not a VRF name"));
        let d = vec![("red".to_string(), "10".to_string())];
        assert!(vrf_table_taken(&d, "blue", "10").is_some());
        assert!(vrf_table_taken(&d, "red", "10").is_none());
        assert!(vlan_tag_error("4095", "vlan")
            .unwrap()
            .contains("out of range"));
        assert!(vlan_tag_error("x", "inner")
            .unwrap()
            .starts_with("inner 'x'"));
        assert_eq!(vlan_tag_error("100", "vlan"), None);
        assert_eq!(global_key("cgnat logging enable"), "cgnat logging");
        assert_eq!(global_key("cgnat rebalance enable 5"), "cgnat rebalance");
        assert_eq!(global_key("cgnat a b c"), "cgnat a b");
        assert_eq!(
            globals_defaulted(&s(&["cgnat rebalance enable"]), &[]),
            s(&["cgnat rebalance disable"])
        );
        assert!(globals_defaulted(&s(&["cgnat rebalance disable"]), &[]).is_empty());
        assert_eq!(
            ordered_globals(&s(&["cgnat logging enable", "cgnat z", "cgnat a"])),
            s(&["cgnat a", "cgnat z", "cgnat logging enable"])
        );
        assert!(linux_ifname_error("a/b").is_some() && linux_ifname_error("").is_some());
        assert!(linux_ifname_error("ens18").is_none());
        assert!(_is_loopback("loop0") && !_is_loopback("loop") && !_is_loopback("loopx"));
        assert!(_is_bundle("ae63") && !_is_bundle("ae64"));
        assert!(_is_tunnel("tun1023") && !_is_tunnel("tun1024"));
        assert!(_is_lcp_tap("tap4096.100") && _is_lcp_tap("tun4096") && !_is_lcp_tap("tun3"));
        assert!(!_is_lcp_tap("tap") && !_is_lcp_tap("tapx"));
        assert!(is_card_name("TenGigabitEthernet0/8/0") && is_card_name("ens18"));
        assert!(!is_card_name("Ten0"));
        assert_eq!(tcp_mss_error("1400"), None);
        assert!(tcp_mss_error("100").is_some());
    }

    #[test]
    fn bundles() {
        let b = new_bundle();
        assert_eq!(b["hash"], "l34");
        let (why, ops) = bundle_statement(&b, &s(&["member", "ens18"])).unwrap();
        assert_eq!(
            (why.as_str(), ops),
            ("", vec![Op::Append(vec![k("members")], json!("ens18"))])
        );
        let (why, _) = bundle_statement(&b, &s(&["lacp", "mode", "x"])).unwrap();
        assert_eq!(why, "expected: lacp mode <active|passive>");
        let (_, ops) = bundle_statement(&b, &s(&["no", "load-balance"])).unwrap();
        assert_eq!(ops, vec![Op::Set(vec![k("hash")], json!("l34"))]);
        assert!(bundle_statement(&json!({}), &s(&["member", "x"])).is_err());
    }

    #[test]
    fn tunnels() {
        let mut t = new_tunnel();
        assert_eq!(t["dpd"], -1);
        assert_eq!(tunnel_error(&t).unwrap().unwrap().0, "no tunnel mode");
        t["mode"] = json!("gre");
        t["source"] = json!("10.0.0.1");
        t["destination"] = json!("2001:db8::1");
        assert!(tunnel_error(&t).unwrap().unwrap().0.contains("family"));
        t["destination"] = json!("10.0.0.2");
        assert_eq!(tunnel_error(&t).unwrap(), None);
        assert_eq!(tunnel_overhead(&t).unwrap(), 24);
        t["protection"] = json!("ipsec");
        assert_eq!(tunnel_overhead(&t).unwrap(), 69);
        assert!(tunnel_encrypted(&t));
        assert!(tunnel_error(&t).unwrap().unwrap().0.contains("preshared"));
        t["ike_psk"] = json!("x");
        t["ike_proposals"] = json!(["aes256-sha1-modp2048"]);
        assert!(tunnel_error(&t)
            .unwrap()
            .unwrap()
            .0
            .contains("sha1 is refused"));
        let lines = tunnel_lines(&t).unwrap();
        assert_eq!(lines[0], " tunnel mode gre");
        assert!(lines.contains(&" tunnel protection ipsec".to_string()));
        let dp = tunnel_dataplane(&obj(t.clone()));
        assert!(!dp.contains_key("ike_psk") && !dp.contains_key("source_if"));
        assert!(dp.contains_key("protection"));
        assert_eq!(_tunnel_address("2001:DB8::1").unwrap(), "2001:db8::1");
        assert_eq!(_tunnel_address("224.0.0.1"), None);
        assert_eq!(_wg_prefix("10.0.0.1/8").unwrap(), "10.0.0.0/8");
        let mut w = new_tunnel();
        w["mode"] = json!("wireguard");
        assert!(wireguard_error(&w)
            .unwrap()
            .unwrap()
            .1
            .contains("lacks source"));
        let (_, ops) = wireguard_statement(&w, &s(&["listen-port", "51820"]), false).unwrap();
        assert_eq!(ops, vec![Op::Set(vec![k("port")], json!(0))]);
        let (_, ops) =
            wireguard_statement(&w, &s(&["allowed-prefix", "10.1.0.0/16"]), false).unwrap();
        assert_eq!(ops.len(), 2);
        let (why, _) = wireguard_statement(&w, &s(&["private-key", "generate"]), false).unwrap();
        assert!(why.contains("typed at the prompt"));
        let (why, _) = wireguard_statement(&w, &s(&["bogus"]), false).unwrap();
        assert!(why.starts_with("expected: tunnel wireguard"));
        let tw = obj(json!({
            "tun1": {"mode": "gre", "source": "1.1.1.1", "destination": "2.2.2.2"},
            "tun0": {"mode": "gre", "source": "1.1.1.1", "destination": "2.2.2.2"},
            "tun10": {"mode": "ipip", "source": "1.1.1.1", "destination": "2.2.2.2"},
        }));
        assert_eq!(
            tunnel_twins(&tw).unwrap(),
            vec![("tun1".to_string(), "tun0".to_string())]
        );
        assert_eq!(
            tunnel_sources(&obj(json!({"tun1": {"source_if": "ge0"}}))).unwrap()["tun1"],
            "ge0"
        );
        assert_eq!(
            tunnel_destinations(&obj(
                json!({"tun1": {"source_if": "ge0", "destination": "1.2.3.4"},
                                             "tun2": {"source_if": "ge0", "destination": "::1"}})
            ))
            .unwrap()
            .len(),
            1
        );
        assert!(tunnel_has_source(&json!({"source_if": "x"})));
        let int_end = json!({"mode": "gre", "source": "10.0.0.1", "destination": 5});
        assert_eq!(_tunnel_ends_error(&int_end).unwrap(), None);
        assert!(tunnel_source_address(&int_end, &[]).is_err());
        let mut vrfs = Map::new();
        vrfs.insert("ge1".into(), json!(10));
        let addrs = vec![
            ("ge0".to_string(), s(&["10.0.0.1/24"])),
            ("ge1".to_string(), s(&["10.9.0.1/24"])),
        ];
        assert!(tunnel_source_held(Ok((&addrs, &vrfs)), &json!({"source": "10.0.0.1"})).unwrap());
        assert!(!tunnel_source_held(Ok((&addrs, &vrfs)), &json!({"source": "10.9.0.1"})).unwrap());
        let gone = || Err(PyErrKind::Attribute("no cfg".into()));
        assert!(tunnel_source_held(gone(), &json!({"source_if": "ge0"})).unwrap());
        assert!(tunnel_source_held(gone(), &json!({"source": "10.0.0.1"})).is_err());
        assert!(quality_on(&[json!({"probe": "x"})]) && !quality_on(&[]));
    }

    #[test]
    fn wan_dhcp_and_pppoe() {
        assert!(is_dhcp_statement(&s(&["no", "dhcp"])));
        let d = Map::new();
        let (why, ops) = dhcp_statement(&d, "ge0", &s(&["ipv4", "address", "dhcp"]));
        assert_eq!(
            (why.as_str(), ops),
            ("", vec![Op::SetDefault(vec![k("ge0")], json!(0))])
        );
        let (why, _) = dhcp_statement(&d, "ge0", &s(&["dhcp", "default-route", "distance", "10"]));
        assert!(why.contains("takes no lease"));
        let d = obj(json!({"ge0": 10}));
        assert_eq!(dhcp_lines(&d, "ge0").len(), 2);
        assert_eq!(dhcp_distance(&d, "ge0").unwrap(), 10);
        assert_eq!(dhcp_distance(&d, "ge1").unwrap(), 254);
        let mut addrs = HashMap::new();
        addrs.insert("ge0".to_string(), s(&["10.0.0.1/24"]));
        assert_eq!(dhcp_errors(&s(&["ge0", "loop0"]), &[], &addrs).len(), 2);
        assert!(is_pppoe_client_statement(&s(&["pppoe", "username"])));
        assert!(pppoe_value_error("username", "a b").is_some());
        assert!(pppoe_value_error("service-name", "isp\n").is_none());
        let c = obj(json!({"ge0": new_pppoe_client()}));
        let (_, ops) = pppoe_client_statement(&c, "ge0", &s(&["pppoe", "username", "bob"]));
        assert_eq!(ops, vec![Op::Set(vec![k("ge0"), k("user")], json!("bob"))]);
        let (why, _) =
            pppoe_client_statement(&Map::new(), "ge0", &s(&["pppoe", "username", "bob"]));
        assert!(why.contains("does not dial"));
        assert_eq!(
            pppoe_client_lines(&c, "ge0").unwrap(),
            s(&[" ipv4 address pppoe"])
        );
        assert_eq!(pppoe_distance(&c, "ge0").unwrap(), 254);
        let cfg = PppoeCfg {
            pppoe_client: c,
            ..Default::default()
        };
        assert_eq!(pppoe_client_errors(&cfg).unwrap().len(), 3);
    }

    #[test]
    fn tunnel_sources_resolve() {
        assert_eq!(unresolved_source("tun0", false), "0.0.0.1");
        assert_eq!(unresolved_source("tun300", true), "100::12d");
        assert_eq!(unresolved_source("tunx", false), "0.0.0.1");
        assert!(is_unresolved_source("0.0.1.2") && is_unresolved_source(""));
        assert!(!is_unresolved_source("10.0.0.1"));
        assert!(is_unresolved_source("100::5"));
        assert!(tunnel_source_if_error("10.0.0.1").is_some());
        assert!(tunnel_source_if_error("10.0.0.0/8")
            .unwrap()
            .contains("prefix"));
        assert!(tunnel_source_if_error("tun1").is_some());
        assert!(tunnel_source_if_error("ge0").is_none());
        let t = json!({"destination": "2001:db8::9"});
        let p = s(&["10.0.0.1/24", "fe80::1/64", "2001:db8::1/64"]);
        assert_eq!(tunnel_source_address(&t, &p).unwrap(), "2001:db8::1");
        assert_eq!(tunnel_source_address(&json!({}), &p).unwrap(), "10.0.0.1");
    }

    #[test]
    fn ospf_and_far_ends() {
        let r = s(&[
            "interface wg0",
            " ip ospf network non-broadcast",
            "router ospf",
            " network 10.0.0.0/30 area 0",
            " neighbor 10.0.0.2",
        ]);
        assert_eq!(
            ospf_on_interface(&r, "wg0", &s(&["10.0.0.1/30"])),
            (true, true)
        );
        assert_eq!(
            ospf_on_interface(&r, "wg0", &s(&["10.1.0.1/30"])),
            (false, true)
        );
        assert_eq!(wireguard_far_end("10.0.0.1/30").unwrap(), "10.0.0.2");
        assert_eq!(wireguard_far_end("10.0.0.1/31").unwrap(), "10.0.0.0");
        assert_eq!(wireguard_far_end("2001:db8::1/126").unwrap(), "2001:db8::2");
        assert_eq!(wireguard_far_end("2001:db8::3/126"), None);
        assert_eq!(wireguard_far_end("10.0.0.1/24"), None);
    }

    #[test]
    fn probes() {
        assert!(probe_host_ok("example.com.") && probe_host_ok("2001:db8::1"));
        assert!(!probe_host_ok("") && !probe_host_ok("a b") && !probe_host_ok("-a.com"));
        assert!(!probe_host_ok("."));
        assert!(probe_source_ok("10.0.0.1") && !probe_source_ok("10.0.0.0/8"));
    }
}
