//! prisma_native.wgkeys: what src/prismash/wgkeys.py exposes, over prisma_core::wgkeys.

use prisma_core::wgkeys;
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyString};

#[pyfunction]
fn x25519<'py>(py: Python<'py>, k: &[u8], u: &[u8]) -> PyResult<Bound<'py, PyBytes>> {
    wgkeys::x25519(k, u)
        .map(|b| PyBytes::new(py, &b))
        .map_err(PyValueError::new_err)
}

#[pyfunction]
#[pyo3(name = "_clamp")]
fn wg_clamp<'py>(py: Python<'py>, k: &[u8]) -> PyResult<Bound<'py, PyAny>> {
    let arr: [u8; wgkeys::KEY_BYTES] = k
        .try_into()
        .map_err(|_| PyValueError::new_err("a scalar is 32 bytes"))?;
    let le = wgkeys::clamp(&arr).to_bytes_le();
    py.get_type::<pyo3::types::PyInt>()
        .call_method1("from_bytes", (PyBytes::new(py, &le), "little"))
}

#[pyfunction]
fn key_from_text(text: &Bound<'_, PyAny>) -> Option<String> {
    // Python's original returns None for anything that is not a str.
    let s = text.cast::<PyString>().ok()?;
    wgkeys::key_from_text(&s.to_string())
}

#[pyfunction]
fn generate_private() -> String {
    wgkeys::generate_private()
}

#[pyfunction]
fn generate_preshared() -> String {
    wgkeys::generate_preshared()
}

#[pyfunction]
#[pyo3(signature = (private=None))]
fn public_key(private: Option<&Bound<'_, PyAny>>) -> PyResult<String> {
    // `private or ""`, then key_from_text(), which refuses what is not a str.
    let Some(p) = private.filter(|p| p.is_truthy().unwrap_or(false)) else {
        return Ok(String::new());
    };
    match p.cast::<PyString>() {
        Ok(s) => Ok(wgkeys::public_key(&s.to_string())),
        Err(_) => Ok(String::new()),
    }
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    for f in [
        wrap_pyfunction!(x25519, m)?,
        wrap_pyfunction!(wg_clamp, m)?,
        wrap_pyfunction!(key_from_text, m)?,
        wrap_pyfunction!(generate_private, m)?,
        wrap_pyfunction!(generate_preshared, m)?,
        wrap_pyfunction!(public_key, m)?,
    ] {
        m.add_function(f)?;
    }
    m.add("KEY_BYTES", wgkeys::KEY_BYTES)?;
    m.add("_A24", wgkeys::A24)?;
    let p = wgkeys::p().to_bytes_le();
    m.add(
        "_P",
        py.get_type::<pyo3::types::PyInt>()
            .call_method1("from_bytes", (PyBytes::new(py, &p), "little"))?,
    )?;
    Ok(())
}
