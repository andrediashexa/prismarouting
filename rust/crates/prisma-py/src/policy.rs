//! prisma_native.policy: the functions of src/prismash/policy.py, over
//! prisma_core::policy, laid over the Python module (PARTIAL, #679).
//!
//! `Term` and `Policies` stay Python: the shell and the suites build them,
//! and change them in place, so every call here reads the instance it is
//! handed - its attributes, as plain lists and dicts - into prisma_core's
//! model, and nothing is written back. The functions that fill or change an
//! object the caller keeps stay Python too (prisma_core::policy says which).
//!
//! One thing is Python's own: `compile_policy(..., hook=True)` asks
//! `quality.hook_lines` for the clause an import map begins with, importing
//! `quality` at call time as the original does.

use crate::{err, to_py, value};
use prisma_core::policy::{self as core, Owner, Policies, Simulation, Term};
use prisma_core::pyval::PyErrKind;
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PySlice, PyTuple};
use serde_json::{Map, Value};
use std::cell::RefCell;

type R<T> = PyResult<T>;

/// `a, b, ... = obj` for n names: ValueError as Python 3.11 words it.
fn unpack<'py>(obj: &Bound<'py, PyAny>, n: usize) -> R<Vec<Bound<'py, PyAny>>> {
    let v: Vec<Bound<'py, PyAny>> = obj.try_iter()?.collect::<R<_>>()?;
    if v.len() < n {
        return Err(PyValueError::new_err(format!(
            "not enough values to unpack (expected {n}, got {})",
            v.len()
        )));
    }
    if v.len() > n {
        return Err(PyValueError::new_err(format!(
            "too many values to unpack (expected {n})"
        )));
    }
    Ok(v)
}

/// The str members of an iterable.
fn strs(obj: &Bound<'_, PyAny>) -> R<Vec<String>> {
    obj.try_iter()?.map(|x| x?.extract::<String>()).collect()
}

/// A dict's (key, value) pairs, in its order.
fn items<'py>(obj: &Bound<'py, PyAny>) -> R<Vec<(String, Bound<'py, PyAny>)>> {
    obj.call_method0("items")?
        .try_iter()?
        .map(|kv| {
            let kv = unpack(&kv?, 2)?;
            Ok((kv[0].extract::<String>()?, kv[1].clone()))
        })
        .collect()
}

fn omap_strs(obj: &Bound<'_, PyAny>) -> R<core::OMap<Vec<String>>> {
    items(obj)?
        .into_iter()
        .map(|(k, v)| Ok((k, strs(&v)?)))
        .collect()
}

/// What a Python `Term` holds.
fn term_of(t: &Bound<'_, PyAny>) -> R<Term> {
    let l = |n: &str| strs(&t.getattr(n)?);
    let mut filters = Vec::new();
    for f in t.getattr("filters")?.try_iter()? {
        let f = unpack(&f?, 3)?;
        let upto = if f[2].is_none() {
            None
        } else {
            Some(f[2].extract::<i64>()?)
        };
        filters.push((f[0].extract()?, f[1].extract()?, upto));
    }
    let mut sets = Vec::new();
    for s in t.getattr("sets")?.try_iter()? {
        let s = unpack(&s?, 2)?;
        sets.push((s[0].extract()?, strs(&s[1])?));
    }
    let then = t.getattr("then")?;
    Ok(Term {
        name: t.getattr("name")?.extract()?,
        prefix_lists: l("prefix_lists")?,
        filters,
        communities: l("communities")?,
        as_paths: l("as_paths")?,
        protocols: l("protocols")?,
        tags: l("tags")?,
        metrics: l("metrics")?,
        neighbors: l("neighbors")?,
        families: l("families")?,
        origins: l("origins")?,
        local_prefs: l("local_prefs")?,
        next_hops: l("next_hops")?,
        large_communities: l("large_communities")?,
        ext_communities: l("ext_communities")?,
        validation: l("validation")?,
        policies: l("policies")?,
        source_vrfs: l("source_vrfs")?,
        sets,
        then: if then.is_none() {
            None
        } else {
            Some(then.extract()?)
        },
    })
}

/// What a Python `Policies` holds.
fn pol_of(p: &Bound<'_, PyAny>) -> R<Policies> {
    let mut statements = Vec::new();
    for (name, terms) in items(&p.getattr("statements")?)? {
        let terms = items(&terms)?
            .into_iter()
            .map(|(k, t)| Ok((k, term_of(&t)?)))
            .collect::<R<_>>()?;
        statements.push((name, terms));
    }
    let mut ext = Vec::new();
    for (name, members) in items(&p.getattr("ext_communities")?)? {
        let mut m = Vec::new();
        for kv in members.try_iter()? {
            let kv = unpack(&kv?, 2)?;
            m.push((kv[0].extract()?, kv[1].extract()?));
        }
        ext.push((name, m));
    }
    Ok(Policies {
        prefix_lists: omap_strs(&p.getattr("prefix_lists")?)?,
        communities: omap_strs(&p.getattr("communities")?)?,
        as_paths: items(&p.getattr("as_paths")?)?
            .into_iter()
            .map(|(k, v)| Ok((k, v.extract()?)))
            .collect::<R<_>>()?,
        statements,
        large_communities: omap_strs(&p.getattr("large_communities")?)?,
        ext_communities: ext,
        defaults: items(&p.getattr("defaults")?)?
            .into_iter()
            .map(|(k, v)| Ok((k, v.extract()?)))
            .collect::<R<_>>()?,
    })
}

/// `uses`: an iterable of (policy, direction).
fn uses_of(obj: &Bound<'_, PyAny>) -> R<Vec<(String, String)>> {
    obj.try_iter()?
        .map(|u| {
            let u = unpack(&u?, 2)?;
            Ok((u[0].extract()?, u[1].extract()?))
        })
        .collect()
}

fn truthy(o: Option<&Bound<'_, PyAny>>) -> R<bool> {
    o.map_or(Ok(false), |o| o.is_truthy())
}

/// A route dict as prisma_core takes it.
fn route_of(obj: &Bound<'_, PyAny>) -> R<Map<String, Value>> {
    match value(obj)? {
        Value::Object(m) => Ok(m),
        other => Err(pyo3::exceptions::PyTypeError::new_err(format!(
            "a route is a dict, not {other}"
        ))),
    }
}

fn map_py<'py>(py: Python<'py>, m: Map<String, Value>) -> R<Bound<'py, PyAny>> {
    to_py(py, &Value::Object(m))
}

// ------------------------------------------------------------- the names

#[pyfunction]
fn vrf_name_error(name: &str) -> Option<String> {
    core::vrf_name_error(name)
}

#[pyfunction]
fn name_error(kind: &Bound<'_, PyAny>, name: &str) -> R<Option<String>> {
    Ok(core::name_error(&crate::py_str(kind)?, name))
}

#[pyfunction]
fn network_error(text: &str) -> Option<String> {
    core::network_error(text)
}

#[pyfunction]
fn community_error(member: &str) -> Option<String> {
    core::community_error(member)
}

#[pyfunction]
fn large_community_error(member: &str) -> Option<String> {
    core::large_community_error(member)
}

#[pyfunction]
fn ext_community_error(member: &str) -> Option<String> {
    core::ext_community_error(member)
}

// --------------------------------------------------------------- findings

#[pyfunction]
fn findings(pol: &Bound<'_, PyAny>) -> R<Vec<(Option<String>, String)>> {
    core::findings(&pol_of(pol)?).map_err(err)
}

#[pyfunction]
#[pyo3(name = "_term_findings_a")]
fn term_findings_a(pol: &Bound<'_, PyAny>, term: &Bound<'_, PyAny>) -> R<Vec<String>> {
    core::term_findings_a(&pol_of(pol)?, &term_of(term)?).map_err(err)
}

#[pyfunction]
#[pyo3(name = "_call_cycles")]
fn call_cycles(pol: &Bound<'_, PyAny>) -> R<Vec<String>> {
    Ok(core::call_cycles(&pol_of(pol)?))
}

#[pyfunction]
#[pyo3(name = "_reject_calls")]
fn reject_calls(pol: &Bound<'_, PyAny>) -> R<Vec<(String, String)>> {
    core::reject_calls(&pol_of(pol)?).map_err(err)
}

#[pyfunction]
#[pyo3(name = "_combinations")]
fn combinations(term: &Bound<'_, PyAny>) -> R<Vec<Vec<(String, String)>>> {
    Ok(core::combinations(&term_of(term)?))
}

// ------------------------------------------------------- the file's block

#[pyfunction]
fn nest(flat: &Bound<'_, PyAny>) -> R<Vec<String>> {
    Ok(core::nest(&strs(flat)?))
}

/// The line numbers are handed back as they came, whatever they are.
#[pyfunction]
fn unnest<'py>(py: Python<'py>, numbered: &Bound<'py, PyAny>) -> R<Bound<'py, PyTuple>> {
    let mut ns = Vec::new();
    let mut lines = Vec::new();
    for (i, item) in numbered.try_iter()?.enumerate() {
        let nr = unpack(&item?, 2)?;
        ns.push(nr[0].clone());
        lines.push((i, nr[1].extract::<String>()?));
    }
    let (out, bad) = core::unnest(&lines);
    let out: Vec<_> = out.into_iter().map(|(i, s)| (ns[i].clone(), s)).collect();
    let bad: Vec<_> = bad
        .into_iter()
        .map(|(i, s, w)| (ns[i].clone(), s, w))
        .collect();
    (out, bad).into_pyobject(py)
}

// ------------------------------------------------------------------- uses

#[pyfunction]
fn map_name(policy: &str, direction: &str) -> R<String> {
    core::map_name(policy, direction).map_err(err)
}

#[pyfunction]
fn use_origin(direction: &str) -> R<Option<String>> {
    core::use_origin(direction).map_err(err)
}

#[pyfunction]
fn use_default(direction: &str) -> &'static str {
    core::use_default(direction)
}

#[pyfunction]
fn sub_map_name(policy: &str, direction: &str) -> R<String> {
    core::sub_map_name(policy, direction).map_err(err)
}

#[pyfunction]
fn inverted_map_name(policy: &str, direction: &str) -> R<String> {
    core::inverted_map_name(policy, direction).map_err(err)
}

#[pyfunction]
fn called_maps(pol: &Bound<'_, PyAny>, policies: &Bound<'_, PyAny>) -> R<Vec<(String, bool)>> {
    Ok(core::called_maps(&pol_of(pol)?, &strs(policies)?))
}

#[pyfunction]
fn export_lines(policy: &str, igp: &str) -> R<Vec<String>> {
    core::export_lines(policy, igp).map_err(err)
}

#[pyfunction]
fn igp_findings(pol: &Bound<'_, PyAny>, policy: &str) -> R<Vec<String>> {
    Ok(core::igp_findings(&pol_of(pol)?, policy))
}

#[pyfunction]
#[pyo3(name = "_set_word")]
fn set_word(what: &str) -> String {
    core::set_word(what)
}

#[pyfunction]
fn chain(name: &str) -> Vec<String> {
    core::chain(name)
}

/// `"+".join(policies)`, with str.join's TypeError for a member not a str.
#[pyfunction]
fn chain_name(policies: &Bound<'_, PyAny>) -> R<String> {
    let mut names = Vec::new();
    for (i, p) in policies.try_iter()?.enumerate() {
        let p = p?;
        match p.extract::<String>() {
            Ok(s) => names.push(s),
            Err(_) => {
                return Err(pyo3::exceptions::PyTypeError::new_err(format!(
                    "sequence item {i}: expected str instance, {} found",
                    p.get_type().name()?
                )))
            }
        }
    }
    Ok(core::chain_name(&names))
}

#[pyfunction]
fn reached(pol: &Bound<'_, PyAny>, policies: &Bound<'_, PyAny>) -> R<Vec<String>> {
    Ok(core::reached(&pol_of(pol)?, &strs(policies)?))
}

#[pyfunction]
fn use_findings(pol: &Bound<'_, PyAny>, name: &str, direction: &str) -> R<Vec<String>> {
    core::use_findings(&pol_of(pol)?, name, direction).map_err(err)
}

// -------------------------------------------------------------- compiling

#[pyfunction]
#[pyo3(name = "_filter_entry")]
fn filter_entry(network: &str, kind: &str, upto: Option<i64>) -> R<Option<String>> {
    core::filter_entry(network, kind, upto).map_err(err)
}

#[pyfunction]
#[pyo3(name = "_family")]
fn family(network: &str) -> &'static str {
    core::family(network)
}

/// compile_all()'s and compile_policy()'s `hook`: quality.hook_lines(rmap),
/// imported when first asked, with the Python error carried past the core.
struct QualityHook<'py> {
    py: Python<'py>,
    failed: RefCell<Option<PyErr>>,
}

impl<'py> QualityHook<'py> {
    fn new(py: Python<'py>) -> Self {
        QualityHook {
            py,
            failed: RefCell::new(None),
        }
    }

    fn call(&self, rmap: &str) -> Result<Vec<String>, PyErrKind> {
        let got = self
            .py
            .import("quality")
            .and_then(|q| q.getattr("hook_lines"))
            .and_then(|f| f.call1((rmap,)))
            .and_then(|lines| strs(&lines));
        got.map_err(|e| {
            *self.failed.borrow_mut() = Some(e);
            PyErrKind::Value("quality.hook_lines".into())
        })
    }

    /// The core's answer, or the Python error the hook met.
    fn finish<T>(&self, got: Result<T, PyErrKind>) -> R<T> {
        match self.failed.borrow_mut().take() {
            Some(e) => Err(e),
            None => got.map_err(err),
        }
    }
}

#[pyfunction]
#[pyo3(signature = (pol, policy, direction, sub=None, inverted=None, hook=None))]
fn compile_policy(
    py: Python<'_>,
    pol: &Bound<'_, PyAny>,
    policy: &str,
    direction: &str,
    sub: Option<&Bound<'_, PyAny>>,
    inverted: Option<&Bound<'_, PyAny>>,
    hook: Option<&Bound<'_, PyAny>>,
) -> R<Vec<String>> {
    let pol = pol_of(pol)?;
    let q = QualityHook::new(py);
    let mut f = |rmap: &str| q.call(rmap);
    let h: Option<core::Hook<'_>> = if truthy(hook)? { Some(&mut f) } else { None };
    let got = core::compile_policy(&pol, policy, direction, truthy(sub)?, truthy(inverted)?, h);
    q.finish(got)
}

#[pyfunction]
#[pyo3(name = "_compile_term")]
#[pyo3(signature = (pol, policy, term, pos, offset, nxt, rmap, origin, direction, inverted=None))]
#[allow(clippy::too_many_arguments)]
fn compile_term(
    pol: &Bound<'_, PyAny>,
    policy: &str,
    term: &Bound<'_, PyAny>,
    pos: i64,
    offset: i64,
    nxt: i64,
    rmap: &str,
    origin: Option<String>,
    direction: &str,
    inverted: Option<&Bound<'_, PyAny>>,
) -> R<Option<core::Compiled>> {
    core::compile_term(
        &pol_of(pol)?,
        policy,
        &term_of(term)?,
        pos,
        offset,
        nxt,
        rmap,
        origin.as_deref(),
        direction,
        truthy(inverted)?,
    )
    .map_err(err)
}

/// A term's own `families` list is handed back itself, as the original
/// does; the families its `set src` says are a new list.
#[pyfunction]
fn term_families<'py>(py: Python<'py>, term: &Bound<'py, PyAny>) -> R<Bound<'py, PyAny>> {
    let own = term.getattr("families")?;
    if own.is_truthy()? {
        return Ok(own);
    }
    core::term_families(&term_of(term)?)
        .map_err(err)?
        .into_pyobject(py)
        .map(|l| l.into_any())
}

#[pyfunction]
#[pyo3(name = "_set_lines")]
#[pyo3(signature = (pol, term, fam=None, direction="import"))]
fn set_lines(
    pol: &Bound<'_, PyAny>,
    term: &Bound<'_, PyAny>,
    fam: Option<String>,
    direction: &str,
) -> R<Vec<String>> {
    core::set_lines(&pol_of(pol)?, &term_of(term)?, fam.as_deref(), direction).map_err(err)
}

#[pyfunction]
#[pyo3(signature = (pol, uses, hook=None))]
fn compile_all(
    py: Python<'_>,
    pol: &Bound<'_, PyAny>,
    uses: &Bound<'_, PyAny>,
    hook: Option<&Bound<'_, PyAny>>,
) -> R<Vec<String>> {
    let pol = pol_of(pol)?;
    let uses = uses_of(uses)?;
    let q = QualityHook::new(py);
    let mut f = |rmap: &str| q.call(rmap);
    let h: Option<core::Hook<'_>> = if truthy(hook)? { Some(&mut f) } else { None };
    let got = core::compile_all(&pol, &uses, h);
    q.finish(got)
}

#[pyfunction]
fn compiled_maps(pol: &Bound<'_, PyAny>, uses: &Bound<'_, PyAny>) -> R<Vec<core::MapUse>> {
    Ok(core::compiled_maps(&pol_of(pol)?, &uses_of(uses)?))
}

#[pyfunction]
fn name_collisions(pol: &Bound<'_, PyAny>, uses: &Bound<'_, PyAny>) -> R<Vec<(String, String)>> {
    core::name_collisions(&pol_of(pol)?, &uses_of(uses)?).map_err(err)
}

#[pyfunction]
#[pyo3(name = "_list_name")]
fn list_name(line: &str) -> R<(String, String)> {
    core::list_name(line).map_err(err)
}

/// An owner as name_collisions() builds it: (None, words), (policy, ("map",
/// role)) or (policy, term). (None, x) is x itself.
#[pyfunction]
#[pyo3(name = "_owner_words")]
fn owner_words<'py>(py: Python<'py>, owner: &Bound<'py, PyAny>) -> R<Bound<'py, PyAny>> {
    let o = unpack(owner, 2)?;
    if o[0].is_none() {
        return Ok(o[1].clone());
    }
    let policy = crate::py_str(&o[0])?;
    let owner = if let Ok(t) = o[1].cast::<PyTuple>() {
        Owner::Map(policy, t.get_item(1)?.extract()?)
    } else {
        Owner::Term(policy, crate::py_str(&o[1])?)
    };
    let said = core::owner_words(&owner).map_err(err)?;
    Ok(pyo3::types::PyString::new(py, &said).into_any())
}

// --------------------------------------------------------------- evaluate

#[pyfunction]
#[pyo3(signature = (pol, policy, prefix, direction="import"))]
fn evaluate(
    pol: &Bound<'_, PyAny>,
    policy: &str,
    prefix: &str,
    direction: &str,
) -> R<Vec<core::Row>> {
    core::evaluate(&pol_of(pol)?, policy, prefix, direction).map_err(err)
}

#[pyfunction]
#[pyo3(name = "_verdict")]
fn verdict(direction: &str) -> &'static str {
    core::verdict(direction)
}

#[pyfunction]
fn use_daemon(direction: &str) -> R<&'static str> {
    core::use_daemon(direction).map_err(err)
}

#[pyfunction]
fn clause_owner(
    pol: &Bound<'_, PyAny>,
    policy: &str,
    seq: &Bound<'_, PyAny>,
) -> R<Option<core::ClauseOwner>> {
    let pol = pol_of(pol)?;
    // An int past i64 is a number no clause has: past every policy, or, in
    // a chain, before the first, where Python's names[k] raises.
    if seq.is_instance_of::<pyo3::types::PyInt>() && seq.extract::<i64>().is_err() {
        let negative = seq.lt(0)?;
        if negative && core::chain(policy).len() > 1 {
            return Err(pyo3::exceptions::PyIndexError::new_err(
                "list index out of range",
            ));
        }
        return Ok(None);
    }
    core::clause_owner(&pol, policy, &value(seq)?).map_err(err)
}

#[pyfunction]
#[pyo3(signature = (pol, policy, direction, maps, sub=None, inverted=None))]
fn counters(
    pol: &Bound<'_, PyAny>,
    policy: &str,
    direction: &str,
    maps: &Bound<'_, PyAny>,
    sub: Option<&Bound<'_, PyAny>>,
    inverted: Option<&Bound<'_, PyAny>>,
) -> R<Option<Vec<core::Hits>>> {
    core::counters(
        &pol_of(pol)?,
        policy,
        direction,
        &value(maps)?,
        truthy(sub)?,
        truthy(inverted)?,
    )
    .map_err(err)
}

#[pyfunction]
fn as_path_regex(text: &str) -> String {
    core::as_path_regex(text)
}

#[pyfunction]
#[pyo3(name = "_members_match")]
fn members_match(lists: &Bound<'_, PyAny>, have: &Bound<'_, PyAny>) -> R<bool> {
    let lists: Vec<Vec<Value>> = lists
        .try_iter()?
        .map(|m| {
            let m = m?;
            if !m.is_truthy()? {
                return Ok(vec![]);
            }
            m.try_iter()?.map(|x| value(&x?)).collect()
        })
        .collect::<R<_>>()?;
    let have: Vec<Value> = have.try_iter()?.map(|x| value(&x?)).collect::<R<_>>()?;
    core::members_match(&lists, &have).map_err(err)
}

#[pyfunction]
#[pyo3(name = "_term_matches")]
fn term_matches(
    pol: &Bound<'_, PyAny>,
    term: &Bound<'_, PyAny>,
    route: &Bound<'_, PyAny>,
    origin: Option<String>,
) -> R<(Option<bool>, String)> {
    core::term_matches(
        &pol_of(pol)?,
        &term_of(term)?,
        &route_of(route)?,
        origin.as_deref(),
    )
    .map_err(err)
}

#[pyfunction]
#[pyo3(name = "_relative")]
fn relative(have: &Bound<'_, PyAny>, arg: &str) -> R<String> {
    let have = if have.is_none() {
        None
    } else {
        Some(value(have)?)
    };
    core::relative(have.as_ref(), arg).map_err(err)
}

fn simulation<'py>(py: Python<'py>, s: Simulation) -> R<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    d.set_item("steps", s.steps)?;
    d.set_item("assumed", s.assumed)?;
    d.set_item("said", s.said)?;
    d.set_item("route", map_py(py, s.route)?)?;
    d.set_item("verdict", s.verdict)?;
    d.set_item("by", s.by)?;
    Ok(d)
}

#[pyfunction]
#[pyo3(signature = (pol, policy, route, direction="import", depth=0))]
fn simulate<'py>(
    py: Python<'py>,
    pol: &Bound<'py, PyAny>,
    policy: &str,
    route: &Bound<'py, PyAny>,
    direction: &str,
    depth: i64,
) -> R<Bound<'py, PyDict>> {
    let s =
        core::simulate(&pol_of(pol)?, policy, &route_of(route)?, direction, depth).map_err(err)?;
    simulation(py, s)
}

/// (use, the words after it) - the same kind of sequence as `words`, cut
/// as the original cuts it - or (None, why).
#[pyfunction]
fn use_from_words<'py>(py: Python<'py>, words: &Bound<'py, PyAny>) -> R<Bound<'py, PyTuple>> {
    match core::use_from_words(&strs(words)?) {
        Ok((u, took)) => {
            let rest = words.get_item(PySlice::new(py, took as isize, isize::MAX, 1))?;
            (u, rest).into_pyobject(py)
        }
        Err(why) => (None::<String>, why).into_pyobject(py),
    }
}

#[pyfunction]
fn use_words(direction: &str) -> String {
    core::use_words(direction)
}

#[pyfunction]
#[pyo3(name = "_route_value")]
fn route_value<'py>(py: Python<'py>, key: &str, text: &str) -> R<Bound<'py, PyTuple>> {
    match core::route_value(key, text) {
        Ok(v) => (to_py(py, &v)?, None::<String>).into_pyobject(py),
        Err(why) => (None::<String>, why).into_pyobject(py),
    }
}

#[pyfunction]
fn route_from_words<'py>(
    py: Python<'py>,
    prefix: &str,
    words: &Bound<'py, PyAny>,
) -> R<Bound<'py, PyTuple>> {
    match core::route_from_words(prefix, &strs(words)?) {
        Ok((route, u)) => (map_py(py, route)?, u, None::<String>).into_pyobject(py),
        Err(why) => (None::<String>, None::<String>, why).into_pyobject(py),
    }
}

#[pyfunction]
fn describe_route(route: &Bound<'_, PyAny>) -> R<Vec<String>> {
    core::describe_route(&route_of(route)?).map_err(err)
}

#[pyfunction]
fn set_keys(pol: &Bound<'_, PyAny>, policy: &str) -> R<Vec<String>> {
    Ok(core::set_keys(&pol_of(pol)?, policy))
}

#[pyfunction]
fn added_members(pol: &Bound<'_, PyAny>, policy: &str, what: &str) -> R<Option<Vec<String>>> {
    core::added_members(&pol_of(pol)?, policy, what).map_err(err)
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    let _ = py;
    m.add_function(wrap_pyfunction!(vrf_name_error, m)?)?;
    m.add_function(wrap_pyfunction!(name_error, m)?)?;
    m.add_function(wrap_pyfunction!(network_error, m)?)?;
    m.add_function(wrap_pyfunction!(community_error, m)?)?;
    m.add_function(wrap_pyfunction!(large_community_error, m)?)?;
    m.add_function(wrap_pyfunction!(ext_community_error, m)?)?;
    m.add_function(wrap_pyfunction!(findings, m)?)?;
    m.add_function(wrap_pyfunction!(term_findings_a, m)?)?;
    m.add_function(wrap_pyfunction!(call_cycles, m)?)?;
    m.add_function(wrap_pyfunction!(reject_calls, m)?)?;
    m.add_function(wrap_pyfunction!(combinations, m)?)?;
    m.add_function(wrap_pyfunction!(nest, m)?)?;
    m.add_function(wrap_pyfunction!(unnest, m)?)?;
    m.add_function(wrap_pyfunction!(map_name, m)?)?;
    m.add_function(wrap_pyfunction!(use_origin, m)?)?;
    m.add_function(wrap_pyfunction!(use_default, m)?)?;
    m.add_function(wrap_pyfunction!(sub_map_name, m)?)?;
    m.add_function(wrap_pyfunction!(inverted_map_name, m)?)?;
    m.add_function(wrap_pyfunction!(called_maps, m)?)?;
    m.add_function(wrap_pyfunction!(export_lines, m)?)?;
    m.add_function(wrap_pyfunction!(igp_findings, m)?)?;
    m.add_function(wrap_pyfunction!(set_word, m)?)?;
    m.add_function(wrap_pyfunction!(chain, m)?)?;
    m.add_function(wrap_pyfunction!(chain_name, m)?)?;
    m.add_function(wrap_pyfunction!(reached, m)?)?;
    m.add_function(wrap_pyfunction!(use_findings, m)?)?;
    m.add_function(wrap_pyfunction!(filter_entry, m)?)?;
    m.add_function(wrap_pyfunction!(family, m)?)?;
    m.add_function(wrap_pyfunction!(compile_policy, m)?)?;
    m.add_function(wrap_pyfunction!(compile_term, m)?)?;
    m.add_function(wrap_pyfunction!(term_families, m)?)?;
    m.add_function(wrap_pyfunction!(set_lines, m)?)?;
    m.add_function(wrap_pyfunction!(compile_all, m)?)?;
    m.add_function(wrap_pyfunction!(compiled_maps, m)?)?;
    m.add_function(wrap_pyfunction!(name_collisions, m)?)?;
    m.add_function(wrap_pyfunction!(list_name, m)?)?;
    m.add_function(wrap_pyfunction!(owner_words, m)?)?;
    m.add_function(wrap_pyfunction!(evaluate, m)?)?;
    m.add_function(wrap_pyfunction!(verdict, m)?)?;
    m.add_function(wrap_pyfunction!(use_daemon, m)?)?;
    m.add_function(wrap_pyfunction!(clause_owner, m)?)?;
    m.add_function(wrap_pyfunction!(counters, m)?)?;
    m.add_function(wrap_pyfunction!(as_path_regex, m)?)?;
    m.add_function(wrap_pyfunction!(members_match, m)?)?;
    m.add_function(wrap_pyfunction!(term_matches, m)?)?;
    m.add_function(wrap_pyfunction!(relative, m)?)?;
    m.add_function(wrap_pyfunction!(simulate, m)?)?;
    m.add_function(wrap_pyfunction!(use_from_words, m)?)?;
    m.add_function(wrap_pyfunction!(use_words, m)?)?;
    m.add_function(wrap_pyfunction!(route_value, m)?)?;
    m.add_function(wrap_pyfunction!(route_from_words, m)?)?;
    m.add_function(wrap_pyfunction!(describe_route, m)?)?;
    m.add_function(wrap_pyfunction!(set_keys, m)?)?;
    m.add_function(wrap_pyfunction!(added_members, m)?)?;
    Ok(())
}
