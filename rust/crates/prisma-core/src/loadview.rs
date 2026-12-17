//! `show system load` (#659): how hard each dataplane worker is working and
//! how much more the busiest could carry, read off two `show runtime`s a
//! window apart. Port of src/prismash/loadview.py; the module documentation
//! there is the design (why not CPU, why the estimate is a floor, why the
//! Clocks column is only ever used as a ratio), and holds here unchanged.
//!
//! Pure: the Shell reads, this decides and draws.

use crate::pyval::{
    float_to_int, format, int_of, int_text, key, num, percent, py_re, round_to, rstrip, split_ws,
    splitlines, str_value, truthy, PyErrKind, PyResult,
};
use crate::system::is_number;
use crate::tuneadvice::{self, ThreadKey};
use regex::Regex;
use serde::Serialize;
use serde_json::{json, Map, Value};
use std::sync::LazyLock as Lazy;

pub const WIDTH: usize = 79;

/// Below this busy ratio the packets-over-busy estimate is not printed: at one
/// packet a call the cost per packet is an order of magnitude above its cost
/// under load, and the quotient would be a number with no meaning.
pub const MIN_BUSY: f64 = 0.05;

/// The counters the dataplane prints on a card that lost something before the
/// graph saw it: the card's ring was full, the buffer pool was empty, or a
/// transmit failed.
pub const CARD_COUNTERS: [&str; 3] = ["rx-miss", "rx-no-buf", "tx-error"];

/// parse_buffers()'s reading; both None is the `{}` of a text with no pool.
#[derive(Debug, Clone, Copy, Default, PartialEq, Serialize)]
pub struct Buffers {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub total: Option<i64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub used: Option<i64>,
}

/// {"total", "used"} out of `show buffers`: the sums of the Total and Used
/// columns over its pools. {} when the text has no pool row.
pub fn parse_buffers(text: &str) -> PyResult<Buffers> {
    let (mut total, mut used, mut seen) = (0i64, 0i64, false);
    for line in splitlines(text) {
        let w = split_ws(line);
        // name, index, numa, size, data size, total, avail, cached, used
        if w.len() >= 9 && w[1..9].iter().all(|x| is_number(x)) && w[0] != "Pool" {
            total += int_text(w[5])?;
            used += int_text(w[8])?;
            seen = true;
        }
    }
    Ok(if seen {
        Buffers {
            total: Some(total),
            used: Some(used),
        }
    } else {
        Buffers::default()
    })
}

static ROW: Lazy<Regex> = Lazy::new(|| {
    py_re(
        r"^(.*?)\s+(\d+)\s+(\d+)\s+(\d+)\s+[\d.]+(?:e[-+]?\d+)?\s+[\d.]+\s*$",
        false,
    )
});

/// {worker: (calls, vectors)}: the cumulative calls and vectors of the
/// worker's graph nodes in state `active` - the nodes that run only with
/// packets - from `show runtime`. Their vectors over their calls is the
/// average size of the batch a graph node is handed, VPP's own "internal
/// node vector rate": near 1 on an idle box, towards 256 at the limit. NOT
/// the input node's, whose calls are polls and are almost all empty: the
/// first version divided by those and printed 0.00 on a box carrying 2,000
/// packets a second.
///
/// In the order the workers were first printed, as the dict is.
pub fn graph_vectors(text: &str) -> PyResult<Vec<(i64, (i64, i64))>> {
    let mut out: Vec<(i64, (i64, i64))> = Vec::new();
    let mut cur: Option<usize> = None;
    for line in splitlines(text) {
        if let Some(m) = tuneadvice::RT_WORKER.captures(line) {
            let w = int_text(&m[1])?;
            cur = Some(match out.iter().position(|(k, _)| *k == w) {
                Some(i) => i,
                None => {
                    out.push((w, (0, 0)));
                    out.len() - 1
                }
            });
            continue;
        }
        if line.starts_with("Thread ") {
            cur = None;
            continue;
        }
        let Some(i) = cur else {
            continue;
        };
        if let Some(r) = ROW.captures(line) {
            if rstrip(&r[1]).ends_with("active") {
                out[i].1 .0 += int_text(&r[2])?;
                out[i].1 .1 += int_text(&r[3])?;
            }
        }
    }
    Ok(out)
}

/// One worker's row of workers().
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub struct WorkerRow {
    pub worker: i64,
    pub pps: i64,
    pub vectors_per_call: f64,
    pub loops_per_second: i64,
    pub busy: f64,
}

/// `text.splitlines()` on what may be None: AttributeError, as Python raises.
fn text_of(text: Option<&str>) -> PyResult<&str> {
    text.ok_or_else(|| {
        PyErrKind::Attribute("'NoneType' object has no attribute 'splitlines'".into())
    })
}

/// One row per worker over the window between two `show runtime` texts:
/// {"worker", "pps", "vectors_per_call", "loops_per_second", "busy"}. The
/// packets a second are the growth of its polling input nodes' vectors, an
/// integer; the busy ratio is the one busy_between() computes. [] when
/// either text holds no worker.
pub fn workers(rt0: Option<&str>, rt1: Option<&str>, seconds: f64) -> PyResult<Vec<WorkerRow>> {
    let a = tuneadvice::parse_runtime(rt0.unwrap_or(""))?;
    let b = tuneadvice::parse_runtime(rt1.unwrap_or(""))?;
    let rates = tuneadvice::thread_rates(&a, &b, seconds);
    let g0 = graph_vectors(rt0.unwrap_or(""))?;
    let g1 = graph_vectors(rt1.unwrap_or(""))?;
    let busy = tuneadvice::busy_between(
        &tuneadvice::runtime_clocks(text_of(rt0)?)?,
        &tuneadvice::runtime_clocks(text_of(rt1)?)?,
    );
    let gv = |g: &[(i64, (i64, i64))], w: i64| {
        g.iter()
            .find(|(k, _)| *k == w)
            .map(|(_, v)| *v)
            .unwrap_or((0, 0))
    };
    let mut out = Vec::new();
    for (key, after) in &b {
        let ThreadKey::Worker(w) = *key else {
            continue;
        };
        let grown = a.get(key).map(|bf| after.vectors - bf.vectors).unwrap_or(0);
        let (c0, v0) = gv(&g0, w);
        let (c1, v1) = gv(&g1, w);
        out.push(WorkerRow {
            worker: w,
            pps: if seconds > 0.0 {
                float_to_int((grown.max(0) as f64 / seconds).round_ties_even())?
            } else {
                0
            },
            vectors_per_call: if c1 > c0 && v1 >= v0 {
                round_to((v1 - v0) as f64 / (c1 - c0) as f64, 2)
            } else {
                0.0
            },
            loops_per_second: float_to_int(rates[key].loops_per_second)?,
            busy: busy.get(&w).copied().unwrap_or(0.0),
        });
    }
    Ok(out)
}

/// A row per interface that has ever lost a packet to one of CARD_COUNTERS
/// (not a sub-interface, a TAP or the loopback):
/// {"name", "window": {counter: n}, "total": {counter: n}} - what grew in
/// the window beside what the box has counted since the dataplane started.
/// `c0`, `c1` are routes.parse_interface_counters() readings.
pub fn cards(c0: &Value, c1: &Value) -> PyResult<Vec<Value>> {
    let Some(c1) = c1.as_object() else {
        return Err(PyErrKind::Type("cards: c1 is not a dict".into()));
    };
    let mut names: Vec<&String> = c1.keys().collect();
    names.sort();
    let zero = json!(0);
    let empty = json!({});
    let mut out = Vec::new();
    for name in names {
        // The dataplane's own loopback and the TAPs are not cards: `local0`
        // read 1,286 transmit errors on the first production box.
        if name.contains('.') || ["local", "tap", "loop"].iter().any(|p| name.starts_with(p)) {
            continue;
        }
        let mut total = Map::new();
        for k in CARD_COUNTERS {
            total.insert(k.into(), json!(int_of(c1[name].get(k).unwrap_or(&zero))?));
        }
        if !total.values().any(truthy) {
            continue;
        }
        let before = c0.get(name.as_str()).unwrap_or(&empty);
        let mut window = Map::new();
        for k in CARD_COUNTERS {
            let t = total[k].as_i64().unwrap_or(0);
            let b = int_of(before.get(k).unwrap_or(&zero))?;
            window.insert(k.into(), json!((t - b).max(0)));
        }
        out.push(json!({"name": name, "total": total, "window": window}));
    }
    Ok(out)
}

/// The busiest worker and the floor of what it could carry:
/// {"worker", "busy", "pps", "floor"}; "floor" is None below MIN_BUSY. None
/// when there is no worker.
pub fn headroom(rows: &[Value]) -> PyResult<Option<Value>> {
    let Some(mut top) = rows.first() else {
        return Ok(None);
    };
    let rank =
        |r: &Value| -> PyResult<(f64, f64)> { Ok((num(key(r, "busy")?)?, num(key(r, "pps")?)?)) };
    let mut best = rank(top)?;
    for r in &rows[1..] {
        let k = rank(r)?;
        // max() keeps the first of equals: only a strictly greater key wins
        if k.0 > best.0 || (k.0 == best.0 && k.1 > best.1) {
            top = r;
            best = k;
        }
    }
    let busy = key(top, "busy")?;
    let pps = key(top, "pps")?;
    let floor = if num(busy)? >= MIN_BUSY {
        json!(float_to_int(num(pps)? / num(busy)?)?)
    } else {
        Value::Null
    };
    Ok(Some(
        json!({"worker": key(top, "worker")?, "busy": busy, "pps": pps,
                   "floor": floor}),
    ))
}

/// The whole reading as data: what render() draws and tests assert.
/// `seconds` is the caller's own value, kept as it was given; `secs` is it as
/// a number.
pub fn facts(
    rt0: Option<&str>,
    rt1: Option<&str>,
    c0: &Value,
    c1: &Value,
    buffers_text: Option<&str>,
    secs: f64,
    seconds: &Value,
) -> PyResult<Value> {
    let rows: Vec<Value> = workers(rt0, rt1, secs)?
        .iter()
        .map(|r| serde_json::to_value(r).expect("a row serializes"))
        .collect();
    let cards = cards(c0, c1)?;
    let buffers = serde_json::to_value(parse_buffers(buffers_text.unwrap_or(""))?)
        .expect("buffers serialize");
    let headroom = headroom(&rows)?.unwrap_or(Value::Null);
    Ok(json!({"seconds": seconds, "workers": rows, "cards": cards,
              "buffers": buffers, "headroom": headroom}))
}

/// The screen, every row inside WIDTH columns.
pub fn render(f: &Value) -> PyResult<Vec<String>> {
    let mut out = vec![format!(
        "forwarding load, measured over {} s (no counter cleared)",
        format(key(f, "seconds")?, ".1f")?
    )];
    let rows = key(f, "workers")?;
    if !truthy(rows) {
        out.push("  the dataplane has no worker threads to measure".into());
        return Ok(out);
    }
    out.push(format!(
        "  {:<8}{:>10}{:>14}{:>12}{:>8}",
        "worker", "pps in", "vectors/call", "loops/s", "busy"
    ));
    for r in rows.as_array().map(Vec::as_slice).unwrap_or(&[]) {
        out.push(format!(
            "  {}{}{}{}{}",
            format(key(r, "worker")?, "<8")?,
            format(key(r, "pps")?, ">10")?,
            format(key(r, "vectors_per_call")?, ">14.2f")?,
            format(key(r, "loops_per_second")?, ">12")?,
            format(key(r, "busy")?, ">8.1%")?
        ));
    }
    let h = key(f, "headroom")?;
    out.push(format!(
        "  busiest: worker {}, {} busy, {} pps in",
        format(key(h, "worker")?, "")?,
        format(key(h, "busy")?, ".1%")?,
        format(key(h, "pps")?, "")?
    ));
    if key(h, "floor")?.is_null() {
        out.push(format!(
            "  headroom: not estimated, the busiest worker is under {} busy",
            percent(MIN_BUSY, 0)
        ));
        out.push("    at this load a packet costs far more than it does under load, so".into());
        out.push(
            "    pps over busy would mean nothing; the ceiling is measured on the bench".into(),
        );
    } else {
        out.push(format!(
            "  headroom: it carries at least {} pps (a floor: the cost",
            format(key(h, "floor")?, "")?
        ));
        out.push("    of a packet falls as the vectors grow, so it carries more than this)".into());
    }
    let cards = key(f, "cards")?;
    if truthy(cards) {
        out.push("cards that lost packets before the graph saw them".into());
        for c in cards.as_array().map(Vec::as_slice).unwrap_or(&[]) {
            out.push(format!("  {}", format(key(c, "name")?, "")?));
            out.push(format!(
                "    {:<12}{:>22}{:>22}",
                "", "in the window", "since start"
            ));
            for k in CARD_COUNTERS {
                out.push(format!(
                    "    {:<12}{}{}",
                    k,
                    format(key(key(c, "window")?, k)?, ">22")?,
                    format(key(key(c, "total")?, k)?, ">22")?
                ));
            }
        }
    }
    let b = key(f, "buffers")?;
    if truthy(b) {
        let total = key(b, "total")?;
        out.push(if truthy(total) {
            let used = key(b, "used")?;
            format!(
                "buffers  {} of {} in use ({})",
                str_value(used),
                str_value(total),
                percent(num(used)? / num(total)?, 1)
            )
        } else {
            "buffers  none".into()
        });
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rt(polls: i64, taken: i64, active: i64, graph_col: &str) -> String {
        format!(
            "Thread 0 vpp_main (lcore 0)\n\
Time 10.0, 10.000000 sec internal node vector rate 0.00 loops/sec 315105.33\n\
Thread 1 vpp_wk_0 (lcore 1)\n\
Time 10.0, 10.000000 sec internal node vector rate 1.62 loops/sec 2223474.99\n\
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call\n\
bpa-out2in                       active        {active:>10}{active:>16}               0{graph_col:>16}            1.00\n\
dpdk-input                       polling       {polls:>10}{taken:>16}               0        3.00e2            0.00\n"
        )
    }

    #[test]
    fn parse_buffers_sums_the_pools() {
        let t = "Pool Name  Index NUMA  Size  Data Size  Total  Avail  Cached   Used\n\
default-numa-0  0  0  2496  2048  430184  405901  3616  20667\n\
default-numa-1  1  1  2496  2048  16  0  0  4\n";
        assert_eq!(
            parse_buffers(t).unwrap(),
            Buffers {
                total: Some(430200),
                used: Some(20671)
            }
        );
        assert_eq!(parse_buffers("").unwrap(), Buffers::default());
        assert_eq!(serde_json::to_value(Buffers::default()).unwrap(), json!({}));
    }

    #[test]
    fn graph_vectors_counts_active_nodes_only() {
        assert_eq!(
            graph_vectors(&rt(22_000_000, 2900, 2000, "1.00e3")).unwrap(),
            [(0, (2000, 2000))]
        );
        assert_eq!(graph_vectors("").unwrap(), []);
    }

    #[test]
    fn workers_reads_the_window() {
        let w = workers(
            Some(&rt(1_000_000, 100, 100, "1.00e3")),
            Some(&rt(3_200_000, 400, 400, "1.00e3")),
            10.0,
        )
        .unwrap();
        assert_eq!(w.len(), 1);
        assert_eq!(
            (w[0].worker, w[0].pps, w[0].loops_per_second),
            (0, 30, 220000)
        );
        assert_eq!(w[0].vectors_per_call, 1.0);
        // python3: loadview.workers() on the same two texts
        assert_eq!(w[0].busy, 0.7843);
        assert!(matches!(
            workers(None, Some(""), 1.0),
            Err(PyErrKind::Attribute(_))
        ));
        assert_eq!(workers(Some(""), Some(""), 0.0).unwrap(), []);
        // python3: a window too short for a float is OverflowError, not a number
        let (a, b) = (rt(10, 5, 0, "1.00e3"), rt(20, 9, 0, "1.00e3"));
        assert!(matches!(
            workers(Some(&a), Some(&b), 1e-320),
            Err(PyErrKind::Overflow(_))
        ));
    }

    #[test]
    fn cards_lists_only_cards_that_lost() {
        let c0 = json!({"ens16": {"rx-miss": 30, "tx-error": 424}});
        let c1 = json!({"ens16": {"rx-miss": 35, "tx-error": 424}, "ens16.3001": {},
                        "ens19": {}, "local0": {"tx-error": 1286}});
        let c = cards(&c0, &c1).unwrap();
        assert_eq!(c.len(), 1);
        assert_eq!(
            c[0]["window"],
            json!({"rx-miss": 5, "rx-no-buf": 0, "tx-error": 0})
        );
        assert_eq!(c[0]["total"]["tx-error"], json!(424));
        let back = cards(&json!({"a": {"rx-miss": 9}}), &json!({"a": {"rx-miss": 3}})).unwrap();
        assert_eq!(back[0]["window"]["rx-miss"], json!(0));
    }

    #[test]
    fn headroom_is_the_busiest_workers_floor() {
        assert_eq!(headroom(&[]).unwrap(), None);
        let rows = [
            json!({"worker": 0, "busy": 0.5, "pps": 100}),
            json!({"worker": 1, "busy": 0.5, "pps": 100}),
            json!({"worker": 2, "busy": 0.01, "pps": 900}),
        ];
        assert_eq!(
            headroom(&rows).unwrap().unwrap(),
            json!({"worker": 0, "busy": 0.5, "pps": 100, "floor": 200})
        );
        assert_eq!(headroom(&rows[2..]).unwrap().unwrap()["floor"], Value::Null);
        assert!(matches!(headroom(&[json!({})]), Err(PyErrKind::Key(_))));
    }

    #[test]
    fn facts_keeps_the_callers_seconds() {
        let f = facts(
            Some(""),
            Some(""),
            &json!({}),
            &json!({}),
            None,
            5.0,
            &json!(5),
        )
        .unwrap();
        assert_eq!(
            f,
            json!({"seconds": 5, "workers": [], "cards": [], "buffers": {}, "headroom": null})
        );
    }

    #[test]
    fn render_draws_the_reading() {
        let none = render(
            &json!({"seconds": 1, "workers": [], "cards": [], "buffers": {}, "headroom": null}),
        )
        .unwrap();
        assert_eq!(
            none,
            [
                "forwarding load, measured over 1.0 s (no counter cleared)",
                "  the dataplane has no worker threads to measure"
            ]
        );
        let rows = vec![json!({"worker": 3, "pps": 500, "vectors_per_call": 1.0,
                               "loops_per_second": 2000, "busy": 0.7123})];
        let f = json!({"seconds": 10.0, "workers": rows, "headroom": headroom(&rows).unwrap(),
                       "cards": [], "buffers": {"total": 1000, "used": 48}});
        let s = render(&f).unwrap();
        assert_eq!(
            s[2],
            "  3              500          1.00        2000   71.2%"
        );
        assert_eq!(s[3], "  busiest: worker 3, 71.2% busy, 500 pps in");
        assert_eq!(
            s[4],
            "  headroom: it carries at least 701 pps (a floor: the cost"
        );
        assert_eq!(s.last().unwrap(), "buffers  48 of 1000 in use (4.8%)");
    }
}
