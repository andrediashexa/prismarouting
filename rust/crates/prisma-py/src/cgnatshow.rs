//! prisma_native.cgnatshow: what src/prismash/cgnatshow.py exposes, over prisma_core::cgnatshow.

use crate::to_py;
use prisma_core::cgnatshow;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyTuple};

macro_rules! screen_fn {
    ($name:ident, $core:path) => {
        #[pyfunction]
        fn $name<'py>(py: Python<'py>, text: &str) -> PyResult<Bound<'py, PyAny>> {
            to_py(py, &$core(text))
        }
    };
}
screen_fn!(parse_translation, cgnatshow::parse_translation);
screen_fn!(parse_top, cgnatshow::parse_top);
screen_fn!(parse_drops, cgnatshow::parse_drops);
screen_fn!(parse_blocks, cgnatshow::parse_blocks);
screen_fn!(parse_identity, cgnatshow::parse_identity);
screen_fn!(parse_history_verify, cgnatshow::parse_history_verify);
screen_fn!(parse_alg, cgnatshow::parse_alg);
screen_fn!(parse_forward, cgnatshow::parse_forward);

#[pyfunction]
fn screen_error(text: &str) -> String {
    cgnatshow::screen_error(text)
}

/// The seven counters a thread row and a total row share, read off any
/// match object, as the original reads `m.group(first + i)`.
#[pyfunction]
#[pyo3(name = "_counts")]
fn cg_counts<'py>(
    py: Python<'py>,
    m: &Bound<'py, PyAny>,
    first: usize,
) -> PyResult<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    let keys = [
        "in_use",
        "blocks",
        "allocations",
        "extensions",
        "releases",
        "refusals",
        "pinned",
    ];
    for (i, k) in keys.iter().enumerate() {
        let g = m.call_method1("group", (first + i,))?;
        let n = py.get_type::<pyo3::types::PyInt>().call1((g,))?;
        d.set_item(k, n)?;
    }
    Ok(d)
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    for f in [
        wrap_pyfunction!(parse_translation, m)?,
        wrap_pyfunction!(parse_top, m)?,
        wrap_pyfunction!(parse_drops, m)?,
        wrap_pyfunction!(parse_blocks, m)?,
        wrap_pyfunction!(parse_identity, m)?,
        wrap_pyfunction!(parse_history_verify, m)?,
        wrap_pyfunction!(parse_alg, m)?,
        wrap_pyfunction!(parse_forward, m)?,
        wrap_pyfunction!(screen_error, m)?,
        wrap_pyfunction!(cg_counts, m)?,
    ] {
        m.add_function(f)?;
    }
    for (k, v) in [
        ("SOURCE_FORMULA", cgnatshow::SOURCE_FORMULA),
        ("SOURCE_RESERVE", cgnatshow::SOURCE_RESERVE),
        ("SOURCE_BPA", cgnatshow::SOURCE_BPA),
        ("SOURCE_OUTSIDE", cgnatshow::SOURCE_OUTSIDE),
    ] {
        m.add(k, v)?;
    }
    m.add("VERDICTS", PyTuple::new(py, cgnatshow::VERDICTS)?)?;
    let nodes = PyDict::new(py);
    for (k, v) in cgnatshow::DROP_NODES {
        nodes.set_item(k, v)?;
    }
    m.add("DROP_NODES", nodes)?;
    Ok(())
}
