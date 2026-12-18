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
}

impl fmt::Display for PyErrKind {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            PyErrKind::Key(s) => write!(f, "KeyError: {s}"),
            PyErrKind::Value(s) => write!(f, "ValueError: {s}"),
            PyErrKind::Type(s) => write!(f, "TypeError: {s}"),
            PyErrKind::Attribute(s) => write!(f, "AttributeError: {s}"),
            PyErrKind::Overflow(s) => write!(f, "OverflowError: {s}"),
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
