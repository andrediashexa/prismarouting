//! The box's CPUs, one by one (#598): the topology - model, sockets, physical
//! cores, threads a core, NUMA nodes, and each logical CPU's socket, core,
//! node, HT siblings and plane - and the usage of each over a window. Port of
//! src/prismash/cpuview.py; the module documentation there is the design (one
//! reader, what busy means), and holds here unchanged.
//!
//! Nothing here reads a file: the Shell and the API's sampler read, and these
//! decide and draw.

use crate::pyval::{
    float_of, format, int_of, key, num, py_eq, rstrip, split_ws, splitlines, str_value, strip,
    truthy, wrap, PyErrKind, PyResult,
};
use crate::tuneadvice::cpu_spec;
use serde::Serialize;
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};

pub const WIDTH: usize = 79;

/// The planes, as GetSystem says them, and as the screen does.
pub const PLANES: [&str; 4] = ["control-plane", "main", "worker", "none"];

/// How the screen says a plane that is not a worker.
pub const SAID: [(&str, &str); 3] = [
    ("control-plane", "control plane"),
    ("main", "main thread"),
    ("none", "none"),
];

/// The CPU's model name, from /proc/cpuinfo's first `model name` line;
/// "" when there is none (an ARM kernel prints none, and a guess here would
/// be a model the box does not have).
pub fn cpu_model(cpuinfo: &str) -> String {
    for line in splitlines(cpuinfo) {
        let (k, v) = line.split_once(':').unwrap_or((line, ""));
        if strip(k) == "model name" && !strip(v).is_empty() {
            return split_ws(v).join(" ");
        }
    }
    String::new()
}

/// One CPU of tuneadvice.cpu_topology()'s "cpus"; None where the key is
/// absent (or, for node and siblings, None).
#[derive(Debug, Clone, Default, PartialEq)]
pub struct CpuEntry {
    pub socket: Option<i64>,
    pub core: Option<i64>,
    pub node: Option<i64>,
    pub siblings: Option<Vec<i64>>,
}

/// tuneadvice.cpu_topology()'s reading, as far as topology_fields() reads it.
/// `online` is None where it was absent or empty; `cpus` is in its order.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Topology {
    pub online: Option<Vec<i64>>,
    pub sockets: Value,
    pub cores: Value,
    pub nodes: Value,
    pub cpus: Vec<(i64, CpuEntry)>,
}

#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct SocketCores {
    pub socket: i64,
    pub physical_cores: i64,
    pub logical_cpus: i64,
}

#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct CpuRow {
    pub cpu: i64,
    pub socket: i64,
    pub core: i64,
    pub numa_node: i64,
    pub siblings: Vec<i64>,
    pub plane: Value,
    pub worker: i64,
}

/// CpuTopology's fields, in the dict's order.
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct TopologyFields {
    pub model: String,
    pub sockets: i64,
    pub physical_cores: i64,
    pub threads_per_core: i64,
    pub numa_nodes: i64,
    pub logical_cpus: i64,
    pub socket_cores: Vec<SocketCores>,
    pub cpus: Vec<CpuRow>,
}

/// `int(v or 0)`.
fn int_or_zero(v: &Value) -> PyResult<i64> {
    if truthy(v) {
        int_of(v)
    } else {
        Ok(0)
    }
}

/// CpuTopology's fields from tuneadvice.cpu_topology() and cpu_planes():
/// the totals, the cores of each socket, and a row per online CPU - its
/// socket, core and node (-1 where /sys did not say), its HT siblings but
/// itself, its plane, and its worker number (-1 for no worker).
///
/// threads_per_core is the largest sibling group, not online / cores: a
/// box with SMT and one sibling offline has 2 threads a core where it has
/// them, and the division would say 1.5.
pub fn topology_fields(
    topology: &Topology,
    planes: &[(i64, Value)],
    model: &str,
    workers: &[i64],
) -> PyResult<TopologyFields> {
    let cpus = &topology.cpus;
    let mut online: Vec<i64> = match &topology.online {
        Some(o) if !o.is_empty() => o.clone(),
        _ => cpus.iter().map(|(c, _)| *c).collect(),
    };
    online.sort_unstable();
    let mut wid: BTreeMap<i64, i64> = BTreeMap::new();
    for (i, c) in workers.iter().enumerate() {
        wid.insert(*c, i as i64);
    }
    let missing = |k: &str| PyErrKind::Key(format!("'{k}'"));
    let mut sockets: BTreeMap<i64, (BTreeSet<i64>, i64)> = BTreeMap::new();
    for (_, v) in cpus {
        let s = sockets
            .entry(v.socket.ok_or_else(|| missing("socket"))?)
            .or_default();
        s.0.insert(v.core.ok_or_else(|| missing("core"))?);
        s.1 += 1;
    }
    let none = CpuEntry::default();
    let mut rows = Vec::new();
    for &c in &online {
        // the last entry of a CPU listed twice, as a dict keeps it
        let v = cpus
            .iter()
            .rev()
            .find(|(k, _)| *k == c)
            .map(|(_, v)| v)
            .unwrap_or(&none);
        rows.push(CpuRow {
            cpu: c,
            socket: v.socket.unwrap_or(-1),
            core: v.core.unwrap_or(-1),
            numa_node: v.node.unwrap_or(-1),
            siblings: v
                .siblings
                .iter()
                .flatten()
                .copied()
                .filter(|&x| x != c)
                .collect(),
            plane: planes
                .iter()
                .rev()
                .find(|(k, _)| *k == c)
                .map(|(_, p)| p.clone())
                .unwrap_or_else(|| json!("none")),
            worker: wid.get(&c).copied().unwrap_or(-1),
        });
    }
    let mut threads_per_core = 0i64;
    for (_, v) in cpus {
        let n = v
            .siblings
            .as_ref()
            .ok_or_else(|| missing("siblings"))?
            .len() as i64;
        threads_per_core = threads_per_core.max(n);
    }
    Ok(TopologyFields {
        model: model.to_string(),
        sockets: int_or_zero(&topology.sockets)?,
        physical_cores: int_or_zero(&topology.cores)?,
        threads_per_core,
        numa_nodes: int_or_zero(&topology.nodes)?,
        logical_cpus: online.len() as i64,
        socket_cores: sockets
            .into_iter()
            .map(|(s, (cores, n))| SocketCores {
                socket: s,
                physical_cores: cores.len() as i64,
                logical_cpus: n,
            })
            .collect(),
        cpus: rows,
    })
}

/// One CpuUsage row.
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct UsageRow {
    pub cpu: i64,
    pub busy_percent: f64,
    pub steal_percent: f64,
    pub polling: bool,
    pub busy_ratio: f64,
    pub window_ms: i64,
}

/// CpuUsage rows from a tuneadvice.cpu_window() reading `ms` milliseconds
/// long: each CPU's busy and steal in percent, and - for a CPU a VPP thread
/// runs on, `threads` {cpu: {"polling", "busy_ratio"}} - whether that
/// thread polls, and a worker's busy ratio (0 for the main thread, which
/// VPP measures none for).
pub fn usage_rows(
    window: &[(i64, Value)],
    ms: &Value,
    threads: &[(i64, Value)],
) -> PyResult<Vec<UsageRow>> {
    let mut cpus: Vec<&(i64, Value)> = window.iter().collect();
    cpus.sort_by_key(|(c, _)| *c);
    let empty = json!({});
    let mut out = Vec::new();
    for (c, w) in cpus {
        let t = threads
            .iter()
            .rev()
            .find(|(k, _)| k == c)
            .map(|(_, t)| t)
            .filter(|t| truthy(t))
            .unwrap_or(&empty);
        let ratio = t.get("busy_ratio").filter(|r| truthy(r));
        out.push(UsageRow {
            cpu: *c,
            busy_percent: float_of(key(w, "busy")?)?,
            steal_percent: float_of(key(w, "steal")?)?,
            polling: t.get("polling").is_some_and(truthy),
            busy_ratio: ratio.map(float_of).transpose()?.unwrap_or(0.0),
            window_ms: int_of(ms)?,
        });
    }
    Ok(out)
}

/// A CPU's plane, said: "worker 3", "main thread", "control plane".
pub fn plane(row: &Value) -> PyResult<Value> {
    let p = key(row, "plane")?;
    if p == "worker" && num(key(row, "worker")?)? >= 0.0 {
        return Ok(json!(format!("worker {}", str_value(key(row, "worker")?))));
    }
    Ok(SAID
        .iter()
        .find(|(k, _)| p == k)
        .map(|(_, s)| json!(s))
        .unwrap_or_else(|| p.clone()))
}

/// A topology number, or "-" for one /sys did not give (-1).
pub fn dash(v: &Value) -> PyResult<String> {
    Ok(if num(v)? < 0.0 {
        "-".into()
    } else {
        str_value(v)
    })
}

/// `text` wrapped to WIDTH.
pub fn wrap_width(text: &str, indent: &str) -> Vec<String> {
    wrap(text, WIDTH, indent, indent)
}

/// `d.get(k) or {}` / `or []`: the value when it is truthy.
fn truthy_get<'a>(d: &'a Value, k: &str) -> Option<&'a Value> {
    d.get(k).filter(|v| truthy(v))
}

/// `show system cpu cores`, as rows no wider than WIDTH, from {"topology":
/// topology_fields(), "usage": usage_rows(), "said": where the usage is
/// from}. A CPU with no usage row reads "-": not measured, never 0.
pub fn render(facts: &Value) -> PyResult<Vec<String>> {
    let empty = json!({});
    let zero = json!(0);
    let t = truthy_get(facts, "topology").unwrap_or(&empty);
    let list = |v: Option<&'_ Value>| -> Vec<Value> {
        v.and_then(Value::as_array).cloned().unwrap_or_default()
    };
    let usage = list(truthy_get(facts, "usage"));
    let mut uses: Vec<(&Value, &Value)> = Vec::new();
    for u in &usage {
        uses.push((key(u, "cpu")?, u));
    }
    let mut out = vec![truthy_get(t, "model")
        .map(str_value)
        .unwrap_or_else(|| "CPU model not reported by the kernel".into())];
    let socket_cores = list(truthy_get(t, "socket_cores"));
    let mut per: Vec<&Value> = Vec::new();
    for s in &socket_cores {
        let p = key(s, "physical_cores")?;
        if !per.iter().any(|q| py_eq(q, p)) {
            per.push(p);
        }
    }
    per.sort_by(|a, b| num(a).unwrap_or(0.0).total_cmp(&num(b).unwrap_or(0.0)));
    let get0 = |k: &str| t.get(k).unwrap_or(&zero);
    let each = if per.len() == 1 && num(get0("sockets"))? > 1.0 {
        format!(" ({} a socket)", str_value(per[0]))
    } else if per.len() > 1 {
        let mut parts = Vec::new();
        for s in list(Some(key(t, "socket_cores")?)) {
            parts.push(format!(
                "{} on socket {}",
                str_value(key(&s, "physical_cores")?),
                str_value(key(&s, "socket")?)
            ));
        }
        format!(" ({})", parts.join(", "))
    } else {
        String::new()
    };
    out.extend(wrap_width(
        &format!(
            "{} socket(s), {} physical core(s){each}, {} thread(s) a core, {} NUMA node(s), {} CPU(s) online",
            format(get0("sockets"), "")?,
            format(get0("physical_cores"), "")?,
            format(get0("threads_per_core"), "")?,
            format(get0("numa_nodes"), "")?,
            format(get0("logical_cpus"), "")?
        ),
        "",
    ));
    out.extend(wrap_width(
        &truthy_get(facts, "said").map(str_value).unwrap_or_default(),
        "",
    ));
    out.extend(wrap_width(
        "busy is user, nice, system, irq and softirq; steal is apart. A polling VPP \
         thread's CPU reads ~100% busy whatever it forwards: a worker's load is VPP's \
         own busy ratio, under VPP.",
        "",
    ));
    out.push(String::new());
    out.push(format!(
        "  {:>3} {:>4} {:>4} {:>4}  {:<10} {:<13} {:>6} {:>6}  VPP",
        "cpu", "sock", "core", "node", "siblings", "plane", "busy", "steal"
    ));
    for r in list(truthy_get(t, "cpus")) {
        let cpu = key(&r, "cpu")?;
        let u = uses
            .iter()
            .rev()
            .find(|(c, _)| py_eq(c, cpu))
            .map(|(_, u)| *u);
        let sibs = list(Some(key(&r, "siblings")?))
            .iter()
            .map(int_of)
            .collect::<PyResult<Vec<i64>>>()?;
        let mut sib = cpu_spec(&sibs);
        if sib.is_empty() {
            sib = "-".into();
        }
        if sib.chars().count() > 10 {
            sib = sib.chars().take(9).collect::<String>() + "+";
        }
        let mut vpp = String::new();
        if let Some(u) = u.filter(|u| truthy(u)) {
            if truthy(key(u, "polling")?) {
                vpp = if key(&r, "plane")? == "worker" {
                    format!("polling {}", format(key(u, "busy_ratio")?, ".0%")?)
                } else {
                    "polling".into()
                };
            }
        }
        let busy = match u.filter(|u| truthy(u)) {
            Some(u) => (
                format!("{}%", format(key(u, "busy_percent")?, ".1f")?),
                format!("{}%", format(key(u, "steal_percent")?, ".1f")?),
            ),
            None => ("-".into(), "-".into()),
        };
        let line = format!(
            "  {} {:>4} {:>4} {:>4}  {:<10} {} {:>6} {:>6}  {vpp}",
            format(cpu, ">3")?,
            dash(key(&r, "socket")?)?,
            dash(key(&r, "core")?)?,
            dash(key(&r, "numa_node")?)?,
            sib,
            format(&plane(&r)?, "<13")?,
            busy.0,
            busy.1
        );
        out.push(rstrip(&line).to_string());
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn entry(socket: i64, core: i64, node: i64, siblings: &[i64]) -> CpuEntry {
        CpuEntry {
            socket: Some(socket),
            core: Some(core),
            node: Some(node),
            siblings: Some(siblings.to_vec()),
        }
    }

    fn half() -> Topology {
        Topology {
            online: Some(vec![0, 1, 2]),
            sockets: json!(1),
            cores: json!(2),
            nodes: json!(1),
            cpus: vec![
                (0, entry(0, 0, 0, &[0, 2])),
                (2, entry(0, 0, 0, &[0, 2])),
                (1, entry(0, 1, 0, &[1])),
            ],
        }
    }

    #[test]
    fn cpu_model_reads_the_first_model_name() {
        assert_eq!(
            cpu_model("processor\t: 0\nmodel name\t:  Xeon   E5 \nmodel name: other"),
            "Xeon E5"
        );
        assert_eq!(cpu_model("CPU part\t: 0xd08\n"), "");
        assert_eq!(cpu_model("model name\t:\n"), "");
    }

    #[test]
    fn topology_fields_counts_and_rows() {
        let f = topology_fields(&half(), &[(0, json!("worker"))], "M", &[0]).unwrap();
        assert_eq!(
            (
                f.sockets,
                f.physical_cores,
                f.threads_per_core,
                f.numa_nodes,
                f.logical_cpus
            ),
            (1, 2, 2, 1, 3)
        );
        assert_eq!(
            f.socket_cores,
            [SocketCores {
                socket: 0,
                physical_cores: 2,
                logical_cpus: 3
            }]
        );
        assert_eq!(f.cpus[0].siblings, [2]);
        assert_eq!(
            (f.cpus[0].plane.clone(), f.cpus[0].worker),
            (json!("worker"), 0)
        );
        assert_eq!(
            (f.cpus[1].plane.clone(), f.cpus[1].worker),
            (json!("none"), -1)
        );
        let bare = Topology {
            online: Some(vec![0, 1]),
            ..Topology::default()
        };
        let b = topology_fields(&bare, &[], "", &[]).unwrap();
        assert_eq!(
            (b.cpus[1].socket, b.cpus[1].numa_node, b.threads_per_core),
            (-1, -1, 0)
        );
        let broken = Topology {
            cpus: vec![(0, CpuEntry::default())],
            ..Topology::default()
        };
        assert!(matches!(
            topology_fields(&broken, &[], "", &[]),
            Err(PyErrKind::Key(_))
        ));
    }

    #[test]
    fn usage_rows_in_percent() {
        let w = [
            (2, json!({"busy": 97.0, "steal": 3})),
            (0, json!({"busy": 12, "steal": 0.0})),
        ];
        let u = usage_rows(
            &w,
            &json!(1000.5),
            &[(2, json!({"polling": true, "busy_ratio": 0.4}))],
        )
        .unwrap();
        assert_eq!(
            u[0],
            UsageRow {
                cpu: 0,
                busy_percent: 12.0,
                steal_percent: 0.0,
                polling: false,
                busy_ratio: 0.0,
                window_ms: 1000
            }
        );
        assert_eq!(
            (u[1].polling, u[1].busy_ratio, u[1].steal_percent),
            (true, 0.4, 3.0)
        );
    }

    #[test]
    fn plane_and_dash_say_it() {
        assert_eq!(
            plane(&json!({"plane": "worker", "worker": 3})).unwrap(),
            json!("worker 3")
        );
        assert_eq!(
            plane(&json!({"plane": "worker", "worker": -1})).unwrap(),
            json!("worker")
        );
        assert_eq!(
            plane(&json!({"plane": "main", "worker": -1})).unwrap(),
            json!("main thread")
        );
        assert_eq!(dash(&json!(-1)).unwrap(), "-");
        assert_eq!(dash(&json!(0)).unwrap(), "0");
    }

    #[test]
    fn wrap_width_is_79() {
        assert_eq!(wrap_width(&"x ".repeat(50), "").len(), 2);
        assert!(wrap_width(&("y".repeat(30) + &" z".repeat(40)), "  ")
            .iter()
            .all(|l| l.chars().count() <= 79));
    }

    #[test]
    fn render_draws_each_cpu() {
        let f = serde_json::to_value(
            topology_fields(&half(), &[(0, json!("worker"))], "M", &[0]).unwrap(),
        )
        .unwrap();
        let u = serde_json::to_value(
            usage_rows(
                &[(0, json!({"busy": 97.0, "steal": 3.0}))],
                &json!(1000),
                &[(0, json!({"polling": true, "busy_ratio": 0.4}))],
            )
            .unwrap(),
        )
        .unwrap();
        let s = render(&json!({"topology": f, "usage": u, "said": "measured"})).unwrap();
        assert_eq!(s[0], "M");
        assert_eq!(
            s[1],
            "1 socket(s), 2 physical core(s), 2 thread(s) a core, 1 NUMA node(s), 3 CPU(s)"
        );
        assert_eq!((s[2].as_str(), s[3].as_str()), ("online", "measured"));
        assert!(s.contains(
            &"    0    0    0    0  2          worker 0       97.0%   3.0%  polling 40%"
                .to_string()
        ));
        assert!(
            s.contains(&"    1    0    1    0  -          none               -      -".to_string())
        );
        assert_eq!(
            render(&json!({})).unwrap().first().cloned(),
            Some("CPU model not reported by the kernel".into())
        );
    }
}
