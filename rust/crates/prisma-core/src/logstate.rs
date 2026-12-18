//! The CGNAT log export's state, as the API serves it (#555). Port of
//! src/prismash/logstate.py; the module documentation there is the design,
//! and holds here unchanged:
//!
//! ONE SOURCE OF TRUTH. Everything here is read from `show bpa logging` - the
//! screen the VTY prints as `show cgnat logging`, byte for byte - and not
//! from the shared segment or the plugin's counters a second time.
//!
//! WHAT "DELIVERING" MEANS, which the screen does not say and the API does:
//!   * a TCP stream has something WAITING when bytes are pending in memory or
//!     the spill file is not empty; its PROGRESS is "bytes sent" growing;
//!   * the UDP export has something FAILING when its send failures or its
//!     dropped records grew; its PROGRESS is the packets the log container
//!     sent, or the records the dataplane emitted, growing;
//!   * a configured stream that has had something waiting (or failing) and
//!     no progress for LOG_STALL seconds is STALLED.
//!
//! Dicts are serde_json Values with insertion order kept, so a row's keys come
//! out in the Python's order and an int stays an int. The clock, the lock and
//! the environment are the PyO3 layer's: here `now` is always given.

use crate::pyval::{
    int_decimal, int_str, int_value, num_f64, num_sub, py_re, py_re_checked, rstrip, split_ws,
    splitlines, str_value, strip, truthy, type_name, PyErrKind, PyResult,
};
use regex::Regex;
use serde_json::{json, Map, Value};
use std::sync::LazyLock as Lazy;

/// How many events the watcher keeps for subscribers that fall behind.
pub const LOG_EVENTS_KEPT: i64 = 256;

pub const STREAMS: [&str; 3] = ["syslog", "ipfix-tcp", "ipfix-udp"];

/// The group every pattern below is written with.
pub const N: &str = r"(\d+)";

/// `re.match`: the pattern anchored at the start only.
fn matcher(pattern: &str) -> Regex {
    py_re(&crate::pyval::anchored(pattern), false)
}

macro_rules! re {
    ($name:ident, $pat:expr) => {
        static $name: Lazy<Regex> = Lazy::new(|| matcher($pat));
    };
}

/// `re.search`, not `re.match`: the pid is anywhere in the line.
static RE_PID: Lazy<Regex> = Lazy::new(|| py_re(r"\(pid (\d+)\)", false));
re!(RE_EXPORTER, r"exporter\s+(\S+):(\d+) src (\S+)");
re!(RE_RECORDS, r"records\s+(\d+) emitted, (\d+) dropped");
re!(
    RE_SENDER,
    r"sender\s+the log container: (\d+) records, (\d+) packets, (\d+) templates, (\d+) send failures, (\d+) dropped"
);
re!(RE_SENDER_DP, r"sender\s+the dataplane: (.*)");
re!(
    RE_EXHAUSTION,
    r"exhaustion\s+.*: (\d+) repeats not reported"
);
re!(RE_QUEUE, r"queue\s+(\d+) event\(s\) dropped");
re!(RE_EXPORT, r"export\s+(\d+) event\(s\) dropped");
re!(RE_TRANSMIT, r"transmit\s+(\S+): (\d+) packet\(s\)");
re!(RE_COLLECTOR, r"collector\s+(\S+):(\d+)\s+(\w+)");
re!(
    RE_TCP_RECORDS,
    r"(?:records|lines)\s+(\d+) (?:emitted|written), (\d+) bytes sent, (\d+) pending"
);
re!(
    RE_SPILL,
    r"spill\s+(\d+) bytes on disk, (\d+) replayed, (\d+) dropped"
);
re!(
    RE_FILE,
    r"file\s+(\d+) bytes now of (\d+) MB at most, (\d+) dropped over it"
);

/// `int(g)` for a group a pattern captured.
fn int_group(g: Option<regex::Match<'_>>) -> PyResult<i64> {
    let g = g.ok_or_else(|| {
        PyErrKind::Type(
            "int() argument must be a string, a bytes-like object or a real number, not 'NoneType'"
                .into(),
        )
    })?;
    let t = g.as_str();
    int_decimal(t).or_else(|| int_str(t)).ok_or_else(|| {
        PyErrKind::Value(format!(
            "invalid literal for int() with base 10: '{}'",
            g.as_str()
        ))
    })
}

fn nums(re: &Regex, line: &str) -> PyResult<Option<Vec<i64>>> {
    match re.captures(line) {
        None => Ok(None),
        Some(c) => (1..c.len())
            .map(|i| int_group(c.get(i)))
            .collect::<PyResult<Vec<_>>>()
            .map(Some),
    }
}

/// The integers `pattern` captures in `line`, or None when it does not match.
/// Every group the callers write is `(\d+)`, so each is digits.
pub fn num(pattern: &str, line: &str) -> PyResult<Option<Vec<i64>>> {
    let re = py_re_checked(&crate::pyval::anchored(pattern), false).map_err(PyErrKind::Value)?;
    nums(&re, line)
}

fn item_assign(v: &mut Value) -> PyResult<&mut Map<String, Value>> {
    let t = type_name(v);
    v.as_object_mut()
        .ok_or_else(|| PyErrKind::Type(format!("'{t}' object does not support item assignment")))
}

fn getk<'a>(d: &'a Value, k: &str) -> PyResult<&'a Value> {
    match d {
        Value::Object(m) => m.get(k).ok_or_else(|| PyErrKind::Key(k.into())),
        other => Err(PyErrKind::Type(format!(
            "'{}' object is not subscriptable",
            type_name(other)
        ))),
    }
}

/// `show bpa logging` as a dict: the IPFIX section's lines, the TCP carrier
/// line, and the two TCP streams. A line it does not know is left out; a
/// stream whose section says "disabled" has configured False.
pub fn parse_logging(text: &str) -> PyResult<Value> {
    let mut out = json!({
        "udp": {"state": "", "exporter": null, "records": 0, "dropped": 0,
                "sender": "dataplane", "sender_reason": "", "packets": 0,
                "send_failures": 0, "container_dropped": 0,
                "container_records": 0},
        "exhaustion_repeats": 0, "queue_dropped": 0, "export_dropped": 0,
        "rings_shared": false, "transmit_interface": "", "transmit_failed": 0,
        "carrier": "dataplane", "logger_pid": 0,
        "ipfix-tcp": {"configured": false}, "syslog": {"configured": false}
    });
    let mut section = "udp";
    for raw in splitlines(text) {
        let line = rstrip(raw);
        let o = out.as_object_mut().expect("a dict");
        if line.starts_with("IPFIX export of block events") {
            section = "udp";
            continue;
        }
        if line.starts_with("TCP streams carried by the log container") {
            let pid = match RE_PID.captures(line) {
                Some(c) => int_group(c.get(1))?,
                None => 0,
            };
            o.insert("carrier".into(), "log-container".into());
            o.insert("logger_pid".into(), pid.into());
            continue;
        }
        if line.starts_with("TCP streams carried by the dataplane") {
            o.insert("carrier".into(), "dataplane".into());
            o.insert("logger_pid".into(), 0.into());
            continue;
        }
        if line.starts_with("TCP transport") {
            section = "ipfix-tcp";
            o.insert(
                section.into(),
                json!({"configured": !line.ends_with("disabled")}),
            );
            continue;
        }
        if line.starts_with("syslog transport") {
            section = "syslog";
            o.insert(
                section.into(),
                json!({"configured": !line.ends_with("disabled")}),
            );
            continue;
        }
        let body = strip(line);
        if section == "udp" {
            udp_line(&mut out, body)?;
        } else {
            tcp_line(o.get_mut(section).expect("the section's dict"), body)?;
        }
    }
    Ok(out)
}

fn set_all(m: &mut Map<String, Value>, keys: &[&str], v: &[i64]) {
    for (k, x) in keys.iter().zip(v) {
        if !k.is_empty() {
            m.insert((*k).into(), (*x).into());
        }
    }
}

/// One line of the IPFIX section into `out`.
pub fn udp_line(out: &mut Value, body: &str) -> PyResult<()> {
    getk(out, "udp")?;
    let o = item_assign(out)?;
    macro_rules! u {
        () => {
            item_assign(o.get_mut("udp").expect("checked above"))?
        };
    }
    if body.starts_with("state ") {
        let last = split_ws(body).last().copied().unwrap_or("").to_string();
        u!().insert("state".into(), last.into());
    } else if body.starts_with("exporter ") {
        let v = match RE_EXPORTER.captures(body) {
            Some(m) => json!({"collector": format!("{}:{}", &m[1], &m[2]), "source": &m[3]}),
            None => Value::Null,
        };
        u!().insert("exporter".into(), v);
    } else if let Some(v) = nums(&RE_RECORDS, body)? {
        set_all(u!(), &["records", "dropped"], &v);
    } else if body.starts_with("sender ") {
        if let Some(v) = nums(&RE_SENDER, body)? {
            let u = u!();
            u.insert("sender".into(), "log-container".into());
            u.insert("sender_reason".into(), "".into());
            set_all(
                u,
                &[
                    "container_records",
                    "packets",
                    "",
                    "send_failures",
                    "container_dropped",
                ],
                &v,
            );
        } else {
            let reason = RE_SENDER_DP
                .captures(body)
                .map(|m| m[1].to_string())
                .unwrap_or_default();
            let u = u!();
            u.insert("sender".into(), "dataplane".into());
            u.insert("sender_reason".into(), reason.into());
        }
    } else if let Some(v) = nums(&RE_EXHAUSTION, body)? {
        o.insert("exhaustion_repeats".into(), v[0].into());
    } else if let Some(v) = nums(&RE_QUEUE, body)? {
        o.insert("queue_dropped".into(), v[0].into());
    } else if let Some(v) = nums(&RE_EXPORT, body)? {
        o.insert("export_dropped".into(), v[0].into());
    } else if body.starts_with("rings ") {
        o.insert(
            "rings_shared".into(),
            body.contains("outside the main heap").into(),
        );
    } else if let Some(m) = RE_TRANSMIT.captures(body) {
        let n = int_group(m.get(2))?;
        o.insert("transmit_interface".into(), m[1].to_string().into());
        o.insert("transmit_failed".into(), n.into());
    }
    Ok(())
}

/// One line of a TCP stream's section into the stream's dict `s`.
pub fn tcp_line(s: &mut Value, body: &str) -> PyResult<()> {
    if let Some(m) = RE_COLLECTOR.captures(body) {
        let s = item_assign(s)?;
        s.insert("collector".into(), format!("{}:{}", &m[1], &m[2]).into());
        s.insert("connection".into(), m[3].to_string().into());
    } else if let Some(v) = nums(&RE_TCP_RECORDS, body)? {
        set_all(item_assign(s)?, &["records", "bytes_sent", "pending"], &v);
    } else if let Some(v) = nums(&RE_SPILL, body)? {
        set_all(item_assign(s)?, &["spilled", "replayed", "dropped"], &v);
    } else if let Some(v) = nums(&RE_FILE, body)? {
        set_all(
            item_assign(s)?,
            &["spill_bytes", "spill_cap_mb", "dropped_over_cap"],
            &v,
        );
    }
    Ok(())
}

/// `d.get(k, default)`.
fn get_or(d: &Value, k: &str, default: Value) -> PyResult<Value> {
    match d {
        Value::Object(m) => Ok(m.get(k).cloned().unwrap_or(default)),
        other => Err(PyErrKind::Type(format!(
            "'{}' object has no attribute 'get'",
            type_name(other)
        ))),
    }
}

/// `v > 0` for a number.
fn positive(v: &Value) -> PyResult<bool> {
    Ok(num_f64(v)? > 0.0)
}

/// `v << 20` for an int.
fn mb_to_bytes(v: &Value) -> PyResult<Value> {
    let i = match v {
        Value::Bool(b) => *b as i64,
        Value::Number(n) if n.is_i64() => n.as_i64().unwrap_or(0),
        other => {
            return Err(PyErrKind::Type(format!(
                "unsupported operand type(s) for <<: '{}' and 'int'",
                type_name(other)
            )))
        }
    };
    i.checked_mul(1 << 20)
        .map(Value::from)
        .ok_or_else(|| PyErrKind::Value("integer past 64 bits".into()))
}

/// Python's `==` between two values: numbers by value (1 == 1.0 == True).
pub fn py_eq(a: &Value, b: &Value) -> bool {
    match (a, b) {
        (Value::Number(_) | Value::Bool(_), Value::Number(_) | Value::Bool(_)) => {
            num_f64(a).ok() == num_f64(b).ok()
        }
        _ => a == b,
    }
}

/// The three streams of a parsed screen as rows of LogStream's fields, before
/// the watcher's verdict. `delivered` and `failing` are the two numbers the
/// rule reads: what grows when the stream gets records out, and what grows
/// when it fails to.
pub fn stream_rows(p: &Value) -> PyResult<Vec<Value>> {
    let mut rows = Vec::new();
    for kind in ["syslog", "ipfix-tcp"] {
        let s = getk(p, kind)?;
        let configured = getk(s, "configured")?.clone();
        let g = |k: &str| get_or(s, k, 0.into());
        let carrier = if truthy(&configured) {
            getk(p, "carrier")?.clone()
        } else {
            "".into()
        };
        let waiting = positive(&g("pending")?)? || positive(&g("spill_bytes")?)?;
        rows.push(json!({
            "kind": kind, "configured": configured,
            "collector": get_or(s, "collector", "".into())?, "source": "",
            "carrier": carrier,
            "carrier_reason": "", "connection": get_or(s, "connection", "".into())?,
            "records": g("records")?, "bytes_sent": g("bytes_sent")?,
            "packets_sent": 0, "pending_bytes": g("pending")?,
            "spill_bytes": g("spill_bytes")?,
            "spill_cap_bytes": mb_to_bytes(&g("spill_cap_mb")?)?,
            "dropped_over_cap": g("dropped_over_cap")?, "send_failures": 0,
            "dropped": g("dropped")?,
            "delivered": g("bytes_sent")?,
            "waiting": waiting,
            "failing": 0}));
    }
    let u = getk(p, "udp")?;
    let exp = getk(u, "exporter")?;
    let on = py_eq(getk(u, "state")?, &"enabled".into()) && !exp.is_null();
    let by_logger = py_eq(getk(u, "sender")?, &"log-container".into());
    let ex = |k: &str| -> PyResult<Value> {
        if truthy(exp) {
            Ok(getk(exp, k)?.clone())
        } else {
            Ok("".into())
        }
    };
    let pick = |a: &str, b: &str| -> PyResult<Value> {
        Ok(getk(u, if by_logger { a } else { b })?.clone())
    };
    let failing = if by_logger {
        crate::pyval::num_add(getk(u, "send_failures")?, getk(u, "container_dropped")?)?
    } else {
        getk(u, "dropped")?.clone()
    };
    rows.push(json!({
        "kind": "ipfix-udp", "configured": on,
        "collector": ex("collector")?, "source": ex("source")?,
        "carrier": if on { getk(u, "sender")?.clone() } else { "".into() },
        "carrier_reason": if on { getk(u, "sender_reason")?.clone() } else { "".into() },
        "connection": "", "records": pick("container_records", "records")?,
        "bytes_sent": 0,
        "packets_sent": if by_logger { getk(u, "packets")?.clone() } else { 0.into() },
        "pending_bytes": 0, "spill_bytes": 0, "spill_cap_bytes": 0, "dropped_over_cap": 0,
        "send_failures": if by_logger { getk(u, "send_failures")?.clone() } else { 0.into() },
        "dropped": pick("container_dropped", "dropped")?,
        "delivered": pick("packets", "records")?,
        "waiting": false,
        "failing": failing}));
    Ok(rows)
}

/// An Event's fields, as state_events() builds them.
pub fn event(kind: &str, text: &str) -> Value {
    json!({"kind": kind, "account": "", "text": text, "revision": "", "comment": ""})
}

/// 'log container' / 'dataplane' for a sentence.
pub fn who(carrier: &Value) -> &'static str {
    if py_eq(carrier, &"log-container".into()) {
        "log container"
    } else {
        "dataplane"
    }
}

/// The sentence a stalled stream's stalled_reason carries.
pub fn why(r: &Value, idle: &Value) -> PyResult<String> {
    let secs = int_value(idle).ok_or_else(|| {
        PyErrKind::Value(format!("cannot convert {} to integer", str_value(idle)))
    })?;
    let f = |k: &str| getk(r, k).map(str_value);
    if py_eq(getk(r, "kind")?, &"ipfix-udp".into()) {
        return Ok(format!("no packet sent for {secs}s while sends failed"));
    }
    if !py_eq(getk(r, "connection")?, &"connected".into()) {
        return Ok(format!(
            "nothing delivered for {secs}s: {} from {}, {} bytes pending, {} spilled",
            f("connection")?,
            f("collector")?,
            f("pending_bytes")?,
            f("spill_bytes")?
        ));
    }
    Ok(format!(
        "nothing delivered for {secs}s: the collector takes nothing, {} bytes pending, {} spilled",
        f("pending_bytes")?,
        f("spill_bytes")?
    ))
}

/// Readings of the screen over time: each stream's verdict (delivering or
/// stalled, and since when it last got anything out), the events between
/// two readings, and the health answer. Thread-safe in the PyO3 layer, which
/// holds it behind a lock: the server's watcher thread, GetLogging and the
/// health service all feed and read it.
#[derive(Debug, Clone)]
pub struct LogWatch {
    pub stall: Value,
    pub keep: i64,
    pub parsed: Option<Value>,
    pub rows: Vec<Value>,
    pub text: String,
    pub at: Value,
    pub error: String,
    /// kind -> {"delivered", "failing", "progress_at", "stalled"}
    pub track: Map<String, Value>,
    pub events: Vec<(i64, Value)>,
    pub seq: i64,
}

impl LogWatch {
    /// A watcher with no reading: `stall` seconds before a stream with
    /// something waiting counts as stalled, `keep` events kept.
    pub fn new(stall: Value, keep: i64) -> Self {
        LogWatch {
            stall,
            keep,
            parsed: None,
            rows: Vec::new(),
            text: String::new(),
            at: json!(0.0),
            error: String::new(),
            track: Map::new(),
            events: Vec::new(),
            seq: 0,
        }
    }

    /// Take one reading of the screen (or "" when the dataplane did not
    /// answer); returns the events it caused.
    pub fn observe(&mut self, text: &str, now: &Value) -> PyResult<Vec<Value>> {
        if strip(text).is_empty() {
            self.error = "the dataplane does not answer `show bpa logging`".into();
            self.at = now.clone();
            return Ok(Vec::new());
        }
        let p = parse_logging(text)?;
        let mut rows = stream_rows(&p)?;
        let mut evs = Vec::new();
        let old: Map<String, Value> = self
            .rows
            .iter()
            .map(|r| (str_value(&r["kind"]), r.clone()))
            .collect();
        for r in rows.iter_mut() {
            let before = old.get(&str_value(&r["kind"]));
            evs.extend(self.verdict(r, before, now)?);
        }
        self.parsed = Some(p);
        self.rows = rows;
        self.text = text.to_string();
        self.at = now.clone();
        self.error.clear();
        for e in &evs {
            self.seq += 1;
            self.events.push((self.seq, e.clone()));
        }
        // del self.events[:-self.keep]
        let n = self.events.len() as i64;
        let stop = -self.keep;
        let stop = if stop < 0 {
            (stop + n).max(0)
        } else {
            stop.min(n)
        };
        self.events.drain(..stop as usize);
        Ok(evs)
    }

    /// Fill r's verdict from its history; the events its change makes.
    pub fn verdict(
        &mut self,
        r: &mut Value,
        before: Option<&Value>,
        now: &Value,
    ) -> PyResult<Vec<Value>> {
        let k = str_value(getk(r, "kind")?);
        let configured = truthy(getk(r, "configured")?);
        let mut t = match self.track.get(&k) {
            Some(t) if configured => t.clone(),
            _ => json!({"delivered": getk(r, "delivered")?, "failing": getk(r, "failing")?,
                        "progress_at": now, "stalled": false}),
        };
        let progressed = !py_eq(getk(r, "delivered")?, getk(&t, "delivered")?);
        let failed = num_f64(getk(r, "failing")?)? > num_f64(getk(&t, "failing")?)?;
        let was_stalled = truthy(getk(&t, "stalled")?);
        let trouble = truthy(getk(r, "waiting")?) || failed || (was_stalled && !progressed);
        if progressed || !trouble {
            t["progress_at"] = now.clone();
        }
        let progress_at = t["progress_at"].clone();
        let stalled = configured
            && trouble
            && num_f64(&num_sub(now, &progress_at)?)? >= num_f64(&self.stall)?;
        let reason = if stalled {
            why(r, &num_sub(now, &progress_at)?)?
        } else {
            String::new()
        };
        {
            let m = item_assign(r)?;
            m.insert("delivering".into(), (!stalled).into());
            m.insert("last_progress".into(), progress_at);
            m.insert("stalled_reason".into(), reason.clone().into());
        }
        let r = &*r;
        let s = |k: &str| getk(r, k).map(str_value);
        let mut evs = Vec::new();
        if let Some(b) = before {
            if truthy(getk(b, "configured")?) && configured {
                if !py_eq(getk(b, "connection")?, getk(r, "connection")?) {
                    if py_eq(getk(r, "connection")?, &"connected".into()) {
                        evs.push(event(
                            "log-connected",
                            &format!("{k}: connected to {}", s("collector")?),
                        ));
                    } else if py_eq(getk(b, "connection")?, &"connected".into()) {
                        evs.push(event(
                            "log-disconnected",
                            &format!("{k}: {} from {}", s("connection")?, s("collector")?),
                        ));
                    }
                }
                if !py_eq(getk(b, "carrier")?, getk(r, "carrier")?) {
                    evs.push(event(
                        "log-carrier",
                        &format!(
                            "{k}: carried by the {}, was the {}",
                            who(getk(r, "carrier")?),
                            who(getk(b, "carrier")?)
                        ),
                    ));
                }
                if py_eq(getk(b, "spill_bytes")?, &0.into()) && positive(getk(r, "spill_bytes")?)? {
                    evs.push(event(
                        "log-spill",
                        &format!("{k}: spilling to disk, {} bytes", s("spill_bytes")?),
                    ));
                }
                if num_f64(getk(r, "dropped_over_cap")?)? > num_f64(getk(b, "dropped_over_cap")?)? {
                    evs.push(event(
                        "log-spill-full",
                        &format!(
                            "{k}: the spill is at its cap, {} bytes dropped over it",
                            s("dropped_over_cap")?
                        ),
                    ));
                }
            }
        }
        if stalled && !was_stalled {
            evs.push(event("log-stalled", &format!("{k}: {reason}")));
        } else if was_stalled && !stalled && configured {
            evs.push(event("log-delivering", &format!("{k}: delivering again")));
        }
        t["delivered"] = r["delivered"].clone();
        t["failing"] = r["failing"].clone();
        t["stalled"] = stalled.into();
        self.track.insert(k, t);
        Ok(evs)
    }

    /// ("SERVING"|"NOT_SERVING", reason) for prisma.v1.LogExport.
    pub fn health(&self) -> PyResult<(&'static str, String)> {
        if !self.error.is_empty() || self.parsed.is_none() {
            let why = if self.error.is_empty() {
                "no reading yet".to_string()
            } else {
                self.error.clone()
            };
            return Ok(("NOT_SERVING", why));
        }
        let mut bad = Vec::new();
        for r in &self.rows {
            if truthy(getk(r, "configured")?) && !truthy(getk(r, "delivering")?) {
                bad.push(format!(
                    "{}: {}",
                    str_value(getk(r, "kind")?),
                    str_value(getk(r, "stalled_reason")?)
                ));
            }
        }
        Ok(if bad.is_empty() {
            ("SERVING", String::new())
        } else {
            ("NOT_SERVING", bad.join("; "))
        })
    }

    /// The kept events after `seq`, oldest first: [(seq, event)].
    pub fn events_after(&self, seq: f64) -> Vec<(i64, Value)> {
        self.events
            .iter()
            .filter(|(s, _)| (*s as f64) > seq)
            .cloned()
            .collect()
    }

    /// The sequence number of the newest event (0 for none).
    pub fn last_seq(&self) -> i64 {
        self.seq
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn screen(
        conn: &str,
        pending: i64,
        spill: i64,
        over: i64,
        sent: i64,
        container: bool,
    ) -> String {
        let carrier = if container {
            "TCP streams carried by the log container (pid 7)"
        } else {
            "TCP streams carried by the dataplane: no log container is running"
        };
        format!(
            "IPFIX export of block events (RFC 8158)\n  state       enabled\n\
  exporter    198.51.100.3:4739 src 198.51.100.2 (path mtu 512, template every 20s)\n\
  records     7 emitted, 2 dropped\n\
  sender      the log container: 1020 records, 68 packets, 8 templates, 0 send failures, 0 dropped\n\
  exhaustion  one record per subscriber per 10s: 690168 repeats not reported\n\
  queue       3 event(s) dropped with a worker's queue full (8192 each)\n\
  rings       /dev/shm/prisma-bpa-log, 7604928 bytes, outside the main heap\n\
  export      4 event(s) dropped with the log container's ring full (65536)\n\
  transmit    ens20: 5 packet(s) the interface failed to send\n\
{carrier}\nTCP transport: disabled\nsyslog transport (RFC 5424 over TCP)\n\
  collector   198.51.100.3:601  {conn}\n\
  lines       3089 written, {sent} bytes sent, {pending} pending\n\
  spill       10 bytes on disk, 4 replayed, 1 dropped\n\
  file        {spill} bytes now of 256 MB at most, {over} dropped over it, 124 resynced\n"
        )
    }

    #[test]
    fn num_reads_groups() {
        assert_eq!(
            num(r"a (\d+) b (\d+)", "a 3 b 40").unwrap(),
            Some(vec![3, 40])
        );
        assert_eq!(num(r"x (\d+)", "y 1").unwrap(), None);
        assert_eq!(num(r"x (\d+)", "x \u{663}").unwrap(), Some(vec![3]));
        assert_eq!(
            num(r"x (\d+)", "zx 1").unwrap(),
            None,
            "anchored at the start"
        );
        assert!(num(r"x (\d+", "x 1").is_err());
        assert!(matches!(num(r"x (\d+)?", "x "), Err(PyErrKind::Type(_))));
        assert!(matches!(num(r"x (\w+)", "x a"), Err(PyErrKind::Value(_))));
    }

    #[test]
    fn parse_logging_reads_the_screen() {
        let p = parse_logging(&screen("connected", 0, 0, 0, 1000, true)).unwrap();
        assert_eq!(p["carrier"], "log-container");
        assert_eq!(p["logger_pid"], 7);
        assert_eq!(p["udp"]["exporter"]["collector"], "198.51.100.3:4739");
        assert_eq!(p["udp"]["container_records"], 1020);
        assert_eq!(p["udp"]["records"], 7);
        assert_eq!(p["exhaustion_repeats"], 690168);
        assert_eq!(
            (p["queue_dropped"].clone(), p["export_dropped"].clone()),
            (json!(3), json!(4))
        );
        assert_eq!(p["rings_shared"], true);
        assert_eq!(p["transmit_interface"], "ens20");
        assert_eq!(p["syslog"]["bytes_sent"], 1000);
        assert_eq!(p["syslog"]["spill_cap_mb"], 256);
        assert_eq!(p["ipfix-tcp"], json!({"configured": false}));
        let keys: Vec<_> = p.as_object().unwrap().keys().cloned().collect();
        assert_eq!(keys[0], "udp");
        assert_eq!(keys.last().unwrap(), "syslog");
        let empty = parse_logging("").unwrap();
        assert_eq!(empty["carrier"], "dataplane");
    }

    #[test]
    fn udp_line_and_tcp_line_fill_their_dicts() {
        let mut o = parse_logging("").unwrap();
        udp_line(&mut o, "queue       12 event(s) dropped").unwrap();
        assert_eq!(o["queue_dropped"], 12);
        udp_line(&mut o, "sender      the dataplane: in a VRF").unwrap();
        assert_eq!(o["udp"]["sender_reason"], "in a VRF");
        udp_line(&mut o, "state       disabled").unwrap();
        assert_eq!(o["udp"]["state"], "disabled");
        assert!(matches!(
            udp_line(&mut json!({}), "x"),
            Err(PyErrKind::Key(_))
        ));
        let mut t = json!({});
        tcp_line(&mut t, "lines       1 written, 2 bytes sent, 3 pending").unwrap();
        tcp_line(&mut t, "collector   c:1  connecting").unwrap();
        assert_eq!(
            t,
            json!({"records": 1, "bytes_sent": 2, "pending": 3,
                             "collector": "c:1", "connection": "connecting"})
        );
    }

    #[test]
    fn stream_rows_are_the_three_streams() {
        let p = parse_logging(&screen("connected", 5, 0, 0, 1000, true)).unwrap();
        let rows = stream_rows(&p).unwrap();
        let kinds: Vec<_> = rows.iter().map(|r| r["kind"].clone()).collect();
        assert_eq!(kinds, STREAMS.iter().map(|s| json!(s)).collect::<Vec<_>>());
        assert_eq!(rows[0]["spill_cap_bytes"], 256 << 20);
        assert_eq!(rows[0]["waiting"], true);
        assert_eq!(rows[1]["carrier"], "");
        assert_eq!(rows[2]["records"], 1020);
        assert_eq!(rows[2]["delivered"], 68);
        assert_eq!(rows[2]["failing"], 0);
        assert!(stream_rows(&json!({})).is_err());
    }

    #[test]
    fn helpers_say_the_sentences() {
        assert_eq!(event("k", "t")["comment"], "");
        assert_eq!(who(&json!("log-container")), "log container");
        assert_eq!(who(&json!("dataplane")), "dataplane");
        let r = json!({"kind": "syslog", "connection": "down", "collector": "c:1",
                       "pending_bytes": 1, "spill_bytes": 2});
        assert_eq!(
            why(&r, &json!(61.5)).unwrap(),
            "nothing delivered for 61s: down from c:1, 1 bytes pending, 2 spilled"
        );
        assert!(why(&json!({"kind": "ipfix-udp"}), &json!(3))
            .unwrap()
            .contains("send"));
        assert!(py_eq(&json!(1), &json!(1.0)) && !py_eq(&json!("a"), &json!(1)));
    }

    #[test]
    fn the_watch_stalls_and_recovers() {
        let mut w = LogWatch::new(json!(60), LOG_EVENTS_KEPT);
        assert_eq!(w.health().unwrap().0, "NOT_SERVING");
        w.observe(&screen("connected", 0, 0, 0, 1000, true), &json!(1000))
            .unwrap();
        assert_eq!(w.health().unwrap(), ("SERVING", String::new()));
        let ev = w
            .observe(&screen("down", 500, 0, 0, 1000, true), &json!(1010))
            .unwrap();
        assert_eq!(ev[0]["kind"], "log-disconnected");
        let ev = w
            .observe(&screen("down", 500, 0, 0, 1000, true), &json!(1070))
            .unwrap();
        assert_eq!(ev[0]["kind"], "log-stalled");
        assert_eq!(w.rows[0]["last_progress"], 1000);
        let ev = w
            .observe(&screen("connected", 0, 0, 0, 2000, false), &json!(1080))
            .unwrap();
        let kinds: Vec<_> = ev.iter().map(|e| e["kind"].clone()).collect();
        assert_eq!(
            kinds,
            [
                json!("log-connected"),
                json!("log-carrier"),
                json!("log-delivering")
            ]
        );
        assert_eq!(w.last_seq(), 5);
        assert_eq!(
            w.events_after(3.0).iter().map(|e| e.0).collect::<Vec<_>>(),
            [4, 5]
        );
        w.observe(" ", &json!(1090)).unwrap();
        assert!(w.health().unwrap().1.contains("does not answer"));
    }

    #[test]
    fn verdict_alone_fills_the_row() {
        let mut w = LogWatch::new(json!(10), 0);
        let mut r = json!({"kind": "ipfix-udp", "configured": true, "delivered": 1,
                           "failing": 0, "waiting": false});
        assert!(w.verdict(&mut r, None, &json!(5)).unwrap().is_empty());
        assert_eq!(r["delivering"], true);
        assert_eq!(w.track["ipfix-udp"]["progress_at"], 5);
    }

    #[test]
    fn keep_slices_as_python() {
        let mut w = LogWatch::new(json!(60), 1);
        w.observe(&screen("connected", 0, 0, 0, 1, true), &json!(0))
            .unwrap();
        w.observe(&screen("down", 0, 0, 0, 1, true), &json!(1))
            .unwrap();
        w.observe(&screen("connected", 0, 0, 0, 1, true), &json!(2))
            .unwrap();
        assert_eq!(w.events.len(), 1);
        let mut all = LogWatch::new(json!(60), 0);
        all.observe(&screen("connected", 0, 0, 0, 1, true), &json!(0))
            .unwrap();
        all.observe(&screen("down", 0, 0, 0, 1, true), &json!(1))
            .unwrap();
        all.observe(&screen("connected", 0, 0, 0, 1, true), &json!(2))
            .unwrap();
        assert_eq!(
            all.events.len(),
            2,
            "keep=0 deletes nothing: events[:-0] is empty"
        );
    }
}
