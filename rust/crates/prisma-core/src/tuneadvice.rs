//! The readings of src/prismash/tuneadvice.py that loadview and cpuview are
//! built on (#678): `show runtime` per thread and per node, the rates and the
//! busy ratio between two of them, and a CPU list's spelling.
//!
//! Only these are ported, and only as Rust the other ports call: tuneadvice
//! itself is not a swapped module, and `import tuneadvice` still answers with
//! the Python. The docstrings there are the design; each function here
//! carries its own.

use crate::pyval::{float_text, int_text, py_re, round_to, rstrip, splitlines, strip, PyResult};
use regex::Regex;
use std::collections::BTreeMap;
use std::sync::LazyLock as Lazy;

/// `[0, 1, 2, 5] -> '0-2,5'`; '' for none.
pub fn cpu_spec(cpus: &[i64]) -> String {
    let mut cpus = cpus.to_vec();
    cpus.sort_unstable();
    cpus.dedup();
    let Some(&first) = cpus.first() else {
        return String::new();
    };
    let (mut runs, mut start, mut prev) = (Vec::new(), first, first);
    for &c in &cpus[1..] {
        if c == prev + 1 {
            prev = c;
            continue;
        }
        runs.push((start, prev));
        start = c;
        prev = c;
    }
    runs.push((start, prev));
    runs.iter()
        .map(|&(a, b)| {
            if a == b {
                a.to_string()
            } else {
                format!("{a}-{b}")
            }
        })
        .collect::<Vec<_>>()
        .join(",")
}

/// A thread of `show runtime`: the main thread, or worker `n`. Workers sort
/// before main, which Python never compares with them.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum ThreadKey {
    Worker(i64),
    Main,
}

/// One thread's reading of parse_runtime().
#[derive(Debug, Clone, Default, PartialEq)]
pub struct RuntimeThread {
    pub loops_hdr: Option<f64>,
    pub calls: i64,
    pub vectors: i64,
    pub polling: bool,
}

/// parse_runtime()'s dict; its order is not observable to any caller here.
pub type Runtime = BTreeMap<ThreadKey, RuntimeThread>;

pub(crate) static RT_ROW: Lazy<Regex> = Lazy::new(|| {
    py_re(
        r"^(.*?)\s+(\d+)\s+(\d+)\s+(\d+)\s+([\d.]+(?:e[-+]?\d+)?)\s+([\d.]+)\s*$",
        false,
    )
});
static RT_LOOPS: Lazy<Regex> = Lazy::new(|| py_re(r"loops/sec\s+([\d.]+(?:e[-+]?\d+)?)", false));
static RT_THREAD: Lazy<Regex> = Lazy::new(|| py_re(r"^Thread \d+ vpp_(main|wk_(\d+))", false));
pub(crate) static RT_WORKER: Lazy<Regex> = Lazy::new(|| py_re(r"^Thread \d+ vpp_wk_(\d+)", false));

/// `show runtime`, per thread: {"main" | worker: {"loops_hdr", "calls",
/// "vectors", "polling"}} - the header's own loops/sec (VPP's smoothed
/// rate), and the polling input nodes' cumulative calls (the most of any:
/// each runs once a loop) and vectors (their sum: what came in).
///
/// A box with no workers prints no `Thread` line, and its one block is the
/// main thread's.
pub fn parse_runtime(text: &str) -> PyResult<Runtime> {
    let mut out = Runtime::new();
    let mut cur: Option<ThreadKey> = None;
    for line in splitlines(text) {
        if let Some(m) = RT_THREAD.captures(line) {
            let key = if &m[1] == "main" {
                ThreadKey::Main
            } else {
                ThreadKey::Worker(int_text(&m[2])?)
            };
            out.entry(key).or_default();
            cur = Some(key);
            continue;
        }
        if line.starts_with("Time ") && cur.is_none() {
            out.entry(ThreadKey::Main).or_default();
            cur = Some(ThreadKey::Main);
        }
        let Some(key) = cur else {
            continue;
        };
        let t = out.get_mut(&key).expect("cur is always a key of out");
        if line.starts_with("Time ") {
            if let Some(h) = RT_LOOPS.captures(line) {
                t.loops_hdr = Some(float_text(&h[1])?);
                continue;
            }
        }
        let Some(r) = RT_ROW.captures(line) else {
            continue;
        };
        if matches!(strip(&r[1]), "Name" | "") {
            continue;
        }
        if !rstrip(&r[1]).ends_with("polling") {
            continue;
        }
        let (calls, vectors) = (int_text(&r[2])?, int_text(&r[3])?);
        t.polling = true;
        t.calls = t.calls.max(calls);
        t.vectors += vectors;
    }
    Ok(out)
}

/// One thread's rates from thread_rates().
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Rates {
    pub loops_per_second: f64,
    pub vectors_per_call: f64,
}

/// {"main" | worker: {"loops_per_second", "vectors_per_call"}} between two
/// parse_runtime() readings `seconds` apart: the polling calls' growth over
/// the window (the loop rate, measured, with no `clear runtime`), and the
/// packets per poll. A thread polling nothing keeps VPP's own header rate.
pub fn thread_rates(before: &Runtime, after: &Runtime, seconds: f64) -> BTreeMap<ThreadKey, Rates> {
    let mut out = BTreeMap::new();
    for (key, a) in after {
        let mut loops = a.loops_hdr.filter(|&l| l != 0.0).unwrap_or(0.0);
        let mut vpc = 0.0;
        if let Some(b) = before.get(key) {
            if a.polling && seconds > 0.0 && a.calls >= b.calls {
                let dc = a.calls - b.calls;
                loops = dc as f64 / seconds;
                vpc = if dc != 0 {
                    (a.vectors - b.vectors) as f64 / dc as f64
                } else {
                    0.0
                };
            }
        }
        // max(0.0, vpc): vpc when it is the greater, 0.0 otherwise (NaN too)
        let vpc = if vpc > 0.0 { vpc } else { 0.0 };
        out.insert(
            *key,
            Rates {
                loops_per_second: round_to(loops, 1),
                vectors_per_call: round_to(vpc, 2),
            },
        );
    }
    out
}

/// A node's row as runtime_clocks() keeps it: (state, calls, vectors, column).
pub type Node = (String, i64, i64, f64);

/// {node: row} in the order `show runtime` first printed each node; a node
/// printed twice keeps its first place and its last row, as a dict does.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Nodes(pub Vec<(String, Node)>);

impl Nodes {
    pub fn get(&self, name: &str) -> Option<&Node> {
        self.0.iter().find(|(n, _)| n == name).map(|(_, v)| v)
    }

    pub fn insert(&mut self, name: String, row: Node) {
        match self.0.iter_mut().find(|(n, _)| *n == name) {
            Some(slot) => slot.1 = row,
            None => self.0.push((name, row)),
        }
    }
}

/// One worker's runtime_clocks() reading. `nodes` is None for a bare
/// {"active", "all"} pair.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Clocks {
    pub active: f64,
    pub all: f64,
    pub nodes: Option<Nodes>,
}

/// Each worker's clocks out of `show runtime`: {worker: {"active", "all",
/// "nodes"}} - the clocks its graph nodes took (state `active`: they run
/// only with packets) and every node's, the input nodes' polling included,
/// since the dataplane started. A row's Packet-Clocks column is per vector
/// when the node had vectors, per call when it had none, so a node's clocks
/// are the column times the one it is per. "nodes" keeps each row as
/// (state, calls, vectors, column) for busy_between(), which must not
/// subtract two of those totals (#664).
/// The API's BusyMeter's since #533, here since #598 so the VTY's per-CPU
/// screen reads a worker's busy ratio with the same parser.
pub fn runtime_clocks(text: &str) -> PyResult<BTreeMap<i64, Clocks>> {
    let mut out: BTreeMap<i64, Clocks> = BTreeMap::new();
    let mut cur: Option<i64> = None;
    for line in splitlines(text) {
        if let Some(m) = RT_WORKER.captures(line) {
            let w = int_text(&m[1])?;
            out.entry(w).or_insert_with(|| Clocks {
                nodes: Some(Nodes::default()),
                ..Clocks::default()
            });
            cur = Some(w);
            continue;
        }
        if line.starts_with("Thread ") {
            cur = None;
            continue;
        }
        let Some(w) = cur else {
            continue;
        };
        let Some(r) = RT_ROW.captures(line) else {
            continue;
        };
        if matches!(strip(&r[1]), "Name" | "") {
            continue;
        }
        let head = rstrip(&r[1]);
        let state = if head.ends_with('"') {
            // head.rsplit('"', 2)[1]
            let parts: Vec<&str> = head.rsplitn(3, '"').collect();
            parts[parts.len() - 2]
        } else {
            *crate::pyval::split_ws(head)
                .last()
                .expect("head is not blank")
        };
        let (calls, vectors) = (int_text(&r[2])?, int_text(&r[3])?);
        let col = float_text(&r[5])?;
        let clocks = col * (if vectors != 0 { vectors } else { calls }) as f64;
        let c = out.get_mut(&w).expect("cur is always a key of out");
        c.all += clocks;
        if state == "active" {
            c.active += clocks;
        }
        c.nodes
            .get_or_insert_with(Nodes::default)
            .insert(head.to_string(), (state.to_string(), calls, vectors, col));
    }
    Ok(out)
}

/// (active, all) clocks one worker spent in the window between two of its
/// runtime_clocks() readings, from the integers `show runtime` prints
/// exactly - calls and vectors - and the column's cost per vector or per
/// call, which moves slowly.
///
/// NOT from the difference of two totals (#664). A total is the column,
/// printed to three digits, times a count that has grown for as long as the
/// dataplane has run: six hours in, the polling node's is 1.9e13 clocks, its
/// rounding is 2e10, and a five-second window holds 1e10. The difference was
/// measured at -1.4e10 to +2.1e10 on a box doing 14,000 packets a second,
/// which read 0% for a loaded worker and 100% for an idle one.
/// A node whose counters went back (`clear runtime` between the readings) is
/// counted from the second reading alone, which is then the window.
pub fn window_clocks(b: &Nodes, a: &Nodes) -> (f64, f64) {
    let (mut active, mut total) = (0.0, 0.0);
    for (name, (state, c1, v1, col)) in &a.0 {
        let (c0, v0) = b.get(name).map(|n| (n.1, n.2)).unwrap_or((0, 0));
        let (mut dc, mut dv) = (c1 - c0, v1 - v0);
        if dc < 0 || dv < 0 {
            dc = *c1;
            dv = *v1;
        }
        let clocks = if state == "active" {
            col * (if *v1 != 0 { dv } else { dc }) as f64
        } else {
            let per_call = if *c1 != 0 {
                col * (if *v1 != 0 { *v1 } else { *c1 }) as f64 / *c1 as f64
            } else {
                0.0
            };
            per_call * dc as f64
        };
        total += clocks;
        if state == "active" {
            active += clocks;
        }
    }
    (active, total)
}

/// The share of each worker's node time that went to its graph between two
/// runtime_clocks() readings: its packets past the input node, 0 to 1.
/// Not the receive in the input node itself, which is counted with the
/// polling it shares a node with, so a worker that cannot keep up reads
/// below 1 - the lab's worker saturated by a packet generator read 0.49.
/// By construction it cannot exceed 1: what the graph took over what the
/// graph and the polling took, both from _window_clocks() (#664).
/// A reading with no per-node rows (a bare {"active", "all"} pair) is the
/// plain ratio of its two differences.
pub fn busy_between(
    before: &BTreeMap<i64, Clocks>,
    after: &BTreeMap<i64, Clocks>,
) -> BTreeMap<i64, f64> {
    let empty = Clocks {
        nodes: Some(Nodes::default()),
        ..Clocks::default()
    };
    let mut out = BTreeMap::new();
    for (w, a) in after {
        let b = before.get(w).unwrap_or(&empty);
        let (work, total) = match (&a.nodes, &b.nodes) {
            (Some(an), Some(bn)) => window_clocks(bn, an),
            _ => (a.active - b.active, a.all - b.all),
        };
        let busy = if total > 0.0 {
            // min(1.0, max(0.0, r)) as Python picks: NaN loses both times
            let r = work / total;
            let r = if r > 0.0 { r } else { 0.0 };
            round_to(if r < 1.0 { r } else { 1.0 }, 4)
        } else {
            0.0
        };
        out.insert(*w, busy);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    const RT: &str = "Thread 0 vpp_main (lcore 0)\n\
Time 10.0, 10.000000 sec internal node vector rate 0.00 loops/sec 315105.33\n\
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call\n\
Thread 1 vpp_wk_0 (lcore 1)\n\
Time 10.0, 10.000000 sec internal node vector rate 1.62 loops/sec 2223474.99\n\
bpa-out2in                       active               100             200               0        1.00e3            2.00\n\
dpdk-input                       polling             1000              50               0        3.00e2            0.05\n\
tap-input                        polling             1000               0               0        2.00e2            0.00\n";

    #[test]
    fn cpu_spec_folds_runs() {
        assert_eq!(cpu_spec(&[5, 0, 1, 2, 2]), "0-2,5");
        assert_eq!(cpu_spec(&[]), "");
        assert_eq!(cpu_spec(&[3]), "3");
    }

    #[test]
    fn parse_runtime_reads_polling_nodes() {
        let r = parse_runtime(RT).unwrap();
        assert_eq!(r[&ThreadKey::Main].loops_hdr, Some(315105.33));
        assert!(!r[&ThreadKey::Main].polling);
        let w = &r[&ThreadKey::Worker(0)];
        assert_eq!((w.calls, w.vectors, w.polling), (1000, 50, true));
        // no Thread line: the one block is main's
        let bare = parse_runtime("Time 1.0, loops/sec 5.00\n").unwrap();
        assert_eq!(bare[&ThreadKey::Main].loops_hdr, Some(5.0));
        assert!(parse_runtime("Thread 0 vpp_main\nTime 1, loops/sec 1.2.3").is_err());
    }

    #[test]
    fn thread_rates_are_growth_over_the_window() {
        let a = parse_runtime(RT).unwrap();
        let mut b = a.clone();
        let w = b.get_mut(&ThreadKey::Worker(0)).unwrap();
        w.calls += 2000;
        w.vectors += 30;
        let r = thread_rates(&a, &b, 10.0);
        assert_eq!(r[&ThreadKey::Worker(0)].loops_per_second, 200.0);
        assert_eq!(r[&ThreadKey::Worker(0)].vectors_per_call, 0.01);
        assert_eq!(r[&ThreadKey::Main].loops_per_second, 315105.3);
    }

    #[test]
    fn runtime_clocks_keeps_each_node() {
        let c = runtime_clocks(RT).unwrap();
        let w = &c[&0];
        assert_eq!(w.active, 2e5);
        assert_eq!(w.all, 2e5 + 1.5e4 + 2e5);
        let n = w.nodes.as_ref().unwrap();
        assert_eq!(n.0[0].0, "bpa-out2in                       active");
        assert_eq!(n.0[1].1 .0, "polling");
        let q = runtime_clocks("Thread 1 vpp_wk_3 (lcore 1)\nfoo \"bar\"   1  1  0  1.0  1.0\n")
            .unwrap();
        assert_eq!(q[&3].nodes.as_ref().unwrap().0[0].1 .0, "bar");
    }

    #[test]
    fn window_clocks_prices_the_window_not_the_totals() {
        let mut b = Nodes::default();
        b.insert("g".into(), ("active".into(), 10, 10, 100.0));
        b.insert("p".into(), ("polling".into(), 100, 0, 50.0));
        let mut a = Nodes::default();
        a.insert("g".into(), ("active".into(), 20, 30, 100.0));
        a.insert("p".into(), ("polling".into(), 200, 0, 50.0));
        assert_eq!(window_clocks(&b, &a), (2000.0, 7000.0));
        // counters that went back: the second reading is the window
        assert_eq!(window_clocks(&a, &b), (1000.0, 6000.0));
    }

    #[test]
    fn busy_between_is_a_clamped_ratio() {
        let mut b = Nodes::default();
        b.insert("g".into(), ("active".into(), 0, 0, 100.0));
        let mut a = Nodes::default();
        a.insert("g".into(), ("active".into(), 1, 1, 100.0));
        a.insert("p".into(), ("polling".into(), 3, 0, 100.0));
        let before = BTreeMap::from([(
            0,
            Clocks {
                nodes: Some(b),
                ..Clocks::default()
            },
        )]);
        let after = BTreeMap::from([(
            0,
            Clocks {
                nodes: Some(a),
                ..Clocks::default()
            },
        )]);
        assert_eq!(busy_between(&before, &after)[&0], 0.25);
        let bare = BTreeMap::from([(
            1,
            Clocks {
                active: 3.0,
                all: 9.0,
                nodes: None,
            },
        )]);
        assert_eq!(busy_between(&BTreeMap::new(), &bare)[&1], 0.3333);
        assert_eq!(busy_between(&bare, &bare)[&1], 0.0);
    }
}
