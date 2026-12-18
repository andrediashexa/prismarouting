//! prisma_native.system: what src/prismash/system.py exposes, over prisma_core::system.

use crate::py_str;
use prisma_core::system;
use pyo3::prelude::*;

#[pyfunction]
fn is_number(v: &Bound<'_, PyAny>) -> PyResult<bool> {
    Ok(system::is_number(&py_str(v)?))
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    let _ = py;
    m.add_function(wrap_pyfunction!(is_number, m)?)?;
    Ok(())
}
