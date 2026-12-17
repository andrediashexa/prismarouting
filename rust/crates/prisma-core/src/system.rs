//! The pieces of src/prismash/system.py that every other module leans on.

/// True if `v` is a decimal number THIS BOX WILL PARSE, ASCII digits only.
///
/// Not `char::is_numeric`, for the reason system.py gives at length (#412):
/// a guard that accepts a character the conversion refuses is a traceback,
/// and one that accepts a digit the conversion maps to ASCII is a saved file
/// that no longer round-trips. ASCII is what the dataplane prints with `%u`
/// and what an operator can type back in.
pub fn is_number(v: &str) -> bool {
    !v.is_empty() && v.bytes().all(|b| b.is_ascii_digit())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_ascii_digits() {
        assert!(is_number("0123"));
        for s in [
            "",
            "\u{b2}",
            "\u{2467}",
            "\u{663}",
            "\u{1d7da}",
            "1.0",
            "-1",
            " 1",
        ] {
            assert!(!is_number(s), "{s:?}");
        }
    }
}
