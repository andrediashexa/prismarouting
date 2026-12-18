//! prisma-core as a Python module (#678).
//!
//! `prisma_native.<module>` exposes, under the same names, what the Python
//! module of the same name in src/prismash exposes to its callers and its
//! suite: the functions, the constants, and the private helpers a suite calls.
//! rust/pyshim's import hook puts these where `import <module>` would find the
//! Python, so the original suites run unmodified against the Rust.
//!
//! This crate only converts: every decision is in prisma-core.

use prisma_core::pyval::PyErrKind;
use pyo3::exceptions::{PyAttributeError, PyKeyError, PyOverflowError, PyTypeError, PyValueError};
use pyo3::prelude::*;
use pythonize::{depythonize, pythonize};

mod cgnatshow;
mod cpuview;
mod dropshow;
mod loadview;
mod logstate;
mod opshow;
mod schedule;
mod system;
mod wgkeys;
use serde_json::Value;

pub(crate) fn err(e: PyErrKind) -> PyErr {
    match e {
        PyErrKind::Key(s) => PyKeyError::new_err(s),
        PyErrKind::Value(s) => PyValueError::new_err(s),
        PyErrKind::Type(s) => PyTypeError::new_err(s),
        PyErrKind::Attribute(s) => PyAttributeError::new_err(s),
        PyErrKind::Overflow(s) => PyOverflowError::new_err(s),
    }
}

pub(crate) fn to_py<'py, T: serde::Serialize>(
    py: Python<'py>,
    v: &T,
) -> PyResult<Bound<'py, PyAny>> {
    pythonize(py, v).map_err(|e| PyValueError::new_err(e.to_string()))
}

pub(crate) fn value(obj: &Bound<'_, PyAny>) -> PyResult<Value> {
    depythonize(obj).map_err(|e| PyTypeError::new_err(e.to_string()))
}

/// `str(obj)`, for the functions whose Python original took any object.
pub(crate) fn py_str(obj: &Bound<'_, PyAny>) -> PyResult<String> {
    Ok(obj.str()?.to_string())
}

// ------------------------------------------------------------------ module

/// One submodule per ported Python module. A new port adds its file, a line
/// here, and nothing else in this crate.
type Register = fn(Python<'_>, &Bound<'_, PyModule>) -> PyResult<()>;
const MODULES: &[(&str, Register)] = &[
    ("cgnatshow", cgnatshow::register),
    ("cpuview", cpuview::register),
    ("dropshow", dropshow::register),
    ("loadview", loadview::register),
    ("logstate", logstate::register),
    ("opshow", opshow::register),
    ("schedule", schedule::register),
    ("system", system::register),
    ("wgkeys", wgkeys::register),
];

#[pymodule]
fn prisma_native(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    let mut ported = Vec::new();
    for (name, register) in MODULES {
        let sub = PyModule::new(py, name)?;
        sub.add("__rust__", true)?;
        register(py, &sub)?;
        m.add_submodule(&sub)?;
        // system is a dependency of the ports, not a port: its Python
        // module is much larger than the one function they need.
        if *name != "system" {
            ported.push(*name);
        }
    }
    m.add("PORTED", pyo3::types::PyTuple::new(py, ported)?)?;
    Ok(())
}
