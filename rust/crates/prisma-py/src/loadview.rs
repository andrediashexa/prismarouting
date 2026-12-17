//! prisma_native.loadview: what src/prismash/loadview.py exposes, over prisma_core::loadview.

use crate::{err, to_py, value};
use prisma_core::loadview;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyTuple};
use serde_json::Value;

#[pyfunction]
fn parse_buffers<'py>(py: Python<'py>, text: Option<&str>) -> PyResult<Bound<'py, PyAny>> {
    to_py(
        py,
        &loadview::parse_buffers(text.unwrap_or("")).map_err(err)?,
    )
}

#[pyfunction]
fn graph_vectors<'py>(py: Python<'py>, text: Option<&str>) -> PyResult<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    for (w, (calls, vectors)) in loadview::graph_vectors(text.unwrap_or("")).map_err(err)? {
        d.set_item(w, PyTuple::new(py, [calls, vectors])?)?;
    }
    Ok(d)
}

#[pyfunction]
fn workers<'py>(
    py: Python<'py>,
    rt0: Option<&str>,
    rt1: Option<&str>,
    seconds: f64,
) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &loadview::workers(rt0, rt1, seconds).map_err(err)?)
}

#[pyfunction]
fn cards<'py>(
    py: Python<'py>,
    c0: &Bound<'py, PyAny>,
    c1: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &loadview::cards(&value(c0)?, &value(c1)?).map_err(err)?)
}

#[pyfunction]
fn headroom<'py>(py: Python<'py>, rows: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyAny>> {
    let rows = match value(rows)? {
        Value::Array(a) => a,
        Value::Null => Vec::new(),
        _ => return Err(pyo3::exceptions::PyTypeError::new_err("rows is not a list")),
    };
    to_py(py, &loadview::headroom(&rows).map_err(err)?)
}

#[pyfunction]
fn facts<'py>(
    py: Python<'py>,
    rt0: Option<&str>,
    rt1: Option<&str>,
    c0: &Bound<'py, PyAny>,
    c1: &Bound<'py, PyAny>,
    buffers_text: Option<&str>,
    seconds: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    let f = loadview::facts(
        rt0,
        rt1,
        &value(c0)?,
        &value(c1)?,
        buffers_text,
        seconds.extract::<f64>()?,
        &value(seconds)?,
    )
    .map_err(err)?;
    to_py(py, &f)
}

#[pyfunction]
#[pyo3(name = "render")]
fn load_render(f: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    loadview::render(&value(f)?).map_err(err)
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    for f in [
        wrap_pyfunction!(parse_buffers, m)?,
        wrap_pyfunction!(graph_vectors, m)?,
        wrap_pyfunction!(workers, m)?,
        wrap_pyfunction!(cards, m)?,
        wrap_pyfunction!(headroom, m)?,
        wrap_pyfunction!(facts, m)?,
        wrap_pyfunction!(load_render, m)?,
    ] {
        m.add_function(f)?;
    }
    m.add("WIDTH", loadview::WIDTH)?;
    m.add("MIN_BUSY", loadview::MIN_BUSY)?;
    m.add("CARD_COUNTERS", PyTuple::new(py, loadview::CARD_COUNTERS)?)?;
    Ok(())
}
