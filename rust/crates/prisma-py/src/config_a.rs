//! prisma_native.config, first half (#679): the module-level functions of
//! src/prismash/config.py that prisma_core::config_a ports, laid over the
//! Python module (PARTIAL), which keeps its classes and the rest.
//!
//! Each function takes what the original takes, under the same parameter
//! names and defaults, so a caller passing keywords is answered the same.
//! Where the original reads a `cfg`, this layer reads the attributes it
//! reads, in the order it reads them, and hands prisma-core the values.
//!
//! Left in Python, because each changes an argument its caller keeps:
//! stage_logging (the hosts list), ungroup_static (descriptions and
//! refused), pref64_remove (the pref64 dict).

use crate::{err, py_str, to_py, value};
use prisma_core::config_a as core;
use prisma_core::pyval::PyErrKind;
use pyo3::exceptions::{PyAttributeError, PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList, PyTuple};
use serde_json::{Map, Value};
use std::collections::BTreeMap;

/// An argument read by its truthiness, as `if not request:` reads it.
struct Truthy(bool);

impl<'a, 'py> FromPyObject<'a, 'py> for Truthy {
    type Error = PyErr;

    fn extract(obj: Borrowed<'a, 'py, PyAny>) -> PyResult<Self> {
        Ok(Truthy(obj.is_truthy()?))
    }
}

fn e(k: PyErrKind) -> PyErr {
    err(k)
}

/// The str items of any iterable, as a loop over it reads them.
fn strs(obj: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    let mut out = Vec::new();
    for item in obj.try_iter()? {
        out.push(item?.extract::<String>()?);
    }
    Ok(out)
}

/// `a, b, ... = obj`: its `n` items, or Python's own unpacking error.
fn unpack<'py>(obj: &Bound<'py, PyAny>, n: usize) -> PyResult<Vec<Bound<'py, PyAny>>> {
    let it = obj.try_iter().map_err(|_| {
        PyTypeError::new_err(format!(
            "cannot unpack non-iterable {} object",
            obj.get_type()
                .name()
                .map(|s| s.to_string())
                .unwrap_or_default()
        ))
    })?;
    let mut out = Vec::new();
    for item in it {
        out.push(item?);
        if out.len() > n {
            return Err(PyValueError::new_err(format!(
                "too many values to unpack (expected {n})"
            )));
        }
    }
    if out.len() < n {
        return Err(PyValueError::new_err(format!(
            "not enough values to unpack (expected {n}, got {})",
            out.len()
        )));
    }
    Ok(out)
}

/// A str argument the original first reads as `if not value:`: "" when it
/// is falsy, the str otherwise.
fn falsy_or_str(v: &Bound<'_, PyAny>) -> PyResult<String> {
    if v.is_truthy()? {
        v.extract()
    } else {
        Ok(String::new())
    }
}

/// `descriptions or {}`, as a map: None when it is falsy.
fn opt_map(d: Option<&Bound<'_, PyAny>>) -> PyResult<Option<Map<String, Value>>> {
    match d {
        Some(d) if d.is_truthy()? => match value(d)? {
            Value::Object(m) => Ok(Some(m)),
            _ => Err(PyAttributeError::new_err("'descriptions' has no 'get'")),
        },
        _ => Ok(None),
    }
}

fn map_of(d: &Bound<'_, PyAny>) -> PyResult<Map<String, Value>> {
    Ok(opt_map(Some(d))?.unwrap_or_default())
}

/// `getattr(cfg, name, None)`.
fn attr_or_none<'py>(cfg: &Bound<'py, PyAny>, name: &str) -> PyResult<Option<Bound<'py, PyAny>>> {
    match cfg.getattr(name) {
        Ok(v) => Ok(Some(v)),
        Err(x) if x.is_instance_of::<PyAttributeError>(cfg.py()) => Ok(None),
        Err(x) => Err(x),
    }
}

/// `str(x)` for a refusal row, as an f-string writes it.
fn why_join(refusal: &Bound<'_, PyAny>, join: fn(&str, &str) -> String) -> PyResult<Py<PyAny>> {
    let rows = unpack(refusal, 2)?;
    if !rows[1].is_truthy()? {
        return Ok(rows[0].clone().unbind());
    }
    let s = join(&py_str(&rows[0])?, &py_str(&rows[1])?);
    Ok(s.into_pyobject(refusal.py())?.into_any().unbind())
}

/// `[(lineno, line)]`, the line numbers kept as the caller's objects.
fn numbered_rows<'py>(obj: &Bound<'py, PyAny>) -> PyResult<Vec<(Bound<'py, PyAny>, String)>> {
    let mut out = Vec::new();
    for item in obj.try_iter()? {
        let row = unpack(&item?, 2)?;
        out.push((row[0].clone(), row[1].extract::<String>()?));
    }
    Ok(out)
}

type Denested<'py> = (
    Vec<(Bound<'py, PyAny>, String)>,
    Vec<(Bound<'py, PyAny>, String, String)>,
);

fn denested<'py>(py: Python<'py>, (out, bad): Denested<'py>) -> PyResult<Bound<'py, PyTuple>> {
    let o = PyList::empty(py);
    for (n, s) in out {
        o.append(PyTuple::new(py, [n, s.into_pyobject(py)?.into_any()])?)?;
    }
    let b = PyList::empty(py);
    for (n, s, w) in bad {
        let s = s.into_pyobject(py)?.into_any();
        let w = w.into_pyobject(py)?.into_any();
        b.append(PyTuple::new(py, [n, s, w])?)?;
    }
    PyTuple::new(py, [o.into_any(), b.into_any()])
}

// ------------------------------------------------------------ functions

#[pyfunction]
fn mapping_digest(py: Python<'_>, lines: &Bound<'_, PyAny>) -> PyResult<String> {
    let lines = strs(lines)?;
    let sha256 = py.import("hashlib")?.getattr("sha256")?;
    let mut failed = None;
    let out = core::mapping_digest(&lines, |b| {
        match sha256
            .call1((pyo3::types::PyBytes::new(py, b),))
            .and_then(|h| h.call_method0("hexdigest"))
            .and_then(|h| h.extract::<String>())
        {
            Ok(h) => h,
            Err(x) => {
                failed = Some(x);
                String::new()
            }
        }
    });
    match failed {
        Some(x) => Err(x),
        None => Ok(out),
    }
}

/// `key` as the original compares it with `==` against words: a str, or
/// nothing that equals one.
fn key_str(key: &Bound<'_, PyAny>) -> String {
    key.extract::<String>().unwrap_or_default()
}

#[pyfunction]
fn cpu_error(key: &Bound<'_, PyAny>, value: &Bound<'_, PyAny>) -> PyResult<Option<String>> {
    Ok(core::cpu_error(&key_str(key), &py_str(value)?))
}

#[pyfunction]
fn memory_error(key: &Bound<'_, PyAny>, value: &Bound<'_, PyAny>) -> PyResult<Option<String>> {
    Ok(core::memory_error(&key_str(key), &py_str(value)?))
}

#[pyfunction]
fn hardware_error(key: &Bound<'_, PyAny>, value: &Bound<'_, PyAny>) -> PyResult<Option<String>> {
    Ok(core::hardware_error(&key_str(key), &py_str(value)?))
}

#[pyfunction]
fn management_error(key: &Bound<'_, PyAny>, value: &Bound<'_, PyAny>) -> PyResult<Option<String>> {
    if key_str(key) != "vrf" {
        return Ok(core::management_error("", ""));
    }
    // A name that is not a str is policy.vrf_name_error's re.fullmatch
    // refusing it.
    if value.is_truthy()? && value.extract::<String>().is_err() {
        return Err(PyTypeError::new_err(format!(
            "expected string or bytes-like object, got '{}'",
            value.get_type().name()?
        )));
    }
    Ok(core::management_error("vrf", &falsy_or_str(value)?))
}

/// `(getattr(cfg, "management", None) or {}).get("vrf", "")`.
fn management_name<'py>(cfg: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyAny>> {
    let py = cfg.py();
    let m = match attr_or_none(cfg, "management")? {
        Some(m) if m.is_truthy()? => m,
        _ => PyDict::new(py).into_any(),
    };
    m.call_method1("get", ("vrf", ""))
}

#[pyfunction]
fn management_table(cfg: &Bound<'_, PyAny>) -> PyResult<i64> {
    let name = management_name(cfg)?;
    if !name.is_truthy()? {
        return Ok(0);
    }
    let devices = map_of(&cfg.getattr("vrf_devices")?)?;
    core::management_table(&value(&name)?, &devices).map_err(e)
}

#[pyfunction]
fn management_vrf_error(cfg: &Bound<'_, PyAny>) -> PyResult<Option<core::Why>> {
    let name = management_name(cfg)?;
    if !name.is_truthy()? {
        return Ok(None);
    }
    let devices = map_of(&cfg.getattr("vrf_devices")?)?;
    Ok(core::management_vrf_error(&value(&name)?, &devices))
}

#[pyfunction]
fn management_members_error(cfg: &Bound<'_, PyAny>) -> PyResult<Option<core::Why>> {
    let table = management_table(cfg)?;
    let tables = if table != 0 {
        let vrfs = match attr_or_none(cfg, "vrfs")? {
            Some(v) => v,
            None => PyDict::new(cfg.py()).into_any(),
        };
        let mut out = Vec::new();
        for v in vrfs.call_method0("values")?.try_iter()? {
            out.push(value(&v?)?);
        }
        out
    } else {
        Vec::new()
    };
    core::management_members_error(table, &tables, || {
        py_str(&cfg.getattr("management")?.get_item("vrf")?)
    })
}

#[pyfunction]
fn one_line_cgnat(words: &Bound<'_, PyAny>) -> PyResult<bool> {
    Ok(core::one_line_cgnat(&strs(words)?))
}

#[pyfunction]
fn nest_cgnat(flat: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    core::nest_cgnat(&strs(flat)?).map_err(e)
}

#[pyfunction]
fn nat_level_block(block: &Bound<'_, PyAny>, level: &str) -> PyResult<Vec<String>> {
    Ok(core::nat_level_block(&strs(block)?, level))
}

#[pyfunction]
fn denest_nat<'py>(py: Python<'py>, numbered: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyTuple>> {
    denested(py, core::denest_nat(&numbered_rows(numbered)?))
}

#[pyfunction]
#[pyo3(signature = (dataplane_if, cpu=None, memory=None, hardware=None, logging=None, management=None))]
fn nest_system(
    dataplane_if: &Bound<'_, PyAny>,
    cpu: Option<&Bound<'_, PyAny>>,
    memory: Option<&Bound<'_, PyAny>>,
    hardware: Option<&Bound<'_, PyAny>>,
    logging: Option<&Bound<'_, PyAny>>,
    management: Option<&Bound<'_, PyAny>>,
) -> PyResult<Vec<String>> {
    let v = |o: Option<&Bound<'_, PyAny>>| o.map_or(Ok(Value::Null), value);
    core::nest_system(
        &value(dataplane_if)?,
        &v(cpu)?,
        &v(memory)?,
        &v(hardware)?,
        &v(logging)?,
        &v(management)?,
    )
    .map_err(e)
}

#[pyfunction]
fn denest_system<'py>(
    py: Python<'py>,
    numbered: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyTuple>> {
    denested(py, core::denest_system(&numbered_rows(numbered)?))
}

#[pyfunction]
fn denest_aaa<'py>(py: Python<'py>, numbered: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyTuple>> {
    denested(py, core::denest_aaa(&numbered_rows(numbered)?))
}

#[pyfunction]
fn denest_pppoe<'py>(
    py: Python<'py>,
    numbered: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyTuple>> {
    denested(py, core::denest_pppoe(&numbered_rows(numbered)?))
}

#[pyfunction]
fn bfd_uses_profile(block: &str, line: &str) -> bool {
    core::bfd_uses_profile(block, line)
}

#[pyfunction]
fn opens_frr_block(line: &str) -> bool {
    core::opens_frr_block(line)
}

#[pyfunction]
fn block_paths(routing: &Bound<'_, PyAny>) -> PyResult<Vec<Option<Vec<String>>>> {
    Ok(core::block_paths(&strs(routing)?))
}

#[pyfunction]
fn statement_extent(routing: &Bound<'_, PyAny>, at: i64) -> PyResult<i64> {
    core::statement_extent(&strs(routing)?, at).map_err(e)
}

#[pyfunction]
fn block_of(routing: &Bound<'_, PyAny>, stmt: &str) -> PyResult<Vec<String>> {
    Ok(core::block_of(&strs(routing)?, stmt))
}

#[pyfunction]
#[pyo3(signature = (stmt, ctx=None))]
fn as_hierarchy(stmt: &str, ctx: Option<&Bound<'_, PyAny>>) -> PyResult<String> {
    let ctx = match ctx {
        Some(c) => strs(c)?,
        None => Vec::new(),
    };
    core::as_hierarchy(stmt, &ctx).map_err(e)
}

#[pyfunction]
fn is_static_route(line: &str) -> bool {
    core::is_static_route(line)
}

#[pyfunction]
fn static_route(words: &Bound<'_, PyAny>) -> PyResult<core::StaticRoute> {
    Ok(core::static_route(&strs(words)?))
}

#[pyfunction]
fn static_route_key(line: &str) -> String {
    core::static_route_key(line)
}

#[pyfunction]
#[pyo3(signature = (line, description=None))]
fn static_route_words(line: &str, description: Option<&Bound<'_, PyAny>>) -> PyResult<String> {
    let d = match description {
        Some(d) if d.is_truthy()? => Some(py_str(d)?),
        _ => None,
    };
    core::static_route_words(line, d.as_deref()).map_err(e)
}

#[pyfunction]
#[pyo3(name = "_bfd_tail")]
fn bfd_tail(w: &Bound<'_, PyAny>) -> PyResult<(Vec<String>, Vec<String>)> {
    let words = strs(w)?;
    let refs: Vec<&str> = words.iter().map(String::as_str).collect();
    let (a, b) = core::_bfd_tail(&refs);
    let own = |x: &[&str]| x.iter().map(|s| s.to_string()).collect();
    Ok((own(a), own(b)))
}

#[pyfunction]
#[pyo3(signature = (routing, descriptions=None))]
fn group_static(
    routing: &Bound<'_, PyAny>,
    descriptions: Option<&Bound<'_, PyAny>>,
) -> PyResult<Vec<String>> {
    core::group_static(&strs(routing)?, opt_map(descriptions)?.as_ref()).map_err(e)
}

#[pyfunction]
#[pyo3(signature = (routing, ctx, descriptions=None))]
fn frr_block_lines(
    routing: &Bound<'_, PyAny>,
    ctx: &Bound<'_, PyAny>,
    descriptions: Option<&Bound<'_, PyAny>>,
) -> PyResult<Vec<String>> {
    core::frr_block_lines(
        &strs(routing)?,
        &strs(ctx)?,
        opt_map(descriptions)?.as_ref(),
    )
    .map_err(e)
}

#[pyfunction]
#[pyo3(signature = (routing, name, family="ip"))]
fn prefix_list_entries(
    routing: &Bound<'_, PyAny>,
    name: &str,
    family: &str,
) -> PyResult<Option<Vec<core::ListEntry>>> {
    core::prefix_list_entries(&strs(routing)?, name, family).map_err(e)
}

#[pyfunction]
fn prefix_entry_covers_addresses(prefix: &str, ge: Option<i64>, le: Option<i64>) -> PyResult<bool> {
    core::prefix_entry_covers_addresses(prefix, ge, le).map_err(e)
}

fn span_rows(obj: &Bound<'_, PyAny>) -> PyResult<Vec<core::Span>> {
    let mut out = Vec::new();
    for item in obj.try_iter()? {
        let ab = unpack(&item?, 2)?;
        out.push((ab[0].extract()?, ab[1].extract()?));
    }
    Ok(out)
}

#[pyfunction]
#[pyo3(name = "_span_minus")]
fn span_minus(lo: i64, hi: i64, taken: &Bound<'_, PyAny>) -> PyResult<Vec<core::Span>> {
    Ok(core::_span_minus(lo, hi, &span_rows(taken)?))
}

#[pyfunction]
#[pyo3(name = "_span_union")]
fn span_union(spans: &Bound<'_, PyAny>) -> PyResult<Vec<core::Span>> {
    Ok(core::_span_union(&span_rows(spans)?))
}

#[pyfunction]
fn spans_as_prefixes(spans: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    core::spans_as_prefixes(&span_rows(spans)?).map_err(e)
}

#[pyfunction]
fn prefix_list_spans<'py>(
    py: Python<'py>,
    entries: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyTuple>> {
    let mut rows = Vec::new();
    let mut held = Vec::new();
    for item in entries.try_iter()? {
        let r = unpack(&item?, 5)?;
        rows.push((
            r[1].extract::<String>().unwrap_or_default(),
            r[2].extract::<String>()?,
            r[3].extract::<Option<i64>>()?,
            r[4].extract::<Option<i64>>()?,
        ));
        held.push(r);
    }
    let (permit, deny, cover, inert) = core::prefix_list_spans(&rows).map_err(e)?;
    let inert_rows = PyList::empty(py);
    for i in inert {
        inert_rows.append(PyTuple::new(py, held[i].iter())?)?;
    }
    PyTuple::new(
        py,
        [
            permit.into_pyobject(py)?.into_any(),
            deny.into_pyobject(py)?.into_any(),
            cover.into_pyobject(py)?.into_any(),
            inert_rows.into_any(),
        ],
    )
}

#[pyfunction]
fn list_entry_key(line: &str) -> Option<String> {
    core::list_entry_key(line)
}

#[pyfunction]
fn split_list_description(line: &str) -> (String, Option<String>, Option<core::Why>) {
    core::split_list_description(line)
}

#[pyfunction]
fn with_list_descriptions(
    routing: &Bound<'_, PyAny>,
    descriptions: &Bound<'_, PyAny>,
) -> PyResult<Vec<String>> {
    Ok(core::with_list_descriptions(
        &strs(routing)?,
        &map_of(descriptions)?,
    ))
}

#[pyfunction]
#[pyo3(signature = (routing, name, family="ip"))]
fn number_list_entries(
    routing: &Bound<'_, PyAny>,
    name: &str,
    family: &str,
) -> PyResult<Vec<String>> {
    core::number_list_entries(&strs(routing)?, name, family).map_err(e)
}

#[pyfunction]
fn list_moves<'py>(
    py: Python<'py>,
    seqs: &Bound<'py, PyAny>,
    n: i64,
    r#where: &str,
    m: i64,
) -> PyResult<Bound<'py, PyAny>> {
    let mut s = Vec::new();
    for x in seqs.try_iter()? {
        s.push(x?.extract::<i64>()?);
    }
    match core::list_moves(&s, n, r#where, m) {
        Ok(moves) => {
            let d = PyDict::new(py);
            for (old, new) in moves {
                d.set_item(old, new)?;
            }
            Ok(d.into_any())
        }
        Err(why) => Ok(why.into_pyobject(py)?.into_any()),
    }
}

#[pyfunction]
#[pyo3(signature = (routing, descriptions, name, mapping, family="ip"))]
fn renumber_list<'py>(
    py: Python<'py>,
    routing: &Bound<'py, PyAny>,
    descriptions: &Bound<'py, PyAny>,
    name: &str,
    mapping: &Bound<'py, PyDict>,
    family: &str,
) -> PyResult<(Vec<String>, Bound<'py, PyAny>)> {
    let mut m = BTreeMap::new();
    for (k, v) in mapping.iter() {
        m.insert(k.extract::<i64>()?, py_str(&v)?);
    }
    let (out, descs) =
        core::renumber_list(&strs(routing)?, &map_of(descriptions)?, name, &m, family)
            .map_err(e)?;
    Ok((out, to_py(py, &Value::Object(descs))?))
}

#[pyfunction]
fn prefix_entry_text(entry: &Bound<'_, PyAny>) -> PyResult<String> {
    let r = unpack(entry, 5)?;
    let v: Vec<Value> = r.iter().map(value).collect::<PyResult<_>>()?;
    Ok(core::prefix_entry_text(&v[0], &v[1], &v[2], &v[3], &v[4]))
}

#[pyfunction]
#[pyo3(signature = (value, request=Truthy(true)))]
fn mac_error(value: &Bound<'_, PyAny>, request: Truthy) -> PyResult<Option<core::Why>> {
    Ok(core::mac_error(&falsy_or_str(value)?, request.0))
}

#[pyfunction]
fn mac_why(refusal: &Bound<'_, PyAny>) -> PyResult<Py<PyAny>> {
    why_join(refusal, core::mac_why)
}

#[pyfunction]
fn asn_error(what: &Bound<'_, PyAny>, value: &Bound<'_, PyAny>) -> PyResult<Option<core::Why>> {
    let v = if value.is_truthy()? {
        py_str(value)?
    } else {
        String::new()
    };
    Ok(core::asn_error(&py_str(what)?, &v))
}

#[pyfunction]
fn asn_why(refusal: &Bound<'_, PyAny>) -> PyResult<Py<PyAny>> {
    why_join(refusal, core::asn_why)
}

#[pyfunction]
fn mac_normal(value: &str) -> PyResult<String> {
    core::mac_normal(value).map_err(e)
}

#[pyfunction]
fn asn_note(value: &Bound<'_, PyAny>) -> PyResult<Option<String>> {
    Ok(core::asn_note(&py_str(value)?))
}

#[pyfunction]
#[pyo3(signature = (what, value, request=Truthy(true)))]
fn text_error(what: &str, value: &str, request: Truthy) -> PyResult<Option<core::Why>> {
    core::text_error(what, value, request.0).map_err(e)
}

#[pyfunction]
fn text_why(refusal: &Bound<'_, PyAny>) -> PyResult<Py<PyAny>> {
    why_join(refusal, core::text_why)
}

#[pyfunction]
fn prefix_error(what: &Bound<'_, PyAny>, value: &Bound<'_, PyAny>) -> PyResult<Option<core::Why>> {
    Ok(core::prefix_error(&py_str(what)?, &falsy_or_str(value)?))
}

#[pyfunction]
fn prefix6_error(what: &Bound<'_, PyAny>, value: &str) -> PyResult<Option<core::Why>> {
    Ok(core::prefix6_error(&py_str(what)?, value))
}

#[pyfunction]
fn nat64_prefix_error(value: &str) -> Option<core::Why> {
    core::nat64_prefix_error(value)
}

#[pyfunction]
fn pref64_value(words: &Bound<'_, PyAny>) -> PyResult<(Option<core::Why>, String)> {
    Ok(core::pref64_value(&strs(words)?))
}

#[pyfunction]
fn pref64_sorted(prefixes: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    core::pref64_sorted(&strs(prefixes)?).map_err(e)
}

#[pyfunction]
#[pyo3(name = "_pref64_owned")]
fn pref64_owned(stmt: &str) -> bool {
    core::_pref64_owned(stmt)
}

#[pyfunction]
fn with_pref64<'py>(
    py: Python<'py>,
    routing: &Bound<'py, PyAny>,
    cfg: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    let pref64 = match attr_or_none(cfg, "pref64")? {
        Some(p) if p.is_truthy()? => p,
        _ => return py.get_type::<PyList>().call1((routing,)),
    };
    let mut held = BTreeMap::new();
    for k in pref64.try_iter()? {
        let k = k?;
        held.insert(k.extract::<String>()?, strs(&pref64.get_item(&k)?)?);
    }
    let lines = strs(routing)?;
    let out = core::with_pref64(&lines, &held, |iface| {
        cfg.getattr("linux_names")?
            .call_method1("get", (iface, iface))?
            .extract::<String>()
    })?;
    Ok(out.into_pyobject(py)?.into_any())
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    let _ = py;
    for f in [
        wrap_pyfunction!(mapping_digest, m)?,
        wrap_pyfunction!(cpu_error, m)?,
        wrap_pyfunction!(memory_error, m)?,
        wrap_pyfunction!(hardware_error, m)?,
        wrap_pyfunction!(management_error, m)?,
        wrap_pyfunction!(management_table, m)?,
        wrap_pyfunction!(management_vrf_error, m)?,
        wrap_pyfunction!(management_members_error, m)?,
        wrap_pyfunction!(one_line_cgnat, m)?,
        wrap_pyfunction!(nest_cgnat, m)?,
        wrap_pyfunction!(nat_level_block, m)?,
        wrap_pyfunction!(denest_nat, m)?,
        wrap_pyfunction!(nest_system, m)?,
        wrap_pyfunction!(denest_system, m)?,
        wrap_pyfunction!(denest_aaa, m)?,
        wrap_pyfunction!(denest_pppoe, m)?,
        wrap_pyfunction!(bfd_uses_profile, m)?,
        wrap_pyfunction!(opens_frr_block, m)?,
        wrap_pyfunction!(block_paths, m)?,
        wrap_pyfunction!(statement_extent, m)?,
        wrap_pyfunction!(block_of, m)?,
        wrap_pyfunction!(as_hierarchy, m)?,
        wrap_pyfunction!(is_static_route, m)?,
        wrap_pyfunction!(static_route, m)?,
        wrap_pyfunction!(static_route_key, m)?,
        wrap_pyfunction!(static_route_words, m)?,
        wrap_pyfunction!(bfd_tail, m)?,
        wrap_pyfunction!(group_static, m)?,
        wrap_pyfunction!(frr_block_lines, m)?,
        wrap_pyfunction!(prefix_list_entries, m)?,
        wrap_pyfunction!(prefix_entry_covers_addresses, m)?,
        wrap_pyfunction!(span_minus, m)?,
        wrap_pyfunction!(span_union, m)?,
        wrap_pyfunction!(spans_as_prefixes, m)?,
        wrap_pyfunction!(prefix_list_spans, m)?,
        wrap_pyfunction!(list_entry_key, m)?,
        wrap_pyfunction!(split_list_description, m)?,
        wrap_pyfunction!(with_list_descriptions, m)?,
        wrap_pyfunction!(number_list_entries, m)?,
        wrap_pyfunction!(list_moves, m)?,
        wrap_pyfunction!(renumber_list, m)?,
        wrap_pyfunction!(prefix_entry_text, m)?,
        wrap_pyfunction!(mac_error, m)?,
        wrap_pyfunction!(mac_why, m)?,
        wrap_pyfunction!(asn_error, m)?,
        wrap_pyfunction!(asn_why, m)?,
        wrap_pyfunction!(mac_normal, m)?,
        wrap_pyfunction!(asn_note, m)?,
        wrap_pyfunction!(text_error, m)?,
        wrap_pyfunction!(text_why, m)?,
        wrap_pyfunction!(prefix_error, m)?,
        wrap_pyfunction!(prefix6_error, m)?,
        wrap_pyfunction!(nat64_prefix_error, m)?,
        wrap_pyfunction!(pref64_value, m)?,
        wrap_pyfunction!(pref64_sorted, m)?,
        wrap_pyfunction!(pref64_owned, m)?,
        wrap_pyfunction!(with_pref64, m)?,
    ] {
        m.add_function(f)?;
    }
    Ok(())
}
