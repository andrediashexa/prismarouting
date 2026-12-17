//! prisma_native.cpuview: what src/prismash/cpuview.py exposes, over prisma_core::cpuview.

use crate::{err, to_py, value};
use prisma_core::cpuview::{self, CpuEntry, Topology};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyTuple};
use serde_json::Value;

/// `d.get(k)`, None for an absent key and for a None value alike.
fn get<'py>(d: &Bound<'py, PyAny>, k: &str) -> PyResult<Option<Bound<'py, PyAny>>> {
    let v = d.call_method1("get", (k,))?;
    Ok(if v.is_none() { None } else { Some(v) })
}

/// `d.get(k)` when it is truthy: the `or` of `d.get(k) or {}`.
fn truthy<'py>(d: &Bound<'py, PyAny>, k: &str) -> PyResult<Option<Bound<'py, PyAny>>> {
    Ok(match get(d, k)? {
        Some(v) if v.is_truthy()? => Some(v),
        _ => None,
    })
}

/// A dict keyed by CPU number, as (cpu, value) pairs in its order.
fn by_cpu<'py>(d: Option<&Bound<'py, PyAny>>) -> PyResult<Vec<(i64, Bound<'py, PyAny>)>> {
    let mut out = Vec::new();
    if let Some(d) = d.filter(|d| d.is_truthy().unwrap_or(false)) {
        for kv in d.call_method0("items")?.try_iter()? {
            let (k, v): (i64, Bound<'py, PyAny>) = kv?.extract()?;
            out.push((k, v));
        }
    }
    Ok(out)
}

fn values(pairs: Vec<(i64, Bound<'_, PyAny>)>) -> PyResult<Vec<(i64, Value)>> {
    pairs
        .into_iter()
        .map(|(k, v)| Ok((k, value(&v)?)))
        .collect()
}

#[pyfunction]
fn cpu_model(cpuinfo: Option<&str>) -> String {
    cpuview::cpu_model(cpuinfo.unwrap_or(""))
}

#[pyfunction]
#[pyo3(signature = (topology, planes, model = String::new(), workers = None))]
fn topology_fields<'py>(
    py: Python<'py>,
    topology: &Bound<'py, PyAny>,
    planes: &Bound<'py, PyAny>,
    model: String,
    workers: Option<Vec<i64>>,
) -> PyResult<Bound<'py, PyAny>> {
    let scalar = |k: &str| -> PyResult<Value> {
        get(topology, k)?
            .map(|v| value(&v))
            .transpose()
            .map(Option::unwrap_or_default)
    };
    let mut cpus = Vec::new();
    for (c, v) in by_cpu(truthy(topology, "cpus")?.as_ref())? {
        let mut e = CpuEntry::default();
        if v.is_truthy()? {
            e.socket = get(&v, "socket")?.map(|x| x.extract()).transpose()?;
            e.core = get(&v, "core")?.map(|x| x.extract()).transpose()?;
            e.node = get(&v, "node")?.map(|x| x.extract()).transpose()?;
            e.siblings = get(&v, "siblings")?.map(|x| x.extract()).transpose()?;
        }
        cpus.push((c, e));
    }
    let t = Topology {
        online: truthy(topology, "online")?
            .map(|o| o.extract())
            .transpose()?,
        sockets: scalar("sockets")?,
        cores: scalar("cores")?,
        nodes: scalar("nodes")?,
        cpus,
    };
    let planes = values(by_cpu(Some(planes))?)?;
    let f =
        cpuview::topology_fields(&t, &planes, &model, &workers.unwrap_or_default()).map_err(err)?;
    to_py(py, &f)
}

#[pyfunction]
#[pyo3(signature = (window, ms, threads = None))]
fn usage_rows<'py>(
    py: Python<'py>,
    window: &Bound<'py, PyAny>,
    ms: &Bound<'py, PyAny>,
    threads: Option<&Bound<'py, PyAny>>,
) -> PyResult<Bound<'py, PyAny>> {
    let window = values(by_cpu(Some(window))?)?;
    let threads = values(by_cpu(threads)?)?;
    to_py(
        py,
        &cpuview::usage_rows(&window, &value(ms)?, &threads).map_err(err)?,
    )
}

#[pyfunction]
#[pyo3(name = "_plane")]
fn plane<'py>(py: Python<'py>, row: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &cpuview::plane(&value(row)?).map_err(err)?)
}

#[pyfunction]
#[pyo3(name = "_dash")]
fn dash(v: &Bound<'_, PyAny>) -> PyResult<String> {
    cpuview::dash(&value(v)?).map_err(err)
}

#[pyfunction]
#[pyo3(name = "_wrap", signature = (text, indent = ""))]
fn wrap(text: &str, indent: &str) -> Vec<String> {
    cpuview::wrap_width(text, indent)
}

#[pyfunction]
#[pyo3(name = "render")]
fn cpu_render(facts: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    cpuview::render(&value(facts)?).map_err(err)
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    for f in [
        wrap_pyfunction!(cpu_model, m)?,
        wrap_pyfunction!(topology_fields, m)?,
        wrap_pyfunction!(usage_rows, m)?,
        wrap_pyfunction!(plane, m)?,
        wrap_pyfunction!(dash, m)?,
        wrap_pyfunction!(wrap, m)?,
        wrap_pyfunction!(cpu_render, m)?,
    ] {
        m.add_function(f)?;
    }
    m.add("WIDTH", cpuview::WIDTH)?;
    m.add("PLANES", PyTuple::new(py, cpuview::PLANES)?)?;
    let said = PyDict::new(py);
    for (k, v) in cpuview::SAID {
        said.set_item(k, v)?;
    }
    m.add("_SAID", said)?;
    Ok(())
}
