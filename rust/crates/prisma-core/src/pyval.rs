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
}

impl fmt::Display for PyErrKind {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            PyErrKind::Key(s) => write!(f, "KeyError: {s}"),
            PyErrKind::Value(s) => write!(f, "ValueError: {s}"),
            PyErrKind::Type(s) => write!(f, "TypeError: {s}"),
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
pub fn fixed(x: f64, n: usize) -> String {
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

/// Python's `round(x)`: half to even, to an integer.
pub fn round_int(x: f64) -> i64 {
    x.round_ties_even() as i64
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
                let n = it.next().expect("a pattern does not end in a backslash");
                match (n, in_class) {
                    ('s', false) => out.push_str(r"[\s\x1c-\x1f]"),
                    ('S', false) => out.push_str(r"[^\s\x1c-\x1f]"),
                    ('s', true) => out.push_str(r"\s\x1c-\x1f"),
                    ('S', true) => out.push_str(r"[^\s\x1c-\x1f]"),
                    ('Z', false) => out.push_str(r"\z"),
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
                }
                continue;
            }
            '[' if in_class => out.push_str(r"\["),
            ']' if in_class => {
                in_class = false;
                out.push(']');
            }
            '$' if !in_class && !multiline => out.push_str(r"(?:\n?\z)"),
            _ => out.push(c),
        }
        let _ = class_start;
        class_start = false;
    }
    regex::Regex::new(&out).unwrap_or_else(|e| panic!("pattern {pattern:?} -> {out:?}: {e}"))
}

#[cfg(test)]
mod re_tests {
    use super::py_re;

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
