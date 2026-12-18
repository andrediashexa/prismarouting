//! `show interface drops` (#656): why each interface's own drop counter is
//! what it is. Port of src/prismash/dropshow.py; the module documentation
//! there is the design, and holds here unchanged.

use crate::pyval::{splitlines, strip};
use crate::system::is_number;
use regex::Regex;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::sync::LazyLock as Lazy;

/// One reason this screen can name: (node, reason's first words, scope, what
/// it is, verdict). See DROP_REASONS in dropshow.py for each row's reasons.
pub type DropReason = (
    &'static str,
    &'static str,
    &'static str,
    &'static str,
    &'static str,
);

pub const DROP_REASONS: &[DropReason] = &[
    (
        "bpa-out2in",
        "block not allocated to any subscriber",
        "out2in",
        "aimed at a block nobody holds",
        "expected",
    ),
    (
        "bpa-out2in",
        "port outside every block",
        "out2in",
        "aimed at a port in no block",
        "expected",
    ),
    (
        "bpa-out2in",
        "no session for destination",
        "out2in",
        "a reply with no session",
        "expected",
    ),
    (
        "bpa-out2in",
        "unsupported protocol",
        "out2in",
        "a protocol the CGNAT does not translate",
        "expected",
    ),
    (
        "bpa-out2in",
        "GRE that is not the enhanced GRE",
        "out2in",
        "GRE that is not PPTP's",
        "expected",
    ),
    (
        "bpa-out2in",
        "truncated packet",
        "out2in",
        "malformed: cut short",
        "look",
    ),
    (
        "bpa-out2in-handoff",
        "packets dropped by congestion",
        "box",
        "a worker's queue was full",
        "look",
    ),
    (
        "bpa-in2out",
        "truncated packet",
        "in2out",
        "malformed: cut short",
        "look",
    ),
    (
        "bpa-in2out-handoff",
        "packets dropped by congestion",
        "box",
        "a worker's queue was full",
        "look",
    ),
    (
        "mpls-input",
        "MPLS not enabled",
        "link",
        "labelled MPLS, which this box does not route",
        "look",
    ),
    (
        "lldp-input",
        "lldp packets received on disabled",
        "link",
        "LLDP, which is off on this port",
        "expected",
    ),
    (
        "llc-input",
        "unknown llc ssap/dsap",
        "link",
        "link-layer frames nothing here speaks",
        "expected",
    ),
    (
        "*-tx",
        "Tx packet drops (dpdk tx failure)",
        "tx",
        "the card would not take it at transmit",
        "look",
    ),
    (
        "ip4-input",
        "ip4 ttl <= 1",
        "box",
        "TTL ran out",
        "expected",
    ),
];

/// Width of the label column.
pub const LABEL: usize = 48;

/// Interfaces that are not a port on the machine.
pub const VIRTUAL: &[&str] = &[
    "tap", "local", "loop", "gre", "ipip", "wg", "ipsec", "vxlan",
];

/// A VLAN sub-interface, by its name: `ens16.3002` is one, `ens16` is not.
pub fn is_sub_interface(name: &str) -> bool {
    name.contains('.')
}

/// A port on the machine: not a sub-interface, not one of VIRTUAL.
pub fn is_physical(name: &str) -> bool {
    !is_sub_interface(name) && !VIRTUAL.iter().any(|v| name.starts_with(v))
}

static COLS: Lazy<Regex> = Lazy::new(|| Regex::new(r"[\s\x1c-\x1f]{2,}").unwrap());

/// `show errors` summed across worker threads: {(node, reason): count}.
pub fn sum_errors(text: &str) -> BTreeMap<(String, String), i64> {
    let mut total = BTreeMap::new();
    for line in splitlines(text) {
        let cols: Vec<&str> = COLS.split(strip(line)).collect();
        if cols.len() < 3 || !is_number(cols[0]) {
            continue;
        }
        let Ok(n) = cols[0].parse::<i64>() else {
            continue;
        };
        *total
            .entry((cols[1].to_string(), cols[2].to_string()))
            .or_insert(0) += n;
    }
    total
}

/// The DROP_REASONS row a counter is, or None when it is not one this screen names.
pub fn classify(node: &str, reason: &str) -> Option<&'static DropReason> {
    DROP_REASONS.iter().find(|row| {
        let (n, r) = (row.0, row.1);
        let node_ok = match n.strip_prefix('*') {
            Some(suffix) => node.ends_with(suffix),
            None => n == node,
        };
        node_ok && (reason.starts_with(r) || r.starts_with(reason))
    })
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
#[serde(default)]
pub struct Reason {
    pub count: i64,
    pub label: String,
    pub verdict: String,
    pub node: String,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
#[serde(default)]
pub struct Interface {
    pub name: String,
    pub received: i64,
    pub drops: i64,
    pub own: i64,
    pub reasons: Vec<Reason>,
    pub explained: i64,
    pub unexplained: i64,
    pub over: i64,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
#[serde(default)]
pub struct Reconciled {
    pub interfaces: Vec<Interface>,
    pub elsewhere: Vec<Reason>,
}

pub type Counters = BTreeMap<String, BTreeMap<String, i64>>;

/// Each interface's drop counter against the reasons that account for it.
/// `direction` is {name: "in2out" | "out2in"}, in the caller's order.
pub fn reconcile(
    counters: &Counters,
    direction: &[(String, String)],
    errors: &BTreeMap<(String, String), i64>,
) -> Reconciled {
    let get = |n: &str, k: &str| counters.get(n).and_then(|c| c.get(k)).copied().unwrap_or(0);
    let names: Vec<&String> = counters.keys().filter(|n| get(n, "drops") > 0).collect();
    let mut carry: BTreeMap<&str, Vec<&str>> = BTreeMap::new();
    for (name, way) in direction {
        carry.entry(way.as_str()).or_default().push(name.as_str());
    }
    let physical: Vec<&String> = names.iter().copied().filter(|n| is_physical(n)).collect();
    let mut by: BTreeMap<&str, Vec<Reason>> =
        names.iter().map(|n| (n.as_str(), Vec::new())).collect();
    let mut elsewhere = Vec::new();
    for ((node, reason), &count) in errors {
        let Some(row) = classify(node, reason) else {
            continue;
        };
        let entry = Reason {
            count,
            label: row.3.into(),
            verdict: row.4.into(),
            node: node.clone(),
        };
        let owner: Option<String> = match row.2 {
            "in2out" | "out2in" => match carry.get(row.2) {
                Some(v) if v.len() == 1 => Some(v[0].to_string()),
                _ => None,
            },
            "link" if physical.len() == 1 => Some(physical[0].clone()),
            "tx" => node.strip_suffix("-tx").map(str::to_string),
            _ => None,
        };
        match owner.as_deref().and_then(|o| by.get_mut(o)) {
            Some(list) => list.push(entry),
            None => elsewhere.push(entry),
        }
    }
    let mut out = Vec::new();
    for name in &names {
        let kids: i64 = if is_sub_interface(name) {
            0
        } else {
            let prefix = format!("{name}.");
            names
                .iter()
                .filter(|k| k.starts_with(&prefix))
                .map(|k| get(k, "drops"))
                .sum()
        };
        let drops = get(name, "drops");
        let own = (drops - kids).max(0);
        let mut reasons = by.remove(name.as_str()).unwrap_or_default();
        reasons.sort_by_key(|r| -r.count);
        let explained: i64 = reasons.iter().map(|r| r.count).sum();
        out.push(Interface {
            name: (*name).clone(),
            received: get(name, "rx packets"),
            drops,
            own,
            reasons,
            explained,
            unexplained: (own - explained).max(0),
            over: (explained - own).max(0),
        });
    }
    Reconciled {
        interfaces: out,
        elsewhere,
    }
}

/// `part` of `whole` as a one-decimal percentage; "-" for nothing received.
pub fn percent(part: i64, whole: i64) -> String {
    if whole <= 0 {
        return "-".into();
    }
    format!("{:.1}%", 100.0 * part as f64 / whole as f64)
}

fn reason_line(r: &Reason) -> String {
    let label: String = r.label.chars().take(LABEL).collect();
    format!("      {:>10}  {:<LABEL$}  {}", r.count, label, r.verdict)
}

/// The screen's lines; every row fits a 79-column console at its widest value.
pub fn render(result: &Reconciled) -> Vec<String> {
    if result.interfaces.is_empty() {
        return vec!["  no interface has dropped a packet".into()];
    }
    let mut lines = Vec::new();
    for i in &result.interfaces {
        lines.push(format!("  {}", i.name));
        lines.push(format!(
            "      dropped {} of {} received ({})",
            i.drops,
            i.received,
            percent(i.drops, i.received)
        ));
        if i.own != i.drops {
            lines.push(format!(
                "      {} of them are this port's own; the rest its sub-interfaces'",
                i.own
            ));
        }
        lines.extend(i.reasons.iter().map(reason_line));
        if i.over != 0 {
            lines.push(format!(
                "      the reasons above add up to {} more than the port dropped",
                i.over
            ));
        }
        lines.push(format!(
            "      {:>10}  not explained by any counter read",
            i.unexplained
        ));
        lines.push(String::new());
    }
    if !result.elsewhere.is_empty() {
        lines.push("  not tied to one interface".into());
        let mut e = result.elsewhere.clone();
        e.sort_by_key(|r| -r.count);
        lines.extend(e.iter().map(reason_line));
        lines.push(String::new());
    }
    lines.push("  expected: what a box in service counts. look: when this grows, find who".into());
    lines.push("  sends it. A number under 'not explained' is a drop no counter named.".into());
    lines
}
