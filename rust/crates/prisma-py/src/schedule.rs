//! prisma_native.schedule: what src/prismash/schedule.py exposes, over
//! prisma_core::schedule.
//!
//! Three things are Python's own here, called through this module's `time`,
//! `hashlib` and `os` attributes at call time (so a caller that replaces one
//! sees the same effect as with the original):
//!   * the local time: `time.localtime`, `mktime`, `strptime`, `strftime` -
//!     the zone rules are the C library's, and Rust's std has none;
//!   * `hashlib.sha256` for config_hash - no hash crate is vendored;
//!   * `os.umask` for Slot.arm - std has no umask, and no libc is a dependency.
//!
//! The files themselves are std::fs, with OSError built from the errno, its
//! text and the file name(s), as Python's own `open`/`os.replace`/`os.remove`
//! raise it.

use crate::py_str;
use prisma_core::pyval::{posix_dirname, posix_split, PyErrKind, PyNum};
use prisma_core::schedule::{self as core, Clock, Tm};
use prisma_core::system;
use pyo3::exceptions::{PyOSError, PyTypeError, PyUnicodeDecodeError, PyValueError};
use pyo3::prelude::*;
use pyo3::sync::PyOnceLock;
use pyo3::types::{PyBytes, PyDict, PyFloat, PyInt, PyString, PyTuple};
use std::io::Write;

static MODULE: PyOnceLock<Py<PyModule>> = PyOnceLock::new();

fn attr<'py>(py: Python<'py>, name: &str) -> PyResult<Bound<'py, PyAny>> {
    MODULE.get(py).expect("registered").bind(py).getattr(name)
}

/// A Python error carried through the core's Clock.
struct ClockErr(PyErr);

impl From<PyErrKind> for ClockErr {
    fn from(e: PyErrKind) -> Self {
        ClockErr(crate::err(e))
    }
}

impl From<ClockErr> for PyErr {
    fn from(e: ClockErr) -> Self {
        e.0
    }
}

impl From<PyErr> for ClockErr {
    fn from(e: PyErr) -> Self {
        ClockErr(e)
    }
}

/// The box's local time, as this module's `time` answers it.
struct PyClock<'py> {
    py: Python<'py>,
    time: Bound<'py, PyAny>,
}

impl<'py> PyClock<'py> {
    fn new(py: Python<'py>) -> PyResult<Self> {
        Ok(PyClock {
            py,
            time: attr(py, "time")?,
        })
    }
}

fn tm_of(t: &Bound<'_, PyAny>) -> PyResult<Tm> {
    let f = |n: &str| -> PyResult<i64> { t.getattr(n)?.extract() };
    Ok(Tm {
        year: f("tm_year")?,
        mon: f("tm_mon")?,
        mday: f("tm_mday")?,
        hour: f("tm_hour")?,
        min: f("tm_min")?,
        sec: f("tm_sec")?,
        wday: f("tm_wday")?,
        yday: f("tm_yday")?,
        isdst: f("tm_isdst")?,
    })
}

fn num_to_py<'py>(py: Python<'py>, n: PyNum) -> PyResult<Bound<'py, PyAny>> {
    Ok(match n {
        PyNum::Int(i) => i.into_pyobject(py)?.into_any(),
        PyNum::Float(f) => PyFloat::new(py, f).into_any(),
    })
}

/// An int or a float from Python, kept as which it is.
fn num_of(v: &Bound<'_, PyAny>) -> PyResult<PyNum> {
    if v.is_instance_of::<PyInt>() {
        Ok(PyNum::Int(v.extract()?))
    } else if v.is_instance_of::<PyFloat>() {
        Ok(PyNum::Float(v.extract()?))
    } else {
        Err(PyTypeError::new_err(format!(
            "'{}' object cannot be interpreted as a number",
            v.get_type().name()?
        )))
    }
}

impl Clock for PyClock<'_> {
    type Error = ClockErr;

    fn localtime(&self, epoch: PyNum) -> Result<Tm, ClockErr> {
        let t = self
            .time
            .call_method1("localtime", (num_to_py(self.py, epoch)?,))?;
        Ok(tm_of(&t)?)
    }

    fn mktime(&self, t: [i64; 9]) -> Result<f64, ClockErr> {
        let tup = PyTuple::new(self.py, t)?;
        Ok(self.time.call_method1("mktime", (tup,))?.extract()?)
    }

    fn strptime_date(&self, s: &str) -> Result<Option<Tm>, ClockErr> {
        match self.time.call_method1("strptime", (s, "%Y-%m-%d")) {
            Ok(t) => Ok(Some(tm_of(&t)?)),
            Err(e) if e.is_instance_of::<PyValueError>(self.py) => Ok(None),
            Err(e) => Err(ClockErr(e)),
        }
    }

    fn strftime(&self, fmt: &str, t: &Tm) -> Result<String, ClockErr> {
        let tup = PyTuple::new(
            self.py,
            [
                t.year, t.mon, t.mday, t.hour, t.min, t.sec, t.wday, t.yday, t.isdst,
            ],
        )?;
        Ok(self.time.call_method1("strftime", (fmt, tup))?.extract()?)
    }
}

/// `time.time() if now is None else now`, with this module's `time`.
fn now_num(py: Python<'_>, now: Option<&Bound<'_, PyAny>>) -> PyResult<PyNum> {
    match now {
        Some(n) if !n.is_none() => num_of(n),
        _ => num_of(&attr(py, "time")?.call_method0("time")?),
    }
}

/// True if `v` is a decimal number THIS BOX WILL PARSE, ASCII digits only.
/// (system.is_number, which the original imports by name.)
#[pyfunction]
fn is_number(v: &Bound<'_, PyAny>) -> PyResult<bool> {
    Ok(system::is_number(&py_str(v)?))
}

/// (hour, minute) of `HH:MM`, or None.
#[pyfunction]
#[pyo3(name = "_hhmm")]
fn hhmm(word: &str) -> Option<(i64, i64)> {
    core::hhmm(word)
}

fn when_tuple<'py>(py: Python<'py>, w: core::When) -> PyResult<Bound<'py, PyTuple>> {
    match w {
        Ok(n) => PyTuple::new(py, [num_to_py(py, n)?, py.None().into_bound(py)]),
        Err(why) => PyTuple::new(
            py,
            [py.None().into_bound(py), PyString::new(py, &why).into_any()],
        ),
    }
}

/// (epoch, None) for the moment `words` name, or (None, reason).
///
/// `HH:MM` is the next such time, today if it is still ahead and tomorrow if
/// it is not; a day name is the next such day, and the same day a week on
/// when it is today and the time has passed. All in the box's own local time,
/// which is what its clock and its `show clock` say.
#[pyfunction]
#[pyo3(signature = (words, now=None))]
fn parse_when<'py>(
    py: Python<'py>,
    words: Vec<String>,
    now: Option<&Bound<'py, PyAny>>,
) -> PyResult<Bound<'py, PyTuple>> {
    let now = now_num(py, now)?;
    let w = core::parse_when(&PyClock::new(py)?, &words, now)?;
    when_tuple(py, w)
}

/// The epoch of `hm` on the local day `days` after `local`'s.
#[pyfunction]
#[pyo3(name = "_at")]
fn at(py: Python<'_>, local: &Bound<'_, PyAny>, hm: &Bound<'_, PyAny>, days: i64) -> PyResult<f64> {
    let f = |n: &str| -> PyResult<i64> { local.getattr(n)?.extract() };
    let tm = Tm {
        year: f("tm_year")?,
        mon: f("tm_mon")?,
        mday: f("tm_mday")?,
        hour: 0,
        min: 0,
        sec: 0,
        wday: 0,
        yday: 0,
        isdst: -1,
    };
    let hm = (hm.get_item(0)?.extract()?, hm.get_item(1)?.extract()?);
    Ok(core::at(&PyClock::new(py)?, &tm, hm, days)?)
}

/// `when`, or why it is too soon or too far: (when, None) or (None, reason).
#[pyfunction]
#[pyo3(name = "_bounded")]
fn bounded<'py>(
    py: Python<'py>,
    when: &Bound<'py, PyAny>,
    now: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyTuple>> {
    match core::bounded(num_of(when)?, num_of(now)?) {
        Ok(_) => PyTuple::new(py, [when.clone(), py.None().into_bound(py)]),
        Err(why) => when_tuple(py, Err(why)),
    }
}

/// `2026-12-17 03:00` in the box's local time.
#[pyfunction]
fn stamp(py: Python<'_>, epoch: &Bound<'_, PyAny>) -> PyResult<String> {
    Ok(core::stamp(&PyClock::new(py)?, num_of(epoch)?)?)
}

/// What a scheduled commit is bound to: the running configuration's text.
#[pyfunction]
fn config_hash(py: Python<'_>, text: &Bound<'_, PyAny>) -> PyResult<String> {
    let data = text.call_method1("encode", ("utf-8",))?;
    attr(py, "hashlib")?
        .call_method1("sha256", (data,))?
        .call_method0("hexdigest")?
        .extract()
}

/// "wait", "run" or "late" for one pending action: not yet, now, or past its
/// moment by more than LATE_SECONDS (a box that was off, or a unit that was
/// stopped) - which is dropped and not carried out.
#[pyfunction]
#[pyo3(signature = (pending, now=None))]
fn due(
    py: Python<'_>,
    pending: &Bound<'_, PyAny>,
    now: Option<&Bound<'_, PyAny>>,
) -> PyResult<&'static str> {
    let now = now_num(py, now)?;
    let when = num_of(&pending.get_item("when")?)?;
    Ok(core::due(when.f64(), now.f64()))
}

/// The `show schedule` rows for what is pending, each inside 79 columns.
#[pyfunction]
#[pyo3(signature = (pendings, now=None))]
fn rows(
    py: Python<'_>,
    pendings: &Bound<'_, PyAny>,
    now: Option<&Bound<'_, PyAny>>,
) -> PyResult<Vec<String>> {
    let now = now_num(py, now)?;
    let mut list = Vec::new();
    if pendings.is_truthy()? {
        for p in pendings.try_iter()? {
            let p = p?;
            list.push(core::Row {
                when: num_of(&p.get_item("when")?)?,
                is_commit: p.get_item("kind")?.eq("commit")?,
                by: p.get_item("by")?.extract()?,
            });
        }
    }
    Ok(core::rows(&PyClock::new(py)?, &list, now)?)
}

// ------------------------------------------------------------------ files

/// OSError as Python raises it: errno, its text, and the file name(s) - which
/// Python's OSError() turns into the subclass the errno names.
fn os_error(e: &std::io::Error, file: Option<&str>, file2: Option<&str>) -> PyErr {
    match e.raw_os_error() {
        Some(code) => {
            let full = e.to_string();
            let text = full
                .strip_suffix(&format!(" (os error {code})"))
                .unwrap_or(&full)
                .to_string();
            match (file, file2) {
                (Some(a), Some(b)) => {
                    PyOSError::new_err((code, text, a.to_string(), None::<i32>, b.to_string()))
                }
                (Some(a), None) => PyOSError::new_err((code, text, a.to_string())),
                _ => PyOSError::new_err((code, text)),
            }
        }
        None => PyOSError::new_err(e.to_string()),
    }
}

/// Python refuses a path with a NUL in it before the system call.
fn no_nul(p: &str) -> PyResult<()> {
    if p.contains('\0') {
        Err(PyValueError::new_err("embedded null byte"))
    } else {
        Ok(())
    }
}

/// `os.makedirs(name, exist_ok=True)`, step for step, so the error names the
/// directory Python's would.
fn makedirs(py: Python<'_>, name: &str) -> PyResult<()> {
    no_nul(name)?;
    let (mut head, mut tail) = posix_split(name);
    if tail.is_empty() {
        (head, tail) = posix_split(head);
    }
    if !head.is_empty() && !tail.is_empty() && !std::path::Path::new(head).exists() {
        if let Err(e) = makedirs(py, head) {
            if !e.is_instance_of::<pyo3::exceptions::PyFileExistsError>(py) {
                return Err(e);
            }
        }
        if tail == "." {
            return Ok(());
        }
    }
    match std::fs::create_dir(name) {
        Ok(()) => Ok(()),
        Err(_) if std::path::Path::new(name).is_dir() => Ok(()),
        Err(e) => Err(os_error(&e, Some(name), None)),
    }
}

/// One pending action on disk: `kind`, when, who asked, and for a commit the
/// configuration to apply and the hash of the one it was written against.
/// Written whole and renamed into place, because the unit that reads it fires
/// every few seconds and a half-written file is a configuration it would
/// apply to itself.
///
/// `kind` and `path` are attributes as in the original (and read at each
/// call), and an instance takes any other attribute, a method included.
#[pyclass(name = "Slot", module = "schedule", dict, subclass)]
struct Slot {
    #[pyo3(get, set)]
    kind: Py<PyAny>,
    #[pyo3(get, set)]
    path: Py<PyAny>,
}

#[pymethods]
impl Slot {
    #[new]
    fn new(
        py: Python<'_>,
        directory: &Bound<'_, PyAny>,
        kind: &Bound<'_, PyAny>,
    ) -> PyResult<Self> {
        let d: String = attr(py, "os")?
            .call_method1("fspath", (directory,))?
            .extract()?;
        let path = core::slot_path(&d, &py_str(kind)?);
        Ok(Slot {
            kind: kind.clone().unbind(),
            path: PyString::new(py, &path).into_any().unbind(),
        })
    }

    /// arm(when, who, base="", body="", umask=0o007), with Python's
    /// defaults: an argument given as None is None, not absent, so
    /// `body=None` raises in write() and `umask=None` in os.umask(), as the
    /// original does (#695). PyO3's Option cannot tell the two apart, so the
    /// optional arguments are read off *args and **kwargs.
    #[pyo3(signature = (when, who, *args, **kwargs))]
    fn arm(
        &self,
        py: Python<'_>,
        when: &Bound<'_, PyAny>,
        who: &Bound<'_, PyAny>,
        args: &Bound<'_, pyo3::types::PyTuple>,
        kwargs: Option<&Bound<'_, pyo3::types::PyDict>>,
    ) -> PyResult<()> {
        const NAMES: [&str; 3] = ["base", "body", "umask"];
        if args.len() > NAMES.len() {
            return Err(PyTypeError::new_err(format!(
                "Slot.arm() takes from 3 to 6 positional arguments but {} were given",
                args.len() + 3
            )));
        }
        let mut given: [Option<Bound<'_, PyAny>>; 3] = [None, None, None];
        for (i, a) in args.iter().enumerate() {
            given[i] = Some(a);
        }
        if let Some(kw) = kwargs {
            for (k, v) in kw.iter() {
                let k: String = k.extract()?;
                let Some(i) = NAMES.iter().position(|n| *n == k) else {
                    return Err(PyTypeError::new_err(format!(
                        "Slot.arm() got an unexpected keyword argument '{k}'"
                    )));
                };
                if given[i].is_some() {
                    return Err(PyTypeError::new_err(format!(
                        "Slot.arm() got multiple values for argument '{k}'"
                    )));
                }
                given[i] = Some(v);
            }
        }
        let [base, body, umask] = given;
        let empty = pyo3::types::PyString::new(py, "").into_any();
        let base = base.unwrap_or_else(|| empty.clone());
        let body = body.unwrap_or_else(|| empty.clone());
        let path: String = self.path.bind(py).extract()?;
        let tmp = format!("{path}.new");
        let os = attr(py, "os")?;
        let umask = match umask {
            Some(u) => u,
            None => 0o007_i32.into_pyobject(py)?.into_any(),
        };
        let old = os.call_method1("umask", (umask,))?;
        let done = self.write(py, &path, &tmp, when, who, Some(&base), Some(&body));
        os.call_method1("umask", (old,))?;
        done
    }

    /// {"kind", "when", "by", "base", "body"}, or None for nothing pending
    /// - and for a file this account cannot read, which the banner asks too.
    /// A file that cannot be parsed is pending and due, so the box acts on
    /// it (as ConfirmPending.read does) rather than dropping it.
    fn read<'py>(&self, py: Python<'py>) -> PyResult<Option<Bound<'py, PyDict>>> {
        let path: String = self.path.bind(py).extract()?;
        no_nul(&path)?;
        let bytes = match std::fs::read(&path) {
            Ok(b) => b,
            Err(_) => return Ok(None),
        };
        let text = match std::str::from_utf8(&bytes) {
            Ok(t) => t,
            // Python's own decoder raises, so the error is the one open().read()
            // raises, reason and position included.
            Err(_) => {
                PyBytes::new(py, &bytes).call_method1("decode", ("utf-8",))?;
                return Err(PyUnicodeDecodeError::new_err("invalid utf-8"));
            }
        };
        let p = core::parse_slot(text);
        let d = PyDict::new(py);
        d.set_item("kind", self.kind.bind(py))?;
        d.set_item("when", p.when)?;
        d.set_item("by", p.by)?;
        d.set_item("base", p.base)?;
        d.set_item("body", p.body)?;
        Ok(Some(d))
    }

    fn clear(&self, py: Python<'_>) -> PyResult<()> {
        let path: String = self.path.bind(py).extract()?;
        no_nul(&path)?;
        match std::fs::remove_file(&path) {
            Ok(()) => Ok(()),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(()),
            Err(e) => Err(os_error(&e, Some(&path), None)),
        }
    }
}

impl Slot {
    /// arm()'s body between the two umask calls: the directory, the file
    /// written whole under its temporary name, and the rename. Each header
    /// line is spelled as the original writes it, in its order, so a value
    /// that cannot be spelled leaves what the original's would.
    #[allow(clippy::too_many_arguments)]
    fn write(
        &self,
        py: Python<'_>,
        path: &str,
        tmp: &str,
        when: &Bound<'_, PyAny>,
        who: &Bound<'_, PyAny>,
        base: Option<&Bound<'_, PyAny>>,
        body: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<()> {
        makedirs(py, posix_dirname(path))?;
        no_nul(tmp)?;
        let mut fh = std::fs::File::create(tmp).map_err(|e| os_error(&e, Some(tmp), None))?;
        let or_dash = |v: Option<&Bound<'_, PyAny>>| -> PyResult<String> {
            match v {
                Some(v) if v.is_truthy()? => py_str(v),
                _ => Ok(String::new()),
            }
        };
        // The original writes line by line into its buffer; what it had
        // written when a value could not be spelled is in the file after.
        let mut lines = Vec::new();
        let spelled = (|| -> PyResult<(String, String, String, String, String)> {
            let kind = py_str(self.kind.bind(py))?;
            lines.push(format!("# prisma-routing scheduled {kind}\n"));
            let when = py.get_type::<PyInt>().call1((when,))?.str()?.to_string();
            lines.push(format!("# when {when}\n"));
            let who = or_dash(Some(who))?;
            lines.push(format!(
                "# by {}\n",
                if who.is_empty() { "-" } else { &who }
            ));
            let base = or_dash(base)?;
            lines.push(format!(
                "# base {}\n",
                if base.is_empty() { "-" } else { &base }
            ));
            let body: String = match body {
                Some(b) => b.extract().map_err(|_| {
                    PyTypeError::new_err(format!(
                        "write() argument must be str, not {}",
                        b.get_type()
                            .name()
                            .map(|n| n.to_string())
                            .unwrap_or_default()
                    ))
                })?,
                None => String::new(),
            };
            Ok((kind, when, who, base, body))
        })();
        let (kind, when, who, base, body) = match spelled {
            Ok(s) => s,
            Err(e) => {
                let _ = fh.write_all(lines.concat().as_bytes());
                return Err(e);
            }
        };
        fh.write_all(core::slot_text(&kind, &when, &who, &base, &body).as_bytes())
            .map_err(|e| os_error(&e, None, None))?;
        drop(fh);
        std::fs::rename(tmp, path).map_err(|e| os_error(&e, Some(tmp), Some(path)))
    }
}

pub fn register(py: Python<'_>, m: &Bound<'_, PyModule>) -> PyResult<()> {
    for f in [
        wrap_pyfunction!(is_number, m)?,
        wrap_pyfunction!(hhmm, m)?,
        wrap_pyfunction!(parse_when, m)?,
        wrap_pyfunction!(at, m)?,
        wrap_pyfunction!(bounded, m)?,
        wrap_pyfunction!(stamp, m)?,
        wrap_pyfunction!(config_hash, m)?,
        wrap_pyfunction!(due, m)?,
        wrap_pyfunction!(rows, m)?,
    ] {
        m.add_function(f)?;
    }
    m.add_class::<Slot>()?;
    for name in ["hashlib", "os", "time"] {
        m.add(name, py.import(name)?)?;
    }
    m.add("LATE_SECONDS", core::LATE_SECONDS)?;
    m.add("HORIZON_DAYS", core::HORIZON_DAYS)?;
    m.add("MIN_SECONDS", core::MIN_SECONDS)?;
    m.add("KINDS", PyTuple::new(py, core::KINDS)?)?;
    m.add("_DAYS", PyTuple::new(py, core::DAYS)?)?;
    m.add("USAGE_WHEN", core::USAGE_WHEN)?;
    let _ = MODULE.set(py, m.clone().unbind());
    Ok(())
}
