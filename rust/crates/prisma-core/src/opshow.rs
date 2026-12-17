//! The rest of the VTY's screens as fields (#558, phase 7): `show ospf
//! interface`, `show isis interface`, `show hardware`, `show logging`, the
//! three probes, and BFD (#559). Port of src/prismash/opshow.py.
//!
//! The *_fields functions take the dict the Shell drew the screen from, as a
//! JSON value, and keep the original's leniency: none of them raises on a
//! value it does not recognise, a field stays at its zero value.

use crate::pyval::{
    self, bool_get, int_value, list_or_empty, str_get, str_key, str_or_empty, strip, PyResult,
};
use regex::Regex;
use serde_json::{json, Map, Value};
use std::sync::LazyLock as Lazy;

/// `v` as an int, `unknown` for "-", None or anything that is not one.
pub fn int_or(v: Option<&Value>, unknown: i64) -> i64 {
    v.and_then(int_value).unwrap_or(unknown)
}

fn count(v: Option<&Value>) -> i64 {
    int_or(v, 0).max(0)
}

/// OspfInterfaces's fields from Shell.ospf_interface_facts().
pub fn ospf_fields(facts: &Value) -> PyResult<Value> {
    let mut rows = Vec::new();
    for r in list_or_empty(facts, "interfaces") {
        let there = r.get("dataplane_mtu");
        rows.push(json!({
            "name": str_key(r, "name")?, "area": str_get(r, "area", "-"),
            "state": str_get(r, "state", ""), "passive": bool_get(r, "passive"),
            "cost": int_or(r.get("cost"), -1),
            "adjacent": count(r.get("adjacent")),
            "neighbors": count(r.get("neighbors")),
            "ospf_mtu": count(r.get("mtu")),
            "dataplane": str_or_empty(r, "dataplane"),
            "dataplane_mtu": count(there),
            "dataplane_mtu_known": !matches!(there, None | Some(Value::Null)),
            "mtu_stall": bool_get(r, "stall"),
        }));
    }
    Ok(json!({"answered": bool_get(facts, "answered"), "interfaces": rows}))
}

/// IsisInterfaces's fields from Shell.isis_interface_facts().
pub fn isis_fields(facts: &Value) -> PyResult<Value> {
    let mut rows = Vec::new();
    for r in list_or_empty(facts, "circuits") {
        rows.push(json!({
            "name": str_key(r, "name")?, "area": str_get(r, "area", ""),
            "circuit_id": str_get(r, "circuit_id", "-"),
            "state": str_get(r, "state", ""), "passive": bool_get(r, "passive"),
            "level": str_get(r, "level", ""), "metric": int_or(r.get("metric"), -1),
            "active_neighbors": count(r.get("active_neighbors")),
            "silent": bool_get(r, "silent"),
        }));
    }
    let punting = facts.get("punting").filter(|v| !v.is_null());
    Ok(
        json!({"answered": bool_get(facts, "answered"), "circuits": rows,
              "punt_known": punting.is_some(),
              "punting": punting.map(pyval::truthy).unwrap_or(false),
              "osi_drops": count(facts.get("drops"))}),
    )
}

/// Hardware's fields from Shell.hardware_facts().
pub fn hardware_fields(facts: &Value) -> PyResult<Value> {
    let mgmt = str_or_empty(facts, "mgmt");
    let mut nics = Vec::new();
    for n in list_or_empty(facts, "nics") {
        let name = str_key(n, "name")?;
        let is_mgmt = !mgmt.is_empty() && n.get("name") == Some(&Value::String(mgmt.clone()));
        nics.push(json!({
            "name": name, "pci": str_or_empty(n, "pci"), "driver": str_or_empty(n, "driver"),
            "dpdk_driver": bool_get(n, "dpdk"), "link": str_or_empty(n, "state"),
            "speed_mbps": count(n.get("speed")), "mac": str_or_empty(n, "mac"),
            "default_route": is_mgmt,
        }));
    }
    let held = facts.get("held").filter(|v| !v.is_null());
    let holds: Vec<String> = match held {
        Some(Value::Array(a)) => a.iter().map(pyval::str_value).collect(),
        Some(Value::String(s)) => s.chars().map(String::from).collect(),
        _ => vec![],
    };
    Ok(
        json!({"dataplane_answered": held.is_some(), "dataplane_holds": holds,
              "nics": nics, "default_route_interface": mgmt}),
    )
}

// ------------------------------------------------------------- show logging

static DAEMON: Lazy<Regex> = Lazy::new(|| {
    Regex::new(r"^Logging configuration for ([^\s\x1c-\x1f]+):[\s\x1c-\x1f]*$").unwrap()
});
static TARGET: Lazy<Regex> =
    Lazy::new(|| Regex::new(r"^(Syslog|Stdout|File) logging:[\s\x1c-\x1f]*(.*)$").unwrap());

/// `disabled`, or `level <l>[, facility <f>][, ident <i>][, filename <f>]`.
pub fn target(rest: &str) -> Value {
    let mut out = Map::new();
    out.insert("enabled".into(), false.into());
    for k in ["level", "facility", "ident", "filename"] {
        out.insert(k.into(), "".into());
    }
    let rest = strip(rest);
    if rest == "disabled" || rest.is_empty() {
        return Value::Object(out);
    }
    out.insert("enabled".into(), true.into());
    for part in rest.split(',') {
        let (k, v) = strip(part).split_once(' ').unwrap_or((strip(part), ""));
        if ["level", "facility", "ident", "filename"].contains(&k) {
            out.insert(k.into(), strip(v).into());
        }
    }
    Value::Object(out)
}

fn after_colon(s: &str) -> &str {
    strip(s.split_once(':').map(|x| x.1).unwrap_or(""))
}

/// FRR's `show logging`, one entry per daemon, in FRR's order.
pub fn parse_routing_logging(text: &str) -> Value {
    let mut daemons: Vec<Map<String, Value>> = Vec::new();
    for line in pyval::splitlines(text) {
        let s = strip(line);
        if let Some(m) = DAEMON.captures(s) {
            let mut d = Map::new();
            d.insert("daemon".into(), m[1].into());
            for k in ["syslog", "stdout", "file"] {
                d.insert(k.into(), target(""));
            }
            d.insert("protocol".into(), "".into());
            d.insert("record_priority".into(), false.into());
            d.insert("record_severity".into(), false.into());
            d.insert("timestamp_precision".into(), 0.into());
            daemons.push(d);
            continue;
        }
        let Some(cur) = daemons.last_mut() else {
            continue;
        };
        if let Some(m) = TARGET.captures(s) {
            cur.insert(m[1].to_lowercase(), target(&m[2]));
        } else if s.starts_with("Protocol name:") {
            cur.insert("protocol".into(), after_colon(s).into());
        } else if s.starts_with("Record priority:") {
            cur.insert(
                "record_priority".into(),
                (after_colon(s) == "enabled").into(),
            );
        } else if s.starts_with("Record severity:") {
            cur.insert(
                "record_severity".into(),
                (after_colon(s) == "enabled").into(),
            );
        } else if s.starts_with("Timestamp precision:") {
            let v = pyval::int_str(after_colon(s)).unwrap_or(0).max(0);
            cur.insert("timestamp_precision".into(), v.into());
        }
    }
    Value::Array(daemons.into_iter().map(Value::Object).collect())
}

// ------------------------------------------------------------------- probes

const S: &str = r"[\s\x1c-\x1f]";
const NS: &str = r"[^\s\x1c-\x1f]";

static PING_REPLY: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        r"^\d+ bytes from ({NS}+?):?{S}.*?icmp_seq=(\d+)(?: ttl=(\d+))?(?: time=([\d.]+) ms)?"
    ))
    .unwrap()
});
static PING_SUM: Lazy<Regex> = Lazy::new(|| {
    Regex::new(r"^(\d+) packets transmitted, (\d+) received,(?: \+\d+ \w+,)* ([\d.]+)% packet loss")
        .unwrap()
});
static PING_RTT: Lazy<Regex> = Lazy::new(|| {
    Regex::new(r"^(?:rtt|round-trip) min/avg/max/mdev = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms")
        .unwrap()
});
static TRACE_HOP: Lazy<Regex> =
    Lazy::new(|| Regex::new(&format!(r"^{S}*(\d+){S}+(?:(\*)|({NS}+){S}+([\d.]+) ms)")).unwrap());
static MTR_HOP: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        r"^{S}*(\d+)\.\|--{S}+({NS}+){S}+([\d.]+)%{S}+(\d+){S}+([\d.]+){S}+([\d.]+){S}+([\d.]+){S}+([\d.]+){S}+([\d.]+)"
    ))
    .unwrap()
});

/// Python's `float(text)` for what `[\d.]+` matched; ValueError when it is not one.
fn float(s: &str) -> PyResult<f64> {
    if s.chars().all(|c| c.is_ascii_digit() || c == '.') {
        if let Ok(f) = s.parse() {
            return Ok(f);
        }
    }
    Err(pyval::PyErrKind::Value(format!(
        "could not convert string to float: '{s}'"
    )))
}

fn int(s: &str) -> PyResult<i64> {
    pyval::int_str(s).ok_or_else(|| {
        pyval::PyErrKind::Value(format!("invalid literal for int() with base 10: '{s}'"))
    })
}

/// One line a probe printed, read into ProbeEvent's kind: ("reply", {...}),
/// ("hop", {...}), ("mtr_hop", {...}), or (None, None).
pub fn probe_line(tool: &str, line: &str) -> PyResult<(Option<&'static str>, Option<Value>)> {
    let s = line.trim_end_matches(['\r', '\n']);
    match tool {
        "ping" => {
            if let Some(m) = PING_REPLY.captures(s) {
                return Ok((
                    Some("reply"),
                    Some(json!({
                        "sequence": int(&m[2])?,
                        "from_address": &m[1],
                        "ttl": m.get(3).map(|x| int(x.as_str())).transpose()?.unwrap_or(0),
                        "rtt_ms": m.get(4).map(|x| float(x.as_str())).transpose()?.unwrap_or(0.0),
                    })),
                ));
            }
        }
        "traceroute" => {
            if let Some(m) = TRACE_HOP.captures(s) {
                let star = m.get(2).is_some();
                return Ok((
                    Some("hop"),
                    Some(json!({
                        "hop": int(&m[1])?,
                        "address": if star { "" } else { &m[3] },
                        "answered": !star,
                        "rtt_ms": if star { 0.0 } else { float(&m[4])? },
                    })),
                ));
            }
        }
        "mtr" => {
            if let Some(m) = MTR_HOP.captures(s) {
                let addr = &m[2];
                let mut nums = [0.0; 5];
                for (i, n) in nums.iter_mut().enumerate() {
                    *n = float(&m[5 + i])?;
                }
                return Ok((
                    Some("mtr_hop"),
                    Some(json!({
                        "hop": int(&m[1])?,
                        "address": if addr == "???" { "" } else { addr },
                        "answered": addr != "???",
                        "loss_percent": float(&m[3])?,
                        "sent": int(&m[4])?,
                        "last_ms": nums[0], "avg_ms": nums[1], "best_ms": nums[2],
                        "worst_ms": nums[3], "stdev_ms": nums[4],
                    })),
                ));
            }
        }
        _ => {}
    }
    Ok((None, None))
}

/// ProbeEnd's fields: the exit status, whether the box's deadline stopped
/// the tool (124), and ping's summary when the output carries one.
pub fn probe_end(tool: &str, text: &str, rc: Option<i64>) -> PyResult<Value> {
    let mut out = json!({
        "exit_status": rc.unwrap_or(-1), "stopped_at_deadline": rc == Some(124),
        "transmitted": 0, "received": 0, "loss_percent": 0.0,
        "rtt_known": false, "rtt_min_ms": 0.0, "rtt_avg_ms": 0.0,
        "rtt_max_ms": 0.0, "rtt_mdev_ms": 0.0,
    });
    if tool != "ping" {
        return Ok(out);
    }
    for line in pyval::splitlines(text) {
        let s = strip(line);
        if let Some(m) = PING_SUM.captures(s) {
            out["transmitted"] = int(&m[1])?.into();
            out["received"] = int(&m[2])?.into();
            out["loss_percent"] = float(&m[3])?.into();
        }
        if let Some(m) = PING_RTT.captures(s) {
            out["rtt_known"] = true.into();
            for (i, k) in ["rtt_min_ms", "rtt_avg_ms", "rtt_max_ms", "rtt_mdev_ms"]
                .iter()
                .enumerate()
            {
                out[*k] = float(&m[i + 1])?.into();
            }
        }
    }
    Ok(out)
}

/// Chunks in, whole lines out.
#[derive(Debug, Default, Clone)]
pub struct LineSplitter {
    pub buf: String,
}

impl LineSplitter {
    pub fn new() -> Self {
        Self::default()
    }

    /// The lines a chunk completes.
    pub fn feed(&mut self, chunk: &str) -> Vec<String> {
        self.buf.push_str(chunk);
        let mut parts: Vec<String> = self.buf.split('\n').map(str::to_string).collect();
        self.buf = parts.pop().unwrap_or_default();
        parts
            .into_iter()
            .map(|l| l.trim_end_matches('\r').to_string())
            .collect()
    }

    /// The last, unterminated line at the end of the run.
    pub fn rest(&mut self) -> Vec<String> {
        let s = self.buf.trim_end_matches('\r').to_string();
        self.buf.clear();
        if s.is_empty() {
            vec![]
        } else {
            vec![s]
        }
    }
}

// ---------------------------------------------------------------- BFD (#559)

/// bfdd's words for a session's state, as BfdSession.State's names.
pub const BFD_STATES: &[(&str, &str)] = &[
    ("up", "STATE_UP"),
    ("down", "STATE_DOWN"),
    ("init", "STATE_INIT"),
    ("shutdown", "STATE_ADMIN_DOWN"),
    ("admin-down", "STATE_ADMIN_DOWN"),
    ("admindown", "STATE_ADMIN_DOWN"),
];

/// One BfdSession's fields from a session of Shell.bfd_facts().
pub fn bfd_session_fields(s: &Value) -> Value {
    let status = str_get(s, "status", "");
    let held = if s.get("uptime").is_some() {
        s.get("uptime")
    } else {
        s.get("downtime")
    };
    let empty = json!({});
    let c = match s.get("counters") {
        Some(v) if pyval::truthy(v) => v,
        _ => &empty,
    };
    let ms = |k: &str| count(s.get(k));
    let n = |k: &str| count(c.get(k));
    let lower = status.to_lowercase();
    let state = BFD_STATES
        .iter()
        .find(|(w, _)| *w == lower)
        .map(|x| x.1)
        .unwrap_or(if status.is_empty() {
            "STATE_UNSPECIFIED"
        } else {
            "STATE_OTHER"
        });
    let vrf = str_or_empty(s, "vrf");
    json!({
        "peer": str_get(s, "peer", ""), "local": str_or_empty(s, "local"),
        "interface": str_or_empty(s, "interface"),
        "vrf": if vrf.is_empty() { "default".to_string() } else { vrf },
        "multihop": bool_get(s, "multihop"),
        "profile": str_or_empty(s, "profile"),
        "state": state,
        "status": status, "seconds_in_state": count(held),
        "diagnostic": str_or_empty(s, "diagnostic"),
        "remote_diagnostic": str_or_empty(s, "remote-diagnostic"),
        "configured": s.get("type") == Some(&json!("configured")),
        "detect_multiplier": ms("detect-multiplier"),
        "receive_interval_ms": ms("receive-interval"),
        "transmit_interval_ms": ms("transmit-interval"),
        "detection_timeout_ms": ms("detection-timeout"),
        "echo_receive_interval_ms": ms("echo-receive-interval"),
        "echo_transmit_interval_ms": ms("echo-transmit-interval"),
        "remote_receive_interval_ms": ms("remote-receive-interval"),
        "remote_transmit_interval_ms": ms("remote-transmit-interval"),
        "remote_detect_multiplier": ms("remote-detect-multiplier"),
        "minimum_ttl": ms("minimum-ttl"),
        "counters_known": pyval::truthy(c),
        "control_packets_in": n("control-packet-input"),
        "control_packets_out": n("control-packet-output"),
        "control_packets_bad": n("controlPacketBadInput"),
        "session_up_count": n("session-up"),
        "session_down_count": n("session-down"),
    })
}

/// BfdSessions's fields from Shell.bfd_facts().
pub fn bfd_fields(facts: &Value) -> Value {
    let ok = bool_get(facts, "answered") && !bool_get(facts, "garbled");
    let sessions: Vec<Value> = if ok {
        list_or_empty(facts, "sessions")
            .iter()
            .map(bfd_session_fields)
            .collect()
    } else {
        vec![]
    };
    json!({"answered": ok, "sessions": sessions})
}

/// ListBfdSessionsRequest.peer read: (address, None) for "" or an address in
/// its canonical form, (None, why) for anything else.
pub fn bfd_peer(text: &str) -> (Option<String>, Option<String>) {
    if text.is_empty() {
        return (Some(String::new()), None);
    }
    match pyval::ip_address(strip(text)) {
        Some(a) => (Some(pyval::ip_str(&a)), None),
        None => (None, Some(format!("'{text}' is not an address"))),
    }
}

/// bfd_fields() narrowed to the sessions with `peer` ("" keeps them all).
pub fn bfd_only(fields: &Value, peer: &str) -> PyResult<Value> {
    if peer.is_empty() {
        return Ok(fields.clone());
    }
    let want = pyval::ip_address(peer).ok_or_else(|| {
        pyval::PyErrKind::Value(format!(
            "'{peer}' does not appear to be an IPv4 or IPv6 address"
        ))
    })?;
    let keep: Vec<Value> = list_or_empty(fields, "sessions")
        .iter()
        .filter(|s| {
            s.get("peer")
                .and_then(Value::as_str)
                .and_then(pyval::ip_address)
                == Some(want)
        })
        .cloned()
        .collect();
    let mut out = fields.clone();
    out["sessions"] = Value::Array(keep);
    Ok(out)
}

/// WatchBfdRequest.interval_seconds: 0 is 2; 1-60; None for the rest.
pub fn bfd_interval(seconds: i64) -> Option<i64> {
    match seconds {
        0 => Some(2),
        1..=60 => Some(seconds),
        _ => None,
    }
}

/// A session's identity across readings.
pub fn bfd_key(f: &Value) -> PyResult<[Value; 5]> {
    let k = |n: &str| {
        f.get(n)
            .cloned()
            .ok_or_else(|| pyval::PyErrKind::Key(format!("'{n}'")))
    };
    Ok([
        k("peer")?,
        k("local")?,
        k("interface")?,
        k("vrf")?,
        k("multihop")?,
    ])
}

/// The WatchBfd events between two readings of bfd_fields(): a list of
/// (kind, fields, previous_state).
pub fn bfd_changes(
    prev: Option<&Value>,
    cur: &Value,
) -> PyResult<Vec<(&'static str, Option<Value>, Value)>> {
    let answered = |v: &Value| v.get("answered").map(pyval::truthy).unwrap_or(false);
    let unspec = || json!("STATE_UNSPECIFIED");
    if !answered(cur) {
        if matches!(prev, Some(p) if !answered(p)) {
            return Ok(vec![]);
        }
        return Ok(vec![("KIND_UNANSWERED", None, unspec())]);
    }
    let sessions = |v: &Value| list_or_empty(v, "sessions").to_vec();
    let Some(prev) = prev.filter(|p| answered(p)) else {
        return Ok(sessions(cur)
            .into_iter()
            .map(|s| ("KIND_INITIAL", Some(s), unspec()))
            .collect());
    };
    // Python dicts keyed by bfd_key: first position, last value.
    let index = |list: Vec<Value>| -> PyResult<Map<String, Value>> {
        let mut m = Map::new();
        for s in list {
            m.insert(serde_json::to_string(&bfd_key(&s)?).unwrap(), s);
        }
        Ok(m)
    };
    let before = index(sessions(prev))?;
    let now = index(sessions(cur))?;
    let down = |v: &Value| v.get("session_down_count").and_then(int_value).unwrap_or(0);
    let mut out = Vec::new();
    for (k, s) in &now {
        match before.get(k) {
            None => out.push(("KIND_APPEARED", Some(s.clone()), unspec())),
            Some(p) if p.get("state") != s.get("state") || down(s) > down(p) => out.push((
                "KIND_CHANGED",
                Some(s.clone()),
                p.get("state").cloned().unwrap_or(Value::Null),
            )),
            _ => {}
        }
    }
    for (k, p) in &before {
        if !now.contains_key(k) {
            out.push((
                "KIND_GONE",
                Some(p.clone()),
                p.get("state").cloned().unwrap_or(Value::Null),
            ));
        }
    }
    Ok(out)
}
