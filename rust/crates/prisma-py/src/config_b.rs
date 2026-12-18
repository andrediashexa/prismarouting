//! prisma_native.config, second half (#679): the module-level functions of
//! src/prismash/config.py that prisma_core::config_b ports, laid over the
//! Python module by rust/pyshim (`PARTIAL`). The classes and the functions
//! not here stay Python.
//!
//! A function that changes a dict it is given in place gets the changes
//! back from the core as `Op`s and applies them here, to the caller's own
//! objects, so nothing the caller holds is replaced by a copy.

use crate::{err, py_str, to_py};
use prisma_core::config_b::{self as core, Key, Op, PppoeCfg, Refusal, Vr, Vrrp};
use prisma_core::pyval::PyErrKind;
use pyo3::exceptions::{PyAttributeError, PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyBool, PyDict, PyFloat, PyInt, PyList, PySet, PySlice, PyString, PyTuple};
use serde_json::{Map, Value};
use std::collections::HashMap;

/// The core's error as Python raises it. A KeyError's argument is the key
/// itself: the core carries it quoted, as `str(KeyError)` prints it.
fn e(x: PyErrKind) -> PyErr {
    match x {
        PyErrKind::Key(s) if s.len() >= 2 && s.starts_with('\'') && s.ends_with('\'') => {
            pyo3::exceptions::PyKeyError::new_err(s[1..s.len() - 1].to_string())
        }
        other => err(other),
    }
}

/// A Python object as a Value: None, bool, int, float, str, a list, tuple
/// or set (as a list), a dict (its keys by str()).
fn pyv(obj: &Bound<'_, PyAny>) -> PyResult<Value> {
    if obj.is_none() {
        return Ok(Value::Null);
    }
    if let Ok(b) = obj.cast::<PyBool>() {
        return Ok(Value::Bool(b.is_true()));
    }
    if obj.is_instance_of::<PyInt>() {
        if let Ok(i) = obj.extract::<i64>() {
            return Ok(Value::from(i));
        }
        if let Ok(u) = obj.extract::<u64>() {
            return Ok(Value::from(u));
        }
        return Err(PyValueError::new_err("an int past 64 bits"));
    }
    if let Ok(f) = obj.cast::<PyFloat>() {
        return Ok(serde_json::Number::from_f64(f.value())
            .map(Value::Number)
            .unwrap_or(Value::Null));
    }
    if let Ok(s) = obj.cast::<PyString>() {
        return Ok(Value::String(s.to_str()?.to_string()));
    }
    if let Ok(d) = obj.cast::<PyDict>() {
        let mut m = Map::new();
        for (k, v) in d.iter() {
            m.insert(py_str(&k)?, pyv(&v)?);
        }
        return Ok(Value::Object(m));
    }
    if obj.is_instance_of::<PyList>()
        || obj.is_instance_of::<PyTuple>()
        || obj.is_instance_of::<PySet>()
        || obj.is_instance_of::<pyo3::types::PyFrozenSet>()
    {
        let mut out = Vec::new();
        for x in obj.try_iter()? {
            out.push(pyv(&x?)?);
        }
        return Ok(Value::Array(out));
    }
    Err(PyTypeError::new_err(format!(
        "config: cannot read a {} here",
        obj.get_type().name()?
    )))
}

/// A dict argument as a Map.
fn map(obj: &Bound<'_, PyAny>) -> PyResult<Map<String, Value>> {
    match pyv(obj)? {
        Value::Object(m) => Ok(m),
        _ => Err(PyAttributeError::new_err(format!(
            "'{}' object has no attribute 'get'",
            obj.get_type().name()?
        ))),
    }
}

/// Every item of an iterable, each a str.
fn strs(obj: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    let mut out = Vec::new();
    for x in obj.try_iter()? {
        out.push(x?.extract::<String>()?);
    }
    Ok(out)
}

/// `x or []` over an iterable of str.
fn strs_or_empty(obj: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    if obj.is_truthy()? {
        strs(obj)
    } else {
        Ok(Vec::new())
    }
}

/// {name: [str, ...]} in the dict's order.
fn str_lists(obj: &Bound<'_, PyAny>) -> PyResult<Vec<(String, Vec<String>)>> {
    let d = obj.cast::<PyDict>()?;
    let mut out = Vec::new();
    for (k, v) in d.iter() {
        out.push((k.extract::<String>()?, strs(&v)?));
    }
    Ok(out)
}

fn refusal<'py>(py: Python<'py>, r: Refusal) -> PyResult<Bound<'py, PyAny>> {
    Ok(PyTuple::new(py, [r.0, r.1])?.into_any())
}

fn maybe<'py>(py: Python<'py>, r: Option<Refusal>) -> PyResult<Bound<'py, PyAny>> {
    match r {
        Some(r) => refusal(py, r),
        None => Ok(py.None().into_bound(py)),
    }
}

fn refusals<'py>(py: Python<'py>, rs: Vec<Refusal>) -> PyResult<Bound<'py, PyList>> {
    let items = rs
        .into_iter()
        .map(|r| refusal(py, r))
        .collect::<PyResult<Vec<_>>>()?;
    PyList::new(py, items)
}

/// `verdict, prose = refusal`: verdict as str(), prose "" when falsy.
fn unpack(refusal: &Bound<'_, PyAny>) -> PyResult<(String, String)> {
    let items: Vec<Bound<'_, PyAny>> = refusal.try_iter()?.collect::<PyResult<_>>()?;
    if items.len() != 2 {
        return Err(PyValueError::new_err(if items.len() > 2 {
            "too many values to unpack (expected 2)".to_string()
        } else {
            format!(
                "not enough values to unpack (expected 2, got {})",
                items.len()
            )
        }));
    }
    let prose = if items[1].is_truthy()? {
        py_str(&items[1])?
    } else {
        String::new()
    };
    Ok((py_str(&items[0])?, prose))
}

/// A Vrrp dict, `{interface: {vrid (int): {...}}}`.
fn vrrp_of(obj: &Bound<'_, PyAny>) -> PyResult<Vrrp> {
    let d = obj.cast::<PyDict>()?;
    let mut out = Vec::new();
    for (ifname, routers) in d.iter() {
        let mut rs = Vec::new();
        for (vrid, vr) in routers.cast::<PyDict>()?.iter() {
            let vr = vr.cast::<PyDict>()?;
            let addresses = match vr.get_item("addresses")? {
                Some(a) => Some(strs(&a)?),
                None => None,
            };
            let priority = match vr.get_item("priority")? {
                Some(p) => Some(pyv(&p)?),
                None => None,
            };
            let track = match vr.get_item("track")? {
                Some(t) => Some(strs(&t)?),
                None => None,
            };
            rs.push((
                vrid.extract::<i64>()?,
                Vr {
                    addresses,
                    priority,
                    track,
                },
            ));
        }
        out.push((ifname.extract::<String>()?, rs));
    }
    Ok(out)
}

fn key_obj<'py>(py: Python<'py>, k: &Key) -> PyResult<Bound<'py, PyAny>> {
    Ok(match k {
        Key::S(s) => PyString::new(py, s).into_any(),
        Key::I(i) => i.into_pyobject(py)?.into_any(),
    })
}

/// Apply the core's changes to the caller's own dict.
fn apply(root: &Bound<'_, PyAny>, ops: Vec<Op>) -> PyResult<()> {
    let py = root.py();
    let walk = |path: &[Key]| -> PyResult<Bound<'_, PyAny>> {
        let mut at = root.clone();
        for k in path {
            at = at.get_item(key_obj(py, k)?)?;
        }
        Ok(at)
    };
    for op in ops {
        match op {
            Op::Set(path, v) => {
                let (last, up) = path.split_last().expect("a path");
                walk(up)?.set_item(key_obj(py, last)?, to_py(py, &v)?)?;
            }
            Op::Pop(path) => {
                let (last, up) = path.split_last().expect("a path");
                walk(up)?.call_method1("pop", (key_obj(py, last)?, py.None()))?;
            }
            Op::SetDefault(path, v) => {
                let (last, up) = path.split_last().expect("a path");
                walk(up)?.call_method1("setdefault", (key_obj(py, last)?, to_py(py, &v)?))?;
            }
            Op::Append(path, v) => {
                walk(&path)?.call_method1("append", (to_py(py, &v)?,))?;
            }
            Op::Remove(path, v) => {
                walk(&path)?.call_method1("remove", (to_py(py, &v)?,))?;
            }
        }
    }
    Ok(())
}

/// `cfg.<name>`, read as Python reads an attribute.
fn attr(cfg: &Bound<'_, PyAny>, name: &str) -> PyResult<Value> {
    pyv(&cfg.getattr(name)?)
}

fn names(v: &Value) -> Vec<String> {
    match v {
        Value::Object(m) => m.keys().cloned().collect(),
        Value::Array(a) => a.iter().map(prisma_core::pyval::str_value).collect(),
        _ => Vec::new(),
    }
}

fn lists(v: &Value) -> HashMap<String, Vec<String>> {
    let mut out = HashMap::new();
    if let Value::Object(m) = v {
        for (k, l) in m {
            let items = match l {
                Value::Array(a) => a.iter().map(prisma_core::pyval::str_value).collect(),
                _ => Vec::new(),
            };
            out.insert(k.clone(), items);
        }
    }
    out
}

/// An int as ipaddress.ip_address reads one, as its text.
fn int_address(obj: &Bound<'_, PyAny>) -> Option<String> {
    let n: u128 = obj.extract().ok()?;
    let ip = if n < (1u128 << 32) {
        prisma_core::pyval_ipb::PyIp::new(false, n)
    } else {
        prisma_core::pyval_ipb::PyIp::new(true, n)
    };
    Some(ip.to_string())
}

// ------------------------------------------------------------------ PREF64

#[pyfunction]
fn take_pref64<'py>(
    py: Python<'py>,
    routing: &Bound<'py, PyAny>,
    linux_names: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyTuple>> {
    let routing = strs(routing)?;
    let mut names = Vec::new();
    for (k, v) in linux_names.cast::<PyDict>()?.iter() {
        names.push((k.extract::<String>()?, v.extract::<String>()?));
    }
    let (kept, pref64, adv) = core::take_pref64(&routing, &names).map_err(e)?;
    let d = PyDict::new(py);
    for (k, v) in pref64 {
        d.set_item(k, PyList::new(py, v)?)?;
    }
    let set = PySet::new(py, adv)?;
    PyTuple::new(
        py,
        [
            PyList::new(py, kept)?.into_any(),
            d.into_any(),
            set.into_any(),
        ],
    )
}

#[pyfunction]
fn canonical_prefix(value: &str) -> String {
    core::canonical_prefix(value)
}

#[pyfunction]
fn prefix_why(refusal: &Bound<'_, PyAny>) -> PyResult<String> {
    let (v, p) = unpack(refusal)?;
    Ok(core::prefix_why(&v, &p))
}

#[pyfunction]
fn _address_family_error(keyword: &str, prefix: &str) -> Option<String> {
    core::_address_family_error(keyword, prefix)
}

// -------------------------------------------------------------------- VRRP

#[pyfunction]
fn vrrp_order(addresses: &Bound<'_, PyAny>) -> PyResult<()> {
    let list = addresses.cast::<PyList>().map_err(|_| {
        PyAttributeError::new_err(format!(
            "'{}' object has no attribute 'sort'",
            addresses
                .get_type()
                .name()
                .map(|n| n.to_string())
                .unwrap_or_default()
        ))
    })?;
    let order = core::vrrp_order(&strs(list)?).map_err(e)?;
    let items: Vec<Bound<'_, PyAny>> = list.iter().collect();
    let sorted = PyList::new(list.py(), order.into_iter().map(|i| items[i].clone()))?;
    list.as_any().set_item(PySlice::full(list.py()), sorted)?;
    Ok(())
}

#[pyfunction]
fn vrrp_problems<'py>(
    py: Python<'py>,
    vrid: &Bound<'py, PyAny>,
    vr: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyList>> {
    let addresses = match vr.get_item("addresses") {
        Ok(a) => Some(strs(&a)?),
        Err(x) if x.is_instance_of::<pyo3::exceptions::PyKeyError>(py) => None,
        Err(x) => return Err(x),
    };
    let v = Vr {
        addresses,
        ..Default::default()
    };
    refusals(py, core::vrrp_problems(&py_str(vrid)?, &v).map_err(e)?)
}

#[pyfunction]
fn vrrp_track_findings<'py>(
    py: Python<'py>,
    vrrp: &Bound<'py, PyAny>,
    addresses: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyList>> {
    let a: HashMap<String, Vec<String>> = str_lists(addresses)?.into_iter().collect();
    refusals(py, core::vrrp_track_findings(&vrrp_of(vrrp)?, &a))
}

#[pyfunction]
fn vrrp_remove<'py>(
    py: Python<'py>,
    vrrp: &Bound<'py, PyAny>,
    iface: &str,
    words: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    match core::vrrp_remove(&vrrp_of(vrrp)?, iface, &strs(words)?) {
        Ok(ops) => {
            apply(vrrp, ops)?;
            Ok(py.None().into_bound(py))
        }
        Err(r) => refusal(py, r),
    }
}

#[pyfunction]
fn vrrp_pair_findings(mine: &Bound<'_, PyAny>, theirs: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    core::vrrp_pair_findings(&vrrp_of(mine)?, &vrrp_of(theirs)?).map_err(e)
}

#[pyfunction]
fn vrrp_why(refusal: &Bound<'_, PyAny>) -> PyResult<String> {
    let (v, p) = unpack(refusal)?;
    Ok(core::vrrp_why(&v, &p))
}

#[pyfunction]
fn _is_ipv4_address(a: &str) -> bool {
    core::_is_ipv4_address(a)
}

// --------------------------------------------------------- interface numbers

/// `text or ""`: None for anything falsy, else the str; what re.search
/// raises for anything else.
fn text_or_none(text: &Bound<'_, PyAny>) -> PyResult<Option<String>> {
    if !text.is_truthy()? {
        return Ok(None);
    }
    if let Ok(s) = text.extract::<String>() {
        return Ok(Some(s));
    }
    Err(PyTypeError::new_err(
        if text.is_instance_of::<pyo3::types::PyBytes>()
            || text.is_instance_of::<pyo3::types::PyByteArray>()
        {
            "cannot use a string pattern on a bytes-like object".to_string()
        } else {
            "expected string or bytes-like object".to_string()
        },
    ))
}

#[pyfunction]
fn startup_default_mtu(text: &Bound<'_, PyAny>) -> PyResult<i64> {
    Ok(core::startup_default_mtu(text_or_none(text)?.as_deref()))
}

#[pyfunction]
fn startup_claimed_cards(text: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    Ok(core::startup_claimed_cards(text_or_none(text)?.as_deref()))
}

#[pyfunction]
fn vrf_device_error<'py>(
    py: Python<'py>,
    name: &str,
    table: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    maybe(py, core::vrf_device_error(name, &py_str(table)?))
}

#[pyfunction]
fn vrf_table_taken<'py>(
    py: Python<'py>,
    devices: &Bound<'py, PyAny>,
    name: &Bound<'py, PyAny>,
    table: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    let mut d = Vec::new();
    for (k, v) in devices.cast::<PyDict>()?.iter() {
        d.push((py_str(&k)?, py_str(&v)?));
    }
    maybe(
        py,
        core::vrf_table_taken(&d, &py_str(name)?, &py_str(table)?),
    )
}

#[pyfunction]
#[pyo3(signature = (word, what=None))]
fn vlan_tag_error(
    word: &Bound<'_, PyAny>,
    what: Option<&Bound<'_, PyAny>>,
) -> PyResult<Option<String>> {
    let what = match what {
        Some(w) => py_str(w)?,
        None => "vlan".to_string(),
    };
    Ok(core::vlan_tag_error(&py_str(word)?, &what))
}

// ----------------------------------------------------------------- globals

#[pyfunction]
fn global_key(line: &str) -> String {
    core::global_key(line)
}

#[pyfunction]
fn globals_defaulted(
    running: &Bound<'_, PyAny>,
    target: &Bound<'_, PyAny>,
) -> PyResult<Vec<String>> {
    Ok(core::globals_defaulted(&strs(running)?, &strs(target)?))
}

#[pyfunction]
fn ordered_globals(lines: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    Ok(core::ordered_globals(&strs(lines)?))
}

// ------------------------------------------------------------------- names

#[pyfunction]
fn linux_ifname_error(name: &str) -> Option<String> {
    core::linux_ifname_error(name)
}

#[pyfunction]
fn _is_loopback(name: &str) -> bool {
    core::_is_loopback(name)
}

#[pyfunction]
fn _is_bundle(name: &str) -> bool {
    core::_is_bundle(name)
}

#[pyfunction]
fn new_bundle(py: Python<'_>) -> PyResult<Bound<'_, PyAny>> {
    to_py(py, &core::new_bundle())
}

#[pyfunction]
fn bundle_statement(bundle: &Bound<'_, PyAny>, w: &Bound<'_, PyAny>) -> PyResult<String> {
    let (why, ops) = core::bundle_statement(&pyv(bundle)?, &strs(w)?).map_err(e)?;
    apply(bundle, ops)?;
    Ok(why)
}

// ------------------------------------------------------------------ tunnels

#[pyfunction]
fn _is_tunnel(name: &str) -> bool {
    core::_is_tunnel(name)
}

#[pyfunction]
fn new_tunnel(py: Python<'_>) -> PyResult<Bound<'_, PyAny>> {
    to_py(py, &core::new_tunnel())
}

#[pyfunction]
fn _tunnel_address(value: &str) -> Option<String> {
    core::_tunnel_address(value)
}

#[pyfunction]
fn _wg_prefix(value: &str) -> Option<String> {
    core::_wg_prefix(value)
}

#[pyfunction]
#[pyo3(signature = (tunnel, w, neg=None))]
fn wireguard_statement(
    tunnel: &Bound<'_, PyAny>,
    w: &Bound<'_, PyAny>,
    neg: Option<&Bound<'_, PyAny>>,
) -> PyResult<String> {
    let neg = match neg {
        Some(n) => n.is_truthy()?,
        None => false,
    };
    let (why, ops) = core::wireguard_statement(&pyv(tunnel)?, &strs(w)?, neg).map_err(e)?;
    apply(tunnel, ops)?;
    Ok(why)
}

#[pyfunction]
fn tunnel_error<'py>(py: Python<'py>, tunnel: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyAny>> {
    maybe(py, core::tunnel_error(&pyv(tunnel)?).map_err(e)?)
}

#[pyfunction]
fn _tunnel_ends_error<'py>(
    py: Python<'py>,
    tunnel: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    maybe(py, core::_tunnel_ends_error(&pyv(tunnel)?).map_err(e)?)
}

#[pyfunction]
fn wireguard_error<'py>(
    py: Python<'py>,
    tunnel: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    maybe(py, core::wireguard_error(&pyv(tunnel)?).map_err(e)?)
}

#[pyfunction]
fn tunnel_twins<'py>(py: Python<'py>, tunnels: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyList>> {
    let twins = core::tunnel_twins(&map(tunnels)?).map_err(e)?;
    refusals(py, twins)
}

#[pyfunction]
fn tunnel_overhead(tunnel: &Bound<'_, PyAny>) -> PyResult<i64> {
    core::tunnel_overhead(&pyv(tunnel)?).map_err(e)
}

#[pyfunction]
fn tunnel_encrypted(tunnel: &Bound<'_, PyAny>) -> PyResult<bool> {
    Ok(core::tunnel_encrypted(&pyv(tunnel)?))
}

#[pyfunction]
fn tunnel_dataplane<'py>(
    py: Python<'py>,
    tunnel: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyDict>> {
    let d = tunnel.cast::<PyDict>()?;
    let keys: Vec<String> = d
        .keys()
        .iter()
        .map(|k| py_str(&k))
        .collect::<PyResult<_>>()?;
    let ipsec = match d.get_item("mode")? {
        Some(m) => m.eq("ipsec")?,
        None => false,
    };
    let (kept, blank) = core::tunnel_dataplane_keys(&keys, ipsec);
    let out = PyDict::new(py);
    for (k, v) in d.iter() {
        if kept.contains(&py_str(&k)?) {
            out.set_item(k, v)?;
        }
    }
    if blank {
        out.set_item("source", "")?;
        out.set_item("destination", "")?;
    }
    Ok(out)
}

#[pyfunction]
fn tunnel_source_held(cfg: &Bound<'_, PyAny>, tunnel: &Bound<'_, PyAny>) -> PyResult<bool> {
    let tunnel = pyv(tunnel)?;
    type Held = (Vec<(String, Vec<String>)>, Map<String, Value>);
    let read = || -> PyResult<Held> {
        Ok((
            str_lists(&cfg.getattr("addresses")?)?,
            map(&cfg.getattr("vrfs")?)?,
        ))
    };
    match read() {
        Ok((a, v)) => core::tunnel_source_held(Ok((&a, &v)), &tunnel).map_err(e),
        // the core says whether Python would have read cfg at all
        Err(x) => match core::tunnel_source_held(Err(PyErrKind::Attribute(String::new())), &tunnel)
        {
            Ok(held) => Ok(held),
            Err(_) => Err(x),
        },
    }
}

#[pyfunction]
fn quality_on(cfg: &Bound<'_, PyAny>) -> PyResult<bool> {
    let q = match cfg.getattr("quality") {
        Ok(q) => q,
        Err(x) if x.is_instance_of::<PyAttributeError>(cfg.py()) => return Ok(false),
        Err(x) => return Err(x),
    };
    let values: Vec<Value> = q
        .call_method0("values")?
        .try_iter()?
        .map(|v| pyv(&v?))
        .collect::<PyResult<_>>()?;
    Ok(core::quality_on(&values))
}

#[pyfunction]
fn tunnel_lines(tunnel: &Bound<'_, PyAny>) -> PyResult<Vec<String>> {
    core::tunnel_lines(&pyv(tunnel)?).map_err(e)
}

// -------------------------------------------------------------- a WAN (#631)

#[pyfunction]
fn is_dhcp_statement(w: &Bound<'_, PyAny>) -> PyResult<bool> {
    Ok(core::is_dhcp_statement(&strs(w)?))
}

#[pyfunction]
fn dhcp_statement(dhcp: &Bound<'_, PyAny>, iface: &str, w: &Bound<'_, PyAny>) -> PyResult<String> {
    let (why, ops) = core::dhcp_statement(&map(dhcp)?, iface, &strs(w)?);
    apply(dhcp, ops)?;
    Ok(why)
}

#[pyfunction]
fn dhcp_lines(dhcp: &Bound<'_, PyAny>, iface: &str) -> PyResult<Vec<String>> {
    Ok(core::dhcp_lines(&map(dhcp)?, iface))
}

#[pyfunction]
fn dhcp_distance(dhcp: &Bound<'_, PyAny>, iface: &str) -> PyResult<i64> {
    core::dhcp_distance(&map(dhcp)?, iface).map_err(e)
}

#[pyfunction]
fn dhcp_errors<'py>(py: Python<'py>, cfg: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyList>> {
    let dhcp = names(&attr(cfg, "dhcp")?);
    if dhcp.is_empty() {
        // Python reads nothing else of cfg then
        return refusals(py, Vec::new());
    }
    let loopbacks = names(&attr(cfg, "loopbacks")?);
    let addresses = lists(&attr(cfg, "addresses")?);
    refusals(py, core::dhcp_errors(&dhcp, &loopbacks, &addresses))
}

// ------------------------------------------------------------- PPPoE (#643)

#[pyfunction]
fn new_pppoe_client(py: Python<'_>) -> PyResult<Bound<'_, PyAny>> {
    to_py(py, &core::new_pppoe_client())
}

#[pyfunction]
fn is_pppoe_client_statement(w: &Bound<'_, PyAny>) -> PyResult<bool> {
    Ok(core::is_pppoe_client_statement(&strs(w)?))
}

#[pyfunction]
fn pppoe_value_error(word: &str, value: &str) -> Option<String> {
    core::pppoe_value_error(word, value)
}

#[pyfunction]
fn pppoe_client_statement(
    clients: &Bound<'_, PyAny>,
    iface: &str,
    w: &Bound<'_, PyAny>,
) -> PyResult<String> {
    let (why, ops) = core::pppoe_client_statement(&map(clients)?, iface, &strs(w)?);
    apply(clients, ops)?;
    Ok(why)
}

#[pyfunction]
fn pppoe_client_lines(clients: &Bound<'_, PyAny>, iface: &str) -> PyResult<Vec<String>> {
    core::pppoe_client_lines(&map(clients)?, iface).map_err(e)
}

#[pyfunction]
fn pppoe_distance(clients: &Bound<'_, PyAny>, iface: &str) -> PyResult<i64> {
    core::pppoe_distance(&map(clients)?, iface).map_err(e)
}

#[pyfunction]
fn pppoe_client_errors<'py>(
    py: Python<'py>,
    cfg: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyList>> {
    let pppoe = match cfg.getattr("pppoe") {
        Ok(p) => pyv(&p)?,
        Err(x) if x.is_instance_of::<PyAttributeError>(py) => Value::Null,
        Err(x) => return Err(x),
    };
    let access = match pppoe.get("interfaces") {
        Some(v) if prisma_core::pyval::truthy(v) => names(v),
        _ => Vec::new(),
    };
    let pppoe_client = map(&cfg.getattr("pppoe_client")?)?;
    if pppoe_client.is_empty() {
        // Python reads nothing else of cfg then
        return refusals(py, Vec::new());
    }
    let vrfs = match attr(cfg, "vrfs")? {
        Value::Object(m) => m,
        _ => Map::new(),
    };
    let c = PppoeCfg {
        access,
        pppoe_client,
        loopbacks: names(&attr(cfg, "loopbacks")?),
        addresses: lists(&attr(cfg, "addresses")?),
        dhcp: names(&attr(cfg, "dhcp")?),
        linux_names: names(&attr(cfg, "linux_names")?),
        vrfs,
    };
    refusals(py, core::pppoe_client_errors(&c).map_err(e)?)
}

// ------------------------------------------------- a tunnel's source (#631)

#[pyfunction]
#[pyo3(signature = (name, v6=None))]
fn unresolved_source(name: &str, v6: Option<&Bound<'_, PyAny>>) -> PyResult<String> {
    let v6 = match v6 {
        Some(v) => v.is_truthy()?,
        None => false,
    };
    Ok(core::unresolved_source(name, v6))
}

#[pyfunction]
fn is_unresolved_source(addr: &Bound<'_, PyAny>) -> bool {
    if let Ok(s) = addr.extract::<String>() {
        return core::is_unresolved_source(&s);
    }
    if addr.is_instance_of::<PyInt>() {
        if let Some(s) = int_address(addr) {
            return core::is_unresolved_source(&s);
        }
    }
    true
}

#[pyfunction]
fn tunnel_has_source(tunnel: &Bound<'_, PyAny>) -> PyResult<bool> {
    Ok(core::tunnel_has_source(&pyv(tunnel)?))
}

#[pyfunction]
fn tunnel_source_if_error(name: &str) -> Option<String> {
    core::tunnel_source_if_error(name)
}

#[pyfunction]
fn tunnel_source_address(
    tunnel: &Bound<'_, PyAny>,
    prefixes: &Bound<'_, PyAny>,
) -> PyResult<String> {
    core::tunnel_source_address(&pyv(tunnel)?, &strs_or_empty(prefixes)?).map_err(e)
}

#[pyfunction]
fn tunnel_sources<'py>(
    py: Python<'py>,
    tunnels: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &core::tunnel_sources(&map(tunnels)?).map_err(e)?)
}

#[pyfunction]
fn tunnel_destinations<'py>(
    py: Python<'py>,
    tunnels: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &core::tunnel_destinations(&map(tunnels)?).map_err(e)?)
}

#[pyfunction]
fn ospf_on_interface<'py>(
    py: Python<'py>,
    routing: &Bound<'py, PyAny>,
    ifname: &str,
    addresses: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyTuple>> {
    let (runs, unicast) =
        core::ospf_on_interface(&strs_or_empty(routing)?, ifname, &strs_or_empty(addresses)?);
    PyTuple::new(py, [runs, unicast])
}

#[pyfunction]
fn wireguard_far_end(address: &str) -> Option<String> {
    core::wireguard_far_end(address)
}

#[pyfunction]
fn tcp_mss_error(value: &Bound<'_, PyAny>) -> PyResult<Option<String>> {
    Ok(core::tcp_mss_error(&py_str(value)?))
}

#[pyfunction]
fn _is_lcp_tap(name: &str) -> bool {
    core::_is_lcp_tap(name)
}

#[pyfunction]
fn is_card_name(name: &str) -> bool {
    core::is_card_name(name)
}

// ------------------------------------------------------------------ probes

#[pyfunction]
fn probe_host_ok(host: &Bound<'_, PyAny>) -> PyResult<bool> {
    if !host.is_truthy()? {
        return Ok(false);
    }
    match host.extract::<String>() {
        Ok(h) => Ok(core::probe_host_ok(&h)),
        Err(_) => Err(PyTypeError::new_err(format!(
            "object of type '{}' has no len()",
            host.get_type().name()?
        ))),
    }
}

#[pyfunction]
fn probe_source_ok(addr: &Bound<'_, PyAny>) -> bool {
    if let Ok(s) = addr.extract::<String>() {
        return core::probe_source_ok(&s);
    }
    addr.is_instance_of::<PyInt>() && int_address(addr).is_some()
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    let _ = py;
    macro_rules! add {
        ($($f:ident),* $(,)?) => { $( m.add_function(wrap_pyfunction!($f, m)?)?; )* };
    }
    add!(
        take_pref64,
        canonical_prefix,
        prefix_why,
        _address_family_error,
        vrrp_order,
        vrrp_problems,
        vrrp_track_findings,
        vrrp_remove,
        vrrp_pair_findings,
        vrrp_why,
        _is_ipv4_address,
        startup_default_mtu,
        startup_claimed_cards,
        vrf_device_error,
        vrf_table_taken,
        vlan_tag_error,
        global_key,
        globals_defaulted,
        ordered_globals,
        linux_ifname_error,
        _is_loopback,
        _is_bundle,
        new_bundle,
        bundle_statement,
        _is_tunnel,
        new_tunnel,
        _tunnel_address,
        _wg_prefix,
        wireguard_statement,
        tunnel_error,
        _tunnel_ends_error,
        wireguard_error,
        tunnel_twins,
        tunnel_overhead,
        tunnel_encrypted,
        tunnel_dataplane,
        tunnel_source_held,
        quality_on,
        tunnel_lines,
        is_dhcp_statement,
        dhcp_statement,
        dhcp_lines,
        dhcp_distance,
        dhcp_errors,
        new_pppoe_client,
        is_pppoe_client_statement,
        pppoe_value_error,
        pppoe_client_statement,
        pppoe_client_lines,
        pppoe_distance,
        pppoe_client_errors,
        unresolved_source,
        is_unresolved_source,
        tunnel_has_source,
        tunnel_source_if_error,
        tunnel_source_address,
        tunnel_sources,
        tunnel_destinations,
        ospf_on_interface,
        wireguard_far_end,
        tcp_mss_error,
        _is_lcp_tap,
        is_card_name,
        probe_host_ok,
        probe_source_ok,
    );
    Ok(())
}
