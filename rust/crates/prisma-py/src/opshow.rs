//! prisma_native.opshow: what src/prismash/opshow.py exposes, over prisma_core::opshow.

use crate::{err, to_py, value};
use prisma_core::opshow;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList, PyString, PyTuple};

macro_rules! fields_fn {
    ($name:ident, $core:path) => {
        #[pyfunction]
        fn $name<'py>(py: Python<'py>, facts: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyAny>> {
            to_py(py, &$core(&value(facts)?).map_err(err)?)
        }
    };
}
fields_fn!(ospf_fields, opshow::ospf_fields);
fields_fn!(isis_fields, opshow::isis_fields);
fields_fn!(hardware_fields, opshow::hardware_fields);

#[pyfunction]
fn bfd_fields<'py>(py: Python<'py>, facts: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &opshow::bfd_fields(&value(facts)?))
}

#[pyfunction]
fn bfd_session_fields<'py>(py: Python<'py>, s: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &opshow::bfd_session_fields(&value(s)?))
}

#[pyfunction]
#[pyo3(name = "_target")]
fn op_target<'py>(py: Python<'py>, rest: &str) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &opshow::target(rest))
}

#[pyfunction]
#[pyo3(name = "_count")]
fn op_count(d: &Bound<'_, PyAny>, key: &str) -> PyResult<i64> {
    let v = value(d)?;
    Ok(opshow::int_or(v.get(key), 0).max(0))
}

#[pyfunction]
fn parse_routing_logging<'py>(py: Python<'py>, text: &str) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &opshow::parse_routing_logging(text))
}

#[pyfunction]
fn probe_line<'py>(py: Python<'py>, tool: &str, line: &str) -> PyResult<Bound<'py, PyTuple>> {
    let (kind, fields) = opshow::probe_line(tool, line).map_err(err)?;
    let fields = match fields {
        Some(f) => to_py(py, &f)?,
        None => py.None().into_bound(py),
    };
    let kind = match kind {
        Some(k) => PyString::new(py, k).into_any(),
        None => py.None().into_bound(py),
    };
    PyTuple::new(py, [kind, fields])
}

#[pyfunction]
fn probe_end<'py>(
    py: Python<'py>,
    tool: &str,
    text: &str,
    rc: Option<i64>,
) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &opshow::probe_end(tool, text, rc).map_err(err)?)
}

#[pyfunction]
fn bfd_peer<'py>(py: Python<'py>, text: &str) -> PyResult<Bound<'py, PyTuple>> {
    let (a, why) = opshow::bfd_peer(text);
    PyTuple::new(
        py,
        [
            a.into_pyobject(py)?.into_any(),
            why.into_pyobject(py)?.into_any(),
        ],
    )
}

#[pyfunction]
fn bfd_only<'py>(
    py: Python<'py>,
    fields: &Bound<'py, PyAny>,
    peer: &str,
) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &opshow::bfd_only(&value(fields)?, peer).map_err(err)?)
}

#[pyfunction]
fn bfd_interval(seconds: i64) -> Option<i64> {
    opshow::bfd_interval(seconds)
}

#[pyfunction]
fn bfd_key<'py>(py: Python<'py>, f: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyTuple>> {
    let k = opshow::bfd_key(&value(f)?).map_err(err)?;
    let items: Vec<Bound<'py, PyAny>> = k.iter().map(|v| to_py(py, v)).collect::<PyResult<_>>()?;
    PyTuple::new(py, items)
}

#[pyfunction]
fn bfd_changes<'py>(
    py: Python<'py>,
    prev: Option<&Bound<'py, PyAny>>,
    cur: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyList>> {
    let prev = prev.map(value).transpose()?;
    let out = opshow::bfd_changes(prev.as_ref(), &value(cur)?).map_err(err)?;
    let mut items = Vec::new();
    for (kind, fields, before) in out {
        let fields = match fields {
            Some(f) => to_py(py, &f)?,
            None => py.None().into_bound(py),
        };
        items.push(PyTuple::new(
            py,
            [
                PyString::new(py, kind).into_any(),
                fields,
                to_py(py, &before)?,
            ],
        )?);
    }
    PyList::new(py, items)
}

/// Chunks in, whole lines out: opshow.LineSplitter.
#[pyclass(name = "LineSplitter")]
struct LineSplitter {
    inner: opshow::LineSplitter,
}

#[pymethods]
impl LineSplitter {
    #[new]
    fn new() -> Self {
        Self {
            inner: opshow::LineSplitter::new(),
        }
    }

    #[getter]
    fn buf(&self) -> String {
        self.inner.buf.clone()
    }

    fn feed(&mut self, chunk: &str) -> Vec<String> {
        self.inner.feed(chunk)
    }

    fn rest(&mut self) -> Vec<String> {
        self.inner.rest()
    }
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    for f in [
        wrap_pyfunction!(ospf_fields, m)?,
        wrap_pyfunction!(isis_fields, m)?,
        wrap_pyfunction!(hardware_fields, m)?,
        wrap_pyfunction!(bfd_fields, m)?,
        wrap_pyfunction!(bfd_session_fields, m)?,
        wrap_pyfunction!(op_target, m)?,
        wrap_pyfunction!(op_count, m)?,
        wrap_pyfunction!(parse_routing_logging, m)?,
        wrap_pyfunction!(probe_line, m)?,
        wrap_pyfunction!(probe_end, m)?,
        wrap_pyfunction!(bfd_peer, m)?,
        wrap_pyfunction!(bfd_only, m)?,
        wrap_pyfunction!(bfd_interval, m)?,
        wrap_pyfunction!(bfd_key, m)?,
        wrap_pyfunction!(bfd_changes, m)?,
    ] {
        m.add_function(f)?;
    }
    m.add_class::<LineSplitter>()?;
    let states = PyDict::new(py);
    for (k, v) in opshow::BFD_STATES {
        states.set_item(k, v)?;
    }
    m.add("BFD_STATES", states)?;
    Ok(())
}
