//! `commit at <when>` and `system reboot at <when>` (#666): an action the box
//! carries out by itself at a moment the operator named. Port of
//! src/prismash/schedule.py; the module documentation there is the design,
//! and holds here unchanged:
//!
//! WHY THE BOX AND NOT THE SESSION. The promise is a file, and a unit polls
//! it. Two slots, one `commit` and one `reboot`.
//!
//! AN ACTION IS NOT CARRIED OUT ON A BOX THAT CHANGED UNDER IT: a scheduled
//! commit records the running configuration it was written against.
//!
//! A BOX THAT WAS OFF AT THE MOMENT DOES NOT CATCH UP: past LATE_SECONDS the
//! action is dropped, and the event says so.
//!
//! Pure: the box's local time comes through `Clock` (the PyO3 layer answers
//! with Python's own `time`, so the zone rules are the C library's, as the
//! original's are), the file's bytes through the caller, and the SHA-256 of
//! `config_hash` through the PyO3 layer too: this crate has no hash crate.

use crate::pyval::{
    float_str, posix_join, split_ws, splitlines_keepends, universal_newlines, PyErrKind, PyNum,
};
use crate::system::is_number;

/// How long after its moment an action may still be carried out. The unit
/// polls every 15 s, so this is the allowance for a busy dataplane, not for a
/// box that was off.
pub const LATE_SECONDS: i64 = 600;

/// The furthest ahead an action may be scheduled. A schedule outlives sessions
/// and upgrades; a month is a decision, a year is a forgotten file.
pub const HORIZON_DAYS: i64 = 30;

/// The soonest, so that "at 14:00" typed at 14:00 is refused as the mistake it
/// is rather than fired before the operator reads the answer.
pub const MIN_SECONDS: i64 = 60;

pub const KINDS: [&str; 2] = ["commit", "reboot"];

pub const DAYS: [&str; 7] = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
];

pub const USAGE_WHEN: &str = "<HH:MM> | tomorrow <HH:MM> | <monday..sunday> <HH:MM> | \
<YYYY-MM-DD> <HH:MM> | in <n> minutes|hours";

/// A `time.struct_time`'s nine fields.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Tm {
    pub year: i64,
    pub mon: i64,
    pub mday: i64,
    pub hour: i64,
    pub min: i64,
    pub sec: i64,
    pub wday: i64,
    pub yday: i64,
    pub isdst: i64,
}

/// The box's local time: what `time.localtime`, `time.mktime`,
/// `time.strptime(s, "%Y-%m-%d")` and `time.strftime` answer.
pub trait Clock {
    type Error: From<PyErrKind>;
    fn localtime(&self, epoch: PyNum) -> Result<Tm, Self::Error>;
    /// `time.mktime((year, mon, mday, hour, min, sec, wday, yday, isdst))`,
    /// fields out of range carried over as the C library does.
    fn mktime(&self, t: [i64; 9]) -> Result<f64, Self::Error>;
    /// `time.strptime(s, "%Y-%m-%d")`, None where it raises ValueError.
    fn strptime_date(&self, s: &str) -> Result<Option<Tm>, Self::Error>;
    fn strftime(&self, fmt: &str, t: &Tm) -> Result<String, Self::Error>;
}

/// (hour, minute) of `HH:MM`, or None.
pub fn hhmm(word: &str) -> Option<(i64, i64)> {
    let (h, m) = word.split_once(':')?;
    if !(is_number(h) && is_number(m)) || m.chars().count() != 2 || h.chars().count() > 2 {
        return None;
    }
    let (h, m): (i64, i64) = (h.parse().ok()?, m.parse().ok()?);
    if h < 24 && m < 60 {
        Some((h, m))
    } else {
        None
    }
}

/// What `parse_when` answers: the moment, or why there is none.
pub type When = Result<PyNum, String>;

/// (epoch, None) for the moment `words` name, or (None, reason).
///
/// `HH:MM` is the next such time, today if it is still ahead and tomorrow if
/// it is not; a day name is the next such day, and the same day a week on
/// when it is today and the time has passed. All in the box's own local time,
/// which is what its clock and its `show clock` say.
pub fn parse_when<C: Clock>(c: &C, words: &[String], now: PyNum) -> Result<When, C::Error> {
    let local = c.localtime(now)?;
    if words.is_empty() {
        return Ok(Err(format!("a moment is needed: {USAGE_WHEN}")));
    }
    let w: Vec<String> = words.iter().map(|x| x.to_lowercase()).collect();
    let soon = now.f64() + MIN_SECONDS as f64;
    if w[0] == "in" {
        if w.len() != 3
            || !is_number(&w[1])
            || !["minute", "minutes", "hour", "hours"].contains(&w[2].as_str())
        {
            return Ok(Err("in <n> minutes|hours: n is a whole number".into()));
        }
        let unit = if w[2].starts_with("minute") { 60 } else { 3600 };
        let ahead = w[1].parse::<i64>().ok().and_then(|n| n.checked_mul(unit));
        return Ok(match ahead {
            Some(a) => bounded(now.plus(PyNum::Int(a))?, now),
            // n past 64 bits: Python's sum is past the horizon, and says so
            None => Err(format!("more than {HORIZON_DAYS} days ahead")),
        });
    }
    if w.len() == 1 {
        let Some(hm) = hhmm(&w[0]) else {
            return Ok(Err(format!("'{}' is not a time: {USAGE_WHEN}", words[0])));
        };
        let mut when = at(c, &local, hm, 0)?;
        if when <= soon {
            when = at(c, &local, hm, 1)?;
        }
        return Ok(bounded(PyNum::Float(when), now));
    }
    if w.len() == 2 {
        let Some(hm) = hhmm(&w[1]) else {
            return Ok(Err(format!("'{}' is not a time: {USAGE_WHEN}", words[1])));
        };
        let day = w[0].as_str();
        if day == "today" {
            return Ok(bounded(PyNum::Float(at(c, &local, hm, 0)?), now));
        }
        if day == "tomorrow" {
            return Ok(bounded(PyNum::Float(at(c, &local, hm, 1)?), now));
        }
        if let Some(i) = DAYS.iter().position(|d| *d == day) {
            let ahead = (i as i64 - local.wday).rem_euclid(7);
            let mut when = at(c, &local, hm, ahead)?;
            if when <= soon {
                when = at(c, &local, hm, ahead + 7)?;
            }
            return Ok(bounded(PyNum::Float(when), now));
        }
        let Some(date) = c.strptime_date(day)? else {
            return Ok(Err(format!("'{}' is not a day: {USAGE_WHEN}", words[0])));
        };
        let when = c.mktime([date.year, date.mon, date.mday, hm.0, hm.1, 0, 0, 0, -1])?;
        return Ok(bounded(PyNum::Float(when), now));
    }
    Ok(Err(USAGE_WHEN.into()))
}

/// The epoch of `hm` on the local day `days` after `local`'s.
pub fn at<C: Clock>(c: &C, local: &Tm, hm: (i64, i64), days: i64) -> Result<f64, C::Error> {
    c.mktime([
        local.year,
        local.mon,
        local.mday + days,
        hm.0,
        hm.1,
        0,
        0,
        0,
        -1,
    ])
}

/// `when`, or why it is too soon or too far.
pub fn bounded(when: PyNum, now: PyNum) -> When {
    if when.f64() < now.f64() + MIN_SECONDS as f64 {
        return Err("that moment has passed or is under a minute away".into());
    }
    if when.f64() > now.f64() + (HORIZON_DAYS * 86400) as f64 {
        return Err(format!("more than {HORIZON_DAYS} days ahead"));
    }
    Ok(when)
}

/// `2026-12-17 03:00` in the box's local time.
pub fn stamp<C: Clock>(c: &C, epoch: PyNum) -> Result<String, C::Error> {
    c.strftime("%Y-%m-%d %H:%M", &c.localtime(epoch)?)
}

/// Where a slot lives: `os.path.join(directory, f"schedule-{kind}")`.
pub fn slot_path(directory: &str, kind: &str) -> String {
    posix_join(directory, &format!("schedule-{kind}"))
}

/// What `Slot.arm` writes: the header and the body. `when` is `int(when)`
/// already spelled; an empty `who` or `base` is written `-`, as the
/// original's `who or '-'`.
pub fn slot_text(kind: &str, when: &str, who: &str, base: &str, body: &str) -> String {
    let dash = |s: &str| {
        if s.is_empty() {
            "-".to_string()
        } else {
            s.to_string()
        }
    };
    format!(
        "# prisma-routing scheduled {kind}\n# when {when}\n# by {}\n# base {}\n{body}",
        dash(who),
        dash(base)
    )
}

/// A slot file read back: `Slot.read`'s dict without its `kind`.
#[derive(Clone, Debug, PartialEq)]
pub struct Pending {
    pub when: f64,
    pub by: String,
    pub base: String,
    pub body: String,
}

/// `Slot.read` past the open: the file's text (decoded, line ends not yet
/// translated, as the bytes are) into its header and body. A file that cannot
/// be parsed is pending and due, so the box acts on it (as
/// ConfirmPending.read does) rather than dropping it: its `when` is 0.0.
pub fn parse_slot(text: &str) -> Pending {
    let text = universal_newlines(text);
    let mut head: Vec<(String, String)> = Vec::new();
    let mut body: Vec<&str> = Vec::new();
    for line in splitlines_keepends(&text) {
        if line.starts_with("# ") && body.is_empty() {
            let w = split_ws(&line[2..]);
            if w.len() == 2 {
                match head.iter_mut().find(|(k, _)| k == w[0]) {
                    Some(kv) => kv.1 = w[1].to_string(),
                    None => head.push((w[0].to_string(), w[1].to_string())),
                }
            }
            continue;
        }
        body.push(line);
    }
    let get = |k: &str| head.iter().find(|(h, _)| h == k).map(|(_, v)| v.clone());
    Pending {
        when: get("when").and_then(|v| float_str(&v)).unwrap_or(0.0),
        by: get("by").unwrap_or_else(|| "-".into()),
        base: get("base").unwrap_or_else(|| "-".into()),
        body: body.concat(),
    }
}

/// "wait", "run" or "late" for one pending action: not yet, now, or past its
/// moment by more than LATE_SECONDS (a box that was off, or a unit that was
/// stopped) - which is dropped and not carried out.
pub fn due(when: f64, now: f64) -> &'static str {
    if now < when {
        "wait"
    } else if now - when <= LATE_SECONDS as f64 {
        "run"
    } else {
        "late"
    }
}

/// One pending action as `rows` reads it.
#[derive(Clone, Debug, PartialEq)]
pub struct Row {
    pub is_commit: bool,
    pub when: PyNum,
    pub by: String,
}

/// The `show schedule` rows for what is pending, each inside 79 columns.
pub fn rows<C: Clock>(c: &C, pendings: &[Row], now: PyNum) -> Result<Vec<String>, C::Error> {
    if pendings.is_empty() {
        return Ok(vec!["nothing is scheduled".into()]);
    }
    let mut sorted: Vec<&Row> = pendings.iter().collect();
    sorted.sort_by(|a, b| {
        a.when
            .f64()
            .partial_cmp(&b.when.f64())
            .unwrap_or(std::cmp::Ordering::Equal)
    });
    let mut out = Vec::new();
    for p in sorted {
        let left = p.when.minus(now)?.int()?.max(0);
        let (h, m) = ((left / 60) / 60, (left / 60) % 60);
        let what = if p.is_commit {
            "commit"
        } else {
            "system reboot"
        };
        let by: String = p.by.chars().take(24).collect();
        out.push(format!(
            "{what:<15}{}  in {h}h{m:02}m  by {by}",
            stamp(c, p.when)?
        ));
    }
    Ok(out)
}

/// A clock on UTC, for the tests here: the civil calendar with no zone.
#[cfg(test)]
pub(crate) mod utc {
    use super::*;

    pub struct Utc;

    fn days_from_civil(y: i64, m: i64, d: i64) -> i64 {
        let y = if m <= 2 { y - 1 } else { y };
        let era = y.div_euclid(400);
        let yoe = y - era * 400;
        let mp = (m + 9) % 12;
        let doy = (153 * mp + 2) / 5 + d - 1;
        let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
        era * 146097 + doe - 719468
    }

    fn civil_from_days(z: i64) -> (i64, i64, i64) {
        let z = z + 719468;
        let era = z.div_euclid(146097);
        let doe = z - era * 146097;
        let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
        let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
        let mp = (5 * doy + 2) / 153;
        let d = doy - (153 * mp + 2) / 5 + 1;
        let m = if mp < 10 { mp + 3 } else { mp - 9 };
        (
            if m <= 2 {
                yoe + era * 400 + 1
            } else {
                yoe + era * 400
            },
            m,
            d,
        )
    }

    impl Clock for Utc {
        type Error = PyErrKind;
        fn localtime(&self, epoch: PyNum) -> Result<Tm, PyErrKind> {
            let s = epoch.f64().floor() as i64;
            let days = s.div_euclid(86400);
            let rem = s.rem_euclid(86400);
            let (year, mon, mday) = civil_from_days(days);
            Ok(Tm {
                year,
                mon,
                mday,
                hour: rem / 3600,
                min: rem % 3600 / 60,
                sec: rem % 60,
                wday: (days + 3).rem_euclid(7),
                yday: days - days_from_civil(year, 1, 1) + 1,
                isdst: 0,
            })
        }
        fn mktime(&self, t: [i64; 9]) -> Result<f64, PyErrKind> {
            let y = t[0] + (t[1] - 1).div_euclid(12);
            let m = (t[1] - 1).rem_euclid(12) + 1;
            let days = days_from_civil(y, m, 1) + t[2] - 1;
            Ok((days * 86400 + t[3] * 3600 + t[4] * 60 + t[5]) as f64)
        }
        fn strptime_date(&self, s: &str) -> Result<Option<Tm>, PyErrKind> {
            let p: Vec<_> = s.split('-').collect();
            let n = |x: &str| x.parse::<i64>().ok();
            Ok(match p[..] {
                [y, m, d] => match (n(y), n(m), n(d)) {
                    (Some(year), Some(mon), Some(mday))
                        if (1..=12).contains(&mon) && (1..=31).contains(&mday) =>
                    {
                        Some(Tm {
                            year,
                            mon,
                            mday,
                            hour: 0,
                            min: 0,
                            sec: 0,
                            wday: 0,
                            yday: 0,
                            isdst: -1,
                        })
                    }
                    _ => None,
                },
                _ => None,
            })
        }
        fn strftime(&self, fmt: &str, t: &Tm) -> Result<String, PyErrKind> {
            assert_eq!(fmt, "%Y-%m-%d %H:%M");
            Ok(format!(
                "{}-{:02}-{:02} {:02}:{:02}",
                t.year, t.mon, t.mday, t.hour, t.min
            ))
        }
    }
}

#[cfg(test)]
mod tests {
    use super::utc::Utc;
    use super::*;

    // Wednesday 2026-12-16 15:00 UTC.
    fn now() -> PyNum {
        PyNum::Float(Utc.mktime([2026, 12, 16, 15, 0, 0, 0, 0, -1]).unwrap())
    }

    fn at_words(w: &[&str]) -> Result<String, String> {
        let words: Vec<String> = w.iter().map(|s| s.to_string()).collect();
        parse_when(&Utc, &words, now())
            .unwrap()
            .map(|e| stamp(&Utc, e).unwrap())
    }

    #[test]
    fn hhmm_takes_two_digit_minutes() {
        assert_eq!(hhmm("03:00"), Some((3, 0)));
        assert_eq!(hhmm("3:00"), Some((3, 0)));
        for bad in [
            "24:00",
            "03:5",
            "0300",
            "123:00",
            ":00",
            "03:60",
            "\u{b3}:00",
        ] {
            assert_eq!(hhmm(bad), None, "{bad}");
        }
    }

    #[test]
    fn parse_when_names_the_moment() {
        assert_eq!(at_words(&["03:00"]).unwrap(), "2026-12-17 03:00");
        assert_eq!(at_words(&["16:30"]).unwrap(), "2026-12-16 16:30");
        assert_eq!(at_words(&["15:00"]).unwrap(), "2026-12-17 15:00");
        assert_eq!(
            at_words(&["tomorrow", "04:15"]).unwrap(),
            "2026-12-17 04:15"
        );
        assert_eq!(at_words(&["today", "23:59"]).unwrap(), "2026-12-16 23:59");
        assert_eq!(at_words(&["FRIDAY", "04:30"]).unwrap(), "2026-12-18 04:30");
        assert_eq!(
            at_words(&["wednesday", "14:00"]).unwrap(),
            "2026-12-23 14:00"
        );
        assert_eq!(
            at_words(&["2026-12-20", "01:00"]).unwrap(),
            "2026-12-20 01:00"
        );
        assert_eq!(
            at_words(&["in", "90", "minutes"]).unwrap(),
            "2026-12-16 16:30"
        );
        assert_eq!(at_words(&["in", "2", "hours"]).unwrap(), "2026-12-16 17:00");
    }

    #[test]
    fn parse_when_says_why_not() {
        assert!(at_words(&["25:00"])
            .unwrap_err()
            .contains("'25:00' is not a time"));
        assert!(at_words(&["someday", "10:00"])
            .unwrap_err()
            .contains("not a day"));
        assert!(at_words(&["in", "x", "hours"])
            .unwrap_err()
            .contains("whole number"));
        assert!(at_words(&["in", "0", "minutes"])
            .unwrap_err()
            .contains("passed"));
        assert!(at_words(&["in", "99999999999999999999", "minutes"])
            .unwrap_err()
            .contains("30 days"));
        assert!(at_words(&[]).unwrap_err().contains("needed"));
        assert_eq!(at_words(&["a", "b", "c", "d"]).unwrap_err(), USAGE_WHEN);
        let int_now = PyNum::Int(1000);
        let words = ["in".to_string(), "2".into(), "minutes".into()];
        assert_eq!(
            parse_when(&Utc, &words, int_now).unwrap(),
            Ok(PyNum::Int(1120))
        );
    }

    #[test]
    fn at_crosses_the_month() {
        let local = Utc.localtime(now()).unwrap();
        let e = at(&Utc, &local, (3, 0), 20).unwrap();
        assert_eq!(stamp(&Utc, PyNum::Float(e)).unwrap(), "2027-01-05 03:00");
    }

    #[test]
    fn bounded_keeps_the_window() {
        let n = now();
        assert!(bounded(PyNum::Float(n.f64() + 30.0), n).is_err());
        assert_eq!(
            bounded(PyNum::Float(n.f64() + 3600.0), n),
            Ok(PyNum::Float(n.f64() + 3600.0))
        );
        assert!(bounded(PyNum::Float(n.f64() + 31.0 * 86400.0), n).is_err());
    }

    #[test]
    fn stamp_is_minutes() {
        assert_eq!(stamp(&Utc, PyNum::Int(0)).unwrap(), "1970-01-01 00:00");
    }

    #[test]
    fn slot_files_round_trip() {
        assert_eq!(slot_path("/d", "commit"), "/d/schedule-commit");
        let t = slot_text("commit", "1700", "ana", "", "hostname a\n");
        assert_eq!(
            t,
            "# prisma-routing scheduled commit\n# when 1700\n# by ana\n# base -\nhostname a\n"
        );
        let p = parse_slot(&t);
        assert_eq!(
            p,
            Pending {
                when: 1700.0,
                by: "ana".into(),
                base: "-".into(),
                body: "hostname a\n".into()
            }
        );
        assert_eq!(parse_slot("# when soon\nx\n").when, 0.0);
        assert_eq!(
            parse_slot("garbage\n# when 5\n").body,
            "garbage\n# when 5\n"
        );
        assert_eq!(parse_slot("# when 5\r\nx\r\n").body, "x\n");
        assert!(parse_slot("# when nan\n").when.is_nan());
    }

    #[test]
    fn due_waits_runs_or_drops() {
        assert_eq!(due(100.0, 99.0), "wait");
        assert_eq!(due(100.0, 100.0), "run");
        assert_eq!(due(100.0, 700.0), "run");
        assert_eq!(due(100.0, 701.0), "late");
        assert_eq!(due(f64::NAN, 1.0), "late");
    }

    #[test]
    fn rows_soonest_first() {
        let n = now();
        assert_eq!(rows(&Utc, &[], n).unwrap(), ["nothing is scheduled"]);
        let r = rows(
            &Utc,
            &[
                Row {
                    is_commit: false,
                    when: PyNum::Float(n.f64() + 7200.0),
                    by: "ana".into(),
                },
                Row {
                    is_commit: true,
                    when: PyNum::Float(n.f64() + 3660.0),
                    by: "b".repeat(40),
                },
            ],
            n,
        )
        .unwrap();
        assert_eq!(
            r[0],
            format!(
                "commit         2026-12-16 16:01  in 1h01m  by {}",
                "b".repeat(24)
            )
        );
        assert!(r[1].starts_with("system reboot  ") && r[1].contains("in 2h00m"));
        let past = rows(
            &Utc,
            &[Row {
                is_commit: true,
                when: PyNum::Int(0),
                by: "x".into(),
            }],
            n,
        )
        .unwrap();
        assert!(past[0].contains("in 0h00m"));
    }
}
