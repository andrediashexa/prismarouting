//! Python's semantics where the port has to keep them.
//!
//! The modules being ported read text the dataplane and FRR print, and dicts
//! the Shell builds. Where Python's builtins answer differently from Rust's
//! (`str.splitlines` breaks on eleven characters, `str.strip` on a different
//! whitespace set, `int()` on padded text, `str(None)` is "None"), the port
//! uses these, so a screen reads the same through both implementations. The
//! end state - every caller typed Rust - needs only the text helpers.

use serde_json::Value;
use std::fmt;

/// An error a Python caller would have seen raised, by its class.
#[derive(Debug, Clone, PartialEq)]
pub enum PyErrKind {
    Key(String),
    Value(String),
    Type(String),
    Attribute(String),
    Overflow(String),
    /// IndexError.
    Index(String),
    /// `ipaddress.AddressValueError`, a ValueError.
    AddressValue(String),
    /// `ipaddress.NetmaskValueError`, a ValueError.
    NetmaskValue(String),
    /// RecursionError: a recursion deeper than the port allows (#679).
    Recursion(String),
}

impl fmt::Display for PyErrKind {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            PyErrKind::Key(s) => write!(f, "KeyError: {s}"),
            PyErrKind::Value(s) => write!(f, "ValueError: {s}"),
            PyErrKind::Type(s) => write!(f, "TypeError: {s}"),
            PyErrKind::Attribute(s) => write!(f, "AttributeError: {s}"),
            PyErrKind::Overflow(s) => write!(f, "OverflowError: {s}"),
            PyErrKind::Index(s) => write!(f, "IndexError: {s}"),
            PyErrKind::AddressValue(s) => write!(f, "AddressValueError: {s}"),
            PyErrKind::NetmaskValue(s) => write!(f, "NetmaskValueError: {s}"),
            PyErrKind::Recursion(s) => write!(f, "RecursionError: {s}"),
        }
    }
}

impl std::error::Error for PyErrKind {}

pub type PyResult<T> = Result<T, PyErrKind>;

/// `str.isspace()` for one character: Unicode White_Space plus the four
/// information separators U+001C..U+001F, which Python counts and Rust does not.
pub fn is_space(c: char) -> bool {
    c.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&c)
}

/// `str.strip()` with no argument.
pub fn strip(s: &str) -> &str {
    s.trim_matches(is_space)
}

/// `str.rstrip()` with no argument.
pub fn rstrip(s: &str) -> &str {
    s.trim_end_matches(is_space)
}

/// `str.split()` with no argument.
pub fn split_ws(s: &str) -> Vec<&str> {
    s.split(is_space).filter(|w| !w.is_empty()).collect()
}

/// `str.splitlines()`: breaks on \n, \r, \r\n, \v, \f, \x1c-\x1e, \x85,
/// U+2028 and U+2029, and drops the break.
pub fn splitlines(s: &str) -> Vec<&str> {
    let mut out = Vec::new();
    let b = s.as_bytes();
    let mut start = 0;
    let mut it = s.char_indices().peekable();
    while let Some((i, c)) = it.next() {
        let brk = matches!(
            c,
            '\n' | '\r'
                | '\u{0b}'
                | '\u{0c}'
                | '\u{1c}'
                | '\u{1d}'
                | '\u{1e}'
                | '\u{85}'
                | '\u{2028}'
                | '\u{2029}'
        );
        if brk {
            out.push(&s[start..i]);
            let mut next = i + c.len_utf8();
            if c == '\r' && b.get(next) == Some(&b'\n') {
                it.next();
                next += 1;
            }
            start = next;
        }
    }
    if start < s.len() {
        out.push(&s[start..]);
    }
    out
}

/// `int(text)` for a str: surrounding whitespace, one sign, ASCII digits with
/// single underscores between them. None where Python raises ValueError.
/// Non-ASCII decimal digits, which Python also takes, are refused: nothing
/// the dataplane or FRR prints carries them.
pub fn int_str(s: &str) -> Option<i64> {
    let t = strip(s);
    let (neg, body) = match t.as_bytes().first() {
        Some(b'-') => (true, &t[1..]),
        Some(b'+') => (false, &t[1..]),
        _ => (false, t),
    };
    if body.is_empty() || body.starts_with('_') || body.ends_with('_') || body.contains("__") {
        return None;
    }
    let digits: String = body.chars().filter(|&c| c != '_').collect();
    if !digits.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    let v: i64 = digits.parse().ok()?;
    Some(if neg { -v } else { v })
}

/// `int(v)` for a value the Shell put in a dict; None where Python raises.
pub fn int_value(v: &Value) -> Option<i64> {
    match v {
        Value::Bool(b) => Some(*b as i64),
        Value::Number(n) => n.as_i64().or_else(|| {
            n.as_f64()
                .filter(|f| f.is_finite())
                .map(|f| f.trunc() as i64)
        }),
        Value::String(s) => int_str(s),
        _ => None,
    }
}

/// `bool(v)`: Python's truthiness.
pub fn truthy(v: &Value) -> bool {
    match v {
        Value::Null => false,
        Value::Bool(b) => *b,
        Value::Number(n) => n.as_f64().map(|f| f != 0.0).unwrap_or(true),
        Value::String(s) => !s.is_empty(),
        Value::Array(a) => !a.is_empty(),
        Value::Object(o) => !o.is_empty(),
    }
}

/// `repr(float)`: the shortest text that reads back as the same float.
pub fn float_repr(f: f64) -> String {
    if f.is_nan() {
        return "nan".into();
    }
    if f.is_infinite() {
        return if f > 0.0 { "inf".into() } else { "-inf".into() };
    }
    let a = f.abs();
    if a != 0.0 && !(1e-4..1e16).contains(&a) {
        // Python: 1e+16, 1.5e-05 - exponent signed and at least two digits.
        let s = format!("{f:e}");
        let (m, e) = s.split_once('e').unwrap();
        let e: i32 = e.parse().unwrap();
        let sign = if e < 0 { '-' } else { '+' };
        return format!("{m}e{sign}{:02}", e.abs());
    }
    let s = format!("{f}");
    if s.contains('.') {
        s
    } else {
        format!("{s}.0")
    }
}

/// `str(v)`.
pub fn str_value(v: &Value) -> String {
    match v {
        Value::Null => "None".into(),
        Value::Bool(true) => "True".into(),
        Value::Bool(false) => "False".into(),
        Value::Number(n) => match n
            .as_i64()
            .map(|i| i.to_string())
            .or_else(|| n.as_u64().map(|u| u.to_string()))
        {
            Some(s) => s,
            None => float_repr(n.as_f64().unwrap_or(0.0)),
        },
        Value::String(s) => s.clone(),
        other => other.to_string(),
    }
}

/// `str(d.get(key) or "")`.
pub fn str_or_empty(d: &Value, key: &str) -> String {
    match d.get(key) {
        Some(v) if truthy(v) => str_value(v),
        _ => String::new(),
    }
}

/// `str(d.get(key, default))`: the default only when the key is absent.
pub fn str_get(d: &Value, key: &str, default: &str) -> String {
    d.get(key)
        .map(str_value)
        .unwrap_or_else(|| default.to_string())
}

/// `str(d[key])`, KeyError when absent.
pub fn str_key(d: &Value, key: &str) -> PyResult<String> {
    d.get(key)
        .map(str_value)
        .ok_or_else(|| PyErrKind::Key(format!("'{key}'")))
}

/// `bool(d.get(key))`.
pub fn bool_get(d: &Value, key: &str) -> bool {
    d.get(key).map(truthy).unwrap_or(false)
}

/// `d.get(key) or []` as a slice.
pub fn list_or_empty<'a>(d: &'a Value, key: &str) -> &'a [Value] {
    match d.get(key) {
        Some(Value::Array(a)) => a,
        _ => &[],
    }
}

/// Python's `f"{x:.{n}f}"`. Rust's `{:.n}` rounds the exact binary value
/// half to even, as Python does, so the two agree digit for digit.
/// NaN is spelled `nan`, as Python spells it, where Rust writes `NaN`.
pub fn fixed(x: f64, n: usize) -> String {
    if x.is_nan() {
        return "nan".into();
    }
    format!("{x:.n$}")
}

/// Python's `f"{x:.{n}%}"`.
pub fn percent(x: f64, n: usize) -> String {
    format!("{}%", fixed(x * 100.0, n))
}

/// Python's `round(x, n)` for a float, as a float.
pub fn round_to(x: f64, n: usize) -> f64 {
    fixed(x, n).parse().unwrap_or(x)
}

/// `int(x)` for a float: toward zero, raising where Python does - ValueError
/// for NaN, OverflowError for an infinity. A finite float past i64, which
/// Python would make a big int, is OverflowError here.
pub fn float_to_int(x: f64) -> PyResult<i64> {
    if x.is_nan() {
        return Err(PyErrKind::Value(
            "cannot convert float NaN to integer".into(),
        ));
    }
    if x.is_infinite() {
        return Err(PyErrKind::Overflow(
            "cannot convert float infinity to integer".into(),
        ));
    }
    let t = x.trunc();
    if !(-9.223_372_036_854_776e18..9.223_372_036_854_776e18).contains(&t) {
        return Err(PyErrKind::Overflow(format!("{t} does not fit an i64")));
    }
    Ok(t as i64)
}

/// Python's `round(x)`: half to even, to an integer.
pub fn round_int(x: f64) -> i64 {
    x.round_ties_even() as i64
}

/// `py_re` for a pattern a caller handed in: Err with the complaint where
/// Python's `re.compile` would raise `re.error` (or where the two dialects
/// disagree), instead of a panic.
/// What Python's `re` module does for a pattern passed as text: compiled once
/// and kept. `re` keeps 512; a caller that builds its pattern per call (as
/// logstate's `_num` does) otherwise recompiles on every call, which made it
/// 200 times the Python's cost (#678). A `Regex` clone shares its program.
pub fn py_re_checked(pattern: &str, multiline: bool) -> Result<regex::Regex, String> {
    use std::collections::HashMap;
    use std::sync::Mutex;
    static CACHE: std::sync::LazyLock<Mutex<HashMap<(String, bool), regex::Regex>>> =
        std::sync::LazyLock::new(|| Mutex::new(HashMap::new()));
    const KEEP: usize = 512;
    let key = (pattern.to_string(), multiline);
    if let Some(re) = CACHE.lock().ok().and_then(|c| c.get(&key).cloned()) {
        return Ok(re);
    }
    let re = py_re_compile(pattern, multiline)?;
    if let Ok(mut c) = CACHE.lock() {
        // As `re` does: past the limit, start again rather than track age.
        if c.len() >= KEEP {
            c.clear();
        }
        c.insert(key, re.clone());
    }
    Ok(re)
}

fn py_re_compile(pattern: &str, multiline: bool) -> Result<regex::Regex, String> {
    // An inline `(?m)` at the start is re.M as much as the argument is: `$`
    // keeps its multi-line meaning and is not rewritten below (#695).
    let multiline = multiline || leading_flags(pattern).contains('m');
    let mut out = String::with_capacity(pattern.len() + 16);
    if multiline {
        out.push_str("(?m)");
    }
    let mut in_class = false;
    let mut class_start = false;
    let mut it = pattern.chars().peekable();
    while let Some(c) = it.next() {
        match c {
            '\\' => {
                let Some(n) = it.next() else {
                    return Err(format!("pattern {pattern:?}: bad escape (end of pattern)"));
                };
                match (n, in_class) {
                    ('s', false) => out.push_str(r"[\s\x1c-\x1f]"),
                    ('S', false) => out.push_str(r"[^\s\x1c-\x1f]"),
                    ('s', true) => out.push_str(r"\s\x1c-\x1f"),
                    ('S', true) => out.push_str(r"[^\s\x1c-\x1f]"),
                    ('Z', false) => out.push_str(r"\z"),
                    // Python reads a backslash before a character that is not
                    // a letter or digit as that character. The regex crate
                    // gives some of them a meaning: `\<` and `\>` are word
                    // boundaries there (#695).
                    // Written as a code point, which is a literal in a class,
                    // outside one and under (?x) alike: `regex::escape` leaves
                    // a space bare, and (?x) then drops it (#695's review).
                    (n, _) if !n.is_ascii_alphanumeric() => {
                        out.push_str(&format!("\\x{{{:X}}}", n as u32));
                    }
                    _ => {
                        out.push('\\');
                        out.push(n);
                    }
                }
                class_start = false;
            }
            '[' if !in_class => {
                in_class = true;
                class_start = true;
                out.push('[');
                if it.peek() == Some(&'^') {
                    out.push(it.next().unwrap());
                }
                // a ']' first in a class is a literal, in both dialects
                if it.peek() == Some(&']') {
                    it.next();
                    out.push_str(r"\]");
                    // a range may start at it: `[]-a]` is ']' to 'a'
                    class_start = false;
                }
                continue;
            }
            '[' if in_class => out.push_str(r"\["),
            ']' if in_class => {
                in_class = false;
                out.push(']');
            }
            '$' if !in_class && !multiline => out.push_str(r"(?:\n?\z)"),
            // `&&`, `~~` and `--` are set operations inside a class in the
            // regex crate and literal characters in Python's (#695).
            '&' | '~' if in_class => {
                out.push('\\');
                out.push(c);
            }
            // `--` in a class: Python reads a range ending in '-' (`[!--]`
            // is '!' to '-'), or, first in the class, a '-' that starts one.
            // The crate reads `--` as set difference; the second '-' is
            // written escaped, so the crate reads the range Python does, and
            // refuses `[a--]` as Python does (#695's review).
            '-' if in_class && class_start => out.push_str(r"\-"),
            '-' if in_class && it.peek() == Some(&'-') => {
                it.next();
                out.push_str(r"-\-");
            }
            _ => out.push(c),
        }
        let _ = class_start;
        class_start = false;
    }
    regex::Regex::new(&out).map_err(|e| format!("pattern {pattern:?} -> {out:?}: {e}"))
}

/// The frames a recursive port may hold at once, on one thread. Python
/// raises RecursionError near 1000 frames of its own; a Rust frame of the
/// policy walk is larger than the stack can hold 1000 of on a thread Python
/// started, and past the stack the process dies with SIGSEGV where Python
/// raised (#679). The port raises the same error, earlier: a policy chain
/// 400 calls deep is not one a box carries.
pub const RECURSION_LIMIT: u32 = 400;

thread_local! {
    static FRAMES: std::cell::Cell<u32> = const { std::cell::Cell::new(0) };
}

/// One frame of a recursive port, counted while it lives.
pub struct Frame(());

impl Drop for Frame {
    fn drop(&mut self) {
        FRAMES.with(|f| f.set(f.get().saturating_sub(1)));
    }
}

/// Enter a frame of a recursive function: RecursionError past the limit.
pub fn enter() -> PyResult<Frame> {
    FRAMES.with(|f| {
        let n = f.get() + 1;
        if n > RECURSION_LIMIT {
            Err(PyErrKind::Recursion(
                "maximum recursion depth exceeded".into(),
            ))
        } else {
            f.set(n);
            Ok(Frame(()))
        }
    })
}

/// The flags of a global inline group at the very start of a pattern, as
/// Python reads them: `(?im)` gives "im"; anything else gives "".
/// `pattern` with an anchor or group put around it after its leading inline
/// flags: `\A(?:(?m)x)` would leave the flags inside, where they are not
/// leading, so `re.match`'s anchor goes after them (#695's review).
pub fn anchored(pattern: &str) -> String {
    let f = leading_flags(pattern);
    if f.is_empty() {
        format!(r"\A(?:{pattern})")
    } else {
        let rest = &pattern[f.len() + 3..];
        format!(r"(?{f})\A(?:{rest})")
    }
}

fn leading_flags(pattern: &str) -> &str {
    pattern
        .strip_prefix("(?")
        .and_then(|r| r.split_once(')'))
        .map(|(f, _)| f)
        .filter(|f| !f.is_empty() && f.chars().all(|c| "aiLmsux".contains(c)))
        .unwrap_or("")
}

#[cfg(test)]
mod format_review_tests {
    use serde_json::json;

    #[test]
    fn a_zero_with_an_alignment_is_the_fill() {
        let f = |v: serde_json::Value, s: &str| super::format(&v, s).unwrap();
        assert_eq!(f(json!(5), ">05"), "00005");
        assert_eq!(f(json!(-5), ">05"), "000-5");
        assert_eq!(f(json!(1.5), ">08.2f"), "00001.50");
        assert_eq!(f(json!("ab"), "^05"), "0ab00");
        assert_eq!(f(json!(""), "<05"), "00000");
        assert_eq!(f(json!(5), "x>05"), "xxxx5");
    }

    #[test]
    fn a_zero_before_the_width_pads_with_zeros() {
        assert_eq!(super::format(&json!(5), "08").unwrap(), "00000005");
        assert_eq!(super::format(&json!(-5), "05").unwrap(), "-0005");
        assert_eq!(super::format(&json!(1.5), "08.2f").unwrap(), "00001.50");
        assert_eq!(super::format(&json!("ab"), "05").unwrap(), "ab000");
    }
}

#[cfg(test)]
mod re_review_tests {
    use super::py_re_checked;

    #[test]
    fn what_the_review_of_675_found() {
        // \< is '<' in Python, a word boundary in the regex crate
        assert!(py_re_checked(r"\<(\d)", false).unwrap().is_match("<5"));
        // && inside a class is two '&' in Python, intersection in the crate
        assert!(py_re_checked(r"[a&&b](\d)", false).unwrap().is_match("&5"));
        assert!(py_re_checked(r"[a~~b]", false).unwrap().is_match("~"));
        // a range ending in '-'; one that runs backwards is refused, as
        // Python refuses it ("bad character range a--")
        assert!(py_re_checked(r"[!--]", false).unwrap().is_match("#"));
        assert!(py_re_checked(r"[+--]", false).unwrap().is_match(","));
        assert!(!py_re_checked(r"[!--]", false).unwrap().is_match("."));
        assert!(py_re_checked(r"[--/]", false).unwrap().is_match("."));
        assert!(py_re_checked(r"[a--]", false).is_err());
        assert!(py_re_checked(r"[]-a]", false).unwrap().is_match("^"));
        // an escaped space under (?x) is a space
        assert!(py_re_checked(r"(?x)a\ b", false).unwrap().is_match("a b"));
        assert!(!py_re_checked(r"(?x)a\ b", false).unwrap().is_match("ab"));
        // an inline (?m) keeps $ multi-line
        assert!(py_re_checked(r"(?m)(\d)$\n", false)
            .unwrap()
            .is_match("5\n"));
        assert_eq!(super::leading_flags("(?im)x"), "im");
        assert_eq!(super::anchored("(?m)x$"), r"(?m)\A(?:x$)");
        assert_eq!(super::anchored("x"), r"\A(?:x)");
        assert_eq!(super::leading_flags("(?:x)"), "");
    }
}
#[cfg(test)]
mod frame_tests {
    fn deep(n: u32) -> super::PyResult<u32> {
        let _f = super::enter()?;
        if n == 0 {
            Ok(0)
        } else {
            Ok(deep(n - 1)? + 1)
        }
    }

    #[test]
    fn a_recursion_past_the_limit_raises_and_the_count_unwinds() {
        assert_eq!(deep(10).unwrap(), 10);
        assert!(matches!(deep(10_000), Err(super::PyErrKind::Recursion(_))));
        assert_eq!(
            deep(super::RECURSION_LIMIT - 1).unwrap(),
            super::RECURSION_LIMIT - 1
        );
    }
}

/// `str.splitlines(True)`: the same breaks as `splitlines`, each line keeping
/// its own.
pub fn splitlines_keepends(s: &str) -> Vec<&str> {
    let mut out = Vec::new();
    let b = s.as_bytes();
    let mut start = 0;
    let mut it = s.char_indices().peekable();
    while let Some((i, c)) = it.next() {
        let brk = matches!(
            c,
            '\n' | '\r'
                | '\u{0b}'
                | '\u{0c}'
                | '\u{1c}'
                | '\u{1d}'
                | '\u{1e}'
                | '\u{85}'
                | '\u{2028}'
                | '\u{2029}'
        );
        if brk {
            let mut next = i + c.len_utf8();
            if c == '\r' && b.get(next) == Some(&b'\n') {
                it.next();
                next += 1;
            }
            out.push(&s[start..next]);
            start = next;
        }
    }
    if start < s.len() {
        out.push(&s[start..]);
    }
    out
}

/// What `open(path).read()` does to line ends in text mode (universal
/// newlines): `\r\n` and a lone `\r` both become `\n`.
pub fn universal_newlines(s: &str) -> String {
    s.replace("\r\n", "\n").replace('\r', "\n")
}

/// `float(text)` for a str: surrounding whitespace, a sign, digits with single
/// underscores between them, `inf`, `infinity` and `nan` in any case. None
/// where Python raises ValueError. Non-ASCII digits, which Python also takes,
/// are refused.
pub fn float_str(s: &str) -> Option<f64> {
    let t = strip(s);
    let bytes = t.as_bytes();
    for (i, &c) in bytes.iter().enumerate() {
        if c == b'_' {
            let ok = i > 0
                && i + 1 < bytes.len()
                && bytes[i - 1].is_ascii_digit()
                && bytes[i + 1].is_ascii_digit();
            if !ok {
                return None;
            }
        } else if !(c.is_ascii_alphanumeric() || c == b'.' || c == b'+' || c == b'-') {
            return None;
        }
    }
    let plain: String = t.chars().filter(|&c| c != '_').collect();
    let body = plain.trim_start_matches(['+', '-']);
    if plain.len() - body.len() > 1 {
        return None;
    }
    let word = body.to_ascii_lowercase();
    if matches!(word.as_str(), "inf" | "infinity" | "nan") {
        return plain.parse().ok();
    }
    // Rust takes "inf"/"nan" spellings only; everything else must be a
    // decimal with an optional exponent, which is Python's grammar too.
    if !body.starts_with(|c: char| c.is_ascii_digit() || c == '.') {
        return None;
    }
    plain.parse().ok()
}

/// `os.path.split(p)` (posixpath): the head without its trailing slashes,
/// unless it is nothing but slashes, and the tail.
pub fn posix_split(p: &str) -> (&str, &str) {
    let i = p.rfind('/').map(|i| i + 1).unwrap_or(0);
    let (head, tail) = (&p[..i], &p[i..]);
    if !head.is_empty() && !head.bytes().all(|b| b == b'/') {
        (head.trim_end_matches('/'), tail)
    } else {
        (head, tail)
    }
}

/// `os.path.dirname(p)` (posixpath).
pub fn posix_dirname(p: &str) -> &str {
    posix_split(p).0
}

/// `os.path.join(a, b)` (posixpath), for two parts.
pub fn posix_join(a: &str, b: &str) -> String {
    if b.starts_with('/') {
        b.to_string()
    } else if a.is_empty() || a.ends_with('/') {
        format!("{a}{b}")
    } else {
        format!("{a}/{b}")
    }
}

/// A Python number held in a Value: an int stays an int, a float a float.
/// Err(TypeError) for anything else, as arithmetic on it would raise.
fn num_parts(v: &Value) -> PyResult<(Option<i64>, f64)> {
    match v {
        Value::Bool(b) => Ok((Some(*b as i64), *b as i64 as f64)),
        Value::Number(n) => Ok((n.as_i64(), n.as_f64().unwrap_or(0.0))),
        _ => Err(PyErrKind::Type(format!(
            "unsupported operand type(s): '{}'",
            type_name(v)
        ))),
    }
}

fn num_value(i: Option<i64>, f: f64) -> Value {
    match i {
        Some(i) => Value::from(i),
        None => serde_json::Number::from_f64(f)
            .map(Value::Number)
            .unwrap_or(Value::Null),
    }
}

/// `a + b` for two Python numbers: int + int is an int, anything with a float
/// a float. An int sum past i64 is a ValueError here where Python grows.
pub fn num_add(a: &Value, b: &Value) -> PyResult<Value> {
    let ((ai, af), (bi, bf)) = (num_parts(a)?, num_parts(b)?);
    match (ai, bi) {
        (Some(x), Some(y)) => x
            .checked_add(y)
            .map(Value::from)
            .ok_or_else(|| PyErrKind::Value("integer past 64 bits".into())),
        _ => Ok(num_value(None, af + bf)),
    }
}

/// `a - b` for two Python numbers, as `num_add`.
pub fn num_sub(a: &Value, b: &Value) -> PyResult<Value> {
    let ((ai, af), (bi, bf)) = (num_parts(a)?, num_parts(b)?);
    match (ai, bi) {
        (Some(x), Some(y)) => x
            .checked_sub(y)
            .map(Value::from)
            .ok_or_else(|| PyErrKind::Value("integer past 64 bits".into())),
        _ => Ok(num_value(None, af - bf)),
    }
}

/// A Python number as f64, for comparing (exact for the ints the callers
/// hold: epochs, counters below 2**53).
pub fn num_f64(v: &Value) -> PyResult<f64> {
    num_parts(v).map(|(_, f)| f)
}

fn in_ranges(table: &[(u32, u32)], c: char) -> bool {
    let c = c as u32;
    table
        .binary_search_by(|&(a, b)| {
            if b < c {
                std::cmp::Ordering::Less
            } else if a > c {
                std::cmp::Ordering::Greater
            } else {
                std::cmp::Ordering::Equal
            }
        })
        .is_ok()
}

/// `str.isprintable()` for one character, by Python 3.11's own table.
pub fn is_printable(c: char) -> bool {
    !in_ranges(NOT_PRINTABLE, c)
}

/// `unicodedata.category(c) in ("Cc", "Cf", "Cs")`: what a terminal may act
/// on rather than show.
pub fn is_control_category(c: char) -> bool {
    in_ranges(CONTROL_CATEGORY, c)
}

/// `int(s, 16)`, ValueError with Python's message where Python raises:
/// surrounding whitespace, a sign, an optional `0x`, single underscores
/// between digits (and one after the `0x`), and Unicode decimal digits read
/// as their values, as `int()` reads them.
pub fn int_text_base16(s: &str) -> PyResult<num_bigint::BigInt> {
    let bad = || {
        let r: String = repr_str(s).chars().take(200).collect();
        PyErrKind::Value(format!("invalid literal for int() with base 16: {r}"))
    };
    // What CPython does first: decimal digits to ASCII, whitespace to ' ',
    // anything else outside ASCII to a character no base takes.
    let t: Vec<u8> = s
        .chars()
        .map(|c| {
            if is_space(c) {
                b' '
            } else if let Some(d) = decimal_value(c) {
                b'0' + d as u8
            } else if c.is_ascii() {
                c as u8
            } else {
                b'?'
            }
        })
        .collect();
    let mut i = 0;
    while i < t.len() && t[i] == b' ' {
        i += 1;
    }
    let mut neg = false;
    if i < t.len() && (t[i] == b'+' || t[i] == b'-') {
        neg = t[i] == b'-';
        i += 1;
    }
    if i + 1 < t.len() && t[i] == b'0' && (t[i + 1] == b'x' || t[i + 1] == b'X') {
        i += 2;
        if i < t.len() && t[i] == b'_' {
            i += 1;
        }
    }
    let mut digits = Vec::new();
    let mut prev_digit = false;
    while i < t.len() && t[i] != b' ' {
        let b = t[i];
        if b == b'_' {
            if !prev_digit {
                return Err(bad());
            }
            prev_digit = false;
        } else if b.is_ascii_hexdigit() {
            digits.push(b);
            prev_digit = true;
        } else {
            return Err(bad());
        }
        i += 1;
    }
    if digits.is_empty() || !prev_digit {
        return Err(bad());
    }
    while i < t.len() && t[i] == b' ' {
        i += 1;
    }
    if i != t.len() {
        return Err(bad());
    }
    let v = num_bigint::BigInt::parse_bytes(&digits, 16).ok_or_else(bad)?;
    Ok(if neg { -v } else { v })
}

fn ip_all_ones(v6: bool) -> u128 {
    if v6 {
        u128::MAX
    } else {
        u32::MAX as u128
    }
}

fn ave(m: String) -> PyErrKind {
    PyErrKind::AddressValue(m)
}

fn err_text(e: PyErrKind) -> String {
    match e {
        PyErrKind::Key(s)
        | PyErrKind::Value(s)
        | PyErrKind::Type(s)
        | PyErrKind::Attribute(s)
        | PyErrKind::Overflow(s)
        | PyErrKind::Index(s)
        | PyErrKind::AddressValue(s)
        | PyErrKind::NetmaskValue(s)
        | PyErrKind::Recursion(s) => s,
    }
}

fn parse_octet(o: &str) -> Result<u32, String> {
    if o.is_empty() {
        return Err("Empty octet not permitted".into());
    }
    if !o.bytes().all(|b| b.is_ascii_digit()) {
        return Err(format!("Only decimal digits permitted in {}", repr_str(o)));
    }
    if o.chars().count() > 3 {
        return Err(format!("At most 3 characters permitted in {}", repr_str(o)));
    }
    if o != "0" && o.starts_with('0') {
        return Err(format!(
            "Leading zeros are not permitted in {}",
            repr_str(o)
        ));
    }
    let n: u32 = o.parse().unwrap_or(u32::MAX);
    if n > 255 {
        return Err(format!("Octet {n} (> 255) not permitted"));
    }
    Ok(n)
}

/// `IPv4Address._ip_int_from_string`.
fn ipv4_int(s: &str) -> PyResult<u32> {
    if s.is_empty() {
        return Err(ave("Address cannot be empty".into()));
    }
    let octets: Vec<&str> = s.split('.').collect();
    if octets.len() != 4 {
        return Err(ave(format!("Expected 4 octets in {}", repr_str(s))));
    }
    let mut v = 0u32;
    for o in octets {
        let n = parse_octet(o).map_err(|e| ave(format!("{e} in {}", repr_str(s))))?;
        v = (v << 8) | n;
    }
    Ok(v)
}

/// `IPv4Address(text)`: its integer, or AddressValueError.
pub fn ipv4_address_text(s: &str) -> PyResult<u32> {
    if s.contains('/') {
        return Err(ave(format!("Unexpected '/' in {}", repr_str(s))));
    }
    ipv4_int(s)
}

/// `IPv4Address(n)` for an int: its integer, or AddressValueError.
pub fn ipv4_address_int(n: i128) -> PyResult<u32> {
    if n < 0 {
        return Err(ave(format!(
            "{n} (< 0) is not permitted as an IPv4 address"
        )));
    }
    if n > u32::MAX as i128 {
        return Err(ave(format!(
            "{n} (>= 2**32) is not permitted as an IPv4 address"
        )));
    }
    Ok(n as u32)
}

fn parse_hextet(h: &str) -> Result<u128, String> {
    if !h.bytes().all(|b| b.is_ascii_hexdigit()) || !h.is_ascii() {
        return Err(format!("Only hex digits permitted in {}", repr_str(h)));
    }
    if h.len() > 4 {
        return Err(format!("At most 4 characters permitted in {}", repr_str(h)));
    }
    u128::from_str_radix(h, 16)
        .map_err(|_| format!("invalid literal for int() with base 16: {}", repr_str(h)))
}

/// `IPv6Address._ip_int_from_string`.
fn ipv6_int(s: &str) -> PyResult<u128> {
    if s.is_empty() {
        return Err(ave("Address cannot be empty".into()));
    }
    let r = repr_str(s);
    let mut parts: Vec<String> = s.split(':').map(String::from).collect();
    if parts.len() < 3 {
        return Err(ave(format!("At least 3 parts expected in {r}")));
    }
    if parts[parts.len() - 1].contains('.') {
        let last = parts.pop().unwrap_or_default();
        let v4 = ipv4_address_text(&last).map_err(|e| ave(format!("{} in {r}", err_text(e))))?;
        parts.push(format!("{:x}", (v4 >> 16) & 0xffff));
        parts.push(format!("{:x}", v4 & 0xffff));
    }
    if parts.len() > 9 {
        return Err(ave(format!("At most 8 colons permitted in {r}")));
    }
    let mut skip = None;
    for (i, p) in parts.iter().enumerate().take(parts.len() - 1).skip(1) {
        if p.is_empty() {
            if skip.is_some() {
                return Err(ave(format!("At most one '::' permitted in {r}")));
            }
            skip = Some(i);
        }
    }
    let (hi, lo, skipped);
    if let Some(at) = skip {
        let (mut h, mut l) = (at, parts.len() - at - 1);
        if parts[0].is_empty() {
            h -= 1;
            if h > 0 {
                return Err(ave(format!(
                    "Leading ':' only permitted as part of '::' in {r}"
                )));
            }
        }
        if parts[parts.len() - 1].is_empty() {
            l -= 1;
            if l > 0 {
                return Err(ave(format!(
                    "Trailing ':' only permitted as part of '::' in {r}"
                )));
            }
        }
        if h + l >= 8 {
            return Err(ave(format!(
                "Expected at most 7 other parts with '::' in {r}"
            )));
        }
        (hi, lo, skipped) = (h, l, 8 - (h + l));
    } else {
        if parts.len() != 8 {
            return Err(ave(format!("Exactly 8 parts expected without '::' in {r}")));
        }
        if parts[0].is_empty() {
            return Err(ave(format!(
                "Leading ':' only permitted as part of '::' in {r}"
            )));
        }
        if parts[7].is_empty() {
            return Err(ave(format!(
                "Trailing ':' only permitted as part of '::' in {r}"
            )));
        }
        (hi, lo, skipped) = (8, 0, 0);
    }
    let mut v: u128 = 0;
    let wrap = |e: String| ave(format!("{e} in {r}"));
    for p in &parts[..hi] {
        v = (v << 16) | parse_hextet(p).map_err(wrap)?;
    }
    if skipped > 0 {
        v = if skipped >= 8 { 0 } else { v << (16 * skipped) };
    }
    for p in &parts[parts.len() - lo..] {
        v = (v << 16) | parse_hextet(p).map_err(wrap)?;
    }
    Ok(v)
}

/// `IPv6Address(text)`: its integer and scope, or AddressValueError.
pub fn ipv6_address_text(s: &str) -> PyResult<(u128, Option<String>)> {
    if s.contains('/') {
        return Err(ave(format!("Unexpected '/' in {}", repr_str(s))));
    }
    let (addr, scope) = match s.split_once('%') {
        None => (s, None),
        Some((a, sc)) => {
            if sc.is_empty() || sc.contains('%') {
                return Err(ave(format!("Invalid IPv6 address: \"{}\"", repr_str(s))));
            }
            (a, Some(sc.to_string()))
        }
    };
    Ok((ipv6_int(addr)?, scope))
}

/// `ipaddress.ip_address(text)`, as an IpNet of the family's full length.
pub fn ip_address_text(s: &str) -> PyResult<IpNet> {
    if let Ok(a) = ipv4_address_text(s) {
        return Ok(IpNet {
            v6: false,
            addr: a as u128,
            prefixlen: 32,
            scope: None,
        });
    }
    if let Ok((a, scope)) = ipv6_address_text(s) {
        return Ok(IpNet {
            v6: true,
            addr: a,
            prefixlen: 128,
            scope,
        });
    }
    Err(PyErrKind::Value(format!(
        "{} does not appear to be an IPv4 or IPv6 address",
        repr_str(s)
    )))
}

fn invalid_netmask(arg: &str) -> PyErrKind {
    PyErrKind::NetmaskValue(format!("{} is not a valid netmask", repr_str(arg)))
}

fn prefix_from_prefix_string(arg: &str, bits: u32) -> PyResult<u32> {
    if arg.is_empty() || !arg.bytes().all(|b| b.is_ascii_digit()) {
        return Err(invalid_netmask(arg));
    }
    let t = arg.trim_start_matches('0');
    if t.len() > 3 {
        return Err(invalid_netmask(arg));
    }
    let n: u32 = if t.is_empty() {
        0
    } else {
        t.parse().unwrap_or(u32::MAX)
    };
    if n > bits {
        return Err(invalid_netmask(arg));
    }
    Ok(n)
}

fn v4_prefix_from_int(ip: u32) -> Option<u32> {
    let zeros = if ip == 0 { 32 } else { ip.trailing_zeros() };
    let len = 32 - zeros;
    let ones = if zeros >= 32 { 0 } else { ip >> zeros };
    let all = if len == 0 { 0 } else { u32::MAX >> (32 - len) };
    (ones == all).then_some(len)
}

fn v4_make_netmask(arg: &str) -> PyResult<u32> {
    if let Ok(n) = prefix_from_prefix_string(arg, 32) {
        return Ok(n);
    }
    let ip = ipv4_int(arg).map_err(|_| invalid_netmask(arg))?;
    v4_prefix_from_int(ip)
        .or_else(|| v4_prefix_from_int(ip ^ u32::MAX))
        .ok_or_else(|| invalid_netmask(arg))
}

fn network(s: &str, strict: bool, v6: bool) -> PyResult<IpNet> {
    let parts: Vec<&str> = s.split('/').collect();
    if parts.len() > 2 {
        return Err(ave(format!("Only one '/' permitted in {}", repr_str(s))));
    }
    let mut net = if v6 {
        let (a, scope) = ipv6_address_text(parts[0])?;
        let len = match parts.get(1) {
            Some(m) => prefix_from_prefix_string(m, 128)?,
            None => 128,
        };
        IpNet {
            v6,
            addr: a,
            prefixlen: len,
            scope,
        }
    } else {
        let a = ipv4_address_text(parts[0])?;
        let len = match parts.get(1) {
            Some(m) => v4_make_netmask(m)?,
            None => 32,
        };
        IpNet {
            v6,
            addr: a as u128,
            prefixlen: len,
            scope: None,
        }
    };
    let mask = net.netmask();
    if net.addr & mask != net.addr {
        if strict {
            return Err(PyErrKind::Value(format!("{net} has host bits set")));
        }
        net = IpNet {
            v6,
            addr: net.addr & mask,
            prefixlen: net.prefixlen,
            scope: None,
        };
    }
    Ok(net)
}

/// `ipaddress.IPv4Network(text, strict)`.
pub fn ipv4_network(s: &str, strict: bool) -> PyResult<IpNet> {
    network(s, strict, false)
}

/// `ipaddress.IPv6Network(text, strict)`.
pub fn ipv6_network(s: &str, strict: bool) -> PyResult<IpNet> {
    network(s, strict, true)
}

/// `ipaddress.summarize_address_range(IPv4Address(first),
/// IPv4Address(last))`, as a list.
pub fn summarize_v4(first: i128, last: i128) -> PyResult<Vec<IpNet>> {
    let (a, b) = (
        ipv4_address_int(first)? as u64,
        ipv4_address_int(last)? as u64,
    );
    if a > b {
        return Err(PyErrKind::Value(
            "last IP address must be greater than first".into(),
        ));
    }
    let mut out = Vec::new();
    let mut f = a;
    while f <= b {
        let zeros = if f == 0 {
            32
        } else {
            f.trailing_zeros().min(32)
        };
        let span = 63 - (b - f + 1).leading_zeros();
        let nbits = zeros.min(span);
        out.push(IpNet {
            v6: false,
            addr: f as u128,
            prefixlen: 32 - nbits,
            scope: None,
        });
        f += 1 << nbits;
    }
    Ok(out)
}

#[cfg(test)]
mod ip_tests {
    use super::*;

    fn e(r: PyResult<IpNet>) -> String {
        format!("{}", r.unwrap_err())
    }

    #[test]
    fn networks_are_pythons() {
        assert_eq!(
            ip_network("10.0.0.1/8", false).unwrap().to_string(),
            "10.0.0.0/8"
        );
        assert_eq!(
            ip_network("2001:DB8::1/32", false).unwrap().to_string(),
            "2001:db8::/32"
        );
        assert_eq!(
            ipv4_network("1.2.3.0/255.255.255.0", true)
                .unwrap()
                .prefixlen,
            24
        );
        assert_eq!(
            ipv4_network("1.2.3.0/0.0.0.255", true).unwrap().prefixlen,
            24
        );
        assert_eq!(ipv4_network("0.0.0.0/0.0.0.0", true).unwrap().prefixlen, 0);
        assert_eq!(ipv4_network("1.2.3.4", true).unwrap().prefixlen, 32);
        assert_eq!(
            ipv6_network("fe80::%eth0/64", true).unwrap().to_string(),
            "fe80::%eth0/64"
        );
        assert_eq!(
            ipv6_network("::ffff:1.2.3.4", true).unwrap().to_string(),
            "::ffff:102:304/128"
        );
        assert_eq!(ipv6_network("::/0", true).unwrap().to_string(), "::/0");
        assert_eq!(
            e(ipv4_network("10.0.0.1/24", true)),
            "ValueError: 10.0.0.1/24 has host bits set"
        );
        assert_eq!(
            e(ipv6_network("fe80::1%eth0/64", true)),
            "ValueError: fe80::1%eth0/64 has host bits set"
        );
        assert_eq!(
            ipv6_network("fe80::1%eth0/64", false).unwrap().to_string(),
            "fe80::/64"
        );
        assert_eq!(
            e(ipv4_network("1.2.3.4/33", true)),
            "NetmaskValueError: '33' is not a valid netmask"
        );
        assert_eq!(
            e(ipv4_network("1.2.3.4/255.0.255.0", true)),
            "NetmaskValueError: '255.0.255.0' is not a valid netmask"
        );
        assert_eq!(
            e(ipv6_network("::1/129", true)),
            "NetmaskValueError: '129' is not a valid netmask"
        );
        assert_eq!(
            e(ipv4_network("1.2.3.4/24/1", true)),
            "AddressValueError: Only one '/' permitted in '1.2.3.4/24/1'"
        );
        assert_eq!(
            e(ipv4_network("01.2.3.4", true)),
            "AddressValueError: Leading zeros are not permitted in '01' in '01.2.3.4'"
        );
        assert_eq!(
            e(ipv4_network("1.2.3.256", true)),
            "AddressValueError: Octet 256 (> 255) not permitted in '1.2.3.256'"
        );
        assert_eq!(
            e(ipv4_network("1.2.3.4 /24", true)),
            "AddressValueError: Only decimal digits permitted in '4 ' in '1.2.3.4 '"
        );
        assert_eq!(
            e(ipv6_network("fe80::1%/64", true)),
            "AddressValueError: Invalid IPv6 address: \"'fe80::1%'\""
        );
        assert_eq!(
            e(ipv6_network("1::2::3", true)),
            "AddressValueError: At most one '::' permitted in '1::2::3'"
        );
        assert_eq!(
            e(ipv6_network("1:2:3:4:5:6:7:8:9", true)),
            "AddressValueError: Exactly 8 parts expected without '::' in '1:2:3:4:5:6:7:8:9'"
        );
        assert_eq!(
            e(ipv6_network("::1.2.3", true)),
            "AddressValueError: Expected 4 octets in '1.2.3' in '::1.2.3'"
        );
        assert_eq!(
            e(ipv6_network("12345::", true)),
            "AddressValueError: At most 4 characters permitted in '12345' in '12345::'"
        );
        assert_eq!(
            e(ipv6_network(":1:2:3:4:5:6:7", true)),
            "AddressValueError: Leading ':' only permitted as part of '::' in ':1:2:3:4:5:6:7'"
        );
        assert_eq!(
            e(ipv6_network("1:2:3:4:5:6:7:8::", true)),
            "AddressValueError: At most 8 colons permitted in '1:2:3:4:5:6:7:8::'"
        );
        assert_eq!(
            e(ip_network("potato", false)),
            "ValueError: 'potato' does not appear to be an IPv4 or IPv6 network"
        );
        assert_eq!(
            e(ip_network("10.0.0.1/24", true)),
            "ValueError: 10.0.0.1/24 has host bits set"
        );
    }

    #[test]
    fn addresses_are_pythons() {
        assert_eq!(ip_address_text("10.0.0.1").unwrap().version(), 4);
        assert_eq!(
            ip_address_text("fe80::1%eth0").unwrap().addr_str(),
            "fe80::1%eth0"
        );
        assert_eq!(
            format!("{}", ip_address_text("1.2.3.4/32").unwrap_err()),
            "ValueError: '1.2.3.4/32' does not appear to be an IPv4 or IPv6 address"
        );
        assert_eq!(
            format!("{}", ipv4_address_int(-1).unwrap_err()),
            "AddressValueError: -1 (< 0) is not permitted as an IPv4 address"
        );
    }

    #[test]
    fn summarize_is_pythons() {
        let s = |a, b| {
            summarize_v4(a, b)
                .unwrap()
                .iter()
                .map(|n| n.to_string())
                .collect::<Vec<_>>()
        };
        assert_eq!(
            s(0xc0000200, 0xc0000282),
            ["192.0.2.0/25", "192.0.2.128/31", "192.0.2.130/32"]
        );
        assert_eq!(s(0, 0xffffffff), ["0.0.0.0/0"]);
        assert!(summarize_v4(2, 1).is_err());
        assert!(summarize_v4(0, 1 << 32).is_err());
    }
}

/// The code points `str.isprintable()` is false for, in Python 3.11.2
/// (Unicode 14.0.0), as inclusive ranges: generated from that Python.
#[rustfmt::skip]
static NOT_PRINTABLE: &[(u32, u32)] = &[
    (0x0, 0x1f), (0x7f, 0xa0), (0xad, 0xad), (0x378, 0x379), (0x380, 0x383), (0x38b, 0x38b),
    (0x38d, 0x38d), (0x3a2, 0x3a2), (0x530, 0x530), (0x557, 0x558), (0x58b, 0x58c), (0x590, 0x590),
    (0x5c8, 0x5cf), (0x5eb, 0x5ee), (0x5f5, 0x605), (0x61c, 0x61c), (0x6dd, 0x6dd), (0x70e, 0x70f),
    (0x74b, 0x74c), (0x7b2, 0x7bf), (0x7fb, 0x7fc), (0x82e, 0x82f), (0x83f, 0x83f), (0x85c, 0x85d),
    (0x85f, 0x85f), (0x86b, 0x86f), (0x88f, 0x897), (0x8e2, 0x8e2), (0x984, 0x984), (0x98d, 0x98e),
    (0x991, 0x992), (0x9a9, 0x9a9), (0x9b1, 0x9b1), (0x9b3, 0x9b5), (0x9ba, 0x9bb), (0x9c5, 0x9c6),
    (0x9c9, 0x9ca), (0x9cf, 0x9d6), (0x9d8, 0x9db), (0x9de, 0x9de), (0x9e4, 0x9e5), (0x9ff, 0xa00),
    (0xa04, 0xa04), (0xa0b, 0xa0e), (0xa11, 0xa12), (0xa29, 0xa29), (0xa31, 0xa31), (0xa34, 0xa34),
    (0xa37, 0xa37), (0xa3a, 0xa3b), (0xa3d, 0xa3d), (0xa43, 0xa46), (0xa49, 0xa4a), (0xa4e, 0xa50),
    (0xa52, 0xa58), (0xa5d, 0xa5d), (0xa5f, 0xa65), (0xa77, 0xa80), (0xa84, 0xa84), (0xa8e, 0xa8e),
    (0xa92, 0xa92), (0xaa9, 0xaa9), (0xab1, 0xab1), (0xab4, 0xab4), (0xaba, 0xabb), (0xac6, 0xac6),
    (0xaca, 0xaca), (0xace, 0xacf), (0xad1, 0xadf), (0xae4, 0xae5), (0xaf2, 0xaf8), (0xb00, 0xb00),
    (0xb04, 0xb04), (0xb0d, 0xb0e), (0xb11, 0xb12), (0xb29, 0xb29), (0xb31, 0xb31), (0xb34, 0xb34),
    (0xb3a, 0xb3b), (0xb45, 0xb46), (0xb49, 0xb4a), (0xb4e, 0xb54), (0xb58, 0xb5b), (0xb5e, 0xb5e),
    (0xb64, 0xb65), (0xb78, 0xb81), (0xb84, 0xb84), (0xb8b, 0xb8d), (0xb91, 0xb91), (0xb96, 0xb98),
    (0xb9b, 0xb9b), (0xb9d, 0xb9d), (0xba0, 0xba2), (0xba5, 0xba7), (0xbab, 0xbad), (0xbba, 0xbbd),
    (0xbc3, 0xbc5), (0xbc9, 0xbc9), (0xbce, 0xbcf), (0xbd1, 0xbd6), (0xbd8, 0xbe5), (0xbfb, 0xbff),
    (0xc0d, 0xc0d), (0xc11, 0xc11), (0xc29, 0xc29), (0xc3a, 0xc3b), (0xc45, 0xc45), (0xc49, 0xc49),
    (0xc4e, 0xc54), (0xc57, 0xc57), (0xc5b, 0xc5c), (0xc5e, 0xc5f), (0xc64, 0xc65), (0xc70, 0xc76),
    (0xc8d, 0xc8d), (0xc91, 0xc91), (0xca9, 0xca9), (0xcb4, 0xcb4), (0xcba, 0xcbb), (0xcc5, 0xcc5),
    (0xcc9, 0xcc9), (0xcce, 0xcd4), (0xcd7, 0xcdc), (0xcdf, 0xcdf), (0xce4, 0xce5), (0xcf0, 0xcf0),
    (0xcf3, 0xcff), (0xd0d, 0xd0d), (0xd11, 0xd11), (0xd45, 0xd45), (0xd49, 0xd49), (0xd50, 0xd53),
    (0xd64, 0xd65), (0xd80, 0xd80), (0xd84, 0xd84), (0xd97, 0xd99), (0xdb2, 0xdb2), (0xdbc, 0xdbc),
    (0xdbe, 0xdbf), (0xdc7, 0xdc9), (0xdcb, 0xdce), (0xdd5, 0xdd5), (0xdd7, 0xdd7), (0xde0, 0xde5),
    (0xdf0, 0xdf1), (0xdf5, 0xe00), (0xe3b, 0xe3e), (0xe5c, 0xe80), (0xe83, 0xe83), (0xe85, 0xe85),
    (0xe8b, 0xe8b), (0xea4, 0xea4), (0xea6, 0xea6), (0xebe, 0xebf), (0xec5, 0xec5), (0xec7, 0xec7),
    (0xece, 0xecf), (0xeda, 0xedb), (0xee0, 0xeff), (0xf48, 0xf48), (0xf6d, 0xf70), (0xf98, 0xf98),
    (0xfbd, 0xfbd), (0xfcd, 0xfcd), (0xfdb, 0xfff), (0x10c6, 0x10c6), (0x10c8, 0x10cc), (0x10ce, 0x10cf),
    (0x1249, 0x1249), (0x124e, 0x124f), (0x1257, 0x1257), (0x1259, 0x1259), (0x125e, 0x125f), (0x1289, 0x1289),
    (0x128e, 0x128f), (0x12b1, 0x12b1), (0x12b6, 0x12b7), (0x12bf, 0x12bf), (0x12c1, 0x12c1), (0x12c6, 0x12c7),
    (0x12d7, 0x12d7), (0x1311, 0x1311), (0x1316, 0x1317), (0x135b, 0x135c), (0x137d, 0x137f), (0x139a, 0x139f),
    (0x13f6, 0x13f7), (0x13fe, 0x13ff), (0x1680, 0x1680), (0x169d, 0x169f), (0x16f9, 0x16ff), (0x1716, 0x171e),
    (0x1737, 0x173f), (0x1754, 0x175f), (0x176d, 0x176d), (0x1771, 0x1771), (0x1774, 0x177f), (0x17de, 0x17df),
    (0x17ea, 0x17ef), (0x17fa, 0x17ff), (0x180e, 0x180e), (0x181a, 0x181f), (0x1879, 0x187f), (0x18ab, 0x18af),
    (0x18f6, 0x18ff), (0x191f, 0x191f), (0x192c, 0x192f), (0x193c, 0x193f), (0x1941, 0x1943), (0x196e, 0x196f),
    (0x1975, 0x197f), (0x19ac, 0x19af), (0x19ca, 0x19cf), (0x19db, 0x19dd), (0x1a1c, 0x1a1d), (0x1a5f, 0x1a5f),
    (0x1a7d, 0x1a7e), (0x1a8a, 0x1a8f), (0x1a9a, 0x1a9f), (0x1aae, 0x1aaf), (0x1acf, 0x1aff), (0x1b4d, 0x1b4f),
    (0x1b7f, 0x1b7f), (0x1bf4, 0x1bfb), (0x1c38, 0x1c3a), (0x1c4a, 0x1c4c), (0x1c89, 0x1c8f), (0x1cbb, 0x1cbc),
    (0x1cc8, 0x1ccf), (0x1cfb, 0x1cff), (0x1f16, 0x1f17), (0x1f1e, 0x1f1f), (0x1f46, 0x1f47), (0x1f4e, 0x1f4f),
    (0x1f58, 0x1f58), (0x1f5a, 0x1f5a), (0x1f5c, 0x1f5c), (0x1f5e, 0x1f5e), (0x1f7e, 0x1f7f), (0x1fb5, 0x1fb5),
    (0x1fc5, 0x1fc5), (0x1fd4, 0x1fd5), (0x1fdc, 0x1fdc), (0x1ff0, 0x1ff1), (0x1ff5, 0x1ff5), (0x1fff, 0x200f),
    (0x2028, 0x202f), (0x205f, 0x206f), (0x2072, 0x2073), (0x208f, 0x208f), (0x209d, 0x209f), (0x20c1, 0x20cf),
    (0x20f1, 0x20ff), (0x218c, 0x218f), (0x2427, 0x243f), (0x244b, 0x245f), (0x2b74, 0x2b75), (0x2b96, 0x2b96),
    (0x2cf4, 0x2cf8), (0x2d26, 0x2d26), (0x2d28, 0x2d2c), (0x2d2e, 0x2d2f), (0x2d68, 0x2d6e), (0x2d71, 0x2d7e),
    (0x2d97, 0x2d9f), (0x2da7, 0x2da7), (0x2daf, 0x2daf), (0x2db7, 0x2db7), (0x2dbf, 0x2dbf), (0x2dc7, 0x2dc7),
    (0x2dcf, 0x2dcf), (0x2dd7, 0x2dd7), (0x2ddf, 0x2ddf), (0x2e5e, 0x2e7f), (0x2e9a, 0x2e9a), (0x2ef4, 0x2eff),
    (0x2fd6, 0x2fef), (0x2ffc, 0x3000), (0x3040, 0x3040), (0x3097, 0x3098), (0x3100, 0x3104), (0x3130, 0x3130),
    (0x318f, 0x318f), (0x31e4, 0x31ef), (0x321f, 0x321f), (0xa48d, 0xa48f), (0xa4c7, 0xa4cf), (0xa62c, 0xa63f),
    (0xa6f8, 0xa6ff), (0xa7cb, 0xa7cf), (0xa7d2, 0xa7d2), (0xa7d4, 0xa7d4), (0xa7da, 0xa7f1), (0xa82d, 0xa82f),
    (0xa83a, 0xa83f), (0xa878, 0xa87f), (0xa8c6, 0xa8cd), (0xa8da, 0xa8df), (0xa954, 0xa95e), (0xa97d, 0xa97f),
    (0xa9ce, 0xa9ce), (0xa9da, 0xa9dd), (0xa9ff, 0xa9ff), (0xaa37, 0xaa3f), (0xaa4e, 0xaa4f), (0xaa5a, 0xaa5b),
    (0xaac3, 0xaada), (0xaaf7, 0xab00), (0xab07, 0xab08), (0xab0f, 0xab10), (0xab17, 0xab1f), (0xab27, 0xab27),
    (0xab2f, 0xab2f), (0xab6c, 0xab6f), (0xabee, 0xabef), (0xabfa, 0xabff), (0xd7a4, 0xd7af), (0xd7c7, 0xd7ca),
    (0xd7fc, 0xf8ff), (0xfa6e, 0xfa6f), (0xfada, 0xfaff), (0xfb07, 0xfb12), (0xfb18, 0xfb1c), (0xfb37, 0xfb37),
    (0xfb3d, 0xfb3d), (0xfb3f, 0xfb3f), (0xfb42, 0xfb42), (0xfb45, 0xfb45), (0xfbc3, 0xfbd2), (0xfd90, 0xfd91),
    (0xfdc8, 0xfdce), (0xfdd0, 0xfdef), (0xfe1a, 0xfe1f), (0xfe53, 0xfe53), (0xfe67, 0xfe67), (0xfe6c, 0xfe6f),
    (0xfe75, 0xfe75), (0xfefd, 0xff00), (0xffbf, 0xffc1), (0xffc8, 0xffc9), (0xffd0, 0xffd1), (0xffd8, 0xffd9),
    (0xffdd, 0xffdf), (0xffe7, 0xffe7), (0xffef, 0xfffb), (0xfffe, 0xffff), (0x1000c, 0x1000c), (0x10027, 0x10027),
    (0x1003b, 0x1003b), (0x1003e, 0x1003e), (0x1004e, 0x1004f), (0x1005e, 0x1007f), (0x100fb, 0x100ff), (0x10103, 0x10106),
    (0x10134, 0x10136), (0x1018f, 0x1018f), (0x1019d, 0x1019f), (0x101a1, 0x101cf), (0x101fe, 0x1027f), (0x1029d, 0x1029f),
    (0x102d1, 0x102df), (0x102fc, 0x102ff), (0x10324, 0x1032c), (0x1034b, 0x1034f), (0x1037b, 0x1037f), (0x1039e, 0x1039e),
    (0x103c4, 0x103c7), (0x103d6, 0x103ff), (0x1049e, 0x1049f), (0x104aa, 0x104af), (0x104d4, 0x104d7), (0x104fc, 0x104ff),
    (0x10528, 0x1052f), (0x10564, 0x1056e), (0x1057b, 0x1057b), (0x1058b, 0x1058b), (0x10593, 0x10593), (0x10596, 0x10596),
    (0x105a2, 0x105a2), (0x105b2, 0x105b2), (0x105ba, 0x105ba), (0x105bd, 0x105ff), (0x10737, 0x1073f), (0x10756, 0x1075f),
    (0x10768, 0x1077f), (0x10786, 0x10786), (0x107b1, 0x107b1), (0x107bb, 0x107ff), (0x10806, 0x10807), (0x10809, 0x10809),
    (0x10836, 0x10836), (0x10839, 0x1083b), (0x1083d, 0x1083e), (0x10856, 0x10856), (0x1089f, 0x108a6), (0x108b0, 0x108df),
    (0x108f3, 0x108f3), (0x108f6, 0x108fa), (0x1091c, 0x1091e), (0x1093a, 0x1093e), (0x10940, 0x1097f), (0x109b8, 0x109bb),
    (0x109d0, 0x109d1), (0x10a04, 0x10a04), (0x10a07, 0x10a0b), (0x10a14, 0x10a14), (0x10a18, 0x10a18), (0x10a36, 0x10a37),
    (0x10a3b, 0x10a3e), (0x10a49, 0x10a4f), (0x10a59, 0x10a5f), (0x10aa0, 0x10abf), (0x10ae7, 0x10aea), (0x10af7, 0x10aff),
    (0x10b36, 0x10b38), (0x10b56, 0x10b57), (0x10b73, 0x10b77), (0x10b92, 0x10b98), (0x10b9d, 0x10ba8), (0x10bb0, 0x10bff),
    (0x10c49, 0x10c7f), (0x10cb3, 0x10cbf), (0x10cf3, 0x10cf9), (0x10d28, 0x10d2f), (0x10d3a, 0x10e5f), (0x10e7f, 0x10e7f),
    (0x10eaa, 0x10eaa), (0x10eae, 0x10eaf), (0x10eb2, 0x10eff), (0x10f28, 0x10f2f), (0x10f5a, 0x10f6f), (0x10f8a, 0x10faf),
    (0x10fcc, 0x10fdf), (0x10ff7, 0x10fff), (0x1104e, 0x11051), (0x11076, 0x1107e), (0x110bd, 0x110bd), (0x110c3, 0x110cf),
    (0x110e9, 0x110ef), (0x110fa, 0x110ff), (0x11135, 0x11135), (0x11148, 0x1114f), (0x11177, 0x1117f), (0x111e0, 0x111e0),
    (0x111f5, 0x111ff), (0x11212, 0x11212), (0x1123f, 0x1127f), (0x11287, 0x11287), (0x11289, 0x11289), (0x1128e, 0x1128e),
    (0x1129e, 0x1129e), (0x112aa, 0x112af), (0x112eb, 0x112ef), (0x112fa, 0x112ff), (0x11304, 0x11304), (0x1130d, 0x1130e),
    (0x11311, 0x11312), (0x11329, 0x11329), (0x11331, 0x11331), (0x11334, 0x11334), (0x1133a, 0x1133a), (0x11345, 0x11346),
    (0x11349, 0x1134a), (0x1134e, 0x1134f), (0x11351, 0x11356), (0x11358, 0x1135c), (0x11364, 0x11365), (0x1136d, 0x1136f),
    (0x11375, 0x113ff), (0x1145c, 0x1145c), (0x11462, 0x1147f), (0x114c8, 0x114cf), (0x114da, 0x1157f), (0x115b6, 0x115b7),
    (0x115de, 0x115ff), (0x11645, 0x1164f), (0x1165a, 0x1165f), (0x1166d, 0x1167f), (0x116ba, 0x116bf), (0x116ca, 0x116ff),
    (0x1171b, 0x1171c), (0x1172c, 0x1172f), (0x11747, 0x117ff), (0x1183c, 0x1189f), (0x118f3, 0x118fe), (0x11907, 0x11908),
    (0x1190a, 0x1190b), (0x11914, 0x11914), (0x11917, 0x11917), (0x11936, 0x11936), (0x11939, 0x1193a), (0x11947, 0x1194f),
    (0x1195a, 0x1199f), (0x119a8, 0x119a9), (0x119d8, 0x119d9), (0x119e5, 0x119ff), (0x11a48, 0x11a4f), (0x11aa3, 0x11aaf),
    (0x11af9, 0x11bff), (0x11c09, 0x11c09), (0x11c37, 0x11c37), (0x11c46, 0x11c4f), (0x11c6d, 0x11c6f), (0x11c90, 0x11c91),
    (0x11ca8, 0x11ca8), (0x11cb7, 0x11cff), (0x11d07, 0x11d07), (0x11d0a, 0x11d0a), (0x11d37, 0x11d39), (0x11d3b, 0x11d3b),
    (0x11d3e, 0x11d3e), (0x11d48, 0x11d4f), (0x11d5a, 0x11d5f), (0x11d66, 0x11d66), (0x11d69, 0x11d69), (0x11d8f, 0x11d8f),
    (0x11d92, 0x11d92), (0x11d99, 0x11d9f), (0x11daa, 0x11edf), (0x11ef9, 0x11faf), (0x11fb1, 0x11fbf), (0x11ff2, 0x11ffe),
    (0x1239a, 0x123ff), (0x1246f, 0x1246f), (0x12475, 0x1247f), (0x12544, 0x12f8f), (0x12ff3, 0x12fff), (0x1342f, 0x143ff),
    (0x14647, 0x167ff), (0x16a39, 0x16a3f), (0x16a5f, 0x16a5f), (0x16a6a, 0x16a6d), (0x16abf, 0x16abf), (0x16aca, 0x16acf),
    (0x16aee, 0x16aef), (0x16af6, 0x16aff), (0x16b46, 0x16b4f), (0x16b5a, 0x16b5a), (0x16b62, 0x16b62), (0x16b78, 0x16b7c),
    (0x16b90, 0x16e3f), (0x16e9b, 0x16eff), (0x16f4b, 0x16f4e), (0x16f88, 0x16f8e), (0x16fa0, 0x16fdf), (0x16fe5, 0x16fef),
    (0x16ff2, 0x16fff), (0x187f8, 0x187ff), (0x18cd6, 0x18cff), (0x18d09, 0x1afef), (0x1aff4, 0x1aff4), (0x1affc, 0x1affc),
    (0x1afff, 0x1afff), (0x1b123, 0x1b14f), (0x1b153, 0x1b163), (0x1b168, 0x1b16f), (0x1b2fc, 0x1bbff), (0x1bc6b, 0x1bc6f),
    (0x1bc7d, 0x1bc7f), (0x1bc89, 0x1bc8f), (0x1bc9a, 0x1bc9b), (0x1bca0, 0x1ceff), (0x1cf2e, 0x1cf2f), (0x1cf47, 0x1cf4f),
    (0x1cfc4, 0x1cfff), (0x1d0f6, 0x1d0ff), (0x1d127, 0x1d128), (0x1d173, 0x1d17a), (0x1d1eb, 0x1d1ff), (0x1d246, 0x1d2df),
    (0x1d2f4, 0x1d2ff), (0x1d357, 0x1d35f), (0x1d379, 0x1d3ff), (0x1d455, 0x1d455), (0x1d49d, 0x1d49d), (0x1d4a0, 0x1d4a1),
    (0x1d4a3, 0x1d4a4), (0x1d4a7, 0x1d4a8), (0x1d4ad, 0x1d4ad), (0x1d4ba, 0x1d4ba), (0x1d4bc, 0x1d4bc), (0x1d4c4, 0x1d4c4),
    (0x1d506, 0x1d506), (0x1d50b, 0x1d50c), (0x1d515, 0x1d515), (0x1d51d, 0x1d51d), (0x1d53a, 0x1d53a), (0x1d53f, 0x1d53f),
    (0x1d545, 0x1d545), (0x1d547, 0x1d549), (0x1d551, 0x1d551), (0x1d6a6, 0x1d6a7), (0x1d7cc, 0x1d7cd), (0x1da8c, 0x1da9a),
    (0x1daa0, 0x1daa0), (0x1dab0, 0x1deff), (0x1df1f, 0x1dfff), (0x1e007, 0x1e007), (0x1e019, 0x1e01a), (0x1e022, 0x1e022),
    (0x1e025, 0x1e025), (0x1e02b, 0x1e0ff), (0x1e12d, 0x1e12f), (0x1e13e, 0x1e13f), (0x1e14a, 0x1e14d), (0x1e150, 0x1e28f),
    (0x1e2af, 0x1e2bf), (0x1e2fa, 0x1e2fe), (0x1e300, 0x1e7df), (0x1e7e7, 0x1e7e7), (0x1e7ec, 0x1e7ec), (0x1e7ef, 0x1e7ef),
    (0x1e7ff, 0x1e7ff), (0x1e8c5, 0x1e8c6), (0x1e8d7, 0x1e8ff), (0x1e94c, 0x1e94f), (0x1e95a, 0x1e95d), (0x1e960, 0x1ec70),
    (0x1ecb5, 0x1ed00), (0x1ed3e, 0x1edff), (0x1ee04, 0x1ee04), (0x1ee20, 0x1ee20), (0x1ee23, 0x1ee23), (0x1ee25, 0x1ee26),
    (0x1ee28, 0x1ee28), (0x1ee33, 0x1ee33), (0x1ee38, 0x1ee38), (0x1ee3a, 0x1ee3a), (0x1ee3c, 0x1ee41), (0x1ee43, 0x1ee46),
    (0x1ee48, 0x1ee48), (0x1ee4a, 0x1ee4a), (0x1ee4c, 0x1ee4c), (0x1ee50, 0x1ee50), (0x1ee53, 0x1ee53), (0x1ee55, 0x1ee56),
    (0x1ee58, 0x1ee58), (0x1ee5a, 0x1ee5a), (0x1ee5c, 0x1ee5c), (0x1ee5e, 0x1ee5e), (0x1ee60, 0x1ee60), (0x1ee63, 0x1ee63),
    (0x1ee65, 0x1ee66), (0x1ee6b, 0x1ee6b), (0x1ee73, 0x1ee73), (0x1ee78, 0x1ee78), (0x1ee7d, 0x1ee7d), (0x1ee7f, 0x1ee7f),
    (0x1ee8a, 0x1ee8a), (0x1ee9c, 0x1eea0), (0x1eea4, 0x1eea4), (0x1eeaa, 0x1eeaa), (0x1eebc, 0x1eeef), (0x1eef2, 0x1efff),
    (0x1f02c, 0x1f02f), (0x1f094, 0x1f09f), (0x1f0af, 0x1f0b0), (0x1f0c0, 0x1f0c0), (0x1f0d0, 0x1f0d0), (0x1f0f6, 0x1f0ff),
    (0x1f1ae, 0x1f1e5), (0x1f203, 0x1f20f), (0x1f23c, 0x1f23f), (0x1f249, 0x1f24f), (0x1f252, 0x1f25f), (0x1f266, 0x1f2ff),
    (0x1f6d8, 0x1f6dc), (0x1f6ed, 0x1f6ef), (0x1f6fd, 0x1f6ff), (0x1f774, 0x1f77f), (0x1f7d9, 0x1f7df), (0x1f7ec, 0x1f7ef),
    (0x1f7f1, 0x1f7ff), (0x1f80c, 0x1f80f), (0x1f848, 0x1f84f), (0x1f85a, 0x1f85f), (0x1f888, 0x1f88f), (0x1f8ae, 0x1f8af),
    (0x1f8b2, 0x1f8ff), (0x1fa54, 0x1fa5f), (0x1fa6e, 0x1fa6f), (0x1fa75, 0x1fa77), (0x1fa7d, 0x1fa7f), (0x1fa87, 0x1fa8f),
    (0x1faad, 0x1faaf), (0x1fabb, 0x1fabf), (0x1fac6, 0x1facf), (0x1fada, 0x1fadf), (0x1fae8, 0x1faef), (0x1faf7, 0x1faff),
    (0x1fb93, 0x1fb93), (0x1fbcb, 0x1fbef), (0x1fbfa, 0x1ffff), (0x2a6e0, 0x2a6ff), (0x2b739, 0x2b73f), (0x2b81e, 0x2b81f),
    (0x2cea2, 0x2ceaf), (0x2ebe1, 0x2f7ff), (0x2fa1e, 0x2ffff), (0x3134b, 0xe00ff), (0xe01f0, 0x10ffff),
];

/// The code points whose `unicodedata.category` is Cc, Cf or Cs, in Python
/// 3.11.2 (Unicode 14.0.0), as inclusive ranges: generated from that Python.
#[rustfmt::skip]
static CONTROL_CATEGORY: &[(u32, u32)] = &[
    (0x0, 0x1f), (0x7f, 0x9f), (0xad, 0xad), (0x600, 0x605), (0x61c, 0x61c), (0x6dd, 0x6dd),
    (0x70f, 0x70f), (0x890, 0x891), (0x8e2, 0x8e2), (0x180e, 0x180e), (0x200b, 0x200f), (0x202a, 0x202e),
    (0x2060, 0x2064), (0x2066, 0x206f), (0xd800, 0xdfff), (0xfeff, 0xfeff), (0xfff9, 0xfffb), (0x110bd, 0x110bd),
    (0x110cd, 0x110cd), (0x13430, 0x13438), (0x1bca0, 0x1bca3), (0x1d173, 0x1d17a), (0xe0001, 0xe0001), (0xe0020, 0xe007f),
];

#[cfg(test)]
mod repr_tests_policy {
    use super::*;
    use serde_json::json;

    #[test]
    fn reprs_are_pythons_too() {
        assert_eq!(repr_str("a"), "'a'");
        assert_eq!(repr_str("a'b"), "\"a'b\"");
        assert_eq!(repr_str("a'b\""), "'a\\'b\"'");
        assert_eq!(repr_str("a\\b\n\x01\x7f"), "'a\\\\b\\n\\x01\\x7f'");
        assert_eq!(repr_str("é"), "'é'");
        assert_eq!(str_py(&json!(["a", 1, null, true])), "['a', 1, None, True]");
        assert_eq!(str_py(&json!({"k": ["v"]})), "{'k': ['v']}");
        assert_eq!(str_py(&json!("x")), "x");
        assert_eq!(str_py(&json!(2.0)), "2.0");
    }
}

/// An `ipaddress.IPv4Network` or `IPv6Network`: its network address (with
/// an IPv6 scope, which Python 3.11 keeps on a network it did not mask) and
/// its prefix length.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct IpNetP {
    pub addr: std::net::IpAddr,
    pub scope: Option<String>,
    pub prefixlen: u32,
}

impl IpNetP {
    /// `.version`: 4 or 6.
    pub fn version(&self) -> u32 {
        if self.addr.is_ipv4() {
            4
        } else {
            6
        }
    }

    /// `.max_prefixlen`: 32 or 128.
    pub fn max_prefixlen(&self) -> u32 {
        if self.addr.is_ipv4() {
            32
        } else {
            128
        }
    }

    fn bits(&self) -> u128 {
        match self.addr {
            std::net::IpAddr::V4(a) => u32::from(a) as u128,
            std::net::IpAddr::V6(a) => u128::from(a),
        }
    }

    fn mask(max: u32, len: u32) -> u128 {
        let ones: u128 = if max == 32 {
            u32::MAX as u128
        } else {
            u128::MAX
        };
        if len == 0 {
            0
        } else {
            ones & !((1u128 << (max - len)) - 1)
        }
    }

    /// `self.subnet_of(other)` for two networks of one version: every
    /// address of self is in other.
    pub fn subnet_of(&self, other: &IpNetP) -> bool {
        let max = self.max_prefixlen();
        other.prefixlen <= self.prefixlen
            && self.bits() & Self::mask(max, other.prefixlen) == other.bits()
    }
}

impl fmt::Display for IpNetP {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match &self.scope {
            Some(s) => write!(f, "{}%{}/{}", ip_str(&self.addr), s, self.prefixlen),
            None => write!(f, "{}/{}", ip_str(&self.addr), self.prefixlen),
        }
    }
}

/// policy's own reading of `ipaddress.ip_network (#679: to be one with ip_network)(text, strict)`, as Python 3.11 reads a str: an
/// IPv4 address with a prefix length, a netmask or a hostmask; else an IPv6
/// address (with a scope) with a prefix length; else ValueError. A network
/// with host bits set is ValueError when strict, its network when not.
pub fn ip_network_p(text: &str, strict: bool) -> PyResult<IpNetP> {
    let generic = || {
        PyErrKind::Value(format!(
            "{} does not appear to be an IPv4 or IPv6 network",
            repr_str(text)
        ))
    };
    let parts: Vec<&str> = text.split('/').collect();
    if parts.len() > 2 {
        return Err(generic());
    }
    let (a, m) = (parts[0], parts.get(1).copied());
    let v4 = a.parse::<std::net::Ipv4Addr>().ok().and_then(|ip| {
        let len = match m {
            None => Some(32),
            Some(m) => match ascii_digits(m) {
                Some(n) if n <= 32 => Some(n),
                _ => v4_mask_len(m),
            },
        }?;
        Some((std::net::IpAddr::V4(ip), None, len))
    });
    let got = v4.or_else(|| {
        let (body, scope) = match a.split_once('%') {
            None => (a, None),
            Some((_, s)) if s.is_empty() || s.contains('%') => return None,
            Some((b, s)) => (b, Some(s.to_string())),
        };
        let ip = ip_address(body).filter(|ip| ip.is_ipv6())?;
        let len = match m {
            None => 128,
            Some(m) => ascii_digits(m).filter(|&n| n <= 128)?,
        };
        Some((ip, scope, len))
    });
    let (addr, scope, prefixlen) = got.ok_or_else(generic)?;
    let mut net = IpNetP {
        addr,
        scope,
        prefixlen,
    };
    let bits = net.bits();
    let masked = bits & IpNetP::mask(net.max_prefixlen(), prefixlen);
    if masked != bits {
        if strict {
            return Err(PyErrKind::Value(format!("{net} has host bits set")));
        }
        net.scope = None;
        net.addr = match net.addr {
            std::net::IpAddr::V4(_) => std::net::IpAddr::V4((masked as u32).into()),
            std::net::IpAddr::V6(_) => std::net::IpAddr::V6(masked.into()),
        };
    }
    Ok(net)
}
#[cfg(test)]
mod more_tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn checked_patterns_do_not_panic() {
        assert!(py_re_checked(r"a (\d+)", false).is_ok());
        assert!(py_re_checked(r"a (\d+", false).is_err());
        assert!(py_re_checked("a\\", false).is_err());
    }

    #[test]
    fn splitlines_keeps_the_ends() {
        assert_eq!(
            splitlines_keepends("a\r\nb\rc\nd\u{2028}e"),
            ["a\r\n", "b\r", "c\n", "d\u{2028}", "e"]
        );
        assert_eq!(splitlines_keepends(""), Vec::<&str>::new());
        assert_eq!(universal_newlines("a\r\nb\rc\n"), "a\nb\nc\n");
    }

    #[test]
    fn float_is_pythons() {
        assert_eq!(float_str(" 1_000.5 "), Some(1000.5));
        assert_eq!(float_str("1e3"), Some(1000.0));
        assert_eq!(float_str("-Infinity"), Some(f64::NEG_INFINITY));
        assert!(float_str("nan").unwrap().is_nan());
        assert_eq!(float_str("1."), Some(1.0));
        assert_eq!(float_str(".5"), Some(0.5));
        for bad in ["", "soon", "1__0", "_1", "1_", "--1", "1e", "0x10", "in f"] {
            assert_eq!(float_str(bad), None, "{bad:?}");
        }
    }

    #[test]
    fn paths_are_posixpaths() {
        assert_eq!(posix_split("/a/b//c"), ("/a/b", "c"));
        assert_eq!(posix_split("//x"), ("//", "x"));
        assert_eq!(posix_split("x"), ("", "x"));
        assert_eq!(posix_split("/a/"), ("/a", ""));
        assert_eq!(posix_dirname("/proc/nope/schedule-commit"), "/proc/nope");
        assert_eq!(posix_join("/d", "f"), "/d/f");
        assert_eq!(posix_join("/d/", "f"), "/d/f");
        assert_eq!(posix_join("", "f"), "f");
        assert_eq!(posix_join("/d", "/f"), "/f");
    }

    #[test]
    fn numbers_keep_their_type() {
        assert_eq!(num_add(&json!(1), &json!(2)).unwrap(), json!(3));
        assert_eq!(num_add(&json!(1), &json!(0.5)).unwrap(), json!(1.5));
        assert_eq!(num_sub(&json!(1.5), &json!(1)).unwrap(), json!(0.5));
        assert_eq!(num_sub(&json!(true), &json!(1)).unwrap(), json!(0));
        assert!(num_add(&json!("a"), &json!(1)).is_err());
        assert!(num_add(&json!(i64::MAX), &json!(1)).is_err());
        assert_eq!(num_f64(&json!(7)).unwrap(), 7.0);
        assert_eq!(type_name(&json!(1.0)), "float");
    }
}

/// A Python int or float, kept apart so arithmetic gives the type Python's
/// would: int with int is an int, anything with a float a float.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum PyNum {
    Int(i64),
    Float(f64),
}

impl PyNum {
    /// `float(x)`.
    pub fn f64(self) -> f64 {
        match self {
            PyNum::Int(i) => i as f64,
            PyNum::Float(f) => f,
        }
    }

    /// `a + b`; an int sum past i64 is a ValueError here where Python grows.
    pub fn plus(self, o: PyNum) -> PyResult<PyNum> {
        match (self, o) {
            (PyNum::Int(a), PyNum::Int(b)) => a
                .checked_add(b)
                .map(PyNum::Int)
                .ok_or_else(|| PyErrKind::Value("integer past 64 bits".into())),
            _ => Ok(PyNum::Float(self.f64() + o.f64())),
        }
    }

    /// `a - b`, as `plus`.
    pub fn minus(self, o: PyNum) -> PyResult<PyNum> {
        match (self, o) {
            (PyNum::Int(a), PyNum::Int(b)) => a
                .checked_sub(b)
                .map(PyNum::Int)
                .ok_or_else(|| PyErrKind::Value("integer past 64 bits".into())),
            _ => Ok(PyNum::Float(self.f64() - o.f64())),
        }
    }

    /// `int(x)`: a float truncated toward zero; ValueError for nan and inf
    /// (Python raises OverflowError for inf).
    pub fn int(self) -> PyResult<i64> {
        match self {
            PyNum::Int(i) => Ok(i),
            PyNum::Float(f) if f.is_nan() => Err(PyErrKind::Value(
                "cannot convert float NaN to integer".into(),
            )),
            PyNum::Float(f) if f.is_infinite() || f.abs() >= 9.2e18 => Err(PyErrKind::Value(
                "cannot convert float infinity to integer".into(),
            )),
            PyNum::Float(f) => Ok(f.trunc() as i64),
        }
    }
}

#[cfg(test)]
mod num_tests {
    use super::*;

    #[test]
    fn pynum_keeps_pythons_types() {
        assert_eq!(PyNum::Int(1).plus(PyNum::Int(2)).unwrap(), PyNum::Int(3));
        assert_eq!(
            PyNum::Int(1).plus(PyNum::Float(0.5)).unwrap(),
            PyNum::Float(1.5)
        );
        assert_eq!(
            PyNum::Float(2.5).minus(PyNum::Int(1)).unwrap(),
            PyNum::Float(1.5)
        );
        assert!(PyNum::Int(i64::MIN).minus(PyNum::Int(1)).is_err());
        assert_eq!(PyNum::Float(-61.9).int().unwrap(), -61);
        assert!(PyNum::Float(f64::NAN).int().is_err());
        assert_eq!(PyNum::Int(7).f64(), 7.0);
    }
}

static DECIMAL: std::sync::LazyLock<regex::Regex> =
    std::sync::LazyLock::new(|| regex::Regex::new(r"\A\d\z").expect("a pattern"));

/// The value of a Unicode decimal digit (what `\d` matches, `str.isdecimal`),
/// or None. Unicode encodes every decimal digit in runs of ten, 0 to 9, so a
/// digit's value is its distance from the start of its run of digits, mod 10.
pub fn decimal_value(c: char) -> Option<u32> {
    let is_digit = |c: char| DECIMAL.is_match(c.encode_utf8(&mut [0; 4]));
    if !is_digit(c) {
        return None;
    }
    let mut first = c as u32;
    while let Some(p) = first.checked_sub(1).and_then(char::from_u32) {
        if !is_digit(p) {
            break;
        }
        first -= 1;
    }
    Some((c as u32 - first) % 10)
}

/// `int(text)` for what a `(\d+)` group captured: Unicode decimal digits, which
/// Python's `int()` reads as their values. None past i64, where Python's int
/// keeps growing.
pub fn int_decimal(s: &str) -> Option<i64> {
    let mut v: i64 = 0;
    for c in s.chars() {
        let d = decimal_value(c)?;
        v = v.checked_mul(10)?.checked_add(d as i64)?;
    }
    if s.is_empty() {
        None
    } else {
        Some(v)
    }
}

#[cfg(test)]
mod decimal_tests {
    use super::*;

    #[test]
    fn unicode_digits_have_their_values() {
        assert_eq!(decimal_value('7'), Some(7));
        assert_eq!(decimal_value('\u{663}'), Some(3)); // ARABIC-INDIC THREE
        assert_eq!(decimal_value('\u{1d7d8}'), Some(0)); // MATHEMATICAL DOUBLE-STRUCK ZERO
        assert_eq!(decimal_value('\u{1d7e1}'), Some(9));
        assert_eq!(decimal_value('\u{b2}'), None); // superscript two is not decimal
        assert_eq!(decimal_value('a'), None);
        assert_eq!(int_decimal("1\u{663}"), Some(13));
        assert_eq!(int_decimal("99999999999999999999"), None);
        assert_eq!(int_decimal(""), None);
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn splitlines_breaks_where_python_does() {
        assert_eq!(
            splitlines("a\r\nb\rc\nd\u{2028}e\x0c"),
            ["a", "b", "c", "d", "e"]
        );
        assert_eq!(splitlines(""), Vec::<&str>::new());
        assert_eq!(splitlines("a\n\n"), ["a", ""]);
    }

    #[test]
    fn strip_counts_the_separators() {
        assert_eq!(strip("\x1c a \u{a0}"), "a");
        assert_eq!(split_ws(" a\x1fb  c "), ["a", "b", "c"]);
    }

    #[test]
    fn int_is_pythons() {
        assert_eq!(int_str(" 12 "), Some(12));
        assert_eq!(int_str("-1_000"), Some(-1000));
        assert_eq!(int_str("1__0"), None);
        assert_eq!(int_str("-"), None);
        assert_eq!(int_str("\u{b2}"), None);
        assert_eq!(int_value(&json!(3.9)), Some(3));
        assert_eq!(int_value(&json!(true)), Some(1));
        assert_eq!(int_value(&json!(null)), None);
    }

    #[test]
    fn str_and_truth_are_pythons() {
        assert_eq!(str_value(&json!(null)), "None");
        assert_eq!(str_value(&json!(1.0)), "1.0");
        assert_eq!(str_value(&json!(1e16)), "1e+16");
        assert_eq!(str_value(&json!(1.5e-5)), "1.5e-05");
        assert!(!truthy(&json!(0)) && !truthy(&json!("")) && truthy(&json!([0])));
    }

    #[test]
    fn rounding_is_pythons() {
        assert_eq!(fixed(0.125, 2), "0.12");
        assert_eq!(fixed(2.675, 2), "2.67");
        assert_eq!(percent(0.0555, 1), "5.5%");
        assert_eq!(round_int(2.5), 2);
        assert_eq!(round_int(3.5), 4);
    }
}

/// `str(ipaddress.ip_address(text))` as Python 3.11 writes it, or None where
/// it raises ValueError. Python spells an IPv4-mapped address in hex groups
/// (`::ffff:102:304`), where Rust's Display writes the dotted quad.
pub fn ip_address(text: &str) -> Option<std::net::IpAddr> {
    if text.contains('%') || text.contains(|c: char| is_space(c)) {
        return None;
    }
    text.parse().ok()
}

/// `str(addr)` for an address, as Python 3.11 writes it.
pub fn ip_str(a: &std::net::IpAddr) -> String {
    match a {
        std::net::IpAddr::V4(v) => v.to_string(),
        std::net::IpAddr::V6(v) => {
            let g = v.segments();
            // the longest run of two or more zero groups, the first on a tie
            let (mut best, mut best_len, mut i) = (usize::MAX, 0usize, 0usize);
            while i < 8 {
                if g[i] == 0 {
                    let s = i;
                    while i < 8 && g[i] == 0 {
                        i += 1;
                    }
                    if i - s > best_len && i - s > 1 {
                        best = s;
                        best_len = i - s;
                    }
                } else {
                    i += 1;
                }
            }
            let hex = |r: &[u16]| {
                r.iter()
                    .map(|x| format!("{x:x}"))
                    .collect::<Vec<_>>()
                    .join(":")
            };
            if best == usize::MAX {
                hex(&g)
            } else {
                format!("{}::{}", hex(&g[..best]), hex(&g[best + best_len..]))
            }
        }
    }
}

/// A Python `re` pattern rewritten for the regex crate, so the port can carry
/// the original's patterns verbatim:
///
/// * `\s` and `\S` count U+001C..U+001F as whitespace, as Python's do;
/// * `\Z` is the regex crate's `\z`;
/// * without `multiline`, `$` also matches before a final newline, as
///   Python's does (`\n?\z`; only group 0 can see the difference);
/// * with `multiline`, the pattern is compiled with `(?m)`, as `re.M`.
///
/// Python's `\d`, `\w` and `.` already mean what the regex crate's do.
pub fn py_re(pattern: &str, multiline: bool) -> regex::Regex {
    py_re_checked(pattern, multiline).unwrap_or_else(|e| panic!("{e}"))
}

#[cfg(test)]
mod re_tests {
    use super::py_re;

    #[test]
    fn a_pattern_is_compiled_once() {
        let a = super::py_re_checked(r"x(\d+)", false).unwrap();
        let b = super::py_re_checked(r"x(\d+)", false).unwrap();
        assert_eq!(a.as_str(), b.as_str());
        assert!(super::py_re_checked(r"x(\d+", false).is_err());
        assert!(super::py_re_checked(r"x(\d+", false).is_err());
    }

    #[test]
    fn whitespace_and_anchors_are_pythons() {
        assert!(py_re(r"^a\sb$", false).is_match("a\x1cb\n"));
        assert!(!py_re(r"^a\Sb$", false).is_match("a\x1db"));
        assert!(py_re(r"^[^\s,]+$", false).is_match("pool1"));
        assert!(!py_re(r"^[^\s,]+$", false).is_match("po\x1fol"));
        assert!(py_re(r"^b$", true).is_match("a\nb\nc"));
        assert!(!py_re(r"^b$", false).is_match("b\nc"));
        assert!(py_re(r"[]x]", false).is_match("]"));
        assert!(py_re(r"[a[]", false).is_match("["));
    }
}

// ------------------------------------------------- conversions that raise

/// `int(text)` for a str, raising ValueError with Python's message.
pub fn int_text(s: &str) -> PyResult<i64> {
    int_str(s).ok_or_else(|| {
        PyErrKind::Value(format!(
            "invalid literal for int() with base 10: {}",
            str_repr(s)
        ))
    })
}

/// `float(text)` for a str: surrounding whitespace, underscores between
/// digits, `inf`/`nan` in any case; ValueError with Python's message where
/// Python raises.
pub fn float_text(s: &str) -> PyResult<f64> {
    let bad = || {
        PyErrKind::Value(format!(
            "could not convert string to float: {}",
            str_repr(s)
        ))
    };
    let t = strip(s);
    let b: Vec<char> = t.chars().collect();
    for (i, &c) in b.iter().enumerate() {
        if c == '_' {
            let digit = |j: Option<&char>| j.is_some_and(|c| c.is_ascii_digit());
            if !digit(i.checked_sub(1).and_then(|j| b.get(j))) || !digit(b.get(i + 1)) {
                return Err(bad());
            }
        } else if !c.is_ascii() {
            return Err(bad());
        }
    }
    let body: String = b.iter().filter(|&&c| c != '_').collect();
    body.parse::<f64>().map_err(|_| bad())
}

/// `int(v)` for a value the Shell put in a dict, raising where Python does:
/// TypeError for None, a list or a dict, ValueError for text that is not one.
pub fn int_of(v: &Value) -> PyResult<i64> {
    match v {
        Value::String(s) => int_text(s),
        Value::Number(n) if n.as_f64().is_some_and(|f| !f.is_finite()) => Err(PyErrKind::Value(
            "cannot convert float NaN or infinity to integer".into(),
        )),
        Value::Bool(_) | Value::Number(_) => {
            int_value(v).ok_or_else(|| PyErrKind::Value(format!("int() of {}", str_value(v))))
        }
        _ => Err(PyErrKind::Type(format!(
            "int() argument must be a string, a bytes-like object or a real number, not '{}'",
            type_name(v)
        ))),
    }
}

/// `float(v)` for a value the Shell put in a dict, raising where Python does.
pub fn float_of(v: &Value) -> PyResult<f64> {
    match v {
        Value::Bool(b) => Ok(*b as i64 as f64),
        Value::Number(n) => Ok(n.as_f64().unwrap_or(0.0)),
        Value::String(s) => float_text(s),
        _ => Err(PyErrKind::Type(format!(
            "float() argument must be a string or a real number, not '{}'",
            type_name(v)
        ))),
    }
}

/// `type(v).__name__` for a value from a dict.
pub fn type_name(v: &Value) -> &'static str {
    match v {
        Value::Null => "NoneType",
        Value::Bool(_) => "bool",
        Value::Number(n) if n.is_f64() => "float",
        Value::Number(_) => "int",
        Value::String(_) => "str",
        Value::Array(_) => "list",
        Value::Object(_) => "dict",
    }
}

/// `repr(s)` for a str with no quote or control character in it, which is all
/// the error messages here quote.
fn str_repr(s: &str) -> String {
    format!("'{s}'")
}

/// `d[key]`, KeyError when absent or when `d` is not a dict.
pub fn key<'a>(d: &'a Value, k: &str) -> PyResult<&'a Value> {
    d.get(k).ok_or_else(|| PyErrKind::Key(format!("'{k}'")))
}

/// A number as Python compares it; TypeError for anything else.
pub fn num(v: &Value) -> PyResult<f64> {
    match v {
        Value::Bool(b) => Ok(*b as i64 as f64),
        Value::Number(n) => Ok(n.as_f64().unwrap_or(0.0)),
        _ => Err(PyErrKind::Type(format!(
            "'{}' is not a number here",
            type_name(v)
        ))),
    }
}

/// `a == b` as Python answers it for two values from a dict: 1 == 1.0 == True.
pub fn py_eq(a: &Value, b: &Value) -> bool {
    match (num(a), num(b)) {
        (Ok(x), Ok(y)) => x == y,
        _ => a == b,
    }
}

// ------------------------------------------------------------ format specs

/// `format(v, spec)` - what an f-string's `{v:spec}` writes - for the specs
/// the screens use: `[[fill]align][width][.precision][f|%]`, or none.
///
/// With no type a value is written as `str()` writes it, except a bool given
/// a non-empty spec, which Python formats as the int it is. Numbers align
/// right and text left unless the spec says. `f` and `%` take any number and
/// raise ValueError for text and TypeError for None, as Python does.
pub fn format(v: &Value, spec: &str) -> PyResult<String> {
    let chars: Vec<char> = spec.chars().collect();
    let mut i = 0;
    let (mut fill, mut align) = (' ', None);
    if chars.len() >= 2 && matches!(chars[1], '<' | '>' | '^') {
        fill = chars[0];
        align = Some(chars[1]);
        i = 2;
    } else if !chars.is_empty() && matches!(chars[0], '<' | '>' | '^') {
        align = Some(chars[0]);
        i = 1;
    }
    // `08`: a zero before the width pads a number with zeros after its sign,
    // as Python's format does (#695). With an alignment and no fill of its
    // own (`>05`) the zero is the fill; with a fill (`x>05`) the fill wins.
    let mut zero = false;
    if chars.get(i) == Some(&'0') {
        i += 1;
        match align {
            None => zero = true,
            Some(_) if i == 2 => fill = '0',
            Some(_) => {}
        }
    }
    let mut width = 0usize;
    while i < chars.len() && chars[i].is_ascii_digit() {
        width = width * 10 + chars[i].to_digit(10).unwrap() as usize;
        i += 1;
    }
    let mut precision = None;
    if i < chars.len() && chars[i] == '.' {
        i += 1;
        let mut p = 0usize;
        while i < chars.len() && chars[i].is_ascii_digit() {
            p = p * 10 + chars[i].to_digit(10).unwrap() as usize;
            i += 1;
        }
        precision = Some(p);
    }
    let kind = chars.get(i).copied();
    if i + usize::from(kind.is_some()) != chars.len() {
        return Err(PyErrKind::Value(format!(
            "Invalid format specifier '{spec}'"
        )));
    }
    let numeric = matches!(v, Value::Number(_) | Value::Bool(_));
    let body = match kind {
        Some(k @ ('f' | '%')) => {
            let x = match v {
                Value::Number(_) | Value::Bool(_) => num(v)?,
                Value::Null => {
                    return Err(PyErrKind::Type(
                        "unsupported format string passed to NoneType.__format__".into(),
                    ))
                }
                _ => {
                    return Err(PyErrKind::Value(format!(
                        "Unknown format code '{k}' for object of type '{}'",
                        type_name(v)
                    )))
                }
            };
            let p = precision.unwrap_or(6);
            if k == 'f' {
                fixed(x, p)
            } else {
                percent(x, p)
            }
        }
        None if precision.is_none() => match v {
            Value::Bool(b) if !spec.is_empty() => (*b as i64).to_string(),
            Value::Null if !spec.is_empty() => {
                return Err(PyErrKind::Type(
                    "unsupported format string passed to NoneType.__format__".into(),
                ))
            }
            _ => str_value(v),
        },
        None if matches!(v, Value::String(_)) => {
            str_value(v).chars().take(precision.unwrap()).collect()
        }
        _ => {
            return Err(PyErrKind::Value(format!(
                "format spec '{spec}' is not one the port knows"
            )))
        }
    };
    let n = body.chars().count();
    if n >= width {
        return Ok(body);
    }
    let pad = width - n;
    if zero {
        let zeros = "0".repeat(pad);
        return Ok(if numeric {
            // after the sign, as Python's '=' alignment puts it
            match body.strip_prefix('-') {
                Some(rest) => format!("-{zeros}{rest}"),
                None => zeros + &body,
            }
        } else {
            body + &zeros
        });
    }
    let fills = |k: usize| std::iter::repeat_n(fill, k).collect::<String>();
    Ok(match align.unwrap_or(if numeric { '>' } else { '<' }) {
        '<' => body + &fills(pad),
        '^' => fills(pad / 2) + &body + &fills(pad - pad / 2),
        _ => fills(pad) + &body,
    })
}

// ---------------------------------------------------------------- textwrap

/// `str.expandtabs(tabsize)`: a tab is spaces to the next multiple of
/// `tabsize`, counted from the last \n or \r.
pub fn expandtabs(s: &str, tabsize: usize) -> String {
    let mut out = String::with_capacity(s.len());
    let mut col = 0usize;
    for c in s.chars() {
        match c {
            '\t' => {
                if tabsize > 0 {
                    let n = tabsize - col % tabsize;
                    out.extend(std::iter::repeat_n(' ', n));
                    col += n;
                }
            }
            '\n' | '\r' => {
                out.push(c);
                col = 0;
            }
            _ => {
                out.push(c);
                col += 1;
            }
        }
    }
    out
}

/// `textwrap.wrap(text, width, initial_indent=, subsequent_indent=,
/// break_on_hyphens=False)` with the other options at their defaults: tabs
/// expanded to 8, each of `\t\n\v\f\r` made a space, the text cut into
/// words at runs of spaces only, blanks dropped at the ends of lines, and a
/// word longer than a line broken across lines. Lengths are in characters,
/// as Python's are. Panics on a width under 1, where Python raises.
pub fn wrap(
    text: &str,
    width: usize,
    initial_indent: &str,
    subsequent_indent: &str,
) -> Vec<String> {
    assert!(width > 0, "invalid width {width} (must be > 0)");
    let munged: String = expandtabs(text, 8)
        .chars()
        .map(|c| {
            if matches!(c, '\t' | '\n' | '\x0b' | '\x0c' | '\r') {
                ' '
            } else {
                c
            }
        })
        .collect();
    // wordsep_simple_re = r'([\t\n\v\f\r ]+)': after the munging, runs of spaces
    let mut chunks: Vec<Vec<char>> = Vec::new();
    for c in munged.chars() {
        match chunks.last_mut() {
            Some(last) if (last[0] == ' ') == (c == ' ') => last.push(c),
            _ => chunks.push(vec![c]),
        }
    }
    let blank = |c: &[char]| strip(&c.iter().collect::<String>()).is_empty();
    chunks.reverse();
    let mut lines: Vec<String> = Vec::new();
    while !chunks.is_empty() {
        let mut cur: Vec<Vec<char>> = Vec::new();
        let mut cur_len = 0usize;
        let indent = if lines.is_empty() {
            initial_indent
        } else {
            subsequent_indent
        };
        let w = width as isize - indent.chars().count() as isize;
        if !lines.is_empty() {
            chunks.pop_if(|c| blank(c));
        }
        while let Some(last) = chunks.last() {
            if (cur_len + last.len()) as isize <= w {
                cur_len += last.len();
                cur.push(chunks.pop().unwrap());
            } else {
                break;
            }
        }
        if let Some(chunk) = chunks.pop_if(|c| c.len() as isize > w) {
            // _handle_long_word, break_long_words on, break_on_hyphens off
            let space_left = if w < 1 {
                1
            } else {
                (w - cur_len as isize) as usize
            };
            let end = space_left.min(chunk.len());
            cur.push(chunk[..end].to_vec());
            chunks.push(chunk[end..].to_vec());
            // Python keeps an empty rest and drops it on the next pass, as
            // the blank first chunk of a line that is not the first.
            chunks.pop_if(|c| c.is_empty());
        }
        cur.pop_if(|c| blank(c));
        if !cur.is_empty() {
            let mut line = indent.to_string();
            for c in &cur {
                line.extend(c.iter());
            }
            lines.push(line);
        }
    }
    lines
}

#[cfg(test)]
mod format_tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn format_is_pythons() {
        assert_eq!(format(&json!(5), "<8").unwrap(), "5       ");
        assert_eq!(format(&json!(5), "8").unwrap(), "       5");
        assert_eq!(format(&json!("ab"), "8").unwrap(), "ab      ");
        assert_eq!(format(&json!(1.0), ">14.2f").unwrap(), "          1.00");
        assert_eq!(format(&json!(0.0712), ">8.1%").unwrap(), "    7.1%");
        assert_eq!(format(&json!(1), ".0%").unwrap(), "100%");
        assert_eq!(format(&json!(1.5), ">6").unwrap(), "   1.5");
        assert_eq!(format(&json!(true), ">3").unwrap(), "  1");
        assert_eq!(format(&json!(true), "").unwrap(), "True");
        assert_eq!(format(&json!(null), "").unwrap(), "None");
        assert!(matches!(
            format(&json!("x"), ".1f"),
            Err(PyErrKind::Value(_))
        ));
        assert!(matches!(
            format(&json!(null), ">3"),
            Err(PyErrKind::Type(_))
        ));
    }

    #[test]
    fn fixed_spells_nan_as_python() {
        assert_eq!(fixed(f64::NAN, 2), "nan");
        assert_eq!(fixed(f64::INFINITY, 1), "inf");
        assert_eq!(percent(f64::NEG_INFINITY, 1), "-inf%");
    }

    #[test]
    fn conversions_raise_as_python() {
        assert_eq!(float_text(" 1_0.5 ").unwrap(), 10.5);
        assert_eq!(float_text("1e999").unwrap(), f64::INFINITY);
        assert!(float_text("1.2.3").is_err() && float_text("_1").is_err());
        assert_eq!(int_of(&json!("7")).unwrap(), 7);
        assert_eq!(int_of(&json!(2.9)).unwrap(), 2);
        assert!(matches!(int_of(&json!(null)), Err(PyErrKind::Type(_))));
        assert!(matches!(int_of(&json!("x")), Err(PyErrKind::Value(_))));
        assert_eq!(float_of(&json!(3)).unwrap(), 3.0);
        assert!(py_eq(&json!(2), &json!(2.0)) && !py_eq(&json!("2"), &json!(2)));
        assert_eq!(key(&json!({"a": 1}), "a").unwrap(), &json!(1));
        assert!(matches!(key(&json!({}), "a"), Err(PyErrKind::Key(_))));
    }

    #[test]
    fn float_to_int_raises_as_python() {
        assert_eq!(float_to_int(-2.9).unwrap(), -2);
        assert!(matches!(float_to_int(f64::NAN), Err(PyErrKind::Value(_))));
        assert!(matches!(
            float_to_int(f64::INFINITY),
            Err(PyErrKind::Overflow(_))
        ));
        assert!(matches!(float_to_int(1e19), Err(PyErrKind::Overflow(_))));
    }

    #[test]
    fn expandtabs_is_pythons() {
        assert_eq!(expandtabs("a\tb\n\tc", 8), "a       b\n        c");
    }

    #[test]
    fn wrap_is_textwraps() {
        // python3 -c 'import textwrap; print(textwrap.wrap("x " * 50, 79,
        //   break_on_hyphens=False))'
        let w = wrap(&"x ".repeat(50), 79, "", "");
        assert_eq!(w, ["x ".repeat(39) + "x", "x ".repeat(9) + "x"]);
        assert_eq!(wrap("", 79, "", ""), Vec::<String>::new());
        assert_eq!(wrap("   ", 79, "", ""), Vec::<String>::new());
        assert_eq!(wrap("abcdefgh", 3, "", ""), ["abc", "def", "gh"]);
        assert_eq!(wrap("ab cd", 4, "> ", "  "), ["> ab", "  cd"]);
        assert_eq!(wrap("a-b c", 3, "", ""), ["a-b", "c"]);
        assert_eq!(wrap("  a\tb", 79, "", ""), ["  a     b"]);
    }
}

// ------------------------------------------------------------ repr, str

/// `repr(s)` for a str, as Python writes it: single quotes unless the text
/// has one and no double quote, `\t` `\n` `\r` and `\\` escaped, every other
/// character `str.isprintable()` refuses as `\xhh`, `\uhhhh` or `\Uhhhhhhhh`.
pub fn repr_str(s: &str) -> String {
    let quote = if s.contains('\'') && !s.contains('"') {
        '"'
    } else {
        '\''
    };
    let mut out = String::with_capacity(s.len() + 2);
    out.push(quote);
    for c in s.chars() {
        let n = c as u32;
        match c {
            _ if c == quote || c == '\\' => {
                out.push('\\');
                out.push(c);
            }
            '\t' => out.push_str("\\t"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            _ if n < 0x20 || n == 0x7f => out.push_str(&format!("\\x{n:02x}")),
            _ if c.is_ascii() || is_printable(c) => out.push(c),
            _ if n <= 0xff => out.push_str(&format!("\\x{n:02x}")),
            _ if n <= 0xffff => out.push_str(&format!("\\u{n:04x}")),
            _ => out.push_str(&format!("\\U{n:08x}")),
        }
    }
    out.push(quote);
    out
}

/// `repr(v)` for a value from a dict: a list `[a, b]` and a dict `{'k': v}`
/// with their members' reprs, a str quoted.
pub fn repr_value(v: &Value) -> String {
    match v {
        Value::String(s) => repr_str(s),
        Value::Array(a) => format!(
            "[{}]",
            a.iter().map(repr_value).collect::<Vec<_>>().join(", ")
        ),
        Value::Object(o) => format!(
            "{{{}}}",
            o.iter()
                .map(|(k, v)| format!("{}: {}", repr_str(k), repr_value(v)))
                .collect::<Vec<_>>()
                .join(", ")
        ),
        other => str_value(other),
    }
}

/// `str(v)` as Python writes every kind of value: str_value() for the
/// scalars, repr_value() for a list or a dict (where str_value() writes JSON).
pub fn str_py(v: &Value) -> String {
    match v {
        Value::Array(_) | Value::Object(_) => repr_value(v),
        other => str_value(other),
    }
}

#[cfg(test)]
mod repr_tests {
    use super::*;

    #[test]
    fn repr_is_pythons() {
        assert_eq!(repr_str("abc"), "'abc'");
        assert_eq!(repr_str("it's"), "\"it's\"");
        assert_eq!(repr_str("'\""), "'\\'\"'");
        assert_eq!(repr_str("a\\b\tc\n\r"), "'a\\\\b\\tc\\n\\r'");
        assert_eq!(repr_str("\x07\x7f"), "'\\x07\\x7f'");
        assert_eq!(repr_str("\u{85}\u{a0}\u{ad}"), "'\\x85\\xa0\\xad'");
        assert_eq!(repr_str("ação"), "'ação'");
        assert_eq!(repr_str("\u{200b}\u{2028}"), "'\\u200b\\u2028'");
        assert_eq!(repr_str("\u{e0001}\u{10ffff}"), "'\\U000e0001\\U0010ffff'");
        assert_eq!(repr_str("\u{378}"), "'\\u0378'"); // unassigned
    }

    #[test]
    fn categories_are_pythons() {
        for c in [
            '\x00',
            '\x1b',
            '\u{9f}',
            '\u{ad}',
            '\u{200b}',
            '\u{feff}',
            '\u{e0001}',
        ] {
            assert!(is_control_category(c), "{c:?}");
        }
        for c in ['a', ' ', '\u{a0}', 'ç', '\u{2028}', '\u{378}'] {
            assert!(!is_control_category(c), "{c:?}");
        }
        assert!(is_printable('ç') && !is_printable('\u{a0}') && is_printable(' '));
    }

    #[test]
    fn int_base16_is_pythons() {
        let v = |s: &str| int_text_base16(s).map(|n| n.to_string());
        assert_eq!(v("ff").unwrap(), "255");
        assert_eq!(v(" 0xF_f\n").unwrap(), "255");
        assert_eq!(v("0x_1").unwrap(), "1");
        assert_eq!(v("-a").unwrap(), "-10");
        assert_eq!(v("\u{663}").unwrap(), "3");
        assert_eq!(
            v("ffffffffffffffffffffffff").unwrap(),
            "79228162514264337593543950335"
        );
        for bad in [
            "", "0x", "_1", "1_", "1__2", "g", "1 2", "\u{ff21}", "0x__1",
        ] {
            assert!(
                matches!(int_text_base16(bad), Err(PyErrKind::Value(_))),
                "{bad:?}"
            );
        }
        assert_eq!(
            int_text_base16("zz").unwrap_err(),
            PyErrKind::Value("invalid literal for int() with base 16: 'zz'".into())
        );
    }
}

// ------------------------------------------------------------- ip_network

/// An `ipaddress` address or network, by its parts: the family, the address
/// as an integer (both families in a u128), the prefix length (the family's
/// width for an address), and an IPv6 address's scope (`fe80::1%eth0`), which
/// Python keeps on the address and prints back.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct IpNet {
    pub v6: bool,
    pub addr: u128,
    pub prefixlen: u32,
    pub scope: Option<String>,
}

impl IpNet {
    /// `.version`.
    pub fn version(&self) -> u32 {
        if self.v6 {
            6
        } else {
            4
        }
    }

    /// `._max_prefixlen`.
    pub fn bits(&self) -> u32 {
        if self.v6 {
            128
        } else {
            32
        }
    }

    /// `int(.netmask)`.
    pub fn netmask(&self) -> u128 {
        let all = ip_all_ones(self.v6);
        if self.prefixlen == 0 {
            0
        } else {
            all ^ all.checked_shr(self.prefixlen).unwrap_or(0)
        }
    }

    /// `int(.broadcast_address)`.
    pub fn broadcast(&self) -> u128 {
        self.addr | (ip_all_ones(self.v6) ^ self.netmask())
    }

    /// `str(.network_address)` - or `str(address)` for an address.
    pub fn addr_str(&self) -> String {
        let a = if self.v6 {
            ip_str(&std::net::IpAddr::V6(std::net::Ipv6Addr::from(self.addr)))
        } else {
            std::net::Ipv4Addr::from(self.addr as u32).to_string()
        };
        match &self.scope {
            Some(s) => format!("{a}%{s}"),
            None => a,
        }
    }
}

impl fmt::Display for IpNet {
    /// `str(network)`: `<address>/<length>`.
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}/{}", self.addr_str(), self.prefixlen)
    }
}

/// `int(text)` of ASCII digits, saturating: a prefix length past any
/// network's reads as one.
fn ascii_digits(s: &str) -> Option<u32> {
    if s.is_empty() || !s.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    Some(s.bytes().fold(0u32, |v, b| {
        v.saturating_mul(10).saturating_add((b - b'0') as u32)
    }))
}

/// The prefix length an IPv4 netmask or hostmask in dotted form says, as
/// `IPv4Network._prefix_from_ip_string` reads it.
fn v4_mask_len(text: &str) -> Option<u32> {
    let m = u32::from(text.parse::<std::net::Ipv4Addr>().ok()?);
    let contiguous = |m: u32| m.leading_ones() + m.trailing_zeros() == 32 || m == 0;
    if contiguous(m) {
        return Some(m.leading_ones());
    }
    let h = !m;
    contiguous(h).then(|| h.leading_ones())
}

/// `ipaddress.ip_network(text, strict)`: IPv4 first, then IPv6; a network
/// with host bits set under `strict` is the first family's ValueError.
pub fn ip_network(s: &str, strict: bool) -> PyResult<IpNet> {
    let family =
        |e: &PyErrKind| matches!(e, PyErrKind::AddressValue(_) | PyErrKind::NetmaskValue(_));
    match ipv4_network(s, strict) {
        Err(e) if family(&e) => {}
        other => return other,
    }
    match ipv6_network(s, strict) {
        Err(e) if family(&e) => {}
        other => return other,
    }
    Err(PyErrKind::Value(format!(
        "{} does not appear to be an IPv4 or IPv6 network",
        repr_str(s)
    )))
}

/// `ipaddress.ip_address(text)` as Python 3.11 reads a str - an IPv6
/// address may carry a `%scope` - as (address, scope), or None where it
/// raises ValueError. Two are equal, as Python compares them, when both
/// parts are.
pub fn ip_address_scoped(text: &str) -> Option<(std::net::IpAddr, Option<String>)> {
    if let Some(ip) = ip_address(text) {
        return Some((ip, None));
    }
    let (body, scope) = text.split_once('%')?;
    if scope.is_empty() || scope.contains('%') || scope.contains('/') {
        return None;
    }
    let ip = ip_address(body).filter(|ip| ip.is_ipv6())?;
    Some((ip, Some(scope.to_string())))
}

#[cfg(test)]
mod network_tests {
    use super::*;

    fn s(t: &str, strict: bool) -> String {
        match ip_network(t, strict) {
            Ok(n) => n.to_string(),
            Err(e) => e.to_string(),
        }
    }

    #[test]
    fn networks_are_pythons() {
        assert_eq!(s("10.0.0.0/8", true), "10.0.0.0/8");
        assert_eq!(s("10.0.0.0/255.0.0.0", true), "10.0.0.0/8");
        assert_eq!(s("10.0.0.0/0.255.255.255", true), "10.0.0.0/8");
        assert_eq!(s("10.0.0.0/08", true), "10.0.0.0/8");
        assert_eq!(s("10.0.0.1", true), "10.0.0.1/32");
        assert_eq!(s("10.0.0.1/8", false), "10.0.0.0/8");
        assert_eq!(
            s("10.0.0.1/8", true),
            "ValueError: 10.0.0.1/8 has host bits set"
        );
        assert_eq!(
            s("10.0.0.0/", true),
            "ValueError: '10.0.0.0/' does not appear to be an IPv4 or IPv6 network"
        );
        assert!(s("10.0.0.0/33", true).starts_with("ValueError"));
        assert_eq!(s("2001:db8::/32", true), "2001:db8::/32");
        assert_eq!(s("1::1.2.3.4/128", true), "1::102:304/128");
        assert_eq!(s("fe80::%eth0/64", true), "fe80::%eth0/64");
        assert_eq!(s("fe80::1%eth0/64", false), "fe80::/64");
        assert_eq!(s("::/0", true), "::/0");
        assert_eq!(s("0.0.0.0/0", true), "0.0.0.0/0");
        let a = ip_network_p("10.1.0.0/16", true).unwrap();
        let b = ip_network_p("10.0.0.0/8", true).unwrap();
        assert!(a.subnet_of(&b) && !b.subnet_of(&a) && a.subnet_of(&a));
        assert_eq!(a.version(), 4);
        assert_eq!(b.max_prefixlen(), 32);
        let c = ip_network_p("::/0", true).unwrap();
        let d = ip_network_p("2001:db8::/32", true).unwrap();
        assert!(d.subnet_of(&c) && c.max_prefixlen() == 128 && c.version() == 6);
        assert_eq!(
            ip_address_scoped("fe80::1%eth0"),
            Some(("fe80::1".parse().unwrap(), Some("eth0".into())))
        );
        assert_eq!(ip_address_scoped("10.0.0.1%x"), None);
        assert_eq!(ip_address_scoped("fe80::%eth0/64"), None);
        assert_eq!(ip_address_scoped("nope"), None);
    }
}
