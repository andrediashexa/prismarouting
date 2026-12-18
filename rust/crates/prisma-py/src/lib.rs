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
use pyo3::exceptions::{
    PyAttributeError, PyIndexError, PyKeyError, PyOverflowError, PyTypeError, PyValueError,
};
use pyo3::prelude::*;
use pythonize::{depythonize, pythonize};

mod cgnatshow;
mod config_a;
mod config_b;
mod cpuview;
mod dropshow;
mod loadview;
mod logstate;
mod opshow;
mod policy;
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
        PyErrKind::Index(s) => PyIndexError::new_err(s),
        PyErrKind::AddressValue(s) => ipaddress_error("AddressValueError", s),
        PyErrKind::NetmaskValue(s) => ipaddress_error("NetmaskValueError", s),
        PyErrKind::Recursion(s) => pyo3::exceptions::PyRecursionError::new_err(s),
    }
}

/// One of `ipaddress`'s own ValueErrors, the class a caller catching it
/// names; a plain ValueError should the module not import.
fn ipaddress_error(class: &str, s: String) -> PyErr {
    Python::attach(|py| {
        match py
            .import("ipaddress")
            .and_then(|m| m.getattr(class))
            .and_then(|c| c.call1((s.clone(),)))
        {
            Ok(e) => PyErr::from_value(e),
            Err(_) => PyValueError::new_err(s),
        }
    })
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

/// Modules ported whole: `import <name>` gets the Rust and nothing else.
const MODULES: &[(&str, Register)] = &[
    ("cgnatshow", cgnatshow::register),
    ("cpuview", cpuview::register),
    ("dropshow", dropshow::register),
    ("loadview", loadview::register),
    ("logstate", logstate::register),
    ("opshow", opshow::register),
    ("schedule", schedule::register),
    ("wgkeys", wgkeys::register),
];

/// Modules ported in part (#679): `import <name>` runs the Python module, and
/// then each function its Rust submodule holds replaces the Python one of
/// the same name. What is not ported yet - the classes, above all, whose
/// instances the rest of the shell holds and changes in place - stays
/// Python, and calls the ported functions through the module's globals as it
/// called the Python ones. A name may appear more than once: each register
/// adds its functions to the same submodule.
const PARTIAL: &[(&str, Register)] = &[
    ("config", config_a::register),
    ("config", config_b::register),
    ("policy", policy::register),
    ("system", system::register),
];

#[pymodule]
fn prisma_native(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    let mut whole = Vec::new();
    for (name, register) in MODULES {
        let sub = PyModule::new(py, name)?;
        sub.add("__rust__", true)?;
        register(py, &sub)?;
        m.add_submodule(&sub)?;
        whole.push(*name);
    }
    let mut partial: Vec<&str> = Vec::new();
    for (name, register) in PARTIAL {
        let sub = match m.getattr(*name) {
            Ok(existing) => existing.cast_into::<PyModule>()?,
            Err(_) => {
                let sub = PyModule::new(py, name)?;
                sub.add("__rust__", true)?;
                sub.add("__partial__", true)?;
                m.add_submodule(&sub)?;
                partial.push(name);
                sub
            }
        };
        register(py, &sub)?;
    }
    m.add("PORTED", pyo3::types::PyTuple::new(py, whole)?)?;
    m.add("PARTIAL", pyo3::types::PyTuple::new(py, partial)?)?;
    Ok(())
}
