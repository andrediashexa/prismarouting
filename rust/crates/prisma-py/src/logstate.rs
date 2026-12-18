//! prisma_native.logstate: what src/prismash/logstate.py exposes, over
//! prisma_core::logstate.
//!
//! What the original reads from its own globals at call time is read here
//! from this module object at call time too: `time` (for `time.time()`) and
//! `LOG_STALL` (LogWatch's default), so a caller that replaces either sees
//! the same effect. The watcher's state sits behind a Mutex that is never
//! held while Python runs: every conversion happens outside it.

use crate::{err, to_py, value};
use prisma_core::logstate as core;
use pyo3::prelude::*;
use pyo3::sync::PyOnceLock;
use pyo3::types::{PyList, PyTuple};
use serde_json::Value;
use std::sync::{Mutex, MutexGuard};

static MODULE: PyOnceLock<Py<PyModule>> = PyOnceLock::new();

fn attr<'py>(py: Python<'py>, name: &str) -> PyResult<Bound<'py, PyAny>> {
    MODULE.get(py).expect("registered").bind(py).getattr(name)
}

/// `time.time() if now is None else now`, with this module's `time`.
fn now_value(py: Python<'_>, now: Option<&Bound<'_, PyAny>>) -> PyResult<Value> {
    match now {
        Some(n) if !n.is_none() => value(n),
        _ => value(&attr(py, "time")?.call_method0("time")?),
    }
}

/// Item assignments the core made to `new`, made again on the Python dict
/// `target`, so the caller's dict is changed in place as the original's is.
fn write_back(
    py: Python<'_>,
    target: &Bound<'_, PyAny>,
    old: &Value,
    new: &Value,
    skip: &str,
) -> PyResult<()> {
    if let Some(m) = new.as_object() {
        for (k, v) in m {
            if k != skip && old.get(k) != Some(v) {
                target.set_item(k, to_py(py, v)?)?;
            }
        }
    }
    Ok(())
}

/// The integers `pattern` captures in `line`, or None when it does not match.
/// Every group the callers write is `(\d+)`, so each is digits.
#[pyfunction]
#[pyo3(name = "_num")]
fn num(pattern: &str, line: &str) -> PyResult<Option<Vec<i64>>> {
    core::num(pattern, line).map_err(err)
}

/// `show bpa logging` as a dict: the IPFIX section's lines, the TCP carrier
/// line, and the two TCP streams. A line it does not know is left out; a
/// stream whose section says "disabled" has configured False.
#[pyfunction]
fn parse_logging<'py>(py: Python<'py>, text: &str) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &core::parse_logging(text).map_err(err)?)
}

/// One line of the IPFIX section into `out`.
#[pyfunction]
#[pyo3(name = "_udp_line")]
fn udp_line(py: Python<'_>, out: &Bound<'_, PyAny>, body: &str) -> PyResult<()> {
    let old = value(out)?;
    let mut new = old.clone();
    core::udp_line(&mut new, body).map_err(err)?;
    write_back(py, out, &old, &new, "udp")?;
    write_back(py, &out.get_item("udp")?, &old["udp"], &new["udp"], "")
}

/// One line of a TCP stream's section into the stream's dict `s`.
#[pyfunction]
#[pyo3(name = "_tcp_line")]
fn tcp_line(py: Python<'_>, s: &Bound<'_, PyAny>, body: &str) -> PyResult<()> {
    let old = value(s)?;
    let mut new = old.clone();
    core::tcp_line(&mut new, body).map_err(err)?;
    write_back(py, s, &old, &new, "")
}

/// The three streams of a parsed screen as rows of LogStream's fields, before
/// the watcher's verdict.
#[pyfunction]
fn stream_rows<'py>(py: Python<'py>, p: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &core::stream_rows(&value(p)?).map_err(err)?)
}

/// An Event's fields, as state_events() builds them.
#[pyfunction]
#[pyo3(name = "_event")]
fn event<'py>(py: Python<'py>, kind: &str, text: &str) -> PyResult<Bound<'py, PyAny>> {
    to_py(py, &core::event(kind, text))
}

/// 'log container' / 'dataplane' for a sentence.
#[pyfunction]
#[pyo3(name = "_who")]
fn who(carrier: &Bound<'_, PyAny>) -> PyResult<&'static str> {
    Ok(core::who(&value(carrier)?))
}

/// Readings of the screen over time: each stream's verdict (delivering or
/// stalled, and since when it last got anything out), the events between
/// two readings, and the health answer. Thread-safe: the server's watcher
/// thread, GetLogging and the health service all feed and read it.
#[pyclass(name = "LogWatch", module = "logstate", frozen)]
struct LogWatch {
    inner: Mutex<core::LogWatch>,
}

impl LogWatch {
    fn lock(&self) -> MutexGuard<'_, core::LogWatch> {
        self.inner.lock().unwrap_or_else(|e| e.into_inner())
    }
}

fn events_list<'py>(py: Python<'py>, evs: &[(i64, Value)]) -> PyResult<Bound<'py, PyList>> {
    let mut items = Vec::new();
    for (s, e) in evs {
        items.push(PyTuple::new(
            py,
            [s.into_pyobject(py)?.into_any(), to_py(py, e)?],
        )?);
    }
    PyList::new(py, items)
}

#[pymethods]
impl LogWatch {
    #[new]
    #[pyo3(signature = (stall=None, keep=core::LOG_EVENTS_KEPT))]
    fn new(py: Python<'_>, stall: Option<&Bound<'_, PyAny>>, keep: i64) -> PyResult<Self> {
        let stall = match stall {
            Some(s) if !s.is_none() => value(s)?,
            _ => value(&attr(py, "LOG_STALL")?)?,
        };
        Ok(LogWatch {
            inner: Mutex::new(core::LogWatch::new(stall, keep)),
        })
    }

    /// Take one reading of the screen (or "" when the dataplane did not
    /// answer); returns the events it caused.
    #[pyo3(signature = (text, now=None))]
    fn observe<'py>(
        &self,
        py: Python<'py>,
        text: &str,
        now: Option<&Bound<'py, PyAny>>,
    ) -> PyResult<Bound<'py, PyAny>> {
        let now = now_value(py, now)?;
        let evs = self.lock().observe(text, &now);
        to_py(py, &evs.map_err(err)?)
    }

    /// Fill r's verdict from its history; the events its change makes.
    #[pyo3(name = "_verdict")]
    fn verdict<'py>(
        &self,
        py: Python<'py>,
        r: &Bound<'py, PyAny>,
        before: &Bound<'py, PyAny>,
        now: &Bound<'py, PyAny>,
    ) -> PyResult<Bound<'py, PyAny>> {
        let old = value(r)?;
        let before = if before.is_none() {
            None
        } else {
            Some(value(before)?)
        };
        let now = value(now)?;
        let mut new = old.clone();
        let evs = self.lock().verdict(&mut new, before.as_ref(), &now);
        let evs = evs.map_err(err)?;
        write_back(py, r, &old, &new, "")?;
        to_py(py, &evs)
    }

    /// The sentence a stalled stream's stalled_reason carries.
    #[staticmethod]
    #[pyo3(name = "_why")]
    fn why(r: &Bound<'_, PyAny>, idle: &Bound<'_, PyAny>) -> PyResult<String> {
        core::why(&value(r)?, &value(idle)?).map_err(err)
    }

    /// ("SERVING"|"NOT_SERVING", reason) for prisma.v1.LogExport.
    fn health(&self) -> PyResult<(&'static str, String)> {
        let h = self.lock().health();
        h.map_err(err)
    }

    /// The latest reading: (parsed, rows, text, at, error).
    fn snapshot<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyTuple>> {
        let w = self.lock().clone();
        let parsed = match &w.parsed {
            Some(p) => to_py(py, p)?,
            None => py.None().into_bound(py),
        };
        PyTuple::new(
            py,
            [
                parsed,
                to_py(py, &w.rows)?,
                w.text.into_pyobject(py)?.into_any(),
                to_py(py, &w.at)?,
                w.error.into_pyobject(py)?.into_any(),
            ],
        )
    }

    /// The kept events after `seq`, oldest first: [(seq, event)].
    fn events_after<'py>(&self, py: Python<'py>, seq: f64) -> PyResult<Bound<'py, PyList>> {
        let evs = self.lock().events_after(seq);
        events_list(py, &evs)
    }

    /// The sequence number of the newest event (0 for none).
    fn last_seq(&self) -> i64 {
        self.lock().last_seq()
    }

    #[getter]
    fn stall<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyAny>> {
        let v = self.lock().stall.clone();
        to_py(py, &v)
    }

    #[setter]
    fn set_stall(&self, v: &Bound<'_, PyAny>) -> PyResult<()> {
        let v = value(v)?;
        self.lock().stall = v;
        Ok(())
    }

    #[getter]
    fn keep(&self) -> i64 {
        self.lock().keep
    }

    #[setter]
    fn set_keep(&self, v: i64) {
        self.lock().keep = v;
    }

    #[getter]
    fn parsed<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyAny>> {
        let v = self.lock().parsed.clone();
        match v {
            Some(p) => to_py(py, &p),
            None => Ok(py.None().into_bound(py)),
        }
    }

    #[getter]
    fn rows<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyAny>> {
        let v = self.lock().rows.clone();
        to_py(py, &v)
    }

    #[getter]
    fn text(&self) -> String {
        self.lock().text.clone()
    }

    #[getter]
    fn at<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyAny>> {
        let v = self.lock().at.clone();
        to_py(py, &v)
    }

    #[getter]
    fn error(&self) -> String {
        self.lock().error.clone()
    }

    #[getter]
    fn track<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyAny>> {
        let v = Value::Object(self.lock().track.clone());
        to_py(py, &v)
    }

    #[getter]
    fn events<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyList>> {
        let v = self.lock().events.clone();
        events_list(py, &v)
    }

    #[getter]
    fn seq(&self) -> i64 {
        self.lock().seq
    }
}

/// `float(os.environ.get(name, default) or default)`, as the original reads
/// its two intervals at import.
fn env_seconds<'py>(py: Python<'py>, name: &str, default: &str) -> PyResult<Bound<'py, PyAny>> {
    let os = py.import("os")?;
    let v = os
        .getattr("environ")?
        .call_method1("get", (name, default))?;
    let v = if v.is_truthy()? {
        v
    } else {
        default
            .parse::<i64>()
            .unwrap_or(0)
            .into_pyobject(py)?
            .into_any()
    };
    py.get_type::<pyo3::types::PyFloat>().call1((v,))
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    for f in [
        wrap_pyfunction!(num, m)?,
        wrap_pyfunction!(parse_logging, m)?,
        wrap_pyfunction!(udp_line, m)?,
        wrap_pyfunction!(tcp_line, m)?,
        wrap_pyfunction!(stream_rows, m)?,
        wrap_pyfunction!(event, m)?,
        wrap_pyfunction!(who, m)?,
    ] {
        m.add_function(f)?;
    }
    m.add_class::<LogWatch>()?;
    for name in ["os", "re", "threading", "time"] {
        m.add(name, py.import(name)?)?;
    }
    m.add("LOG_STALL", env_seconds(py, "PRISMA_API_LOG_STALL", "60")?)?;
    m.add(
        "LOG_INTERVAL",
        env_seconds(py, "PRISMA_API_LOG_INTERVAL", "10")?,
    )?;
    m.add("LOG_EVENTS_KEPT", core::LOG_EVENTS_KEPT)?;
    m.add("STREAMS", PyTuple::new(py, core::STREAMS)?)?;
    m.add("_N", core::N)?;
    let _ = MODULE.set(py, m.clone().unbind());
    Ok(())
}
