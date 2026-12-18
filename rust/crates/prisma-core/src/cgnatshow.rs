//! The CGNAT's `show` screens as fields (#558): what `show cgnat translation`,
//! `top`, `drops`, `blocks`, `identity`, `history verify`, `alg` and `forward`
//! print, read back into the fields OperationalService's typed rpcs answer
//! with. Port of src/prismash/cgnatshow.py, whose documentation is the design.
//!
//! The patterns are the original's, compiled through pyval::py_re.

use crate::pyval::{py_re, splitlines, strip};
use regex::{Captures, Regex};
use serde_json::{json, Map, Value};
use std::sync::LazyLock as Lazy;

/// A pool's name as the dataplane prints it: one word.
pub const POOL: &str = r"[^\s,]+";

macro_rules! re {
    ($name:ident, $pat:expr) => {
        static $name: Lazy<Regex> = Lazy::new(|| py_re(&$pat, false));
    };
    ($name:ident, $pat:expr, M) => {
        static $name: Lazy<Regex> = Lazy::new(|| py_re(&$pat, true));
    };
}

re!(REFUSAL, r"^(show bpa [a-z ]+: \S.*|unknown input\b.*)$");

/// The dataplane's refusal, when the screen is one; "" otherwise.
pub fn screen_error(text: &str) -> String {
    let first = splitlines(text)
        .into_iter()
        .find(|l| !strip(l).is_empty())
        .unwrap_or("");
    let s = strip(first);
    if REFUSAL.is_match(s) {
        s.to_string()
    } else {
        String::new()
    }
}

pub const SOURCE_FORMULA: &str = "formula";
pub const SOURCE_RESERVE: &str = "reserve";
pub const SOURCE_BPA: &str = "bpa";
pub const SOURCE_OUTSIDE: &str = "outside_range";

fn n(c: &Captures, i: usize) -> i64 {
    // `\d+` matched it, which in Python's re takes any Unicode decimal digit,
    // and int() reads them all. A run past i64 stops the call rather than
    // answering a number Python would not: #693 is the int of any size.
    crate::pyval::int_decimal(&c[i]).unwrap_or_else(|| {
        panic!(
            "an integer past 64 bits is not ported yet (#693): {}",
            &c[i]
        )
    })
}

re!(
    XLT_OUTSIDE,
    format!(r"^(\S+):(\d+) belongs to pool ({POOL}) but to no block"),
    M
);
re!(XLT_HEAD, r"^(\S+):(\d+)  ->  (.+?)\s*$", M);
re!(
    XLT_POOL,
    format!(
        r"^  pool ({POOL}), (reserve block|block) (\d+), (DETERMINISTIC NAT64|DETERMINISTIC RESERVE|DETERMINISTIC|BPA|DYNAMIC)"
    ),
    M
);

/// `show bpa translation <public> <port>`.
pub fn parse_translation(text: &str) -> Value {
    let mut out = json!({"public_address": "", "port": 0, "subscriber": "", "pool": "",
                         "block": 0, "source": "", "nat64": false, "now_only": false});
    if let Some(m) = XLT_OUTSIDE.captures(text) {
        out["public_address"] = m[1].into();
        out["port"] = n(&m, 2).into();
        out["pool"] = m[3].into();
        out["source"] = SOURCE_OUTSIDE.into();
        return out;
    }
    let Some(m) = XLT_HEAD.captures(text) else {
        return out;
    };
    out["public_address"] = m[1].into();
    out["port"] = n(&m, 2).into();
    let who = m[3].to_string();
    out["subscriber"] = (if who.starts_with("nobody") { "" } else { &who }).into();
    if let Some(m) = XLT_POOL.captures(text) {
        out["pool"] = m[1].into();
        out["block"] = n(&m, 3).into();
        let kind = &m[4];
        let source = match kind {
            "DETERMINISTIC NAT64" | "DETERMINISTIC" => SOURCE_FORMULA,
            "DETERMINISTIC RESERVE" => SOURCE_RESERVE,
            _ => SOURCE_BPA,
        };
        out["source"] = source.into();
        out["nat64"] = (kind == "DETERMINISTIC NAT64" || who.contains(':')).into();
        out["now_only"] = (source != SOURCE_FORMULA).into();
    }
    out
}

re!(
    TOP_ROW,
    r"^(\S+)\s+(\S+)\s+(\d+)/(\d+)\s+(\d+)%\s+(\d+)\s+(\d+)\s*$"
);
re!(TOP_HOLDING, r"^(\d+) subscriber\(s\) holding blocks", M);

/// `show bpa top [<n>]`: the rows, most nearly full first, and the count.
pub fn parse_top(text: &str) -> Value {
    let rows: Vec<Value> = splitlines(text)
        .into_iter()
        .filter_map(|l| TOP_ROW.captures(l))
        .map(|m| {
            json!({
        "subscriber": &m[1], "pool": &m[2], "ports_used": n(&m, 3), "ports_total": n(&m, 4),
        "percent_full": n(&m, 5), "blocks": n(&m, 6), "refusals": n(&m, 7)})
        })
        .collect();
    let holding = TOP_HOLDING.captures(text).map(|m| n(&m, 1)).unwrap_or(0);
    json!({"rows": rows, "holding": holding})
}

/// The dataplane's node names, as the screen heads them, and the API's.
pub const DROP_NODES: &[(&str, &str)] = &[("bpa-in2out", "in2out"), ("bpa-out2in", "out2in")];
re!(DROP_COUNTER, r"^\s+(\d+)  (\S.*?)\s*$");

/// `show bpa drops`: per node, each counter that is not zero.
pub fn parse_drops(text: &str) -> Value {
    let mut nodes: Vec<Map<String, Value>> = Vec::new();
    let mut dropped = false;
    for line in splitlines(text) {
        let s = strip(line);
        if let Some((_, api)) = DROP_NODES.iter().find(|(k, _)| *k == s) {
            if !line.starts_with(' ') {
                let mut node = Map::new();
                node.insert("node".into(), (*api).into());
                node.insert("counters".into(), json!([]));
                nodes.push(node);
                dropped = false;
                continue;
            }
        }
        let Some(node) = nodes.last_mut() else {
            continue;
        };
        if s == "packets that did not get through" {
            dropped = true;
        } else if s == "everything else it counted" {
            dropped = false;
        } else if let Some(m) = DROP_COUNTER.captures(line) {
            node["counters"]
                .as_array_mut()
                .unwrap()
                .push(json!({"reason": &m[2], "count": n(&m, 1), "dropped": dropped}));
        }
    }
    json!({"nodes": nodes})
}

re!(
    THREAD,
    r"^  thread (\d+): (\d+)/(\d+) blocks in use, (\d+) allocations \((\d+) extensions\), (\d+) releases, (\d+) refusals, (\d+) pinned"
);
re!(
    TOTAL,
    r"^  total: (\d+)/(\d+) in use, (\d+) allocations \((\d+) extensions\), (\d+) releases, (\d+) refusals, (\d+) pinned"
);
re!(BLK_POOL, format!(r"^pool ({POOL}) \(hold-down (\d+)s\)$"));
re!(
    BLK_RESERVE,
    format!(
        r"^pool ({POOL}) \(deterministic reserve, (\d+) block\(s\) per public address, (\d+) in all, hold-down (\d+)s\)$"
    )
);
re!(BLK_LENT, r"^\s+(\d+) lent to another thread");
re!(
    BLK_STRIDE,
    r"^  stride (\d+): (\d+) extensions placed where it says, (\d+) fell back"
);
re!(
    BLK_PAIRED,
    r"^  RFC 4787 REQ-2 paired: (\d+) of (\d+) extension"
);
re!(BLK_EXHAUSTED, r"^  reserve exhausted (\d+) time");

/// The seven counters a thread row and a total row share, from group `first`.
fn counts(m: &Captures, first: usize) -> Map<String, Value> {
    let keys = [
        "in_use",
        "blocks",
        "allocations",
        "extensions",
        "releases",
        "refusals",
        "pinned",
    ];
    keys.iter()
        .enumerate()
        .map(|(i, k)| (k.to_string(), n(m, first + i).into()))
        .collect()
}

fn blocks_pool(name: &str, reserve: bool, hold: i64, per: i64, all: i64) -> Map<String, Value> {
    let v = json!({"pool": name, "reserve": reserve, "holddown_seconds": hold,
        "reserve_per_address": per, "reserve_blocks": all, "threads": [],
        "total": null, "stride": 0, "stride_placed": 0, "stride_fell_back": 0,
        "paired": 0, "paired_of": 0, "paired_shown": false, "reserve_exhausted": 0});
    let Value::Object(m) = v else { unreachable!() };
    m
}

/// `show bpa blocks`: every pool that allocates blocks, per worker and in total.
pub fn parse_blocks(text: &str) -> Value {
    let mut pools: Vec<Map<String, Value>> = Vec::new();
    let mut thread_open = false;
    for line in splitlines(text) {
        if let Some(m) = BLK_POOL.captures(line) {
            pools.push(blocks_pool(&m[1], false, n(&m, 2), 0, 0));
            continue;
        }
        if let Some(m) = BLK_RESERVE.captures(line) {
            pools.push(blocks_pool(&m[1], true, n(&m, 4), n(&m, 2), n(&m, 3)));
            continue;
        }
        let Some(p) = pools.last_mut() else { continue };
        if let Some(m) = THREAD.captures(line) {
            let mut t = counts(&m, 2);
            t.insert("thread".into(), n(&m, 1).into());
            t.insert("lent".into(), 0.into());
            p["threads"].as_array_mut().unwrap().push(Value::Object(t));
            thread_open = true;
            continue;
        }
        if let Some(m) = BLK_LENT.captures(line) {
            if thread_open {
                // the thread row last read, which may sit in an earlier pool
                let last = pools
                    .iter_mut()
                    .rev()
                    .find_map(|p| p["threads"].as_array_mut().and_then(|t| t.last_mut()));
                if let Some(t) = last {
                    t["lent"] = n(&m, 1).into();
                }
                continue;
            }
        }
        let p = pools.last_mut().unwrap();
        if let Some(m) = TOTAL.captures(line) {
            p.insert("total".into(), Value::Object(counts(&m, 1)));
        } else if let Some(m) = BLK_STRIDE.captures(line) {
            p.insert("stride".into(), n(&m, 1).into());
            p.insert("stride_placed".into(), n(&m, 2).into());
            p.insert("stride_fell_back".into(), n(&m, 3).into());
        } else if let Some(m) = BLK_PAIRED.captures(line) {
            p.insert("paired".into(), n(&m, 1).into());
            p.insert("paired_of".into(), n(&m, 2).into());
            p.insert("paired_shown".into(), true.into());
        } else if let Some(m) = BLK_EXHAUSTED.captures(line) {
            p.insert("reserve_exhausted".into(), n(&m, 1).into());
        }
    }
    json!({"pools": pools})
}

re!(
    ID_TABLE,
    r"^identity table: (\d+) entry\(s\), read (.+?)\s*$",
    M
);
re!(ID_RADIUS, r"^radius accounting: listening on port (\d+)", M);
re!(
    ID_PACKETS,
    r"^  packets    (\d+) received, (\d+) applied, (\d+) answered",
    M
);
re!(
    ID_REFUSED,
    r"^  refused    (\d+) bad authenticator, (\d+) malformed",
    M
);
re!(
    ID_NAMES,
    r"^  (\d+) name\(s\) were longer than (\d+) characters",
    M
);

/// `show bpa identity`: counts and when the table was read; never an entry.
pub fn parse_identity(text: &str) -> Value {
    let mut out = json!({"loaded": false, "entries": 0, "read_at": "", "radius": false,
        "radius_port": 0, "received": 0, "applied": 0, "answered": 0,
        "bad_authenticator": 0, "malformed": 0, "truncated_names": 0, "name_limit": 0});
    if let Some(m) = ID_TABLE.captures(text) {
        out["loaded"] = true.into();
        out["entries"] = n(&m, 1).into();
        out["read_at"] = m[2].into();
    }
    if let Some(m) = ID_RADIUS.captures(text) {
        out["radius"] = true.into();
        out["radius_port"] = n(&m, 1).into();
    }
    if let Some(m) = ID_PACKETS.captures(text) {
        out["received"] = n(&m, 1).into();
        out["applied"] = n(&m, 2).into();
        out["answered"] = n(&m, 3).into();
    }
    if let Some(m) = ID_REFUSED.captures(text) {
        out["bad_authenticator"] = n(&m, 1).into();
        out["malformed"] = n(&m, 2).into();
    }
    if let Some(m) = ID_NAMES.captures(text) {
        out["truncated_names"] = n(&m, 1).into();
        out["name_limit"] = n(&m, 2).into();
    }
    out
}

/// HistoryVerdict's names, by what the screen says.
pub const VERDICTS: &[&str] = &[
    "intact",
    "no_trail",
    "no_chained_entries",
    "altered",
    "removed",
    "truncated_mid_entry",
    "truncated_end",
];

re!(HV_PATH, r"^configuration trail: (.+?)\s*$", M);
re!(HV_NOTRAIL, r"^no trail at (.+?)\s*$", M);
re!(
    HV_UNCHAINED,
    r"^  (\d+) entr(?:y|ies) carr(?:ies|y) no digest",
    M
);
re!(HV_INCOMPLETE, r"^  INCOMPLETE: (\d+) entr", M);
re!(
    HV_CHECKED,
    r"^  (\d+) entr(?:y|ies) checked, chain intact",
    M
);
re!(HV_HEAD, r"^  head  seq (\d+) sha256 ([0-9a-f]+)", M);
re!(
    HV_NOCHAIN,
    r"^  no chained entries: nothing here is covered",
    M
);
re!(
    HV_TRUNC_END,
    r"^  TRUNCATED: the file ends at entry (\d+) and this dataplane wrote up to (\d+) - (\d+) entr",
    M
);
re!(
    HV_TRUNC_MID,
    r"^  TRUNCATED: the file ends mid-entry\n    (.*)$",
    M
);
re!(
    HV_REMOVED,
    r"^  BROKEN before entry (\d+)\n    the sequence jumps from (\d+) to (\d+): (\d+) entr",
    M
);
re!(HV_ALTERED, r"^  BROKEN at entry (\d+)\n    (.*)$", M);

/// `show bpa pool history verify`: the trail's path, the verdict, and the
/// entry or the numbers the verdict names.
pub fn parse_history_verify(text: &str) -> Value {
    let mut out = json!({"path": "", "verdict": "", "checked": 0, "unchained": 0,
        "unwritten": 0, "entry": 0, "entry_text": "", "removed": 0,
        "head_seq": 0, "head_sha256": "", "file_ends_at": 0, "dataplane_wrote_to": 0});
    if let Some(m) = HV_PATH.captures(text) {
        out["path"] = m[1].into();
    }
    if let Some(m) = HV_NOTRAIL.captures(text) {
        if out["path"] == "" {
            out["path"] = m[1].into();
        }
        out["verdict"] = "no_trail".into();
        return out;
    }
    if let Some(m) = HV_UNCHAINED.captures(text) {
        out["unchained"] = n(&m, 1).into();
    }
    if let Some(m) = HV_INCOMPLETE.captures(text) {
        out["unwritten"] = n(&m, 1).into();
    }
    if let Some(m) = HV_CHECKED.captures(text) {
        out["checked"] = n(&m, 1).into();
        out["verdict"] = "intact".into();
    }
    if let Some(m) = HV_HEAD.captures(text) {
        out["head_seq"] = n(&m, 1).into();
        out["head_sha256"] = m[2].into();
    }
    if HV_NOCHAIN.is_match(text) {
        out["verdict"] = "no_chained_entries".into();
    }
    if let Some(m) = HV_TRUNC_END.captures(text) {
        out["verdict"] = "truncated_end".into();
        out["file_ends_at"] = n(&m, 1).into();
        out["dataplane_wrote_to"] = n(&m, 2).into();
        out["removed"] = n(&m, 3).into();
    }
    if let Some(m) = HV_TRUNC_MID.captures(text) {
        out["verdict"] = "truncated_mid_entry".into();
        out["entry_text"] = m[1].into();
    }
    if let Some(m) = HV_REMOVED.captures(text) {
        out["verdict"] = "removed".into();
        out["entry"] = n(&m, 1).into();
        out["removed"] = n(&m, 4).into();
    }
    if let Some(m) = HV_ALTERED.captures(text) {
        out["verdict"] = "altered".into();
        out["entry"] = n(&m, 1).into();
        out["entry_text"] = m[2].into();
    }
    out
}

re!(ALG_ROW, r"^  (\S+)\s+(on|off)\s+(.*?)\s*$");

/// `show bpa alg`: each pool with each ALG on or off, as the dataplane has it.
pub fn parse_alg(text: &str) -> Value {
    let mut pools: Vec<Value> = Vec::new();
    for line in splitlines(text) {
        if strip(line).is_empty() {
            continue;
        }
        if !line.starts_with(' ') {
            if strip(line) == "no pools configured" {
                break;
            }
            pools.push(json!({"pool": strip(line), "algs": []}));
            continue;
        }
        if let (Some(m), Some(p)) = (ALG_ROW.captures(line), pools.last_mut()) {
            p["algs"]
                .as_array_mut()
                .unwrap()
                .push(json!({"alg": &m[1], "on": &m[2] == "on", "description": &m[3]}));
        }
    }
    json!({"pools": pools})
}

re!(FWD_POOL, format!(r"^pool ({POOL})\s*$"));
re!(FORWARD, r"^  (\S+) (\S+):(\d+) -> (\S+):(\d+)\s*$");

/// `show bpa forward [<pool>]`: every port forward the dataplane holds.
pub fn parse_forward(text: &str) -> Value {
    let mut out = Vec::new();
    let mut pool = String::new();
    for line in splitlines(text) {
        if let Some(m) = FWD_POOL.captures(line) {
            pool = m[1].to_string();
            continue;
        }
        if let Some(m) = FORWARD.captures(line) {
            if !pool.is_empty() {
                out.push(
                    json!({"pool": pool, "protocol": &m[1], "public_address": &m[2],
                    "public_port": n(&m, 3), "private_address": &m[4], "private_port": n(&m, 5)}),
                );
            }
        }
    }
    json!({"forwards": out})
}
