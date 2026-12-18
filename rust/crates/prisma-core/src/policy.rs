//! Routing policy, Junos-style, compiled to what FRR applies (#458). Port of
//! src/prismash/policy.py; the module documentation there is the design, and
//! holds here unchanged:
//!
//! The maintainer chose the shape (2026-09-25): `policy-options` holds named
//! prefix lists, communities and AS-path expressions, and `policy-statement`s
//! made of ordered `term`s, each with `from` conditions, `set` actions and a
//! `then` that ends it. A policy is applied as `import` or `export` on a BGP
//! neighbor. FRR has no such language - it has route-maps, prefix-lists,
//! community-lists and AS-path access-lists - so this module is the compiler,
//! and it is pure: text in, FRR statements out, nothing asked of the box.
//!
//! THE MODEL IS FLAT, the way the CGNAT model is (config.nest_cgnat): every
//! statement is one line that says where it lives, and the file writes it as
//! the nested block an operator types.
//!
//! WHAT A TERM MEANS, as Junos says it: `from` lines of the same kind are
//! ORed and lines of different kinds are ANDed; `set` lines change the route
//! when the term matches; `then accept` and `then reject` end the evaluation;
//! `then next term`, or no `then` at all, applies the sets and goes on.
//!
//! WHAT FRR IS GIVEN, per use: one route-map, `PO-<policy>-IN` or `-OUT`, one
//! clause per term at sequence term-position x 10, and the clause split per
//! address family when the term matches prefixes of both.
//!
//! THE DEFAULT AT THE END, decided with the maintainer: as Junos. A route no
//! term decided is accepted, on BGP import and export alike, by a last clause
//! at 65535.
//!
//! THE `PO-` NAMESPACE IS THIS COMPILER'S.
//!
//! PORTED IN PART (#679). `Term` and `Policies` are Python classes whose
//! instances the shell and the suites build and change in place, so they,
//! and the functions that fill them or change an argument the caller keeps
//! (`parse`, `_parse_one`, `_parse_term`, `_parse_from_a`, `_parse_set_a`,
//! `_not_invertible`'s `seen`, `_apply_sets`'s `said`, `_walk`'s `out`),
//! stay Python; `_address` and `_filter_matches` hand or take an
//! `ipaddress` object. Here, [`Policies`] and [`Term`] are what the PyO3
//! layer reads off those instances for a call, and every other function is
//! ported over them; the three helpers that stay Python have private Rust
//! twins the ported functions use.

use crate::pyval::{
    decimal_value, ip_address_scoped, ip_network_p, py_eq, repr_str, rstrip, split_ws, str_py,
    type_name, IpNetP, PyErrKind, PyResult,
};
use num_bigint::BigInt;
use serde_json::{Map, Value};
use std::collections::{BTreeMap, BTreeSet, HashSet, VecDeque};

/// The prefix of every FRR object this compiler emits (#458).
pub const PREFIX: &str = "PO-";
/// The longest name a policy, a prefix list, a community or an AS-path
/// expression takes: short enough that every FRR name built from it fits.
pub const NAME_MAX: usize = 32;
/// The sequence the Junos default takes in every route-map: past any term.
pub const DEFAULT_SEQ: i64 = 65535;
/// The directions a policy is applied in, and the suffix FRR's map gets.
pub const DIRECTIONS: [(&str, &str); 2] = [("import", "IN"), ("export", "OUT")];
/// The IGPs a policy can be exported into (#458 step 2), and the protocols
/// each can redistribute from, as FRR's `redistribute` names them.
pub const IGPS: [(&str, [&str; 5]); 2] = [
    ("ospf", ["bgp", "connected", "kernel", "static", "isis"]),
    ("isis", ["bgp", "connected", "kernel", "static", "ospf"]),
];
pub const U32: u128 = 4294967295;
/// `from validation-state`, Junos's words, and the RPKI state FRR's `match
/// rpki` names for each.
pub const VALIDATION_STATES: [(&str, &str); 3] = [
    ("valid", "valid"),
    ("invalid", "invalid"),
    ("unknown", "notfound"),
];
/// The kinds an extended community set holds (route target, site of origin).
pub const EXT_KINDS: [&str; 2] = ["rt", "soo"];
/// What `from origin` and `set origin` take: BGP's three.
pub const ORIGINS: [&str; 3] = ["igp", "egp", "incomplete"];
/// Where `set next-hop discard` sends a route (RTBH), per family.
pub const DISCARD: [(&str, &str); 2] = [("ip", "192.0.2.1"), ("ipv6", "100::1")];
/// The blackhole routes the discard next hops resolve through.
pub const DISCARD_ROUTES: [&str; 2] = [
    "ip route 192.0.2.1/32 blackhole tag 4294967294",
    "ipv6 route 100::1/128 blackhole tag 4294967294",
];
/// The AS-path access-list `set as-path remove-private` excludes by.
pub const PRIVATE_AS_LIST: &str = "PO-PRIVATE-AS";
/// RFC 6996's private ranges: 64512-65534 and 4200000000-4294967294.
pub const PRIVATE_AS_REGEX: &str = "^(6451[2-9]|645[2-9][0-9]|64[6-9][0-9][0-9]|\
65[0-4][0-9][0-9]|655[0-2][0-9]|6553[0-4]|\
42[0-8][0-9]{7}|429[0-3][0-9]{6}|4294[0-8][0-9]{5}|\
42949[0-5][0-9]{4}|429496[0-6][0-9]{3}|\
4294967[01][0-9]{2}|42949672[0-8][0-9]|\
429496729[0-4])$";
/// Policies applied together are one FRR route-map named for all of them,
/// joined by this.
pub const CHAIN_SEP: &str = "+";
/// In a chain, each policy's clauses start at a multiple of this.
pub const BLOCK: i64 = 1000;
/// How many clauses one term may compile to.
pub const CLAUSES_MAX: usize = 10;
/// Phase B (#536): each attach point, the protocol whose routes its map is
/// handed (None: the daemon's own), and FRR's verdict on a route no term
/// decided.
pub const ATTACHES: [(&str, Option<&str>, &str); 10] = [
    ("bgp:default", Some("bgp"), "deny"),
    ("bgp:network", Some("bgp"), "permit"),
    ("bgp:aggregate", Some("bgp"), "permit"),
    ("bgp:suppress", Some("bgp"), "deny"),
    ("bgp:advertise", Some("bgp"), "deny"),
    ("bgp:condition", Some("bgp"), "deny"),
    ("bgp:table", Some("bgp"), "permit"),
    ("ospf:default", None, "deny"),
    ("isis:default", None, "deny"),
    ("bgp:vrfimport", Some("bgp"), "deny"),
];
/// How each attach point is said where a policy is listed and refused.
pub const ATTACH_WORDS: [(&str, &str); 10] = [
    ("bgp:default", "default-originate"),
    ("bgp:network", "network"),
    ("bgp:aggregate", "aggregate-address policy"),
    ("bgp:suppress", "aggregate-address suppress-policy"),
    ("bgp:advertise", "advertise"),
    ("bgp:condition", "advertise condition"),
    ("bgp:table", "table-policy"),
    ("ospf:default", "ospf default-information"),
    ("isis:default", "isis default-information"),
    ("bgp:vrfimport", "vrf-import"),
];
/// The protocols a FIB policy is per (#536), and zebra's `ipv6 protocol` word.
pub const FIB_PROTOCOLS: [(&str, &str); 4] = [
    ("bgp", "bgp"),
    ("ospf", "ospf6"),
    ("isis", "isis"),
    ("static", "static"),
];
/// What a use's map may set, where it is not every action.
pub const USE_SETS: [(&str, &[&str]); 6] = [
    ("fib", &["src"]),
    ("bgp:table", &["metric", "next-hop"]),
    ("bgp:suppress", &[]),
    ("bgp:advertise", &[]),
    ("bgp:condition", &[]),
    (
        "bgp:vrfimport",
        &[
            "local-preference",
            "community",
            "large-community",
            "med",
            "metric",
            "origin",
            "weight",
        ],
    ),
];
/// The actions only a BGP route takes.
pub const BGP_SETS: [&str; 11] = [
    "local-preference",
    "community",
    "as-path-prepend",
    "next-hop",
    "as-path-prepend-last-as",
    "origin",
    "weight",
    "med",
    "large-community",
    "extended-community",
    "as-path-remove-private",
];
/// What simulate() reads of a route (#538), besides its `prefix`.
pub const ROUTE_KEYS: [&str; 13] = [
    "neighbor",
    "community",
    "large-community",
    "extended-community",
    "as-path",
    "origin",
    "local-preference",
    "metric",
    "tag",
    "next-hop",
    "validation-state",
    "source-vrf",
    "weight",
];
pub const ROUTE_LISTS: [&str; 4] = [
    "community",
    "large-community",
    "extended-community",
    "as-path",
];
/// How `test policy ... at <use>` names a use (#538).
pub const AT_WORDS: [(&str, &str); 12] = [
    ("import", "import"),
    ("export", "export"),
    ("default-originate", "bgp:default"),
    ("network", "bgp:network"),
    ("aggregate", "bgp:aggregate"),
    ("suppress", "bgp:suppress"),
    ("advertise", "bgp:advertise"),
    ("condition", "bgp:condition"),
    ("table", "bgp:table"),
    ("vrf-import", "bgp:vrfimport"),
    ("ospf-default", "ospf:default"),
    ("isis-default", "isis:default"),
];
/// The route attribute each action changes (#538).
pub const SET_KEYS: [(&str, &str); 13] = [
    ("local-preference", "local-preference"),
    ("community", "community"),
    ("large-community", "large-community"),
    ("extended-community", "extended-community"),
    ("as-path-prepend", "as-path"),
    ("as-path-prepend-last-as", "as-path"),
    ("as-path-remove-private", "as-path"),
    ("metric", "metric"),
    ("med", "metric"),
    ("tag", "tag"),
    ("weight", "weight"),
    ("origin", "origin"),
    ("next-hop", "next-hop"),
];

fn lookup<V: Copy>(table: &[(&str, V)], k: &str) -> Option<V> {
    table.iter().find(|(n, _)| *n == k).map(|(_, v)| *v)
}

fn flip(action: &str) -> PyResult<&'static str> {
    match action {
        "permit" => Ok("deny"),
        "deny" => Ok("permit"),
        other => Err(PyErrKind::Key(other.to_string())),
    }
}

// ------------------------------------------------------------------ model

/// A name -> value dict, in the order its keys were inserted.
pub type OMap<V> = Vec<(String, V)>;

fn get<'a, V>(m: &'a OMap<V>, k: &str) -> Option<&'a V> {
    m.iter().find(|(n, _)| n == k).map(|(_, v)| v)
}

fn has<V>(m: &OMap<V>, k: &str) -> bool {
    m.iter().any(|(n, _)| n == k)
}

/// One term of a policy-statement, as its lines said it: what the PyO3 layer
/// read off a Python `Term`.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Term {
    pub name: String,
    pub prefix_lists: Vec<String>,
    /// (network, kind, upto length or None)
    pub filters: Vec<(String, String, Option<i64>)>,
    pub communities: Vec<String>,
    pub as_paths: Vec<String>,
    pub protocols: Vec<String>,
    pub tags: Vec<String>,
    pub metrics: Vec<String>,
    pub neighbors: Vec<String>,
    pub families: Vec<String>,
    pub origins: Vec<String>,
    pub local_prefs: Vec<String>,
    pub next_hops: Vec<String>,
    pub large_communities: Vec<String>,
    pub ext_communities: Vec<String>,
    pub validation: Vec<String>,
    pub policies: Vec<String>,
    pub source_vrfs: Vec<String>,
    /// (what, [args])
    pub sets: Vec<(String, Vec<String>)>,
    /// "accept" | "reject" | "next term" | "next policy" | None
    pub then: Option<String>,
}

impl Term {
    /// A term named `name` with nothing in it.
    pub fn new(name: &str) -> Self {
        Term {
            name: name.to_string(),
            ..Default::default()
        }
    }

    fn then_is(&self, what: &str) -> bool {
        self.then.as_deref() == Some(what)
    }

    /// `term.then or default`.
    fn then_or<'a>(&'a self, default: &'a str) -> &'a str {
        match self.then.as_deref() {
            Some(t) if !t.is_empty() => t,
            _ => default,
        }
    }
}

/// Everything `policy-options` holds: what the PyO3 layer read off a Python
/// `Policies`. `statements` keeps each term under its dict key, which is its
/// name as parse() fills it.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Policies {
    pub prefix_lists: OMap<Vec<String>>,
    pub communities: OMap<Vec<String>>,
    pub as_paths: OMap<String>,
    pub statements: OMap<OMap<Term>>,
    pub large_communities: OMap<Vec<String>>,
    pub ext_communities: OMap<Vec<(String, String)>>,
    pub defaults: OMap<String>,
}

impl Policies {
    /// `pol.statements.get(name, {}).values()`.
    fn terms(&self, name: &str) -> impl Iterator<Item = &Term> {
        get(&self.statements, name)
            .into_iter()
            .flat_map(|t| t.iter().map(|(_, t)| t))
    }
}

// ------------------------------------------------------- Python's pieces

fn index_error() -> PyErrKind {
    PyErrKind::Index("list index out of range".into())
}

/// `args[i]`, IndexError past the end.
fn arg(args: &[String], i: usize) -> PyResult<&str> {
    args.get(i).map(String::as_str).ok_or_else(index_error)
}

/// `vals[-1]`.
fn last(vals: &[String]) -> PyResult<&str> {
    vals.last().map(String::as_str).ok_or_else(index_error)
}

/// `a, b = args`, ValueError as Python 3.11 words it.
fn unpack2(args: &[String]) -> PyResult<(&str, &str)> {
    match args {
        [a, b] => Ok((a, b)),
        _ if args.len() < 2 => Err(PyErrKind::Value(format!(
            "not enough values to unpack (expected 2, got {})",
            args.len()
        ))),
        _ => Err(PyErrKind::Value(
            "too many values to unpack (expected 2)".into(),
        )),
    }
}

/// `re.fullmatch(r"\d+", s)`: Unicode decimal digits, as Python's `\d`.
fn digits(s: &str) -> bool {
    !s.is_empty() && s.chars().all(|c| decimal_value(c).is_some())
}

/// `re.fullmatch(r"[+-]?\d+", s)`.
fn signed_digits(s: &str) -> bool {
    digits(s.strip_prefix(['+', '-']).unwrap_or(s))
}

/// `int(s)` of what digits() accepted, saturating where Python's int grows:
/// enough for every comparison here, which is against U32 at most.
fn dec(s: &str) -> u128 {
    s.chars()
        .filter_map(decimal_value)
        .fold(0u128, |v, d| v.saturating_mul(10).saturating_add(d as u128))
}

/// `int(s)` of [+-]digits, exactly.
fn big(s: &str) -> BigInt {
    let (neg, body) = match s.strip_prefix('-') {
        Some(b) => (true, b),
        None => (false, s.strip_prefix('+').unwrap_or(s)),
    };
    let ascii: String = body
        .chars()
        .filter_map(decimal_value)
        .map(|d| char::from(b'0' + d as u8))
        .collect();
    let v: BigInt = ascii.parse().unwrap_or_default();
    if neg {
        -v
    } else {
        v
    }
}

/// Python's `s[n:]` by code points.
fn chars_from(s: &str, n: usize) -> String {
    s.chars().skip(n).collect()
}

// ------------------------------------------------------------- the names

/// A VRF name as Linux takes it - an interface name, fifteen characters - or
/// `default`, FRR's word for the default table (#537).
fn is_vrf_name(name: &str) -> bool {
    let c: Vec<char> = name.chars().collect();
    !c.is_empty()
        && c.len() <= 15
        && c[0].is_ascii_alphanumeric()
        && c[1..]
            .iter()
            .all(|&x| x.is_ascii_alphanumeric() || "_.-".contains(x))
}

/// Why `name` cannot be a VRF's name, or None (#537).
pub fn vrf_name_error(name: &str) -> Option<String> {
    if !is_vrf_name(name) {
        return Some(format!(
            "'{name}' is not a VRF name: letters, digits, '_', '.' and '-', at most 15"
        ));
    }
    None
}

/// Why `name` cannot name a `kind`, or None.
pub fn name_error(kind: &str, name: &str) -> Option<String> {
    let c: Vec<char> = name.chars().collect();
    let shaped = !c.is_empty()
        && c[0].is_ascii_alphanumeric()
        && c[1..]
            .iter()
            .all(|&x| x.is_ascii_alphanumeric() || "_.-".contains(x));
    if !shaped || c.len() > NAME_MAX {
        return Some(format!(
            "{kind} '{name}': a name is letters, digits, '.', '_' and '-', at most {NAME_MAX} characters"
        ));
    }
    None
}

/// Why `text` is not a network in canonical form, or None.
pub fn network_error(text: &str) -> Option<String> {
    match ip_network_p(text, true) {
        Ok(_) => None,
        Err(_) => Some(format!(
            "'{text}' is not a network (address/length, host bits zero)"
        )),
    }
}

/// Why `member` is not a BGP community (ASN:value), or None.
pub fn community_error(member: &str) -> Option<String> {
    let ok = match member.split_once(':') {
        Some((a, b)) => digits(a) && digits(b) && dec(a) <= 65535 && dec(b) <= 65535,
        None => false,
    };
    if !ok {
        return Some(format!(
            "'{member}' is not a community: ASN:value, each 0-65535"
        ));
    }
    None
}

/// Why `member` is not a large community (ASN:value:value), or None.
pub fn large_community_error(member: &str) -> Option<String> {
    let parts: Vec<&str> = member.split(':').collect();
    let ok = parts.len() == 3 && parts.iter().all(|p| digits(p) && dec(p) <= U32);
    if !ok {
        return Some(format!(
            "'{member}' is not a large community: ASN:value:value, each 0-{U32}"
        ));
    }
    None
}

/// Why `member` is not an extended community the compiler writes - rt or
/// soo, then ASN:value or address:value - or None.
pub fn ext_community_error(member: &str) -> Option<String> {
    let (kind, val) = member.split_once(':').unwrap_or((member, ""));
    let why = Some(format!(
        "'{member}' is not an extended community: rt:<asn>:<value> or \
         soo:<asn>:<value>, or an address in place of the ASN"
    ));
    if !EXT_KINDS.contains(&kind) {
        return why;
    }
    let (head, tail) = val.rsplit_once(':').unwrap_or(("", val));
    if head.is_empty() || !digits(tail) {
        return why;
    }
    if head.parse::<std::net::Ipv4Addr>().is_ok() {
        return if dec(tail) > 65535 { why } else { None };
    }
    if !digits(head) || dec(head) > U32 {
        return why;
    }
    // A 2-byte ASN leaves 32 bits for the value, a 4-byte one 16 (RFC 4360,
    // RFC 5668): FRR refuses the rest.
    let top = if dec(head) <= 65535 { U32 } else { 65535 };
    if dec(tail) > top {
        why
    } else {
        None
    }
}

// --------------------------------------------------------------- findings

/// [(policy or None, why)] for what the compiler cannot compile: a name a
/// term uses that nothing defines, and a statement with no term.
pub fn findings(pol: &Policies) -> PyResult<Vec<(Option<String>, String)>> {
    let mut out = Vec::new();
    for (pname, terms) in &pol.statements {
        let at = |t: &Term, what: String| {
            (
                Some(pname.clone()),
                format!("policy-statement {pname} term {}: {what}", t.name),
            )
        };
        if terms.is_empty() {
            out.push((
                Some(pname.clone()),
                format!("policy-statement {pname} has no term"),
            ));
        }
        for (_, term) in terms {
            for n in &term.prefix_lists {
                if !has(&pol.prefix_lists, n) {
                    out.push(at(term, format!("no prefix-list {n}")));
                }
            }
            for n in &term.communities {
                if !has(&pol.communities, n) {
                    out.push(at(term, format!("no community {n}")));
                }
            }
            for n in &term.as_paths {
                if !has(&pol.as_paths, n) {
                    out.push(at(term, format!("no as-path {n}")));
                }
            }
            for (what, args) in &term.sets {
                if what == "community" && !has(&pol.communities, arg(args, 1)?) {
                    out.push(at(term, format!("no community {}", arg(args, 1)?)));
                }
            }
            for why in term_findings_a(pol, term)? {
                out.push(at(term, why));
            }
        }
    }
    out.extend(call_cycles(pol).into_iter().map(|w| (None, w)));
    out.extend(reject_calls(pol)?.into_iter().map(|(p, w)| (Some(p), w)));
    Ok(out)
}

/// What phase A's conditions and actions name and nothing defines (#535).
pub fn term_findings_a(pol: &Policies, term: &Term) -> PyResult<Vec<String>> {
    let mut out = Vec::new();
    for n in &term.large_communities {
        if !has(&pol.large_communities, n) {
            out.push(format!("no large-community {n}"));
        }
    }
    for n in &term.ext_communities {
        if !has(&pol.ext_communities, n) {
            out.push(format!("no extended-community {n}"));
        }
    }
    for n in &term.policies {
        if !has(&pol.statements, n) {
            out.push(format!("no policy-statement {n}"));
        }
    }
    for (what, args) in &term.sets {
        if what == "large-community" && !has(&pol.large_communities, arg(args, 1)?) {
            out.push(format!("no large-community {}", arg(args, 1)?));
        }
        if what == "extended-community" && !has(&pol.ext_communities, arg(args, 1)?) {
            out.push(format!("no extended-community {}", arg(args, 1)?));
        }
    }
    let fams = if term.families.is_empty() {
        1
    } else {
        term.families.len()
    };
    if combinations(term).len() * fams.max(1) > CLAUSES_MAX {
        out.push(format!(
            "more than {CLAUSES_MAX} combinations of neighbor, origin, local-preference, \
             next-hop, validation-state and source-vrf; split it into terms"
        ));
    }
    Ok(out)
}

/// A policy that reaches itself through `from policy` (#535): FRR would call
/// route-maps in a circle. One sentence per policy in a cycle.
pub fn call_cycles(pol: &Policies) -> Vec<String> {
    let calls: BTreeMap<&str, BTreeSet<&str>> = pol
        .statements
        .iter()
        .map(|(p, terms)| {
            (
                p.as_str(),
                terms
                    .iter()
                    .flat_map(|(_, t)| t.policies.iter().map(String::as_str))
                    .collect(),
            )
        })
        .collect();
    let mut out = Vec::new();
    for (&start, first) in &calls {
        let mut seen = HashSet::new();
        let mut todo: Vec<&str> = first.iter().copied().collect();
        while let Some(n) = todo.pop() {
            if n == start {
                out.push(format!(
                    "policy-statement {start}: from policy reaches itself again"
                ));
                break;
            }
            if !seen.insert(n) {
                continue;
            }
            if let Some(more) = calls.get(n) {
                todo.extend(more.iter().copied());
            }
        }
    }
    out
}

/// A reject term whose `from policy` FRR cannot run (#542): [(policy, why)].
/// Such a term rejects what the called policy accepts and lets the rest go
/// on, which compiles to a call of the policy INVERTED. Inside the inverted
/// map a term with `from policy` can only be an accept term; a reject, next
/// term or next policy term with `from policy` would need a call whose deny
/// goes on, which FRR has no word for.
pub fn reject_calls(pol: &Policies) -> PyResult<Vec<(String, String)>> {
    let mut out = Vec::new();
    for (pname, terms) in &pol.statements {
        for (_, term) in terms {
            if !term.then_is("reject") {
                continue;
            }
            for x in &term.policies {
                if let Some(why) = not_invertible(pol, x, &mut HashSet::new())? {
                    out.push((
                        pname.clone(),
                        format!(
                            "policy-statement {pname} term {}: then reject with from policy \
                             {x}, and {why}; FRR can call a policy inverted only when every \
                             term of it with from policy is an accept term",
                            term.name
                        ),
                    ));
                }
            }
        }
    }
    Ok(out)
}

/// Why `policy` cannot be called inverted (#542), or None. The Python
/// `_not_invertible` stays Python: it fills the caller's `seen`.
fn not_invertible(
    pol: &Policies,
    policy: &str,
    seen: &mut HashSet<String>,
) -> PyResult<Option<String>> {
    let _frame = crate::pyval::enter()?;
    seen.insert(policy.to_string());
    for term in pol.terms(policy) {
        if term.policies.is_empty() {
            continue;
        }
        if !term.then_is("accept") {
            return Ok(Some(format!(
                "{policy} term {} has from policy and then {}",
                term.name,
                term.then_or("next term")
            )));
        }
        for y in &term.policies {
            if !seen.contains(y) {
                if let Some(why) = not_invertible(pol, y, seen)? {
                    return Ok(Some(why));
                }
            }
        }
    }
    Ok(None)
}

/// The single-value conditions of a term as FRR clauses take them: one
/// clause per combination of the ORed values of these kinds. [(kind,
/// value), ...] per clause; [[]] when the term has none.
pub fn combinations(term: &Term) -> Vec<Vec<(String, String)>> {
    let mut combos: Vec<Vec<(String, String)>> = vec![vec![]];
    for (kind, vals) in [
        ("peer", &term.neighbors),
        ("origin", &term.origins),
        ("local-preference", &term.local_prefs),
        ("next-hop", &term.next_hops),
        ("rpki", &term.validation),
        ("source-vrf", &term.source_vrfs),
    ] {
        if !vals.is_empty() {
            combos = combos
                .iter()
                .flat_map(|c| {
                    vals.iter().map(move |v| {
                        let mut c = c.clone();
                        c.push((kind.to_string(), v.clone()));
                        c
                    })
                })
                .collect();
        }
    }
    combos
}

// ------------------------------------------------------- the file's block

/// The model's flat `policy-options ...` lines as the block a file carries
/// and an operator types, in the order the lines came. The inverse of
/// unnest(); the one writer of the block.
pub fn nest(flat: &[String]) -> Vec<String> {
    let mut pls: OMap<Vec<String>> = Vec::new();
    let mut others: Vec<String> = Vec::new();
    // policy -> (its default-action, [(term, [body])])
    let mut stmts: OMap<(Option<String>, OMap<Vec<String>>)> = Vec::new();
    fn slot<'a, V: Default>(m: &'a mut OMap<V>, k: &str) -> &'a mut V {
        let i = match m.iter().position(|(n, _)| n == k) {
            Some(i) => i,
            None => {
                m.push((k.to_string(), V::default()));
                m.len() - 1
            }
        };
        &mut m[i].1
    }
    for line in flat {
        let all = split_ws(line);
        let w: &[&str] = all.get(1..).unwrap_or(&[]);
        if w.first() == Some(&"prefix-list") && w.len() >= 2 {
            let nets = slot(&mut pls, w[1]);
            if w.len() == 3 {
                nets.push(w[2].to_string());
            }
        } else if w.first() == Some(&"policy-statement") && w.len() >= 2 {
            let st = slot(&mut stmts, w[1]);
            if w.len() == 4 && w[2] == "default-action" {
                st.0 = Some(w[3].to_string());
            } else if w.len() >= 4 && w[2] == "term" {
                let body = slot(&mut st.1, w[3]);
                if w.len() > 4 {
                    body.push(w[4..].join(" "));
                }
            }
        } else if !w.is_empty() {
            others.push(w.join(" "));
        }
    }
    if pls.is_empty() && others.is_empty() && stmts.is_empty() {
        return vec![];
    }
    let mut out = vec!["policy-options".to_string()];
    for (name, nets) in &pls {
        out.push(format!(" prefix-list {name}"));
        out.extend(nets.iter().map(|n| format!("  {n}")));
        out.push("  exit".into());
    }
    out.extend(others.iter().map(|o| format!(" {o}")));
    for (name, (default, terms)) in &stmts {
        out.push(format!(" policy-statement {name}"));
        if let Some(d) = default {
            out.push(format!("  default-action {d}"));
        }
        for (term, body) in terms {
            out.push(format!("  term {term}"));
            out.extend(body.iter().map(|b| format!("   {b}")));
            out.push("   exit".into());
        }
        out.push("  exit".into());
    }
    out.push(" exit".into());
    out
}

/// A numbered line unnest() gives back, and one it refused with why.
pub type Numbered<N> = (Vec<(N, String)>, Vec<(N, String, String)>);

/// The `policy-options` block of a file as the model's flat lines: (the
/// numbered lines with the block rewritten, [(lineno, statement, why)]).
/// Lines outside the block pass through untouched.
pub fn unnest<N: Clone>(numbered: &[(N, String)]) -> Numbered<N> {
    let (mut out, mut bad) = (Vec::new(), Vec::new());
    let mut depth: usize = 0;
    let mut place: Vec<String> = Vec::new();
    for (n, raw) in numbered {
        let s = crate::pyval::strip(raw);
        if depth == 0 {
            if s == "policy-options" {
                depth = 1;
                place.clear();
            } else {
                out.push((n.clone(), raw.clone()));
            }
            continue;
        }
        if s.is_empty() || s.starts_with('!') {
            continue;
        }
        if matches!(s, "exit" | "quit" | "end") {
            depth -= 1;
            place.truncate(depth.saturating_sub(1));
            continue;
        }
        if depth == 1 {
            let w = split_ws(s);
            out.push((n.clone(), format!("policy-options {s}")));
            if (w[0] == "prefix-list" || w[0] == "policy-statement") && w.len() == 2 {
                depth = 2;
                place = vec![s.to_string()];
            }
        } else if depth == 2 && place[0].starts_with("prefix-list ") {
            out.push((n.clone(), format!("policy-options {} {s}", place[0])));
        } else if depth == 2 {
            let w = split_ws(s);
            if w[0] == "term" && w.len() == 2 {
                out.push((n.clone(), format!("policy-options {} {s}", place[0])));
                depth = 3;
                place = vec![place[0].clone(), s.to_string()];
            } else if w[0] == "default-action" && w.len() == 2 {
                out.push((n.clone(), format!("policy-options {} {s}", place[0])));
            } else {
                bad.push((
                    n.clone(),
                    s.to_string(),
                    "under a policy-statement there are terms, 'term <name>'".to_string(),
                ));
            }
        } else {
            out.push((
                n.clone(),
                format!("policy-options {} {} {s}", place[0], place[1]),
            ));
        }
    }
    (out, bad)
}

// ------------------------------------------------------------------- uses

/// The FRR route-map a policy becomes when used in `direction`: `import` or
/// `export` on a BGP neighbor, `<igp>:<protocol>` for the part of an export
/// into an IGP that redistributes from one protocol, and phase B's (#536)
/// `fib:<protocol>` and ATTACHES, named the same way.
pub fn map_name(policy: &str, direction: &str) -> PyResult<String> {
    if let Some(s) = lookup(&DIRECTIONS, direction) {
        return Ok(format!("{PREFIX}{policy}-{s}"));
    }
    let parts: Vec<&str> = direction.split(':').collect();
    match parts.len() {
        2 => Ok(format!(
            "{PREFIX}{policy}-{}-{}",
            parts[0].to_uppercase(),
            parts[1].to_uppercase()
        )),
        1 => Err(PyErrKind::Value(
            "not enough values to unpack (expected 2, got 1)".into(),
        )),
        _ => Err(PyErrKind::Value(
            "too many values to unpack (expected 2)".into(),
        )),
    }
}

/// The protocol whose routes the map of a use sees (#536): BGP's on a
/// neighbor and at BGP's attach points, the one an IGP export's part or a
/// FIB policy is for, and None where the daemon hands the map routes of its
/// own choosing - an IGP's default origination.
pub fn use_origin(direction: &str) -> PyResult<Option<String>> {
    if lookup(&DIRECTIONS, direction).is_some() {
        return Ok(Some("bgp".into()));
    }
    if let Some((_, o, _)) = ATTACHES.iter().find(|(n, _, _)| *n == direction) {
        return Ok(o.map(str::to_string));
    }
    direction
        .split(':')
        .nth(1)
        .map(|s| Some(s.to_string()))
        .ok_or_else(index_error)
}

/// FRR's verdict, permit or deny, on a route no term of a use decided: the
/// Junos default for a neighbor (accept) and an IGP export (reject), an
/// attach point's own (ATTACHES), and a FIB policy's, installed (#536).
pub fn use_default(direction: &str) -> &'static str {
    if lookup(&DIRECTIONS, direction).is_some() {
        return "permit";
    }
    if let Some((_, _, d)) = ATTACHES.iter().find(|(n, _, _)| *n == direction) {
        return d;
    }
    if direction.starts_with("fib:") {
        "permit"
    } else {
        "deny"
    }
}

/// The FRR route-map `from policy <policy>` calls (#535): the policy on its
/// own, with its default, for the same use as the map that calls it.
pub fn sub_map_name(policy: &str, direction: &str) -> PyResult<String> {
    let full = map_name(policy, direction)?;
    let rest = chars_from(&full, PREFIX.len() + policy.chars().count() + 1);
    Ok(format!("{PREFIX}{policy}-SUB-{rest}"))
}

/// The FRR route-map a reject term's `from policy <policy>` calls (#542): the
/// policy on its own, inverted - what it accepts denied, what it rejects
/// permitted - so the term rejects exactly what the policy accepts.
pub fn inverted_map_name(policy: &str, direction: &str) -> PyResult<String> {
    let full = map_name(policy, direction)?;
    let rest = chars_from(&full, PREFIX.len() + policy.chars().count() + 1);
    Ok(format!("{PREFIX}{policy}-NOT-{rest}"))
}

/// The maps a use of `policies` calls through `from policy` (#542):
/// [(policy, inverted)] in the order first met. A reject term calls its
/// policy inverted, and inside an inverted map an accept term calls its own
/// inverted too; every other call is the policy's own map. Without a reject
/// term calling one, this is reached()'s policies after the first, each not
/// inverted.
pub fn called_maps(pol: &Policies, policies: &[String]) -> Vec<(String, bool)> {
    let mut out: Vec<(String, bool)> = Vec::new();
    let mut todo: VecDeque<(String, bool, bool)> =
        policies.iter().map(|p| (p.clone(), false, true)).collect();
    while let Some((p, inv, top)) = todo.pop_front() {
        if !top {
            if out.iter().any(|(q, i)| *q == p && *i == inv) {
                continue;
            }
            out.push((p.clone(), inv));
        }
        for term in pol.terms(&p) {
            let flip = term.then_is("reject") || (inv && term.then_is("accept"));
            todo.extend(term.policies.iter().map(|y| (y.clone(), flip, false)));
        }
    }
    out
}

/// The `redistribute` statements an `export <policy>` inside `router <igp>`
/// stands for: one per protocol the IGP can take routes from, each with the
/// route-map compiled for that protocol. Every protocol, not only the ones
/// the policy names today, so a term added to the policy later applies
/// without the export being typed again; a protocol no term accepts gets a
/// map whose only clause is the default, reject.
pub fn export_lines(policy: &str, igp: &str) -> PyResult<Vec<String>> {
    let protos = lookup(&IGPS, igp).ok_or_else(|| PyErrKind::Key(igp.to_string()))?;
    let mut out = Vec::new();
    for proto in protos {
        let rmap = map_name(policy, &format!("{igp}:{proto}"))?;
        if igp == "ospf" {
            out.push(format!(" redistribute {proto} route-map {rmap}"));
        } else {
            let six = if proto == "ospf" { "ospf6" } else { proto };
            for (fam, src) in [("ipv4", proto), ("ipv6", six)] {
                for level in ["level-1", "level-2"] {
                    out.push(format!(
                        " redistribute {fam} {src} {level} route-map {rmap}"
                    ));
                }
            }
        }
    }
    Ok(out)
}

/// Why `policy` cannot be exported into an IGP, one reason per term that
/// says something only a BGP route has, or [] when it can. Refused at the
/// export rather than compiled into a map that would ignore it.
pub fn igp_findings(pol: &Policies, policy: &str) -> Vec<String> {
    let mut out = Vec::new();
    for term in pol.terms(policy) {
        let mut bgp_only: Vec<String> = Vec::new();
        if !term.communities.is_empty() {
            bgp_only.push("from community".into());
        }
        if !term.as_paths.is_empty() {
            bgp_only.push("from as-path".into());
        }
        for (kind, vals) in [
            ("neighbor", &term.neighbors),
            ("origin", &term.origins),
            ("local-preference", &term.local_prefs),
            ("large-community", &term.large_communities),
            ("extended-community", &term.ext_communities),
            ("validation-state", &term.validation),
            ("source-vrf", &term.source_vrfs),
        ] {
            if !vals.is_empty() {
                bgp_only.push(format!("from {kind}"));
            }
        }
        for (what, _) in &term.sets {
            if BGP_SETS.contains(&what.as_str()) {
                bgp_only.push(format!("set {}", set_word(what)));
            }
        }
        if !bgp_only.is_empty() {
            out.push(format!(
                "term {}: {} is for BGP routes",
                term.name,
                bgp_only.join(", ")
            ));
        }
    }
    out
}

/// The `set` a model's action was typed as: the word after `set`.
pub fn set_word(what: &str) -> String {
    match what {
        "as-path-prepend-last-as" => "as-path-prepend last-as".into(),
        "as-path-remove-private" => "as-path remove-private".into(),
        other => other.into(),
    }
}

/// The policies a use names, in order: one, or a chain's several.
pub fn chain(name: &str) -> Vec<String> {
    name.split(CHAIN_SEP).map(str::to_string).collect()
}

/// The one name a chain of policies is used under (#535).
pub fn chain_name(policies: &[String]) -> String {
    policies.join(CHAIN_SEP)
}

/// Every policy a use evaluates: the ones it names, and every one their
/// terms call through `from policy`, in the order first met.
pub fn reached(pol: &Policies, policies: &[String]) -> Vec<String> {
    let mut out: Vec<String> = Vec::new();
    let mut todo: VecDeque<String> = policies.iter().cloned().collect();
    while let Some(p) = todo.pop_front() {
        if out.contains(&p) {
            continue;
        }
        for term in pol.terms(&p) {
            todo.extend(term.policies.iter().cloned());
        }
        out.push(p);
    }
    out
}

/// Why the policies of `name` - one, or a chain - cannot be used in
/// `direction`, one reason per term, or [] when they can (#535). An IGP
/// export takes nothing only BGP has; `set metric-type` is for an export into
/// OSPF; `set next-hop self` says this box, so it is for an export, and
/// `peer-address` says the neighbour, so for an import.
///
/// Phase B (#536): a FIB policy and an IGP's default origination take nothing
/// only BGP has either; `set src` is for a FIB policy, and a FIB policy sets
/// nothing else; an attach point that only matches sets nothing (USE_SETS);
/// and where the daemon chooses the routes, `from protocol` has nothing to
/// match.
pub fn use_findings(pol: &Policies, name: &str, direction: &str) -> PyResult<Vec<String>> {
    let mut out = Vec::new();
    let scope = direction.split(':').next().unwrap_or("");
    let igp = (lookup(&DIRECTIONS, direction).is_none() && lookup(&IGPS, scope).is_some())
        || scope == "fib";
    let sets_ok = lookup(&USE_SETS, direction).or_else(|| lookup(&USE_SETS, scope));
    let place = match lookup(&ATTACH_WORDS, direction) {
        Some(w) => w,
        None if scope == "fib" => "a fib-policy",
        None => "None",
    };
    for p in reached(pol, &chain(name)) {
        if igp {
            out.extend(
                igp_findings(pol, &p)
                    .into_iter()
                    .map(|w| format!("{p} {w}")),
            );
        }
        for term in pol.terms(&p) {
            let t = &term.name;
            if !term.source_vrfs.is_empty() && direction != "bgp:vrfimport" && !igp {
                out.push(format!(
                    "{p} term {t}: from source-vrf is for a vrf-import, where a route is leaked"
                ));
            }
            if !term.neighbors.is_empty() && direction == "bgp:vrfimport" {
                out.push(format!(
                    "{p} term {t}: from neighbor matches nothing on vrf-import: a leaked \
                     route comes from a VRF, which from source-vrf names"
                ));
            }
            if !term.protocols.is_empty() && use_origin(direction)?.is_none() {
                out.push(format!(
                    "{p} term {t}: from protocol has nothing to match on {place}: the \
                     daemon chooses the routes it looks at"
                ));
            }
            for (what, args) in &term.sets {
                if igp && BGP_SETS.contains(&what.as_str()) {
                    continue; // said by igp_findings()
                }
                if let Some(ok) = sets_ok {
                    if !ok.contains(&what.as_str()) {
                        let takes = if ok.is_empty() {
                            String::new()
                        } else {
                            format!(": it takes set {}", ok.join(" and set "))
                        };
                        out.push(format!(
                            "{p} term {t}: set {} does nothing on {place}{takes}",
                            set_word(what)
                        ));
                        continue;
                    }
                }
                if what == "src" && scope != "fib" {
                    out.push(format!("{p} term {t}: set src is for a fib-policy"));
                }
                if what == "metric-type" && scope != "ospf" {
                    out.push(format!(
                        "{p} term {t}: set metric-type is for an export into OSPF"
                    ));
                }
                if igp {
                    continue; // a next hop is BGP's, said above
                }
                if what == "next-hop" && args.as_slice() == ["self"] && direction != "export" {
                    out.push(format!(
                        "{p} term {t}: set next-hop self is for an export to a BGP neighbor"
                    ));
                }
                if what == "next-hop"
                    && args.as_slice() == ["peer-address"]
                    && direction != "import"
                {
                    out.push(format!(
                        "{p} term {t}: set next-hop peer-address is for an import"
                    ));
                }
            }
        }
    }
    Ok(out)
}

// -------------------------------------------------------------- compiling

/// `str(upto)` as an f-string writes an int or None.
fn upto_str(upto: Option<i64>) -> String {
    upto.map_or_else(|| "None".into(), |u| u.to_string())
}

/// The prefix-list entry for one route-filter, after `permit`.
pub fn filter_entry(network: &str, kind: &str, upto: Option<i64>) -> PyResult<Option<String>> {
    let net = ip_network_p(network, true)?;
    let top = net.max_prefixlen();
    Ok(match kind {
        "exact" => Some(network.to_string()),
        "orlonger" if net.prefixlen < top => Some(format!("{network} le {top}")),
        "orlonger" => Some(network.to_string()),
        // nothing is longer than a host route
        "longer" if net.prefixlen >= top => None,
        "longer" => Some(format!("{network} ge {} le {top}", net.prefixlen + 1)),
        _ if upto == Some(net.prefixlen as i64) => Some(network.to_string()),
        _ => Some(format!("{network} le {}", upto_str(upto))),
    })
}

/// "ipv6" for a network with a colon in it, else "ip".
pub fn family(network: &str) -> &'static str {
    if network.contains(':') {
        "ipv6"
    } else {
        "ip"
    }
}

/// What a use's map takes at the front: the clause quality.hook_lines()
/// writes for the map's name (#630), asked of the caller.
pub type Hook<'a> = &'a mut dyn FnMut(&str) -> PyResult<Vec<String>>;

/// The FRR statements that make `policy` in `direction`: its generated
/// lists, then its route-map, then the Junos default. Nothing that another
/// use of another policy would emit, so two uses compile side by side.
///
/// `policy` may be a chain, `A+B` (#535): one route-map whose clauses are
/// each policy's in turn, policy k's from k x BLOCK, so a route no term of A
/// decided goes on to B's, `then next policy` jumps there, and a policy's own
/// `default-action` is a clause at the end of its block. `sub` is the map a
/// `from policy` term calls: the policy alone, under sub_map_name().
///
/// `inverted` is the map a reject term's `from policy` calls (#542), the
/// policy alone under inverted_map_name(): the same clauses, numbered the
/// same, with every decision the other way.
///
/// `hook` (#630): on a box that measures a path, a BGP neighbour's import map
/// begins with a clause that calls the prober's PQ-IN and goes on to the
/// terms (quality.hook_lines), at sequence 1. None is `hook=False`.
pub fn compile_policy(
    pol: &Policies,
    policy: &str,
    direction: &str,
    sub: bool,
    inverted: bool,
    hook: Option<Hook<'_>>,
) -> PyResult<Vec<String>> {
    let names = chain(policy);
    let rmap = if inverted {
        inverted_map_name(policy, direction)?
    } else if sub {
        sub_map_name(policy, direction)?
    } else {
        map_name(policy, direction)?
    };
    // Which protocol's routes this map sees: a term naming other protocols
    // never matches here, so it is left out.
    let origin = use_origin(direction)?;
    let (mut lists, mut clauses): (Vec<String>, Vec<String>) = (vec![], vec![]);
    if let Some(hook) = hook {
        if direction == "import" && !sub && !inverted {
            clauses.extend(hook(&rmap)?);
        }
    }
    for (k, name) in names.iter().enumerate() {
        let offset = if names.len() > 1 { k as i64 * BLOCK } else { 0 };
        // Where `then next policy` goes: the next policy's first clause, or
        // past every policy, to the default.
        let nxt = if k + 1 < names.len() {
            (k as i64 + 1) * BLOCK
        } else {
            DEFAULT_SEQ
        };
        for (pos, term) in pol.terms(name).enumerate() {
            if let Some((l, c)) = compile_term(
                pol,
                name,
                term,
                pos as i64 + 1,
                offset,
                nxt,
                &rmap,
                origin.as_deref(),
                direction,
                inverted,
            )? {
                lists.extend(l);
                clauses.extend(c);
            }
        }
        if let Some(d) = get(&pol.defaults, name) {
            let last = if names.len() > 1 {
                offset + BLOCK - 1
            } else {
                DEFAULT_SEQ - 1
            };
            let mut action = if d == "accept" { "permit" } else { "deny" };
            if inverted {
                action = flip(action)?;
            }
            clauses.push(format!("route-map {rmap} {action} {last}"));
            clauses.push("exit".into());
        }
    }
    // THE JUNOS DEFAULT, which is not one default: use_default().
    let mut default = use_default(direction);
    if inverted {
        default = flip(default)?;
    }
    clauses.push(format!("route-map {rmap} {default} {DEFAULT_SEQ}"));
    clauses.push("exit".into());
    lists.extend(clauses);
    Ok(lists)
}

/// The FRR lines of one term: (lists, clauses).
pub type Compiled = (Vec<String>, Vec<String>);

/// One term as (lists, clauses), or None when it matches nothing here. Its
/// clauses are at offset + pos x 10 + 0..9: one per family its prefixes
/// have, times one per combination of its single-value conditions.
/// `inverted`: the term in a map called inverted (compile_policy()).
#[allow(clippy::too_many_arguments)]
pub fn compile_term(
    pol: &Policies,
    policy: &str,
    term: &Term,
    pos: i64,
    offset: i64,
    nxt: i64,
    rmap: &str,
    origin: Option<&str>,
    direction: &str,
    inverted: bool,
) -> PyResult<Option<Compiled>> {
    if let Some(o) = origin.filter(|o| !o.is_empty()) {
        if !term.protocols.is_empty() && !term.protocols.iter().any(|p| p == o) {
            return Ok(None);
        }
    }
    let base = format!("{PREFIX}{policy}-T{}", term.name);
    let mut lists = Vec::new();
    // The prefix conditions of the term, ORed, into one list per family.
    let mut per_family: [(&str, Vec<String>); 2] = [("ip", vec![]), ("ipv6", vec![])];
    let slot = |f: &str| usize::from(f == "ipv6");
    for n in &term.prefix_lists {
        for net in get(&pol.prefix_lists, n).into_iter().flatten() {
            per_family[slot(family(net))].1.push(net.clone());
        }
    }
    for (net, kind, upto) in &term.filters {
        if let Some(entry) = filter_entry(net, kind, *upto)? {
            per_family[slot(family(net))].1.push(entry);
        }
    }
    // `from family` (#535) keeps the prefixes of that family, and on a term
    // with no prefix condition is every prefix of it.
    let allowed: Vec<&str> = term_families(term)?
        .iter()
        .map(|f| match f.as_str() {
            "inet" => Ok("ip"),
            "inet6" => Ok("ipv6"),
            other => Err(PyErrKind::Key(other.to_string())),
        })
        .collect::<PyResult<_>>()?;
    if !allowed.is_empty() {
        for (fam, nets) in per_family.iter_mut() {
            if !allowed.contains(fam) {
                nets.clear();
            }
        }
        if term.prefix_lists.is_empty() && term.filters.is_empty() {
            for fam in &allowed {
                per_family[slot(fam)].1 = vec![if *fam == "ip" {
                    "0.0.0.0/0 le 32".into()
                } else {
                    "::/0 le 128".into()
                }];
            }
        }
    }
    let families: Vec<&str> = per_family
        .iter()
        .filter(|(_, n)| !n.is_empty())
        .map(|(f, _)| *f)
        .collect();
    // A TERM THAT ASKED FOR PREFIXES AND GOT NONE MATCHES NOTHING (#484).
    if (!term.prefix_lists.is_empty() || !term.filters.is_empty() || !allowed.is_empty())
        && families.is_empty()
    {
        return Ok(None);
    }
    let list_name = |fam: &str| format!("{base}-{}", if fam == "ip" { '4' } else { '6' });
    for fam in &families {
        let name = list_name(fam);
        for (seq, entry) in per_family[slot(fam)].1.iter().enumerate() {
            lists.push(format!(
                "{fam} prefix-list {name} seq {} permit {entry}",
                (seq + 1) * 5
            ));
        }
    }
    let members = |m: Option<&Vec<String>>| m.map(|v| v.join(" ")).unwrap_or_default();
    let comm = (!term.communities.is_empty()).then(|| format!("{base}-C"));
    if let Some(comm) = &comm {
        for (seq, n) in term.communities.iter().enumerate() {
            lists.push(format!(
                "bgp community-list standard {comm} seq {} permit {}",
                (seq + 1) * 5,
                members(get(&pol.communities, n))
            ));
        }
    }
    let large = (!term.large_communities.is_empty()).then(|| format!("{base}-L"));
    if let Some(large) = &large {
        for (seq, n) in term.large_communities.iter().enumerate() {
            lists.push(format!(
                "bgp large-community-list standard {large} seq {} permit {}",
                (seq + 1) * 5,
                members(get(&pol.large_communities, n))
            ));
        }
    }
    let ext = (!term.ext_communities.is_empty()).then(|| format!("{base}-E"));
    if let Some(ext) = &ext {
        for (seq, n) in term.ext_communities.iter().enumerate() {
            let vals: Vec<String> = get(&pol.ext_communities, n)
                .into_iter()
                .flatten()
                .map(|(k, v)| format!("{k} {v}"))
                .collect();
            lists.push(format!(
                "bgp extcommunity-list standard {ext} seq {} permit {}",
                (seq + 1) * 5,
                vals.join(" ")
            ));
        }
    }
    let aspath = (!term.as_paths.is_empty()).then(|| format!("{base}-A"));
    if let Some(aspath) = &aspath {
        for (seq, n) in term.as_paths.iter().enumerate() {
            lists.push(format!(
                "bgp as-path access-list {aspath} seq {} permit {}",
                (seq + 1) * 5,
                get(&pol.as_paths, n).map(String::as_str).unwrap_or("")
            ));
        }
    }
    let mut clauses = Vec::new();
    // The clause's action: a deny where the route ends rejected, unless the
    // term asks a `from policy` - FRR runs `call` only on a permit clause.
    let ends = if inverted { "accept" } else { "reject" };
    let action = if term.then_is(ends) && term.policies.is_empty() {
        "deny"
    } else {
        "permit"
    };
    // Which way the term calls its policy (_reject_calls()).
    let flip_call = term.then_is("reject") || (inverted && term.then_is("accept"));
    let mut i = 0;
    let fams: Vec<Option<&str>> = if families.is_empty() {
        vec![None]
    } else {
        families.iter().map(|f| Some(*f)).collect()
    };
    for fam in fams {
        for combo in combinations(term) {
            let mut clause = vec![format!(
                "route-map {rmap} {action} {}",
                offset + pos * 10 + i
            )];
            i += 1;
            if let Some(fam) = fam {
                clause.push(format!(
                    " match {fam} address prefix-list {}",
                    list_name(fam)
                ));
            }
            if let Some(c) = &comm {
                clause.push(format!(" match community {c}"));
            }
            if let Some(c) = &large {
                clause.push(format!(" match large-community {c}"));
            }
            if let Some(c) = &ext {
                clause.push(format!(" match extcommunity {c}"));
            }
            if let Some(c) = &aspath {
                clause.push(format!(" match as-path {c}"));
            }
            for (kind, val) in &combo {
                if kind == "next-hop" {
                    let nh = if val.contains(':') { "ipv6" } else { "ip" };
                    clause.push(format!(" match {nh} next-hop address {val}"));
                } else if kind == "rpki" {
                    let st = lookup(&VALIDATION_STATES, val)
                        .ok_or_else(|| PyErrKind::Key(val.clone()))?;
                    clause.push(format!(" match rpki {st}"));
                } else {
                    clause.push(format!(" match {kind} {val}"));
                }
            }
            // One value each: FRR takes one `match tag` and one `match
            // metric` per clause, and a second replaces the first.
            if !term.tags.is_empty() {
                clause.push(format!(" match tag {}", last(&term.tags)?));
            }
            if !term.metrics.is_empty() {
                clause.push(format!(" match metric {}", last(&term.metrics)?));
            }
            if action == "permit" {
                // FRR's `call`, measured on 10.7.1 (#542).
                for p in &term.policies {
                    let name = if flip_call {
                        inverted_map_name(p, direction)?
                    } else {
                        sub_map_name(p, direction)?
                    };
                    clause.push(format!(" call {name}"));
                }
                // A reject term's sets are not for the route it lets go on.
                if !term.then_is("reject") {
                    clause.extend(set_lines(pol, term, fam, direction)?);
                }
                if term.then_is("next policy") {
                    clause.push(format!(" on-match goto {nxt}"));
                } else if (term.then_is("reject") && !inverted)
                    || !(term.then_is("accept") || term.then_is("reject"))
                {
                    clause.push(" on-match next".into());
                }
            }
            clauses.extend(clause);
            clauses.push("exit".into());
        }
    }
    Ok(Some((lists, clauses)))
}

/// The families a term is for, as `from family` says them: its own, or, on
/// a term that sets a source address (#536), that address's - zebra cannot
/// give an IPv6 route an IPv4 source, so `set src 10.0.0.1` is a term about
/// IPv4 routes. [] is both.
pub fn term_families(term: &Term) -> PyResult<Vec<String>> {
    if !term.families.is_empty() {
        return Ok(term.families.clone());
    }
    let mut out = BTreeSet::new();
    for (what, args) in &term.sets {
        if what == "src" {
            out.insert(if arg(args, 0)?.contains(':') {
                "inet6"
            } else {
                "inet"
            });
        }
    }
    Ok(out.into_iter().map(str::to_string).collect())
}

/// The FRR `set` lines of a term's actions, for a clause of family `fam`
/// (None: a clause that sees both) in a map used in `direction`.
pub fn set_lines(
    pol: &Policies,
    term: &Term,
    fam: Option<&str>,
    direction: &str,
) -> PyResult<Vec<String>> {
    let mut out = Vec::new();
    let fams: Vec<&str> = match fam {
        Some(f) if !f.is_empty() => vec![f],
        _ => vec!["ip", "ipv6"],
    };
    let members = |m: Option<&Vec<String>>| m.map(|v| v.join(" ")).unwrap_or_default();
    for (what, args) in &term.sets {
        match what.as_str() {
            "local-preference" => out.push(format!(" set local-preference {}", arg(args, 0)?)),
            "as-path-prepend" => out.push(format!(" set as-path prepend {}", args.join(" "))),
            "community" => {
                let (op, name) = unpack2(args)?;
                let m = members(get(&pol.communities, name));
                out.push(match op {
                    "add" => format!(" set community {m} additive"),
                    "set" => format!(" set community {m}"),
                    _ => format!(" set comm-list {PREFIX}C-{name} delete"),
                });
            }
            "metric" | "tag" => out.push(format!(" set {what} {}", arg(args, 0)?)),
            "next-hop" if matches!(arg(args, 0)?, "self" | "peer-address") => {
                // FRR's one word for both (#535).
                for f in &fams {
                    out.push(format!(" set {f} next-hop peer-address"));
                }
            }
            "next-hop" if arg(args, 0)? == "discard" => {
                for f in &fams {
                    let to = lookup(&DISCARD, f).ok_or_else(|| PyErrKind::Key(f.to_string()))?;
                    let g = if *f == "ipv6" { "global " } else { "" };
                    out.push(format!(" set {f} next-hop {g}{to}"));
                }
            }
            "next-hop" => {
                let a = arg(args, 0)?;
                let (nh, g) = if a.contains(':') {
                    ("ipv6", "global ")
                } else {
                    ("ip", "")
                };
                out.push(format!(" set {nh} next-hop {g}{a}"));
            }
            "origin" | "weight" => out.push(format!(" set {what} {}", arg(args, 0)?)),
            "med" => out.push(format!(" set metric {}", arg(args, 0)?)),
            "as-path-prepend-last-as" => {
                out.push(format!(" set as-path prepend last-as {}", arg(args, 0)?))
            }
            "as-path-remove-private" => out.push(format!(
                " set as-path exclude as-path-access-list {PRIVATE_AS_LIST}"
            )),
            "large-community" => {
                let (op, name) = unpack2(args)?;
                let m = members(get(&pol.large_communities, name));
                out.push(match op {
                    "add" => format!(" set large-community {m} additive"),
                    "set" => format!(" set large-community {m}"),
                    _ => format!(" set large-comm-list {PREFIX}L-{name} delete"),
                });
            }
            "extended-community" => {
                // FRR 10.7.1's `set extcommunity rt|soo` MERGES, and takes no
                // `additive`: add is the plain statement, and set clears first.
                let (op, name) = unpack2(args)?;
                let m = get(&pol.ext_communities, name);
                if op == "set" {
                    out.push(" set extcommunity none".into());
                }
                for kind in EXT_KINDS {
                    let vals: Vec<&str> = m
                        .into_iter()
                        .flatten()
                        .filter(|(k, _)| k == kind)
                        .map(|(_, v)| v.as_str())
                        .collect();
                    if !vals.is_empty() {
                        out.push(format!(" set extcommunity {kind} {}", vals.join(" ")));
                    }
                }
            }
            "metric-type" if direction.starts_with("ospf:") => {
                out.push(format!(" set metric-type type-{}", arg(args, 0)?))
            }
            "src"
                if {
                    // Python builds (None, _family(args[0])) before asking.
                    let f = family(arg(args, 0)?);
                    fam.is_none() || fam == Some(f)
                } =>
            {
                out.push(format!(" set src {}", arg(args, 0)?))
            }
            _ => {}
        }
    }
    Ok(out)
}

/// A route-map compile_all() emits: (policy, direction, sub, inverted).
pub type MapUse = (String, String, bool, bool);

/// Every FRR statement for `uses`, a set of (policy, direction): the
/// community-lists a `delete` names, then each use compiled. Sorted by use,
/// so the same configuration always compiles to the same text. `hook` is
/// compile_policy()'s, for each neighbour's import map (#630).
pub fn compile_all(
    pol: &Policies,
    uses: &[(String, String)],
    mut hook: Option<Hook<'_>>,
) -> PyResult<Vec<String>> {
    let mut out = Vec::new();
    let sets: Vec<&(String, Vec<String>)> = pol
        .statements
        .iter()
        .flat_map(|(_, terms)| terms.iter().flat_map(|(_, t)| t.sets.iter()))
        .collect();
    let mut deleted = BTreeSet::new();
    for (what, args) in &sets {
        if what == "community" && arg(args, 0)? == "delete" {
            deleted.insert(arg(args, 1)?.to_string());
        }
    }
    for name in &deleted {
        for (seq, member) in get(&pol.communities, name)
            .into_iter()
            .flatten()
            .enumerate()
        {
            out.push(format!(
                "bgp community-list standard {PREFIX}C-{name} seq {} permit {member}",
                (seq + 1) * 5
            ));
        }
    }
    // Phase A (#535): the large-community lists a delete names, the private-AS
    // list remove-private excludes by, and the discard routes - each emitted
    // only when something uses it.
    let mut ldeleted = BTreeSet::new();
    for (what, args) in &sets {
        if what == "large-community" && arg(args, 0)? == "delete" {
            ldeleted.insert(arg(args, 1)?.to_string());
        }
    }
    for name in &ldeleted {
        for (seq, member) in get(&pol.large_communities, name)
            .into_iter()
            .flatten()
            .enumerate()
        {
            out.push(format!(
                "bgp large-community-list standard {PREFIX}L-{name} seq {} permit {member}",
                (seq + 1) * 5
            ));
        }
    }
    if sets.iter().any(|(w, _)| w == "as-path-remove-private") {
        out.push(format!(
            "bgp as-path access-list {PRIVATE_AS_LIST} seq 5 permit {PRIVATE_AS_REGEX}"
        ));
    }
    for (policy, direction, sub, inverted) in compiled_maps(pol, uses) {
        let h = hook.as_mut().map(|h| &mut **h as Hook<'_>);
        out.extend(compile_policy(pol, &policy, &direction, sub, inverted, h)?);
    }
    if !uses.is_empty()
        && sets
            .iter()
            .any(|(w, a)| w == "next-hop" && a.as_slice() == ["discard"])
    {
        out.extend(DISCARD_ROUTES.iter().map(|s| s.to_string()));
    }
    // A policy used twice emits its prefix lists once per use. Handed to FRR
    // once each.
    let mut seen = HashSet::new();
    let mut unique = Vec::new();
    for line in out {
        if !(line.starts_with(' ') || line.starts_with("exit") || line.starts_with("route-map "))
            && !seen.insert(line.clone())
        {
            continue;
        }
        unique.push(line);
    }
    Ok(unique)
}

/// [(policy, direction, sub, inverted)]: every route-map compile_all() emits
/// for `uses`, in its order - each use's own map, then the maps `from
/// policy` calls for every use that reaches them, then the ones a reject
/// term calls inverted (#542).
pub fn compiled_maps(pol: &Policies, uses: &[(String, String)]) -> Vec<MapUse> {
    let mut sorted: Vec<&(String, String)> = uses.iter().collect();
    sorted.sort();
    let mut out: Vec<MapUse> = sorted
        .into_iter()
        .map(|(p, d)| (p.clone(), d.clone(), false, false))
        .collect();
    let mut plain = BTreeSet::new();
    let mut inv = BTreeSet::new();
    for (policy, direction) in uses {
        for top in chain(policy) {
            for (p, i) in called_maps(pol, &[top]) {
                if i {
                    inv.insert((p, direction.clone()));
                } else {
                    plain.insert((p, direction.clone()));
                }
            }
        }
    }
    out.extend(plain.into_iter().map(|(p, d)| (p, d, true, false)));
    out.extend(inv.into_iter().map(|(p, d)| (p, d, true, true)));
    out
}

/// Who owns an FRR name in name_collisions(): a policy's map in one of its
/// roles ("", "sub", "not"), a term's list, or a list a statement shares.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Owner {
    Map(String, String),
    Term(String, String),
    Shared(String),
}

/// [(policy, why)] for two things the compiler would emit under one FRR name
/// (#543). Its names are built from the operator's, and a name may hold `-`,
/// so a policy literally named X-SUB compiles its map to the name of X's
/// called map. FRR keeps one object per name: the routing is wrong, and
/// nothing says so. Each object's owner is found by compiling it as
/// compile_all() does, so a configuration whose names are all distinct is
/// not refused and compiles as it did.
pub fn name_collisions(
    pol: &Policies,
    uses: &[(String, String)],
) -> PyResult<Vec<(String, String)>> {
    let mut owners: BTreeMap<(String, String), Vec<Owner>> = BTreeMap::new();
    let mut add = |k: (String, String), o: Owner| {
        let v = owners.entry(k).or_default();
        if !v.contains(&o) {
            v.push(o);
        }
    };
    for (policy, direction, sub, inverted) in compiled_maps(pol, uses) {
        let rmap = if inverted {
            inverted_map_name(&policy, &direction)?
        } else if sub {
            sub_map_name(&policy, &direction)?
        } else {
            map_name(&policy, &direction)?
        };
        let role = if inverted {
            "not"
        } else if sub {
            "sub"
        } else {
            ""
        };
        add(
            ("route-map".into(), rmap.clone()),
            Owner::Map(policy.clone(), role.into()),
        );
        let origin = use_origin(&direction)?;
        for name in chain(&policy) {
            for term in pol.terms(&name) {
                let got = compile_term(
                    pol,
                    &name,
                    term,
                    1,
                    0,
                    DEFAULT_SEQ,
                    &rmap,
                    origin.as_deref(),
                    &direction,
                    inverted,
                )?;
                for line in got.map(|g| g.0).unwrap_or_default() {
                    add(
                        list_name(&line)?,
                        Owner::Term(name.clone(), term.name.clone()),
                    );
                }
            }
        }
    }
    for line in compile_all(pol, &[], None)? {
        if line.starts_with(' ') || line.starts_with("exit") || line.starts_with("route-map ") {
            continue;
        }
        let (namespace, lname) = list_name(&line)?;
        let what = if line.contains(" community-list ") {
            "community"
        } else {
            "large-community"
        };
        let o = if lname == PRIVATE_AS_LIST {
            Owner::Shared("set as-path remove-private".into())
        } else {
            Owner::Shared(format!(
                "set {what} delete {}",
                chars_from(&lname, PREFIX.len() + 2)
            ))
        };
        add((namespace, lname), o);
    }
    let mut out = Vec::new();
    for ((namespace, name), who) in owners {
        if who.len() < 2 {
            continue;
        }
        let mut said: Vec<String> = who.iter().map(owner_words).collect::<PyResult<_>>()?;
        said.sort();
        // Said at the longest policy name: the one that took a derived name's
        // shape, X-SUB beside X.
        let first = who
            .iter()
            .filter_map(|o| match o {
                Owner::Map(p, _) | Owner::Term(p, _) if !p.is_empty() => Some(p),
                _ => None,
            })
            .max_by(|a, b| (a.chars().count(), a).cmp(&(b.chars().count(), b)))
            .ok_or_else(|| PyErrKind::Value("max() arg is an empty sequence".into()))?;
        out.push((
            first.clone(),
            format!(
                "policy-statement {first}: {} compile to the same FRR {namespace} {name}; \
                 FRR keeps one object per name, so rename one of them",
                said.join(" and ")
            ),
        ));
    }
    Ok(out)
}

/// (namespace, name) of a list line the compiler emits: the words before
/// `seq`, and the last of them.
pub fn list_name(line: &str) -> PyResult<(String, String)> {
    let w = split_ws(line);
    let i = w
        .iter()
        .position(|x| *x == "seq")
        .ok_or_else(|| PyErrKind::Value("'seq' is not in list".into()))?;
    // Python's w[:i - 1] and w[i - 1]: at i == 0, the last word.
    let j = if i == 0 { w.len() - 1 } else { i - 1 };
    Ok((w[..j].join(" "), w[j].to_string()))
}

/// How name_collisions() says an owner: a policy, a term, a list.
pub fn owner_words(owner: &Owner) -> PyResult<String> {
    Ok(match owner {
        Owner::Shared(s) => s.clone(),
        Owner::Map(p, role) => {
            let said = match role.as_str() {
                "" => "",
                "sub" => " as from policy calls it",
                "not" => " as a reject term's from policy calls it",
                other => return Err(PyErrKind::Key(other.to_string())),
            };
            format!("policy-statement {p}{said}")
        }
        Owner::Term(p, t) => format!("policy-statement {p} term {t}"),
    })
}

// --------------------------------------------------------------- evaluate

/// Whether `route` matches one route-filter. The Python `_filter_matches`
/// stays Python: it takes an `ipaddress` network.
fn filter_matches(route: &IpNetP, network: &str, kind: &str, upto: Option<i64>) -> PyResult<bool> {
    let net = ip_network_p(network, true)?;
    if route.version() != net.version() || !route.subnet_of(&net) {
        return Ok(false);
    }
    Ok(match kind {
        "exact" => route.prefixlen == net.prefixlen,
        "orlonger" => true,
        "longer" => route.prefixlen > net.prefixlen,
        _ => match upto {
            Some(u) => route.prefixlen as i64 <= u,
            None => {
                return Err(PyErrKind::Type(
                    "'<=' not supported between instances of 'int' and 'NoneType'".into(),
                ))
            }
        },
    })
}

/// A row of evaluate(): (term name or None for the default, verdict, why).
pub type Row = (Option<String>, String, String);

/// What `policy` does with a route to `prefix`, term by term (#458 step 3):
/// [(term name or None for the default, verdict, why)], ending at the first
/// term that decides.
///
/// From the prefix alone. A condition the prefix does not answer is not
/// guessed: the term is reported as deciding only if the route carries it,
/// and the walk goes on as if it did not. The family is answered by the
/// prefix. Prefix lists match exactly, as FRR's `permit <network>` does;
/// route filters as their kind says.
pub fn evaluate(pol: &Policies, policy: &str, prefix: &str, direction: &str) -> PyResult<Vec<Row>> {
    let route = ip_network_p(prefix, false)?;
    let fam = if route.version() == 6 {
        "inet6"
    } else {
        "inet"
    };
    let mut out: Vec<Row> = Vec::new();
    let row = |t: &Term, v: &str, w: &str| (Some(t.name.clone()), v.to_string(), w.to_string());
    for term in pol.terms(policy) {
        let fams = term_families(term)?;
        if !fams.is_empty() && !fams.iter().any(|f| f == fam) {
            out.push(row(
                term,
                "no match",
                &format!("the prefix is not {}", fams.join(" or ")),
            ));
            continue;
        }
        let prefix_conds = !(term.prefix_lists.is_empty() && term.filters.is_empty());
        let mut hit = false;
        for n in &term.prefix_lists {
            for net in get(&pol.prefix_lists, n).into_iter().flatten() {
                if ip_network_p(net, true)? == route {
                    hit = true;
                }
            }
        }
        for (net, kind, upto) in &term.filters {
            if filter_matches(&route, net, kind, *upto)? {
                hit = true;
            }
        }
        if prefix_conds && !hit {
            out.push(row(
                term,
                "no match",
                "the prefix is in none of its lists or filters",
            ));
            continue;
        }
        let unknown: Vec<&str> = [
            ("community", &term.communities),
            ("large-community", &term.large_communities),
            ("extended-community", &term.ext_communities),
            ("as-path", &term.as_paths),
            ("protocol", &term.protocols),
            ("tag", &term.tags),
            ("metric", &term.metrics),
            ("neighbor", &term.neighbors),
            ("origin", &term.origins),
            ("local-preference", &term.local_prefs),
            ("next-hop", &term.next_hops),
            ("validation-state", &term.validation),
            ("source-vrf", &term.source_vrfs),
            ("called policy", &term.policies),
        ]
        .into_iter()
        .filter(|(_, v)| !v.is_empty())
        .map(|(c, _)| c)
        .collect();
        let action = term.then_or("next term");
        let sets: Vec<String> = term
            .sets
            .iter()
            .map(|(w, a)| rstrip(&format!("set {} {}", set_word(w), a.join(" "))).to_string())
            .collect();
        let what = if sets.is_empty() {
            action.to_string()
        } else {
            format!("{action} ({})", sets.join(", "))
        };
        if !unknown.is_empty() {
            out.push(row(
                term,
                &format!("if the route's {} match: {what}", unknown.join(" and ")),
                "the prefix alone does not say",
            ));
            continue;
        }
        out.push(row(
            term,
            &what,
            if prefix_conds {
                "matches"
            } else {
                "has no prefix condition, so every route matches"
            },
        ));
        if action == "accept" || action == "reject" {
            return Ok(out);
        }
        if action == "next policy" {
            // This policy is done with the route: in a chain the next one
            // takes it, alone the default does - not this policy's own.
            out.push((
                None,
                verdict(direction).into(),
                "next policy: the policies after this one, or the default for this use".into(),
            ));
            return Ok(out);
        }
    }
    if let Some(d) = get(&pol.defaults, policy) {
        out.push((
            None,
            d.clone(),
            "no term decided: this policy's default-action".into(),
        ));
        return Ok(out);
    }
    out.push((
        None,
        verdict(direction).into(),
        "no term decided: the default for this use".into(),
    ));
    Ok(out)
}

/// A use's default as `test policy` says it: accept or reject.
pub fn verdict(direction: &str) -> &'static str {
    if use_default(direction) == "permit" {
        "accept"
    } else {
        "reject"
    }
}

// ---------------------------------------------------------------- phase D

/// The FRR daemon whose route-map a use is (#538), as `show route-map json`
/// keys its section: bgpd for a neighbor and BGP's attach points, ospfd and
/// isisd for an export into the IGP and its default, zebra for a FIB
/// policy. Every daemon holds every route-map; only this one runs it, so
/// only its counters move.
pub fn use_daemon(direction: &str) -> PyResult<&'static str> {
    let scope = direction.split(':').next().unwrap_or("");
    if lookup(&DIRECTIONS, direction).is_some() || scope == "bgp" {
        return Ok("bgpd");
    }
    match scope {
        "ospf" => Ok("ospfd"),
        "isis" => Ok("isisd"),
        "fib" => Ok("zebra"),
        other => Err(PyErrKind::Key(other.to_string())),
    }
}

/// What a clause was compiled from: (policy, term), each None where it is a
/// default.
pub type ClauseOwner = (Option<String>, Option<String>);

/// `seq` as a clause number: an int (a bool is one), or a float, which
/// Python compares and divides but cannot index with.
enum Seq {
    Int(i64),
    Float(f64),
}

/// What the clause at `seq` of the map `policy` - one, or a chain - was
/// compiled from (#538): (policy, term name), (policy, None) for a policy's
/// own default-action, (None, None) for the use's default. The inverse of
/// compile_policy()'s numbering; None for a number it never writes.
///
/// `seq` is what FRR's JSON gave, an int; a float, None or text raise where
/// Python's divmod, `//` or list index would.
pub fn clause_owner(pol: &Policies, policy: &str, seq: &Value) -> PyResult<Option<ClauseOwner>> {
    let names = chain(policy);
    let s = match seq {
        Value::Bool(b) => Seq::Int(*b as i64),
        // An int past i64 is past every clause number.
        Value::Number(n) if n.is_u64() && n.as_i64().is_none() => return Ok(None),
        Value::Number(n) => match n.as_i64() {
            Some(i) => Seq::Int(i),
            None => Seq::Float(n.as_f64().unwrap_or(f64::NAN)),
        },
        other => {
            let op = if names.len() > 1 { "divmod()" } else { "//" };
            return Err(PyErrKind::Type(format!(
                "unsupported operand type(s) for {op}: '{}' and 'int'",
                type_name(other)
            )));
        }
    };
    let as_f = |s: &Seq| match s {
        Seq::Int(i) => *i as f64,
        Seq::Float(f) => *f,
    };
    if as_f(&s) == DEFAULT_SEQ as f64 {
        return Ok(Some((None, None)));
    }
    let float_index =
        || PyErrKind::Type("list indices must be integers or slices, not float".into());
    let py_index = |k: i64| -> PyResult<usize> {
        let n = names.len() as i64;
        let j = if k < 0 { k + n } else { k };
        if (0..n).contains(&j) {
            Ok(j as usize)
        } else {
            Err(index_error())
        }
    };
    let (k, rem): (usize, Seq) = if names.len() > 1 {
        let (k, rem) = match s {
            Seq::Int(i) => (Seq::Int(i.div_euclid(BLOCK)), Seq::Int(i.rem_euclid(BLOCK))),
            Seq::Float(f) => {
                let k = (f / BLOCK as f64).floor();
                (Seq::Float(k), Seq::Float(f - k * BLOCK as f64))
            }
        };
        if as_f(&k) >= names.len() as f64 {
            return Ok(None);
        }
        let k = match k {
            Seq::Int(k) => k,
            Seq::Float(_) => return Err(float_index()),
        };
        if as_f(&rem) == (BLOCK - 1) as f64 {
            return Ok(Some((Some(names[py_index(k)?].clone()), None)));
        }
        (py_index(k)?, rem)
    } else {
        if as_f(&s) == (DEFAULT_SEQ - 1) as f64 {
            return Ok(Some((Some(names[0].clone()), None)));
        }
        (0, s)
    };
    let terms: Vec<&String> = get(&pol.statements, &names[k])
        .into_iter()
        .flatten()
        .map(|(n, _)| n)
        .collect();
    let pos = match rem {
        Seq::Int(r) => Seq::Int(r.div_euclid(10)),
        Seq::Float(r) => Seq::Float((r / 10.0).floor()),
    };
    if !(1.0 <= as_f(&pos) && as_f(&pos) <= terms.len() as f64) {
        return Ok(None);
    }
    match pos {
        Seq::Int(p) => Ok(Some((
            Some(names[k].clone()),
            Some(terms[(p - 1) as usize].clone()),
        ))),
        Seq::Float(_) => Err(float_index()),
    }
}

/// `x.get(key)` on a value Python would call `.get` on.
fn dict_get<'a>(v: &'a Value, key: &str) -> PyResult<Option<&'a Value>> {
    match v {
        Value::Object(o) => Ok(o.get(key)),
        other => Err(PyErrKind::Attribute(format!(
            "'{}' object has no attribute 'get'",
            type_name(other)
        ))),
    }
}

/// `list(v)`: what a for loop over `v` walks - a list's items, a dict's
/// keys, a str's characters.
fn py_iter(v: &Value) -> PyResult<Vec<Value>> {
    match v {
        Value::Array(a) => Ok(a.clone()),
        Value::Object(o) => Ok(o.keys().map(|k| Value::String(k.clone())).collect()),
        Value::String(s) => Ok(s.chars().map(|c| Value::String(c.to_string())).collect()),
        other => Err(PyErrKind::Type(format!(
            "'{}' object is not iterable",
            type_name(other)
        ))),
    }
}

/// A row of counters(): (policy, term, hits).
pub type Hits = (Option<String>, Option<String>, Option<i64>);

/// How many routes each part of `policy` - one, or a chain - matched where
/// it is used in `direction` (#538), from FRR's `show route-map json` read
/// into `maps`: [(policy, term or None, hits)], each policy's terms in
/// order, then its default-action when it has one, then (None, None, hits)
/// for the use's default. `sub` is the map a `from policy` term calls,
/// `inverted` the one a reject term calls (#542), numbered the same.
///
/// A hit is a clause that matched: a clause's `invoked` counts the routes it
/// matched. A term compiled to several clauses is their sum. hits is None
/// for a term that compiled to no clause here. The whole answer is None when
/// the daemon that runs the use did not report the map.
pub fn counters(
    pol: &Policies,
    policy: &str,
    direction: &str,
    maps: &Value,
    sub: bool,
    inverted: bool,
) -> PyResult<Option<Vec<Hits>>> {
    let rmap = if inverted {
        inverted_map_name(policy, direction)?
    } else if sub {
        sub_map_name(policy, direction)?
    } else {
        map_name(policy, direction)?
    };
    let daemon = dict_get(maps, use_daemon(direction)?)?;
    let empty = Value::Object(Map::new());
    let section = match daemon {
        Some(d) if crate::pyval::truthy(d) => d,
        _ => &empty,
    };
    let got = match dict_get(section, &rmap)? {
        Some(g) if crate::pyval::truthy(g) => g,
        _ => return Ok(None),
    };
    let mut hits: Vec<(ClauseOwner, i64)> = Vec::new();
    let rules = match dict_get(got, "rules")? {
        Some(r) => py_iter(r)?,
        None => vec![],
    };
    for rule in &rules {
        let seq = dict_get(rule, "sequenceNumber")?
            .cloned()
            .unwrap_or(Value::Null);
        if let Some(owner) = clause_owner(pol, policy, &seq)? {
            let n = match dict_get(rule, "invoked")? {
                Some(v) => crate::pyval::int_of(v)?,
                None => 0,
            };
            match hits.iter_mut().find(|(o, _)| *o == owner) {
                Some((_, h)) => *h += n,
                None => hits.push((owner, n)),
            }
        }
    }
    let hit = |o: ClauseOwner| hits.iter().find(|(x, _)| *x == o).map(|(_, h)| *h);
    let mut out = Vec::new();
    for name in chain(policy) {
        for (term, _) in get(&pol.statements, &name).into_iter().flatten() {
            out.push((
                Some(name.clone()),
                Some(term.clone()),
                hit((Some(name.clone()), Some(term.clone()))),
            ));
        }
        if has(&pol.defaults, &name) {
            out.push((
                Some(name.clone()),
                None,
                Some(hit((Some(name.clone()), None)).unwrap_or(0)),
            ));
        }
    }
    out.push((None, None, Some(hit((None, None)).unwrap_or(0))));
    Ok(Some(out))
}

/// An as-path expression as Python reads it: FRR's `_` is a boundary.
pub fn as_path_regex(text: &str) -> String {
    text.replace('_', "(^|[,{}() ]|$)")
}

/// `set(v)`: TypeError for a member Python cannot hash.
fn hashable(vals: &[Value]) -> PyResult<()> {
    match vals
        .iter()
        .find(|v| matches!(v, Value::Array(_) | Value::Object(_)))
    {
        Some(v) => Err(PyErrKind::Type(format!(
            "unhashable type: '{}'",
            type_name(v)
        ))),
        None => Ok(()),
    }
}

/// Whether any named set's members are all in `have` (FRR's standard list:
/// entries ORed, an entry's members ANDed).
pub fn members_match(lists: &[Vec<Value>], have: &[Value]) -> PyResult<bool> {
    hashable(have)?;
    for m in lists {
        if m.is_empty() {
            continue;
        }
        hashable(m)?;
        if m.iter().all(|x| have.iter().any(|h| py_eq(x, h))) {
            return Ok(true);
        }
    }
    Ok(false)
}

fn strs(v: &[String]) -> Vec<Value> {
    v.iter().map(|s| Value::String(s.clone())).collect()
}

/// `str.join(v)`: TypeError for a member that is not a str.
fn join_strs(sep: &str, v: &Value) -> PyResult<String> {
    let items = py_iter(v)?;
    let mut out = Vec::new();
    for (i, x) in items.iter().enumerate() {
        match x {
            Value::String(s) => out.push(s.clone()),
            other => {
                return Err(PyErrKind::Type(format!(
                    "sequence item {i}: expected str instance, {} found",
                    type_name(other)
                )))
            }
        }
    }
    Ok(out.join(sep))
}

/// `ipaddress.ip_network_p(route["prefix"], strict=False)`.
fn route_prefix(route: &Map<String, Value>) -> PyResult<IpNetP> {
    match route.get("prefix") {
        None => Err(PyErrKind::Key("prefix".into())),
        Some(Value::String(s)) => ip_network_p(s, false),
        Some(other) => Err(PyErrKind::Value(format!(
            "{} does not appear to be an IPv4 or IPv6 network",
            crate::pyval::repr_value(other)
        ))),
    }
}

/// Whether `term` matches `route` at a use whose map sees `origin`'s routes:
/// (True|False|None, why). None is a condition the route does not say; False
/// wins over it, as one condition that fails is enough.
pub fn term_matches(
    pol: &Policies,
    term: &Term,
    route: &Map<String, Value>,
    origin: Option<&str>,
) -> PyResult<(Option<bool>, String)> {
    if let Some(o) = origin.filter(|o| !o.is_empty()) {
        if !term.protocols.is_empty() && !term.protocols.iter().any(|p| p == o) {
            return Ok((
                Some(false),
                format!(
                    "this use sees {o} routes, and the term is for {}: it is not compiled here",
                    term.protocols.join(" or ")
                ),
            ));
        }
    }
    let prefix = route_prefix(route)?;
    let fam = if prefix.version() == 6 {
        "inet6"
    } else {
        "inet"
    };
    let fams = term_families(term)?;
    if !fams.is_empty() && !fams.iter().any(|f| f == fam) {
        return Ok((
            Some(false),
            format!("the prefix is not {}", fams.join(" or ")),
        ));
    }
    if !term.prefix_lists.is_empty() || !term.filters.is_empty() {
        let mut hit = false;
        'lists: for n in &term.prefix_lists {
            for net in get(&pol.prefix_lists, n).into_iter().flatten() {
                if ip_network_p(net, true)? == prefix {
                    hit = true;
                    break 'lists;
                }
            }
        }
        if !hit {
            for (net, kind, upto) in &term.filters {
                if filter_matches(&prefix, net, kind, *upto)? {
                    hit = true;
                    break;
                }
            }
        }
        if !hit {
            return Ok((
                Some(false),
                "the prefix is in none of its lists or filters".into(),
            ));
        }
    }
    let need: Vec<&str> = [
        ("community", &term.communities),
        ("large-community", &term.large_communities),
        ("extended-community", &term.ext_communities),
        ("as-path", &term.as_paths),
        ("tag", &term.tags),
        ("metric", &term.metrics),
        ("neighbor", &term.neighbors),
        ("origin", &term.origins),
        ("local-preference", &term.local_prefs),
        ("next-hop", &term.next_hops),
        ("validation-state", &term.validation),
        ("source-vrf", &term.source_vrfs),
    ]
    .into_iter()
    .filter(|(_, v)| !v.is_empty())
    .map(|(k, _)| k)
    .collect();
    let unknown: Vec<&str> = need
        .iter()
        .copied()
        .filter(|k| !route.contains_key(*k))
        .collect();
    let have = |k: &str| need.contains(&k).then(|| route.get(k)).flatten();
    let mut fails: Vec<String> = Vec::new();
    let named = |m: &OMap<Vec<String>>, names: &[String]| -> Vec<Vec<Value>> {
        names
            .iter()
            .map(|n| get(m, n).map(|v| strs(v)).unwrap_or_default())
            .collect()
    };
    if let Some(h) = have("community") {
        if !members_match(&named(&pol.communities, &term.communities), &py_iter(h)?)? {
            fails.push("its communities are not on the route".into());
        }
    }
    if let Some(h) = have("large-community") {
        if !members_match(
            &named(&pol.large_communities, &term.large_communities),
            &py_iter(h)?,
        )? {
            fails.push("its large communities are not on the route".into());
        }
    }
    if let Some(h) = have("extended-community") {
        let lists: Vec<Vec<Value>> = term
            .ext_communities
            .iter()
            .map(|n| {
                get(&pol.ext_communities, n)
                    .into_iter()
                    .flatten()
                    .map(|(k, v)| Value::String(format!("{k}:{v}")))
                    .collect()
            })
            .collect();
        if !members_match(&lists, &py_iter(h)?)? {
            fails.push("its extended communities are not on the route".into());
        }
    }
    if let Some(h) = have("as-path") {
        let path = join_strs(" ", h)?;
        let mut any = false;
        for n in &term.as_paths {
            if let Some(expr) = get(&pol.as_paths, n) {
                let re = crate::pyval::py_re_checked(&as_path_regex(expr), false)
                    .map_err(|e| PyErrKind::Value(format!("as-path {n}: {e}")))?;
                if re.is_match(&path) {
                    any = true;
                    break;
                }
            }
        }
        if !any {
            fails.push(format!(
                "the AS path '{path}' matches none of its expressions"
            ));
        }
    }
    // One value each, as the clause holds the last (_compile_term).
    for (key, vals) in [("tag", &term.tags), ("metric", &term.metrics)] {
        if let Some(h) = have(key) {
            let l = last(vals)?;
            if str_py(h) != l {
                fails.push(format!("the route's {key} is {}, not {l}", str_py(h)));
            }
        }
    }
    for (key, vals) in [
        ("neighbor", &term.neighbors),
        ("origin", &term.origins),
        ("local-preference", &term.local_prefs),
        ("next-hop", &term.next_hops),
        ("validation-state", &term.validation),
        ("source-vrf", &term.source_vrfs),
    ] {
        let Some(h) = have(key) else { continue };
        let val = str_py(h);
        let same = if key == "neighbor" || key == "next-hop" {
            let a = ip_address_scoped(&val);
            vals.iter().any(|v| ip_address_scoped(v) == a)
        } else {
            vals.contains(&val)
        };
        if !same {
            fails.push(format!(
                "the route's {key} is {val}, not {}",
                vals.join(" or ")
            ));
        }
    }
    if let Some(f) = fails.into_iter().next() {
        return Ok((Some(false), f));
    }
    if !unknown.is_empty() {
        let mut why = format!("the route's {} is not known", unknown.join(" and "));
        if unknown.contains(&"validation-state") {
            why += " - and with no RPKI cache in sync, FRR's match rpki matches no state";
        }
        return Ok((None, why));
    }
    Ok((Some(true), "matches".into()))
}

/// `set ... +n|-n|n` on `have`: the value, or how it is made of it.
pub fn relative(have: Option<&Value>, arg: &str) -> PyResult<String> {
    let first = arg
        .chars()
        .next()
        .ok_or_else(|| PyErrKind::Index("string index out of range".into()))?;
    if first != '+' && first != '-' {
        return Ok(arg.to_string());
    }
    let have = match have {
        None | Some(Value::Null) => return Ok(format!("its own {arg}")),
        Some(h) => str_py(h),
    };
    if !digits(&have) {
        return Ok(format!("its own {arg}"));
    }
    let a = if signed_digits(arg) {
        big(arg)
    } else {
        match crate::pyval::int_str(arg) {
            Some(v) => BigInt::from(v),
            None => {
                return Err(PyErrKind::Value(format!(
                    "invalid literal for int() with base 10: {}",
                    repr_str(arg)
                )))
            }
        }
    };
    let v = big(&have) + a;
    Ok(if v < BigInt::from(0) {
        "0".into()
    } else {
        v.to_string()
    })
}

/// The route after `term`'s actions at the use `direction`, as FRR's set
/// clauses change it; what changes nothing here goes into `said`. The Python
/// `_apply_sets` stays Python: it fills the caller's `said`.
fn apply_sets(
    pol: &Policies,
    term: &Term,
    route: &Map<String, Value>,
    direction: &str,
    said: &mut Vec<String>,
) -> PyResult<Map<String, Value>> {
    let scope = direction.split(':').next().unwrap_or("");
    let igp = (lookup(&DIRECTIONS, direction).is_none() && lookup(&IGPS, scope).is_some())
        || scope == "fib";
    let sets_ok = lookup(&USE_SETS, direction).or_else(|| lookup(&USE_SETS, scope));
    let fam = match route.get("prefix") {
        Some(Value::String(p)) if p.contains(':') => "ipv6",
        Some(Value::String(_)) => "ip",
        Some(other) => {
            return Err(PyErrKind::Type(format!(
                "argument of type '{}' is not iterable",
                type_name(other)
            )))
        }
        None => return Err(PyErrKind::Key("prefix".into())),
    };
    let mut r = route.clone();
    let s = |x: &str| Value::String(x.to_string());
    let list_of = |r: &Map<String, Value>, k: &str| -> PyResult<Vec<Value>> {
        r.get(k).map(py_iter).unwrap_or(Ok(vec![]))
    };
    for (what, args) in &term.sets {
        let w = what.as_str();
        if sets_ok.is_some_and(|ok| !ok.contains(&w))
            || (igp && BGP_SETS.contains(&w))
            || (w == "metric-type" && scope != "ospf")
            || (w == "src" && scope != "fib")
        {
            said.push(format!(
                "term {}: set {} changes nothing here",
                term.name,
                set_word(w)
            ));
            continue;
        }
        match w {
            "local-preference" => {
                let v = relative(r.get("local-preference"), arg(args, 0)?)?;
                r.insert(w.into(), s(&v));
            }
            "community" | "large-community" => {
                let (op, name) = unpack2(args)?;
                let lists = if w == "community" {
                    &pol.communities
                } else {
                    &pol.large_communities
                };
                let members = strs(get(lists, name).map(Vec::as_slice).unwrap_or(&[]));
                let mut have = list_of(&r, w)?;
                if op == "set" {
                    have = members;
                } else if op == "add" {
                    let more: Vec<Value> = members
                        .into_iter()
                        .filter(|m| !have.iter().any(|h| py_eq(h, m)))
                        .collect();
                    have.extend(more);
                } else {
                    have.retain(|h| !members.iter().any(|m| py_eq(h, m)));
                }
                r.insert(w.into(), Value::Array(have));
            }
            "extended-community" => {
                let (op, name) = unpack2(args)?;
                let members: Vec<Value> = get(&pol.ext_communities, name)
                    .into_iter()
                    .flatten()
                    .map(|(k, v)| Value::String(format!("{k}:{v}")))
                    .collect();
                let mut have = if op == "set" { vec![] } else { list_of(&r, w)? };
                let more: Vec<Value> = members
                    .into_iter()
                    .filter(|m| !have.iter().any(|h| py_eq(h, m)))
                    .collect();
                have.extend(more);
                r.insert(w.into(), Value::Array(have));
            }
            "as-path-prepend" => {
                let mut path = strs(args);
                path.extend(list_of(&r, "as-path")?);
                r.insert("as-path".into(), Value::Array(path));
            }
            "as-path-prepend-last-as" => {
                let path = list_of(&r, "as-path")?;
                let a = arg(args, 0)?;
                let new = if path.is_empty() {
                    vec![s(&format!("(the neighbor's AS x {a})"))]
                } else {
                    let n = if digits(a) {
                        dec(a) as usize
                    } else {
                        crate::pyval::int_text(a)?.max(0) as usize
                    };
                    let mut p = vec![path[0].clone(); n];
                    p.extend(path);
                    p
                };
                r.insert("as-path".into(), Value::Array(new));
            }
            "as-path-remove-private" => {
                // The pattern is anchored at both ends, and the regex crate's
                // `$` is the end of the text: is_match is re.fullmatch.
                static PRIVATE: std::sync::LazyLock<regex::Regex> =
                    std::sync::LazyLock::new(|| {
                        regex::Regex::new(PRIVATE_AS_REGEX).expect("a pattern")
                    });
                let mut kept = Vec::new();
                for a in list_of(&r, "as-path")? {
                    let Value::String(t) = &a else {
                        return Err(PyErrKind::Type(format!(
                            "expected string or bytes-like object, got '{}'",
                            type_name(&a)
                        )));
                    };
                    if !PRIVATE.is_match(t) {
                        kept.push(a);
                    }
                }
                r.insert("as-path".into(), Value::Array(kept));
            }
            "metric" | "med" => {
                let a = arg(args, 0)?;
                let v = if a == "igp" {
                    "the IGP metric to the next hop".to_string()
                } else {
                    relative(r.get("metric"), a)?
                };
                r.insert("metric".into(), s(&v));
            }
            "tag" | "weight" | "origin" | "src" => {
                let a = arg(args, 0)?;
                r.insert(w.into(), s(a));
            }
            "metric-type" => {
                let a = arg(args, 0)?;
                r.insert(w.into(), s(&format!("type-{a}")));
            }
            "next-hop" => {
                let a = arg(args, 0)?;
                let v = match a {
                    "self" => s("this box's address on the session"),
                    "peer-address" => match r.get("neighbor") {
                        Some(n) if direction == "import" => n.clone(),
                        _ if direction == "import" => s("the neighbor's address"),
                        _ => s("this box's address on the session"),
                    },
                    "discard" => s(&format!(
                        "{} (discard)",
                        lookup(&DISCARD, fam).unwrap_or_default()
                    )),
                    other => s(other),
                };
                r.insert(w.into(), v);
            }
            _ => {}
        }
    }
    Ok(r)
}

/// A step of simulate(): (policy, term or None, outcome, why).
pub type Step = (Option<String>, Option<String>, String, String);

/// What simulate() returns: the dict's keys, in its order.
#[derive(Clone, Debug, PartialEq)]
pub struct Simulation {
    pub steps: Vec<Step>,
    pub assumed: Vec<String>,
    pub said: Vec<String>,
    pub route: Map<String, Value>,
    pub verdict: String,
    pub by: ClauseOwner,
}

/// What the map `policy` - one, or a chain - compiles to in `direction` does
/// with `route` (#538): every phase A-C condition and action, walked in the
/// order and with the semantics FRR runs the map in - a chain's next
/// policy, a policy's default-action, `from policy` as FRR's `call` (on a
/// reject term, the policy inverted: #542), the use's own default - so the
/// answer is the daemon's and not a reading of the text. `route` is a dict
/// of ROUTE_KEYS and `prefix`.
///
/// A condition the route does not say is not guessed: the term is "unknown",
/// the walk goes on as if it did not match, and the assumption is said.
pub fn simulate(
    pol: &Policies,
    policy: &str,
    route: &Map<String, Value>,
    direction: &str,
    depth: i64,
) -> PyResult<Simulation> {
    let mut out = Simulation {
        steps: vec![],
        assumed: vec![],
        said: vec![],
        route: route.clone(),
        verdict: String::new(),
        by: (None, None),
    };
    let origin = use_origin(direction)?;
    for name in chain(policy) {
        let got = walk(pol, &name, &mut out, direction, origin.as_deref(), depth)?;
        if let Some((v, by)) = &got {
            if v == "accept" || v == "reject" {
                out.verdict = v.clone();
                out.by = by.clone();
                return Ok(out);
            }
        }
        if got.is_none() {
            if let Some(d) = get(&pol.defaults, &name) {
                out.steps.push((
                    Some(name.clone()),
                    None,
                    "match".into(),
                    format!("no term decided: default-action {d}"),
                ));
                out.verdict = d.clone();
                out.by = (Some(name.clone()), None);
                return Ok(out);
            }
        }
    }
    out.verdict = verdict(direction).into();
    out.by = (None, None);
    out.steps.push((
        None,
        None,
        "match".into(),
        format!(
            "no term decided: the default of the use, {}",
            verdict(direction)
        ),
    ));
    Ok(out)
}

/// One policy's terms against out.route, for simulate(): ("accept" |
/// "reject", by), ("next policy", by), or None when no term decided. The
/// Python `_walk` stays Python: it fills the caller's `out`.
fn walk(
    pol: &Policies,
    name: &str,
    out: &mut Simulation,
    direction: &str,
    origin: Option<&str>,
    depth: i64,
) -> PyResult<Option<(String, ClauseOwner)>> {
    let _frame = crate::pyval::enter()?;
    let by = |t: &Term| (Some(name.to_string()), Some(t.name.clone()));
    let step = |t: &Term, o: &str, w: String| {
        (
            Some(name.to_string()),
            Some(t.name.clone()),
            o.to_string(),
            w,
        )
    };
    for term in pol.terms(name) {
        let (got, why) = term_matches(pol, term, &out.route, origin)?;
        match got {
            None => {
                out.assumed
                    .push(format!("{name} term {} did not match: {why}", term.name));
                out.steps.push(step(term, "unknown", why));
                continue;
            }
            Some(false) => {
                out.steps.push(step(term, "no match", why));
                continue;
            }
            Some(true) => {}
        }
        if term.then_is("reject") && term.policies.is_empty() {
            out.steps.push(step(term, "match", "then reject".into()));
            return Ok(Some(("reject".into(), by(term))));
        }
        // FRR runs a clause's sets before its call, and the called map sees
        // them (measured, #542). A reject term's sets are not compiled.
        if !term.then_is("reject") {
            out.route = apply_sets(pol, term, &out.route, direction, &mut out.said)?;
        }
        let mut passed = true;
        for p in &term.policies {
            if depth > 8 {
                out.said
                    .push(format!("from policy {p}: called too deep to follow"));
                continue;
            }
            let sub = simulate(pol, p, &out.route, direction, depth + 1)?;
            for (sp, st, so, sw) in sub.steps {
                out.steps.push((
                    sp,
                    st,
                    so,
                    format!("called by {name} term {}: {sw}", term.name),
                ));
            }
            out.assumed.extend(sub.assumed);
            out.said.extend(sub.said);
            // What the called map's sets did stays on the route, whichever
            // way it decided.
            out.route = sub.route;
            if term.then_is("reject") {
                // The term rejects what the policy accepts; what it rejects
                // goes on to the next term (#542).
                passed = sub.verdict == "accept";
                if !passed {
                    out.steps.push(step(
                        term,
                        "no match",
                        format!("from policy {p} rejected the route, so the term does not match"),
                    ));
                }
                break;
            }
            if sub.verdict == "reject" {
                out.steps.push(step(
                    term,
                    "match",
                    format!("from policy {p} rejected the route, and FRR's call rejects it here"),
                ));
                return Ok(Some(("reject".into(), by(term))));
            }
        }
        if !passed {
            continue;
        }
        if term.then_is("reject") {
            out.steps.push(step(
                term,
                "match",
                format!(
                    "from policy {} accepted the route: then reject",
                    arg(&term.policies, 0)?
                ),
            ));
            return Ok(Some(("reject".into(), by(term))));
        }
        let then = term.then_or("next term");
        out.steps.push(step(term, "match", format!("then {then}")));
        if then == "accept" {
            return Ok(Some(("accept".into(), by(term))));
        }
        if then == "next policy" {
            return Ok(Some(("next policy".into(), by(term))));
        }
    }
    Ok(None)
}

/// The use `at <words>` names: Ok((use, how many words it took)), or
/// Err(why).
pub fn use_from_words(words: &[String]) -> Result<(String, usize), String> {
    if let Some(u) = words.first().and_then(|w| lookup(&AT_WORDS, w)) {
        return Ok((u.to_string(), 1));
    }
    if words.len() >= 2 {
        if let Some(protos) = lookup(&IGPS, &words[0]) {
            if protos.contains(&words[1].as_str()) {
                return Ok((format!("{}:{}", words[0], words[1]), 2));
            }
        }
        if words[0] == "fib" && lookup(&FIB_PROTOCOLS, &words[1]).is_some() {
            return Ok((format!("fib:{}", words[1]), 2));
        }
    }
    let said = words[..words.len().min(2)].join(" ");
    Err(format!(
        "at: {} is not a use",
        if said.is_empty() { "nothing" } else { &said }
    ))
}

/// A use as `at` takes it: the inverse of use_from_words().
pub fn use_words(direction: &str) -> String {
    for (word, u) in AT_WORDS {
        if u == direction {
            return word.to_string();
        }
    }
    direction.replace(':', " ")
}

/// A route attribute typed after `route <prefix>`: Ok(value) - a list or a
/// str - or Err(why).
pub fn route_value(key: &str, text: &str) -> Result<Value, String> {
    let list = || -> Vec<&str> { text.split(',').filter(|v| !v.is_empty()).collect() };
    let check: Option<fn(&str) -> Option<String>> = match key {
        "community" => Some(community_error),
        "large-community" => Some(large_community_error),
        "extended-community" => Some(ext_community_error),
        _ => None,
    };
    if let Some(check) = check {
        let vals = list();
        if let Some(bad) = vals.iter().find_map(|v| check(v)) {
            return Err(bad);
        }
        return Ok(Value::Array(
            vals.into_iter().map(|v| Value::String(v.into())).collect(),
        ));
    }
    if key == "as-path" {
        let vals = list();
        if !vals.iter().all(|v| digits(v) && dec(v) <= U32) {
            return Err("as-path: AS numbers, comma-separated: 65001,65002".into());
        }
        return Ok(Value::Array(
            vals.into_iter().map(|v| Value::String(v.into())).collect(),
        ));
    }
    let text_v = || Value::String(text.to_string());
    if key == "neighbor" || key == "next-hop" {
        return if ip_address_scoped(text).is_some() {
            Ok(text_v())
        } else {
            Err(format!("{key}: '{text}' is not an address"))
        };
    }
    if key == "origin" {
        return if ORIGINS.contains(&text) {
            Ok(text_v())
        } else {
            Err("origin: igp, egp or incomplete".into())
        };
    }
    if key == "validation-state" {
        return if lookup(&VALIDATION_STATES, text).is_some() {
            Ok(text_v())
        } else {
            Err("validation-state: valid, invalid or unknown".into())
        };
    }
    if key == "source-vrf" {
        return match vrf_name_error(text) {
            Some(why) => Err(format!("source-vrf: {why}")),
            None => Ok(text_v()),
        };
    }
    if !digits(text) || dec(text) > U32 {
        return Err(format!("{key} <0-{U32}>"));
    }
    Ok(text_v())
}

/// The route `test policy <p> route <prefix> [<attribute> <value>]... [at
/// <use>]` describes (#538): Ok((route, use)), or Err(why). A list attribute
/// not typed is none, a value not typed is unknown (ROUTE_KEYS); lists are
/// comma-separated, as a word takes them.
pub fn route_from_words(
    prefix: &str,
    words: &[String],
) -> Result<(Map<String, Value>, String), String> {
    let net = ip_network_p(prefix, false).map_err(|_| format!("not a prefix: {prefix}"))?;
    let mut route = Map::new();
    route.insert("prefix".into(), Value::String(net.to_string()));
    for k in ROUTE_LISTS {
        route.insert(k.into(), Value::Array(vec![]));
    }
    let (mut using, mut i) = ("import".to_string(), 0);
    while i < words.len() {
        if words[i] == "at" {
            let (u, took) = use_from_words(&words[i + 1..])?;
            using = u;
            i += 1 + took;
            continue;
        }
        let key = if words[i] == "med" {
            "metric"
        } else {
            words[i].as_str()
        };
        if !ROUTE_KEYS.contains(&key) {
            return Err(format!("{}: not an attribute of a route", words[i]));
        }
        if i + 1 >= words.len() {
            return Err(format!("{}: a value after it", words[i]));
        }
        let val = route_value(key, &words[i + 1])?;
        route.insert(key.into(), val);
        i += 2;
    }
    Ok((route, using))
}

/// A route's attributes as `attribute value` lines: its prefix, then
/// ROUTE_KEYS' order, then what a set added (metric-type, src).
pub fn describe_route(route: &Map<String, Value>) -> PyResult<Vec<String>> {
    let mut out = Vec::new();
    if let Some(p) = route.get("prefix") {
        out.push(format!("prefix {}", str_py(p)));
    }
    for key in ROUTE_KEYS.iter().chain(["metric-type", "src"].iter()) {
        let Some(val) = route.get(*key) else { continue };
        let val = if ROUTE_LISTS.contains(key) {
            if crate::pyval::truthy(val) {
                join_strs(" ", val)?
            } else {
                "(none)".into()
            }
        } else {
            str_py(val)
        };
        out.push(format!("{key} {val}"));
    }
    Ok(out)
}

/// The route attributes a use of `policy` - one, or a chain - may have
/// changed (#538): what any term of any policy it reaches sets. What a route
/// read after the use says of the others is what it was before it.
pub fn set_keys(pol: &Policies, policy: &str) -> Vec<String> {
    let mut out = BTreeSet::new();
    for p in reached(pol, &chain(policy)) {
        for term in pol.terms(&p) {
            for (what, _) in &term.sets {
                if let Some(k) = lookup(&SET_KEYS, what) {
                    out.insert(k.to_string());
                }
            }
        }
    }
    out.into_iter().collect()
}

/// The members a use of `policy` - one, or a chain - adds to a route's
/// `what`, community or large-community (#538), when every action on it
/// adds; None when one sets or deletes, or none acts on it. A route read
/// after the use, less these, is the route before it - unless it arrived
/// already carrying one of them.
pub fn added_members(pol: &Policies, policy: &str, what: &str) -> PyResult<Option<Vec<String>>> {
    let lists = if what == "community" {
        &pol.communities
    } else {
        &pol.large_communities
    };
    let mut ops: Vec<&Vec<String>> = Vec::new();
    for p in reached(pol, &chain(policy)) {
        for term in pol.terms(&p) {
            ops.extend(term.sets.iter().filter(|(w, _)| w == what).map(|(_, a)| a));
        }
    }
    if ops.is_empty() {
        return Ok(None);
    }
    for args in &ops {
        if unpack2(args)?.0 != "add" {
            return Ok(None);
        }
    }
    let mut out = BTreeSet::new();
    for args in &ops {
        let (_, name) = unpack2(args)?;
        out.extend(get(lists, name).into_iter().flatten().cloned());
    }
    Ok(Some(out.into_iter().collect()))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn v(x: &[&str]) -> Vec<String> {
        x.iter().map(|s| s.to_string()).collect()
    }

    fn set(what: &str, args: &[&str]) -> (String, Vec<String>) {
        (what.to_string(), v(args))
    }

    /// The policies test/test_prismash_policy.py's example and phase A
    /// fixtures hold, as policy.parse() reads them; the expected texts below
    /// are the Python's own output for them.
    fn fixture() -> Policies {
        let mut p = Policies {
            prefix_lists: vec![("CUST".into(), v(&["203.0.113.0/24", "2001:db8::/32"]))],
            communities: vec![
                ("TAG".into(), v(&["65000:100"])),
                ("NOEXP".into(), v(&["65000:666"])),
            ],
            as_paths: vec![("PRIV".into(), "_6451[2-9]_".into())],
            large_communities: vec![("LC".into(), v(&["65000:1:2"]))],
            ext_communities: vec![(
                "EC".into(),
                vec![
                    ("rt".into(), "65000:100".into()),
                    ("soo".into(), "65000:200".into()),
                ],
            )],
            defaults: vec![("UP-IN".into(), "reject".into())],
            ..Default::default()
        };
        let mut t10 = Term::new("10");
        t10.prefix_lists = v(&["CUST"]);
        t10.sets = vec![
            set("as-path-prepend", &["65000"]),
            set("community", &["add", "TAG"]),
        ];
        t10.then = Some("accept".into());
        let mut t20 = Term::new("20");
        t20.filters = vec![("198.51.100.0/22".into(), "upto".into(), Some(24))];
        t20.then = Some("reject".into());
        let mut t30 = Term::new("30");
        t30.communities = v(&["NOEXP"]);
        t30.sets = vec![set("community", &["delete", "NOEXP"])];
        t30.then = Some("next term".into());
        let mut i1 = Term::new("1");
        i1.as_paths = v(&["PRIV"]);
        i1.then = Some("reject".into());
        let mut i2 = Term::new("2");
        i2.neighbors = v(&["10.0.0.2", "10.0.0.3"]);
        i2.families = v(&["inet"]);
        i2.sets = vec![
            set("local-preference", &["+20"]),
            set("large-community", &["add", "LC"]),
            set("extended-community", &["set", "EC"]),
        ];
        i2.then = Some("next policy".into());
        let mut r = Term::new("r");
        r.policies = v(&["UP-IN"]);
        r.then = Some("reject".into());
        let mut a = Term::new("a");
        a.validation = v(&["invalid"]);
        a.sets = vec![set("next-hop", &["discard"])];
        a.then = Some("accept".into());
        p.statements = vec![
            (
                "UP-OUT".into(),
                vec![("10".into(), t10), ("20".into(), t20), ("30".into(), t30)],
            ),
            ("UP-IN".into(), vec![("1".into(), i1), ("2".into(), i2)]),
            ("CALL".into(), vec![("r".into(), r), ("a".into(), a)]),
        ];
        p
    }

    fn term<'a>(p: &'a Policies, policy: &str, t: &str) -> &'a Term {
        get(get(&p.statements, policy).unwrap(), t).unwrap()
    }

    fn route(j: Value) -> Map<String, Value> {
        match j {
            Value::Object(m) => m,
            _ => panic!("a route is an object"),
        }
    }

    #[test]
    fn python_pieces() {
        assert_eq!(lookup(&DIRECTIONS, "export"), Some("OUT"));
        assert_eq!(lookup(&DIRECTIONS, "x"), None);
        assert_eq!(flip("permit"), Ok("deny"));
        assert_eq!(flip("deny"), Ok("permit"));
        assert!(flip("x").is_err());
        let m: OMap<i32> = vec![("a".into(), 1)];
        assert_eq!(get(&m, "a"), Some(&1));
        assert!(has(&m, "a") && !has(&m, "b"));
        assert_eq!(arg(&v(&["x"]), 0), Ok("x"));
        assert_eq!(arg(&v(&[]), 0), Err(index_error()));
        assert_eq!(last(&v(&["a", "b"])), Ok("b"));
        assert!(last(&[]).is_err());
        assert_eq!(unpack2(&v(&["a", "b"])), Ok(("a", "b")));
        assert_eq!(
            unpack2(&v(&["a"])),
            Err(PyErrKind::Value(
                "not enough values to unpack (expected 2, got 1)".into()
            ))
        );
        assert_eq!(
            unpack2(&v(&["a", "b", "c"])),
            Err(PyErrKind::Value(
                "too many values to unpack (expected 2)".into()
            ))
        );
        assert!(digits("012") && digits("\u{663}") && !digits("") && !digits("1a"));
        assert!(signed_digits("+1") && signed_digits("-1") && !signed_digits("+-1"));
        assert_eq!(dec("4294967296"), 4294967296);
        assert_eq!(dec("1\u{663}"), 13);
        assert_eq!(dec(&"9".repeat(60)), u128::MAX);
        assert_eq!(big("-12").to_string(), "-12");
        assert_eq!(big("+\u{663}").to_string(), "3");
        assert_eq!(chars_from("éab", 1), "ab");
        assert_eq!(upto_str(None), "None");
        assert_eq!(upto_str(Some(24)), "24");
        let t = Term::new("x");
        assert_eq!(t.name, "x");
        assert!(!t.then_is("accept"));
        assert_eq!(t.then_or("next term"), "next term");
        let mut t = Term::new("x");
        t.then = Some(String::new());
        assert_eq!(t.then_or("next term"), "next term");
        assert_eq!(fixture().terms("UP-OUT").count(), 3);
        assert_eq!(fixture().terms("NONE").count(), 0);
    }

    #[test]
    fn names() {
        assert!(is_vrf_name("red") && is_vrf_name("abcdefghijklmno"));
        assert!(!is_vrf_name("abcdefghijklmnop") && !is_vrf_name("-a") && !is_vrf_name(""));
        assert_eq!(vrf_name_error("default"), None);
        assert_eq!(
            vrf_name_error("a b").unwrap(),
            "'a b' is not a VRF name: letters, digits, '_', '.' and '-', at most 15"
        );
        assert_eq!(name_error("community", "a_b.c-d"), None);
        assert_eq!(
            name_error("as-path", &"a".repeat(33)).unwrap(),
            format!(
                "as-path '{}': a name is letters, digits, '.', '_' and '-', at most 32 characters",
                "a".repeat(33)
            )
        );
        assert!(name_error("x", "").is_some() && name_error("x", "_a").is_some());
        assert_eq!(network_error("10.0.0.0/8"), None);
        assert_eq!(
            network_error("10.0.0.1/8").unwrap(),
            "'10.0.0.1/8' is not a network (address/length, host bits zero)"
        );
        assert_eq!(community_error("65535:0"), None);
        assert!(community_error("65536:0").is_some() && community_error("1:2:3").is_some());
        assert_eq!(large_community_error("4294967295:0:1"), None);
        assert!(large_community_error("4294967296:0:1").is_some());
        assert!(large_community_error("1:2").is_some());
        assert_eq!(ext_community_error("rt:65000:4294967295"), None);
        assert_eq!(ext_community_error("soo:192.0.2.1:7"), None);
        assert!(ext_community_error("soo:192.0.2.1:65536").is_some());
        assert!(ext_community_error("rt:4200000000:65536").is_some());
        assert!(ext_community_error("xx:1:2").is_some() && ext_community_error("rt:5").is_some());
    }

    #[test]
    fn findings_and_cycles() {
        let mut p = fixture();
        assert_eq!(findings(&p), Ok(vec![]));
        let mut t = Term::new("9");
        t.prefix_lists = v(&["MISSING"]);
        t.policies = v(&["LOOP"]);
        t.then = Some("reject".into());
        t.sets = vec![set("community", &["add", "NOPE"])];
        let mut l = Term::new("1");
        l.policies = v(&["LOOP"]);
        l.then = Some("next term".into());
        p.statements.push(("LOOP".into(), vec![("1".into(), l)]));
        p.statements.push(("BAD".into(), vec![("9".into(), t)]));
        p.statements.push(("EMPTY".into(), vec![]));
        let got = findings(&p).unwrap();
        assert_eq!(
            got,
            vec![
                (
                    Some("BAD".into()),
                    "policy-statement BAD term 9: no prefix-list MISSING".into()
                ),
                (
                    Some("BAD".into()),
                    "policy-statement BAD term 9: no community NOPE".into()
                ),
                (
                    Some("EMPTY".into()),
                    "policy-statement EMPTY has no term".into()
                ),
                (
                    None,
                    "policy-statement LOOP: from policy reaches itself again".into()
                ),
                (
                    Some("BAD".into()),
                    "policy-statement BAD term 9: then reject with from policy LOOP, and LOOP \
                     term 1 has from policy and then next term; FRR can call a policy \
                     inverted only when every term of it with from policy is an accept term"
                        .into()
                ),
            ]
        );
        assert_eq!(
            call_cycles(&p),
            v(&["policy-statement LOOP: from policy reaches itself again"])
        );
        assert_eq!(reject_calls(&p).unwrap().len(), 1);
        assert_eq!(
            not_invertible(&p, "LOOP", &mut HashSet::new())
                .unwrap()
                .unwrap(),
            "LOOP term 1 has from policy and then next term"
        );
        assert_eq!(not_invertible(&p, "UP-IN", &mut HashSet::new()), Ok(None));
        let mut many = Term::new("m");
        many.neighbors = v(&["1.1.1.1", "2.2.2.2", "3.3.3.3"]);
        many.origins = v(&["igp", "egp"]);
        many.local_prefs = v(&["1", "2"]);
        let why = term_findings_a(&p, &many).unwrap();
        assert!(why[0].starts_with("more than 10 combinations"), "{why:?}");
        many.local_prefs.pop();
        many.sets = vec![set("large-community", &["add", "NOLC"])];
        assert_eq!(
            term_findings_a(&p, &many),
            Ok(v(&["no large-community NOLC"]))
        );
    }

    #[test]
    fn combinations_are_one_clause_each() {
        let p = fixture();
        let c = combinations(term(&p, "UP-IN", "2"));
        assert_eq!(c.len(), 2);
        assert_eq!(c[1], vec![("peer".to_string(), "10.0.0.3".to_string())]);
        assert_eq!(combinations(&Term::new("x")), vec![vec![]]);
    }

    #[test]
    fn nest_and_unnest() {
        let flat = v(&[
            "policy-options prefix-list CUST 203.0.113.0/24",
            "policy-options prefix-list CUST 2001:db8::/32",
            "policy-options community TAG members 65000:100",
            "policy-options policy-statement UP-OUT term 10 from prefix-list CUST",
            "policy-options policy-statement UP-OUT term 10 set as-path-prepend 65000",
            "policy-options policy-statement UP-IN default-action reject",
        ]);
        let block = nest(&flat);
        assert_eq!(
            block,
            v(&[
                "policy-options",
                " prefix-list CUST",
                "  203.0.113.0/24",
                "  2001:db8::/32",
                "  exit",
                " community TAG members 65000:100",
                " policy-statement UP-OUT",
                "  term 10",
                "   from prefix-list CUST",
                "   set as-path-prepend 65000",
                "   exit",
                "  exit",
                " policy-statement UP-IN",
                "  default-action reject",
                "  exit",
                " exit",
            ])
        );
        assert_eq!(nest(&[]), Vec::<String>::new());
        let numbered: Vec<(usize, String)> = block.iter().cloned().enumerate().collect();
        let (out, bad) = unnest(&numbered);
        assert!(bad.is_empty());
        let back: Vec<String> = out.into_iter().map(|(_, s)| s).collect();
        assert_eq!(nest(&back), block);
        let (out, bad) = unnest(&[
            (1, "x".to_string()),
            (2, "policy-options".into()),
            (3, " policy-statement P".into()),
            (4, "  from prefix-list X".into()),
            (5, "  exit".into()),
            (6, " exit".into()),
        ]);
        assert_eq!(
            out,
            vec![
                (1, "x".to_string()),
                (3, "policy-options policy-statement P".into())
            ]
        );
        assert_eq!(
            bad[0].2,
            "under a policy-statement there are terms, 'term <name>'"
        );
    }

    #[test]
    fn map_names_and_uses() {
        assert_eq!(map_name("P", "import").unwrap(), "PO-P-IN");
        assert_eq!(map_name("P", "ospf:static").unwrap(), "PO-P-OSPF-STATIC");
        assert!(matches!(map_name("P", "weird"), Err(PyErrKind::Value(_))));
        assert!(matches!(map_name("P", "a:b:c"), Err(PyErrKind::Value(_))));
        assert_eq!(sub_map_name("P", "export").unwrap(), "PO-P-SUB-OUT");
        assert_eq!(
            inverted_map_name("Pé", "bgp:table").unwrap(),
            "PO-Pé-NOT-BGP-TABLE"
        );
        assert_eq!(use_origin("import"), Ok(Some("bgp".into())));
        assert_eq!(use_origin("ospf:default"), Ok(None));
        assert_eq!(use_origin("fib:static"), Ok(Some("static".into())));
        assert_eq!(use_origin("weird"), Err(index_error()));
        assert_eq!(use_default("export"), "permit");
        assert_eq!(use_default("bgp:default"), "deny");
        assert_eq!(use_default("fib:bgp"), "permit");
        assert_eq!(use_default("ospf:bgp"), "deny");
        assert_eq!(verdict("import"), "accept");
        assert_eq!(verdict("isis:bgp"), "reject");
        assert_eq!(use_daemon("bgp:table"), Ok("bgpd"));
        assert_eq!(use_daemon("isis:bgp"), Ok("isisd"));
        assert_eq!(use_daemon("fib:bgp"), Ok("zebra"));
        assert_eq!(use_daemon("x:y"), Err(PyErrKind::Key("x".into())));
        assert_eq!(use_words("bgp:vrfimport"), "vrf-import");
        assert_eq!(use_words("ospf:static"), "ospf static");
        assert_eq!(
            use_from_words(&v(&["table", "x"])),
            Ok(("bgp:table".into(), 1))
        );
        assert_eq!(
            use_from_words(&v(&["ospf", "static"])),
            Ok(("ospf:static".into(), 2))
        );
        assert_eq!(
            use_from_words(&v(&["fib", "ospf"])),
            Ok(("fib:ospf".into(), 2))
        );
        assert_eq!(use_from_words(&[]), Err("at: nothing is not a use".into()));
        assert_eq!(
            use_from_words(&v(&["a", "b", "c"])),
            Err("at: a b is not a use".into())
        );
        assert_eq!(chain("A+B"), v(&["A", "B"]));
        assert_eq!(chain_name(&v(&["A", "B"])), "A+B");
        assert_eq!(set_word("as-path-remove-private"), "as-path remove-private");
        assert_eq!(set_word("med"), "med");
        assert_eq!(family("::/0"), "ipv6");
        assert_eq!(family("0.0.0.0/0"), "ip");
        assert_eq!(as_path_regex("_1_"), "(^|[,{}() ]|$)1(^|[,{}() ]|$)");
    }

    #[test]
    fn exports_and_reach() {
        assert_eq!(
            export_lines("P", "ospf").unwrap()[0],
            " redistribute bgp route-map PO-P-OSPF-BGP"
        );
        let isis = export_lines("P", "isis").unwrap();
        assert_eq!(isis.len(), 20);
        assert_eq!(
            isis[18],
            " redistribute ipv6 ospf6 level-1 route-map PO-P-ISIS-OSPF"
        );
        assert_eq!(export_lines("P", "rip"), Err(PyErrKind::Key("rip".into())));
        let p = fixture();
        assert_eq!(
            reached(&p, &v(&["CALL", "UP-OUT"])),
            v(&["CALL", "UP-OUT", "UP-IN"])
        );
        assert_eq!(
            called_maps(&p, &v(&["CALL"])),
            vec![("UP-IN".to_string(), true)]
        );
        assert_eq!(
            igp_findings(&p, "CALL"),
            v(&["term a: from validation-state, set next-hop is for BGP routes"])
        );
        assert_eq!(
            use_findings(&p, "CALL", "ospf:static").unwrap(),
            v(&[
                "CALL term a: from validation-state, set next-hop is for BGP routes",
                "UP-IN term 1: from as-path is for BGP routes",
                "UP-IN term 2: from neighbor, set local-preference, set large-community, \
                 set extended-community is for BGP routes",
            ])
        );
        let mut q = fixture();
        q.statements[0].1[0].1.protocols = v(&["static"]);
        q.statements[0].1[0].1.sets.push(set("src", &["10.0.0.1"]));
        let why = use_findings(&q, "UP-OUT", "ospf:default").unwrap();
        assert!(why.contains(&"UP-OUT term 10: from protocol has nothing to match on ospf default-information: the daemon chooses the routes it looks at".to_string()), "{why:?}");
        assert!(why.contains(&"UP-OUT term 10: set src is for a fib-policy".to_string()));
        let why = use_findings(&q, "UP-OUT", "bgp:suppress").unwrap();
        assert!(why.contains(&"UP-OUT term 10: set as-path-prepend does nothing on aggregate-address suppress-policy".to_string()), "{why:?}");
    }

    #[test]
    fn filters() {
        assert_eq!(
            filter_entry("10.0.0.0/8", "exact", None),
            Ok(Some("10.0.0.0/8".into()))
        );
        assert_eq!(
            filter_entry("10.0.0.0/8", "orlonger", None),
            Ok(Some("10.0.0.0/8 le 32".into()))
        );
        assert_eq!(filter_entry("192.0.2.1/32", "longer", None), Ok(None));
        assert_eq!(
            filter_entry("2001:db8::/32", "longer", None),
            Ok(Some("2001:db8::/32 ge 33 le 128".into()))
        );
        assert_eq!(
            filter_entry("10.0.0.0/8", "upto", Some(8)),
            Ok(Some("10.0.0.0/8".into()))
        );
        assert_eq!(
            filter_entry("10.0.0.0/8", "upto", None),
            Ok(Some("10.0.0.0/8 le None".into()))
        );
        assert!(filter_entry("10.0.0.1/8", "exact", None).is_err());
        let r = ip_network_p("10.1.0.0/16", true).unwrap();
        assert_eq!(filter_matches(&r, "10.0.0.0/8", "longer", None), Ok(true));
        assert_eq!(filter_matches(&r, "10.0.0.0/8", "exact", None), Ok(false));
        assert_eq!(
            filter_matches(&r, "10.0.0.0/8", "upto", Some(12)),
            Ok(false)
        );
        assert_eq!(filter_matches(&r, "::/0", "orlonger", None), Ok(false));
        assert!(matches!(
            filter_matches(&r, "10.0.0.0/8", "upto", None),
            Err(PyErrKind::Type(_))
        ));
    }

    #[test]
    fn compiles_as_the_python_does() {
        let p = fixture();
        let want = v(&[
            "ip prefix-list PO-UP-OUT-T10-4 seq 5 permit 203.0.113.0/24",
            "ipv6 prefix-list PO-UP-OUT-T10-6 seq 5 permit 2001:db8::/32",
            "ip prefix-list PO-UP-OUT-T20-4 seq 5 permit 198.51.100.0/22 le 24",
            "bgp community-list standard PO-UP-OUT-T30-C seq 5 permit 65000:666",
            "route-map PO-UP-OUT-OUT permit 10",
            " match ip address prefix-list PO-UP-OUT-T10-4",
            " set as-path prepend 65000",
            " set community 65000:100 additive",
            "exit",
            "route-map PO-UP-OUT-OUT permit 11",
            " match ipv6 address prefix-list PO-UP-OUT-T10-6",
            " set as-path prepend 65000",
            " set community 65000:100 additive",
            "exit",
            "route-map PO-UP-OUT-OUT deny 20",
            " match ip address prefix-list PO-UP-OUT-T20-4",
            "exit",
            "route-map PO-UP-OUT-OUT permit 30",
            " match community PO-UP-OUT-T30-C",
            " set comm-list PO-C-NOEXP delete",
            " on-match next",
            "exit",
            "route-map PO-UP-OUT-OUT permit 65535",
            "exit",
        ]);
        assert_eq!(
            compile_policy(&p, "UP-OUT", "export", false, false, None),
            Ok(want)
        );
        let chained = compile_policy(&p, "UP-IN+UP-OUT", "import", false, false, None).unwrap();
        assert!(chained.contains(&" on-match goto 1000".to_string()));
        assert!(chained.contains(&"route-map PO-UP-IN+UP-OUT-IN deny 999".to_string()));
        assert!(chained.contains(&"route-map PO-UP-IN+UP-OUT-IN permit 1011".to_string()));
        let mut asked = vec![];
        let mut hook = |rmap: &str| -> PyResult<Vec<String>> {
            asked.push(rmap.to_string());
            Ok(vec![format!("route-map {rmap} permit 1"), "exit".into()])
        };
        let hooked = compile_policy(&p, "UP-OUT", "import", false, false, Some(&mut hook)).unwrap();
        assert_eq!(hooked[4], "route-map PO-UP-OUT-IN permit 1");
        assert_eq!(asked, v(&["PO-UP-OUT-IN"]));
        let all = compile_all(&p, &[("CALL".into(), "import".into())], None).unwrap();
        assert_eq!(
            all[0],
            "bgp community-list standard PO-C-NOEXP seq 5 permit 65000:666"
        );
        assert_eq!(
            all[1..6],
            v(&[
                "route-map PO-CALL-IN permit 10",
                " call PO-UP-IN-NOT-IN",
                " on-match next",
                "exit",
                "route-map PO-CALL-IN permit 20",
            ])[..]
        );
        assert!(all.contains(&"route-map PO-UP-IN-NOT-IN permit 65534".to_string()));
        assert!(all.contains(&"route-map PO-UP-IN-NOT-IN deny 65535".to_string()));
        assert_eq!(all[all.len() - 2..], DISCARD_ROUTES.map(String::from)[..]);
        let twice = compile_all(
            &p,
            &[
                ("UP-OUT".into(), "import".into()),
                ("UP-OUT".into(), "export".into()),
            ],
            None,
        )
        .unwrap();
        assert_eq!(
            twice
                .iter()
                .filter(|l| l.starts_with("ip prefix-list PO-UP-OUT-T10-4"))
                .count(),
            1
        );
        assert_eq!(
            compiled_maps(&p, &[("CALL".into(), "import".into())]),
            vec![
                ("CALL".into(), "import".into(), false, false),
                ("UP-IN".into(), "import".into(), true, true),
            ]
        );
    }

    #[test]
    fn terms_compile_alone() {
        let p = fixture();
        let t = term(&p, "UP-IN", "2");
        let (lists, clauses) = compile_term(
            &p,
            "UP-IN",
            t,
            2,
            0,
            65535,
            "RM",
            Some("bgp"),
            "import",
            false,
        )
        .unwrap()
        .unwrap();
        assert_eq!(
            lists,
            v(&["ip prefix-list PO-UP-IN-T2-4 seq 5 permit 0.0.0.0/0 le 32"])
        );
        assert_eq!(clauses[0], "route-map RM permit 20");
        assert_eq!(clauses[2], " match peer 10.0.0.2");
        let mut s = Term::new("s");
        s.protocols = v(&["static"]);
        assert_eq!(
            compile_term(&p, "X", &s, 1, 0, 65535, "RM", Some("bgp"), "import", false),
            Ok(None)
        );
        let mut f = Term::new("f");
        f.prefix_lists = v(&["MISSING"]);
        assert_eq!(
            compile_term(&p, "X", &f, 1, 0, 65535, "RM", None, "import", false),
            Ok(None)
        );
        let mut src = Term::new("src");
        src.sets = vec![set("src", &["2001:db8::1"]), set("src", &["10.0.0.1"])];
        assert_eq!(term_families(&src), Ok(v(&["inet", "inet6"])));
        assert_eq!(term_families(t), Ok(v(&["inet"])));
        assert_eq!(
            set_lines(&p, &src, Some("ipv6"), "fib:bgp"),
            Ok(v(&[" set src 2001:db8::1"]))
        );
        let mut nh = Term::new("nh");
        nh.sets = vec![
            set("next-hop", &["discard"]),
            set("next-hop", &["2001:db8::9"]),
            set("metric-type", &["1"]),
            set("med", &["igp"]),
        ];
        assert_eq!(
            set_lines(&p, &nh, None, "ospf:bgp"),
            Ok(v(&[
                " set ip next-hop 192.0.2.1",
                " set ipv6 next-hop global 100::1",
                " set ipv6 next-hop global 2001:db8::9",
                " set metric-type type-1",
                " set metric igp",
            ]))
        );
        assert_eq!(
            set_lines(&p, t, None, "import"),
            Ok(v(&[
                " set local-preference +20",
                " set large-community 65000:1:2 additive",
                " set extcommunity none",
                " set extcommunity rt 65000:100",
                " set extcommunity soo 65000:200",
            ]))
        );
    }

    #[test]
    fn collisions() {
        let mut p = fixture();
        let mut t = Term::new("1");
        t.then = Some("accept".into());
        p.statements
            .push(("UP-IN-SUB".into(), vec![("1".into(), t)]));
        let got = name_collisions(
            &p,
            &[
                ("CALL".into(), "import".into()),
                ("UP-IN-SUB".into(), "x:import".into()),
            ],
        )
        .unwrap();
        assert_eq!(got, vec![]);
        let mut a = Term::new("1");
        a.policies = v(&["UP-OUT"]);
        a.then = Some("accept".into());
        p.statements.push(("Q".into(), vec![("1".into(), a)]));
        let mut b = Term::new("1");
        b.then = Some("accept".into());
        p.statements
            .push(("UP-OUT-SUB".into(), vec![("1".into(), b)]));
        let got = name_collisions(
            &p,
            &[
                ("Q".into(), "import".into()),
                ("UP-OUT-SUB".into(), "import".into()),
            ],
        )
        .unwrap();
        assert_eq!(got.len(), 1);
        assert_eq!(got[0].0, "UP-OUT-SUB");
        assert_eq!(
            got[0].1,
            "policy-statement UP-OUT-SUB: policy-statement UP-OUT as from policy calls it and \
             policy-statement UP-OUT-SUB compile to the same FRR route-map PO-UP-OUT-SUB-IN; \
             FRR keeps one object per name, so rename one of them"
        );
        assert_eq!(
            list_name("bgp community-list standard PO-C-X seq 5 permit 1:1"),
            Ok(("bgp community-list standard".into(), "PO-C-X".into()))
        );
        assert_eq!(list_name("seq a b"), Ok(("seq a".into(), "b".into())));
        assert!(list_name("no s-e-q").is_err());
        assert_eq!(owner_words(&Owner::Shared("x".into())), Ok("x".into()));
        assert_eq!(
            owner_words(&Owner::Map("P".into(), "not".into())),
            Ok("policy-statement P as a reject term's from policy calls it".into())
        );
        assert_eq!(
            owner_words(&Owner::Term("P".into(), "t".into())),
            Ok("policy-statement P term t".into())
        );
        assert!(owner_words(&Owner::Map("P".into(), "zz".into())).is_err());
    }

    #[test]
    fn evaluates() {
        let p = fixture();
        assert_eq!(
            evaluate(&p, "UP-OUT", "198.51.100.0/24", "export"),
            Ok(vec![
                (
                    Some("10".into()),
                    "no match".into(),
                    "the prefix is in none of its lists or filters".into()
                ),
                (Some("20".into()), "reject".into(), "matches".into()),
            ])
        );
        let rows = evaluate(&p, "UP-IN", "10.0.0.0/8", "import").unwrap();
        assert_eq!(rows[0].1, "if the route's as-path match: reject");
        assert_eq!(
            rows[1].1,
            "if the route's neighbor match: next policy (set local-preference +20, set \
             large-community add LC, set extended-community set EC)"
        );
        assert_eq!(
            rows[2],
            (
                None,
                "reject".into(),
                "no term decided: this policy's default-action".into()
            )
        );
        assert!(evaluate(&p, "UP-IN", "nope", "import").is_err());
        assert_eq!(
            evaluate(&p, "NONE", "::/0", "bgp:default").unwrap()[0].1,
            "reject"
        );
    }

    #[test]
    fn clause_owners_and_counters() {
        let p = fixture();
        let c = "UP-IN+UP-OUT";
        assert_eq!(clause_owner(&p, c, &json!(65535)), Ok(Some((None, None))));
        assert_eq!(
            clause_owner(&p, c, &json!(999)),
            Ok(Some((Some("UP-IN".into()), None)))
        );
        assert_eq!(
            clause_owner(&p, c, &json!(1010)),
            Ok(Some((Some("UP-OUT".into()), Some("10".into()))))
        );
        assert_eq!(clause_owner(&p, c, &json!(5000)), Ok(None));
        assert_eq!(
            clause_owner(&p, c, &json!(-1)),
            Ok(Some((Some("UP-OUT".into()), None)))
        );
        assert_eq!(
            clause_owner(&p, "UP-OUT", &json!(65534)),
            Ok(Some((Some("UP-OUT".into()), None)))
        );
        assert_eq!(
            clause_owner(&p, "UP-OUT", &json!(21)),
            Ok(Some((Some("UP-OUT".into()), Some("20".into()))))
        );
        assert_eq!(clause_owner(&p, "UP-OUT", &json!(40)), Ok(None));
        assert!(matches!(
            clause_owner(&p, "UP-OUT", &json!(10.0)),
            Err(PyErrKind::Type(_))
        ));
        assert_eq!(clause_owner(&p, "UP-OUT", &json!(40.0)), Ok(None));
        assert_eq!(clause_owner(&p, c, &json!(u64::MAX)), Ok(None));
        assert_eq!(
            clause_owner(&p, c, &Value::Null),
            Err(PyErrKind::Type(
                "unsupported operand type(s) for divmod(): 'NoneType' and 'int'".into()
            ))
        );
        let maps = json!({"bgpd": {"PO-UP-IN+UP-OUT-IN": {"rules": [
            {"sequenceNumber": 10, "invoked": 2}, {"sequenceNumber": 20, "invoked": 3},
            {"sequenceNumber": 21, "invoked": 1}, {"sequenceNumber": 999, "invoked": 4},
            {"sequenceNumber": 1010, "invoked": 5}, {"sequenceNumber": 65535, "invoked": 6}]}}});
        assert_eq!(
            counters(&p, c, "import", &maps, false, false),
            Ok(Some(vec![
                (Some("UP-IN".into()), Some("1".into()), Some(2)),
                (Some("UP-IN".into()), Some("2".into()), Some(4)),
                (Some("UP-IN".into()), None, Some(4)),
                (Some("UP-OUT".into()), Some("10".into()), Some(5)),
                (Some("UP-OUT".into()), Some("20".into()), None),
                (Some("UP-OUT".into()), Some("30".into()), None),
                (None, None, Some(6)),
            ]))
        );
        assert_eq!(counters(&p, c, "export", &maps, false, false), Ok(None));
        assert!(matches!(
            counters(&p, c, "import", &json!([]), false, false),
            Err(PyErrKind::Attribute(_))
        ));
        assert_eq!(dict_get(&json!({"a": 1}), "a"), Ok(Some(&json!(1))));
        assert!(dict_get(&json!(1), "a").is_err());
        assert_eq!(py_iter(&json!("ab")), Ok(vec![json!("a"), json!("b")]));
        assert_eq!(py_iter(&json!({"k": 1})), Ok(vec![json!("k")]));
        assert!(py_iter(&json!(1)).is_err());
    }

    #[test]
    fn route_matching() {
        assert_eq!(hashable(&[json!("a"), json!(1)]), Ok(()));
        assert!(hashable(&[json!(["a"])]).is_err());
        assert_eq!(
            members_match(
                &[vec![json!("a")], vec![json!("b"), json!("c")]],
                &[json!("c"), json!("b")]
            ),
            Ok(true)
        );
        assert_eq!(members_match(&[vec![]], &[json!("a")]), Ok(false));
        assert_eq!(members_match(&[vec![json!(1)]], &[json!(1.0)]), Ok(true));
        assert_eq!(strs(&v(&["a"])), vec![json!("a")]);
        assert_eq!(join_strs(" ", &json!(["a", "b"])), Ok("a b".into()));
        assert!(join_strs(" ", &json!(["a", 1])).is_err());
        assert_eq!(
            route_prefix(&route(json!({"prefix": "10.0.0.1/8"})))
                .unwrap()
                .to_string(),
            "10.0.0.0/8"
        );
        assert_eq!(
            route_prefix(&route(json!({}))),
            Err(PyErrKind::Key("prefix".into()))
        );
        let p = fixture();
        let r = route(json!({"prefix": "10.0.0.0/8", "as-path": ["65000", "64513"]}));
        assert_eq!(
            term_matches(&p, term(&p, "UP-IN", "1"), &r, Some("bgp")),
            Ok((Some(true), "matches".into()))
        );
        let r = route(json!({"prefix": "10.0.0.0/8", "neighbor": "10.0.0.9"}));
        assert_eq!(
            term_matches(&p, term(&p, "UP-IN", "2"), &r, Some("bgp")),
            Ok((
                Some(false),
                "the route's neighbor is 10.0.0.9, not 10.0.0.2 or 10.0.0.3".into()
            ))
        );
        let r = route(json!({"prefix": "10.0.0.0/8"}));
        assert_eq!(
            term_matches(&p, term(&p, "CALL", "a"), &r, Some("bgp")),
            Ok((None, "the route's validation-state is not known - and with no RPKI cache in sync, FRR's match rpki matches no state".into()))
        );
        assert_eq!(relative(None, "+5"), Ok("its own +5".into()));
        assert_eq!(relative(Some(&json!("100")), "-500"), Ok("0".into()));
        assert_eq!(relative(Some(&json!(100)), "+5"), Ok("105".into()));
        assert_eq!(relative(Some(&json!("100")), "7"), Ok("7".into()));
        assert!(relative(Some(&json!("1")), "").is_err());
        let mut said = vec![];
        let got = apply_sets(
            &p,
            term(&p, "UP-IN", "2"),
            &route(json!({"prefix": "10.0.0.0/8", "local-preference": "100"})),
            "import",
            &mut said,
        )
        .unwrap();
        assert_eq!(got["local-preference"], json!("120"));
        assert_eq!(
            got["extended-community"],
            json!(["rt:65000:100", "soo:65000:200"])
        );
        let mut rp = Term::new("rp");
        rp.sets = vec![
            set("as-path-remove-private", &[]),
            set("as-path-prepend", &["1"]),
            set("src", &["1.1.1.1"]),
        ];
        let got = apply_sets(
            &p,
            &rp,
            &route(json!({"prefix": "::/0", "as-path": ["64512", "65000"]})),
            "ospf:bgp",
            &mut said,
        )
        .unwrap();
        assert_eq!(got["as-path"], json!(["64512", "65000"]));
        assert_eq!(said.len(), 3);
    }

    #[test]
    fn simulates() {
        let p = fixture();
        let r = route(
            json!({"prefix": "10.0.0.0/8", "neighbor": "10.0.0.2", "validation-state": "invalid",
            "community": [], "large-community": [], "extended-community": ["rt:1:1"], "as-path": ["65000"],
            "local-preference": "100"}),
        );
        let s = simulate(&p, "CALL", &r, "import", 0).unwrap();
        assert_eq!(s.verdict, "reject");
        assert_eq!(s.by, (Some("CALL".into()), Some("r".into())));
        assert_eq!(s.steps.len(), 4);
        assert_eq!(
            s.steps[3].3,
            "from policy UP-IN accepted the route: then reject"
        );
        assert_eq!(
            s.steps[2].3,
            "called by CALL term r: no term decided: the default of the use, accept"
        );
        assert_eq!(s.route["local-preference"], json!("120"));
        assert_eq!(
            s.route["extended-community"],
            json!(["rt:65000:100", "soo:65000:200"])
        );
        let mut out = Simulation {
            steps: vec![],
            assumed: vec![],
            said: vec![],
            route: route(json!({"prefix": "203.0.113.0/24"})),
            verdict: String::new(),
            by: (None, None),
        };
        let got = walk(&p, "UP-OUT", &mut out, "export", Some("bgp"), 0).unwrap();
        assert_eq!(
            got,
            Some(("accept".into(), (Some("UP-OUT".into()), Some("10".into()))))
        );
        assert_eq!(out.route["community"], json!(["65000:100"]));
        assert_eq!(out.route["as-path"], json!(["65000"]));
    }

    #[test]
    fn routes_from_words() {
        assert_eq!(
            route_value("community", "1:1,,2:2"),
            Ok(json!(["1:1", "2:2"]))
        );
        assert!(route_value("community", "1:99999").is_err());
        assert_eq!(route_value("as-path", "1,2"), Ok(json!(["1", "2"])));
        assert_eq!(
            route_value("neighbor", "fe80::1%eth0"),
            Ok(json!("fe80::1%eth0"))
        );
        assert_eq!(
            route_value("next-hop", "x"),
            Err("next-hop: 'x' is not an address".into())
        );
        assert_eq!(route_value("origin", "igp"), Ok(json!("igp")));
        assert!(route_value("validation-state", "x").is_err());
        assert!(route_value("source-vrf", "-x").is_err());
        assert_eq!(
            route_value("tag", "4294967296"),
            Err("tag <0-4294967295>".into())
        );
        let (r, u) =
            route_from_words("10.1.2.3/16", &v(&["med", "5", "at", "ospf", "static"])).unwrap();
        assert_eq!(u, "ospf:static");
        assert_eq!(
            serde_json::to_string(&r).unwrap(),
            r#"{"prefix":"10.1.0.0/16","community":[],"large-community":[],"extended-community":[],"as-path":[],"metric":"5"}"#
        );
        assert_eq!(route_from_words("x", &[]), Err("not a prefix: x".into()));
        assert_eq!(
            route_from_words("::/0", &v(&["tag"])),
            Err("tag: a value after it".into())
        );
        assert_eq!(
            route_from_words("::/0", &v(&["at", "zz"])),
            Err("at: zz is not a use".into())
        );
        assert_eq!(
            describe_route(&r),
            Ok(v(&[
                "prefix 10.1.0.0/16",
                "community (none)",
                "large-community (none)",
                "extended-community (none)",
                "as-path (none)",
                "metric 5"
            ]))
        );
        assert_eq!(
            describe_route(&route(json!({"tag": [1, "a"], "src": 5}))),
            Ok(v(&["tag [1, 'a']", "src 5"]))
        );
    }

    #[test]
    fn what_a_use_changes() {
        let p = fixture();
        assert_eq!(
            set_keys(&p, "CALL"),
            v(&[
                "extended-community",
                "large-community",
                "local-preference",
                "next-hop"
            ])
        );
        assert_eq!(added_members(&p, "UP-OUT", "community"), Ok(None));
        assert_eq!(
            added_members(&p, "UP-IN", "large-community"),
            Ok(Some(v(&["65000:1:2"])))
        );
        assert_eq!(added_members(&p, "UP-IN", "community"), Ok(None));
    }
}
