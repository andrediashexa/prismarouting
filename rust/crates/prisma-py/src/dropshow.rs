//! prisma_native.dropshow: what src/prismash/dropshow.py exposes, over prisma_core::dropshow.

use crate::to_py;
use prisma_core::dropshow;
use pyo3::exceptions::PyTypeError;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyTuple};
use pythonize::depythonize;

#[pyfunction]
fn sum_errors<'py>(py: Python<'py>, text: Option<&str>) -> PyResult<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    for ((node, reason), n) in dropshow::sum_errors(text.unwrap_or("")) {
        d.set_item(PyTuple::new(py, [node, reason])?, n)?;
    }
    Ok(d)
}

fn reason_tuple<'py>(py: Python<'py>, r: &dropshow::DropReason) -> PyResult<Bound<'py, PyTuple>> {
    PyTuple::new(py, [r.0, r.1, r.2, r.3, r.4])
}

#[pyfunction]
fn classify<'py>(
    py: Python<'py>,
    node: &str,
    reason: &str,
) -> PyResult<Option<Bound<'py, PyTuple>>> {
    dropshow::classify(node, reason)
        .map(|r| reason_tuple(py, r))
        .transpose()
}

#[pyfunction]
fn reconcile<'py>(
    py: Python<'py>,
    counters: &Bound<'py, PyDict>,
    direction: &Bound<'py, PyDict>,
    errors: &Bound<'py, PyDict>,
) -> PyResult<Bound<'py, PyAny>> {
    let counters: dropshow::Counters =
        depythonize(counters.as_any()).map_err(|e| PyTypeError::new_err(e.to_string()))?;
    let mut dir = Vec::new();
    for (k, v) in direction.iter() {
        dir.push((k.extract::<String>()?, v.extract::<String>()?));
    }
    let mut errs = std::collections::BTreeMap::new();
    for (k, v) in errors.iter() {
        let (node, reason): (String, String) = k.extract()?;
        errs.insert((node, reason), v.extract::<i64>()?);
    }
    to_py(py, &dropshow::reconcile(&counters, &dir, &errs))
}

#[pyfunction]
#[pyo3(name = "render")]
fn drop_render(result: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    let r: dropshow::Reconciled =
        depythonize(result).map_err(|e| PyTypeError::new_err(e.to_string()))?;
    Ok(dropshow::render(&r))
}

#[pyfunction]
fn percent(part: i64, whole: i64) -> String {
    dropshow::percent(part, whole)
}

#[pyfunction]
fn is_physical(name: &str) -> bool {
    dropshow::is_physical(name)
}

#[pyfunction]
fn is_sub_interface(name: &str) -> bool {
    dropshow::is_sub_interface(name)
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    for f in [
        wrap_pyfunction!(sum_errors, m)?,
        wrap_pyfunction!(classify, m)?,
        wrap_pyfunction!(reconcile, m)?,
        wrap_pyfunction!(drop_render, m)?,
        wrap_pyfunction!(percent, m)?,
        wrap_pyfunction!(is_physical, m)?,
        wrap_pyfunction!(is_sub_interface, m)?,
    ] {
        m.add_function(f)?;
    }
    let reasons: Vec<Bound<'_, PyTuple>> = dropshow::DROP_REASONS
        .iter()
        .map(|r| reason_tuple(py, r))
        .collect::<PyResult<_>>()?;
    m.add("DROP_REASONS", PyTuple::new(py, reasons)?)?;
    m.add("LABEL", dropshow::LABEL)?;
    m.add("VIRTUAL", PyTuple::new(py, dropshow::VIRTUAL)?)?;
    Ok(())
}
