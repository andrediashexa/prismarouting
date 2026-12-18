//! The first half of src/prismash/config.py's module-level functions (#679):
//! the system and NAT blocks, FRR's block structure, static routes,
//! prefix-lists, and the refusals of MAC, AS, text and prefix values.
//!
//! Function for function, each carrying the original's docstring. The
//! classes `Pool` and `Config` stay Python, and so do the functions here
//! that change an argument the caller keeps (`stage_logging`,
//! `ungroup_static`, `pref64_remove`): the PyO3 layer reads what a `cfg`
//! holds and hands it over as values.
//!
//! Where the original reached into another module (policy.vrf_name_error,
//! eventfwd.host_words, the aaa and pppoe hierarchy words), what it needs is
//! a private copy here under the same name.

use crate::pyval::{
    self, int_text_base16, ip_address_text, ip_network, ipv4_network, ipv6_network,
    is_control_category, is_space, py_eq, repr_str, split_ws, str_value, strip, truthy, PyErrKind,
    PyResult,
};
use crate::system::is_number;
use serde_json::{Map, Value};
use std::collections::BTreeMap;

/// A refusal: (verdict, prose).
pub type Why = (String, String);

fn why(a: impl Into<String>, b: impl Into<String>) -> Option<Why> {
    Some((a.into(), b.into()))
}

/// `len(raw) - len(raw.lstrip())`: the indent, in characters.
fn indent_of(raw: &str) -> usize {
    raw.chars().take_while(|&c| is_space(c)).count()
}

/// `int(text)` for text `is_number` passed: ASCII digits. Python's int has no
/// bound; past i64 is an OverflowError here.
fn digits(s: &str) -> PyResult<i64> {
    s.parse::<i64>()
        .map_err(|_| PyErrKind::Overflow(format!("{s} does not fit an i64")))
}

/// Whether ASCII digits `s` (is_number) name a number in `lo..=hi`, at any
/// length.
fn digits_in(s: &str, lo: u64, hi: u64) -> bool {
    let t = s.trim_start_matches('0');
    if t.len() > 19 {
        return false;
    }
    let n: u64 = if t.is_empty() {
        0
    } else {
        t.parse().unwrap_or(u64::MAX)
    };
    (lo..=hi).contains(&n)
}

// ----------------------------------------------------------- the digest

/// How many hex characters of the digest are shown.
pub const MAPPING_DIGEST_CHARS: usize = 16;

/// The digest of a mapping text, in one place so both halves agree.
///
/// `sha256` is hashlib's: this crate takes no hashing crate, so the caller
/// hands the one it has. What is hashed, and how much of it is shown, is
/// decided here.
pub fn mapping_digest(lines: &[String], sha256_hex: impl FnOnce(&[u8]) -> String) -> String {
    let hex = sha256_hex(lines.join("\n").as_bytes());
    hex.chars().take(MAPPING_DIGEST_CHARS).collect()
}

// ------------------------------------------------------- system settings

/// A bound on a typo, not on a machine.
pub const CPU_CORES_MAX: u64 = 1024;
pub const MEMORY_GB_MAX: u64 = 4096;
pub const BUFFERS_MAX: u64 = 16777216;
pub const VRF_RESERVED_PREFIX: &str = "prisma-";

/// Why `cpu <key> <value>` cannot be taken, or None.
pub fn cpu_error(key: &str, value: &str) -> Option<String> {
    let cores = |v: &str| is_number(v) && digits_in(v, 1, CPU_CORES_MAX);
    match key {
        "control-plane" => (!cores(value)).then(|| {
            format!("expected: control-plane <1-{CPU_CORES_MAX}>, a number of physical cores")
        }),
        "main-thread" => (!matches!(value, "shared" | "dedicated"))
            .then(|| "expected: main-thread <shared|dedicated>".to_string()),
        "workers" => (!cores(value)).then(|| {
            format!("expected: workers <1-{CPU_CORES_MAX}>, at most how many cores VPP polls with")
        }),
        "cgnat-workers" => (!cores(value)).then(|| {
            format!("expected: cgnat-workers <1-{CPU_CORES_MAX}>, how many workers translate")
        }),
        _ => Some(
            "under 'cpu' there is 'control-plane', 'main-thread', 'workers' and 'cgnat-workers'"
                .into(),
        ),
    }
}

/// Why `memory <key> <value>` cannot be taken, or None.
pub fn memory_error(key: &str, value: &str) -> Option<String> {
    match key {
        "control-plane" => (!(is_number(value) && digits_in(value, 1, MEMORY_GB_MAX))).then(|| {
            format!(
                "expected: control-plane <1-{MEMORY_GB_MAX}>, whole GB kept out of the hugepages"
            )
        }),
        "buffers" => (!(is_number(value) && digits_in(value, 1024, BUFFERS_MAX))).then(|| {
            format!("expected: buffers <1024-{BUFFERS_MAX}>, packet buffers per NUMA node")
        }),
        _ => Some("under 'memory' there is 'control-plane' and 'buffers'".into()),
    }
}

/// Why `hardware <key> <value>` cannot be taken, or None.
pub fn hardware_error(key: &str, value: &str) -> Option<String> {
    match key {
        "unsupported-sfp" => (!matches!(value, "allow" | "refuse"))
            .then(|| "expected: unsupported-sfp <allow|refuse>; refuse is the default".to_string()),
        _ => Some("under 'hardware' there is 'unsupported-sfp'".into()),
    }
}

/// policy.py's: why `name` cannot be a VRF's name, or None (#537) -
/// `re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,14}", name)`.
fn vrf_name_error(name: &str) -> Option<String> {
    let b = name.as_bytes();
    let ok = !b.is_empty()
        && name.is_ascii()
        && b.len() <= 15
        && b[0].is_ascii_alphanumeric()
        && b[1..]
            .iter()
            .all(|&c| c.is_ascii_alphanumeric() || matches!(c, b'_' | b'.' | b'-'));
    (!ok).then(|| {
        format!("'{name}' is not a VRF name: letters, digits, '_', '.' and '-', at most 15")
    })
}

/// Why `management <key> <value>` cannot be taken, or None.
///
/// An empty `value` is Python's falsy one: "no name".
pub fn management_error(key: &str, value: &str) -> Option<String> {
    if key != "vrf" {
        return Some("under 'management' there is 'vrf'".into());
    }
    let bad = value.is_empty() || vrf_name_error(value).is_some();
    if bad || value == "default" || value.starts_with(VRF_RESERVED_PREFIX) {
        return Some(
            "expected: vrf <name>, a VRF of this configuration ('vrf <name> table <id>')".into(),
        );
    }
    None
}

/// The table of the management VRF `cfg` names, or 0: none named, or a
/// name with no `vrf <name> table <id>` beside it.
///
/// `name` is `(cfg.management or {}).get("vrf", "")`, `vrf_devices`
/// `cfg.vrf_devices`.
pub fn management_table(name: &Value, vrf_devices: &Map<String, Value>) -> PyResult<i64> {
    if !truthy(name) {
        return Ok(0);
    }
    let found = match name {
        Value::String(s) => vrf_devices.get(s),
        _ => None,
    };
    match found {
        Some(v) => pyval::int_of(v),
        None => Ok(0),
    }
}

/// Why `cfg`'s `management vrf` cannot be applied, as (verdict, prose), or
/// None (#580): the VRF must be one this configuration makes, or the rules
/// would send the box's own traffic to a table nothing fills.
pub fn management_vrf_error(name: &Value, vrf_devices: &Map<String, Value>) -> Option<Why> {
    if !truthy(name) {
        return None;
    }
    let held = matches!(name, Value::String(s) if vrf_devices.contains_key(s));
    if held {
        return None;
    }
    let name = str_value(name);
    why(
        format!("management vrf {name}: no such VRF here"),
        format!(
            "'vrf {name} table <id>' makes it, and the management interface goes in with its own \
             'vrf <id>'"
        ),
    )
}

/// Why `cfg`'s `management vrf` would strand the box's own traffic, as
/// (verdict, prose), or None (#580): a VRF no interface is in. The rules
/// send what the box originates to the VRF's table, and zebra gives every
/// VRF table an unreachable default - so it would go nowhere, the replies
/// to a session opened on the main table with it. Asked of a commit that
/// changes the setting, never of a boot: a card missing at boot (#575) is
/// a box that comes up without it, not one that refuses its file.
///
/// `table` is management_table(cfg), `vrf_tables` the values of
/// `cfg.vrfs`, and `name` reads `cfg.management["vrf"]` - only when it is
/// asked for, as the original does.
pub fn management_members_error<E>(
    table: i64,
    vrf_tables: &[Value],
    name: impl FnOnce() -> Result<String, E>,
) -> Result<Option<Why>, E> {
    let t = Value::from(table);
    if table == 0 || vrf_tables.iter().any(|v| py_eq(v, &t) && !v.is_string()) {
        return Ok(None);
    }
    let name = name()?;
    Ok(why(
        format!("management vrf {name}: no interface is in it"),
        format!(
            "the management interface goes in with 'vrf {table}', in this commit or an earlier \
             one; the box's own traffic would otherwise go to a table with no way out"
        ),
    ))
}

// ----------------------------------------------------------------- nat

pub const NAT_HIERARCHY: &str = "nat";
pub const CGNAT_LEVEL: &str = "cgnat";
pub const NAT64_LEVEL: &str = "nat64";
pub const ROUTING_HEADER: &str = "! routing";
pub const ONE_LINE_GONE: &str =
    "the one-line CGNAT form is gone: enter 'nat', then 'cgnat', and type the rest there";
pub const NAT_LEVELS_SAY: &str = "under 'nat' there is 'cgnat' and 'nat64'";
pub const NAT64_LEVEL_SAYS: &str =
    "under 'nat64' there are pools; interfaces, logging and timeouts are under 'cgnat'";

/// Is this the one-line form #446 removed - `nat cgnat ...` or the older
/// `cgnat ...`, with or without `no` in front?
pub fn one_line_cgnat<S: AsRef<str>>(words: &[S]) -> bool {
    let mut w: Vec<&str> = words.iter().map(AsRef::as_ref).collect();
    if w.first() == Some(&"no") {
        w.remove(0);
    }
    w.first() == Some(&CGNAT_LEVEL) || w.get(..2) == Some(&[NAT_HIERARCHY, CGNAT_LEVEL][..])
}

/// The model's flat CGNAT statements - `cgnat pool p`, its ` inside ...`
/// lines, `cgnat interface ...`, `cgnat timeout ...` - as the `nat` >
/// `cgnat` block (#446). The inverse of denest_nat(), and the one writer of
/// the block: what the box saves, shows and reads back are one shape.
pub fn nest_cgnat(flat: &[String]) -> PyResult<Vec<String>> {
    // One body per level (#572), each written only when it has something.
    let levels = [CGNAT_LEVEL, NAT64_LEVEL];
    let mut bodies: [Vec<String>; 2] = [Vec::new(), Vec::new()];
    let mut level = 0;
    for line in flat {
        if line.starts_with(' ') {
            bodies[level].push(format!("  {line}"));
            continue;
        }
        match levels
            .iter()
            .position(|lv| line.starts_with(&format!("{lv} ")))
        {
            Some(i) => {
                level = i;
                bodies[i].push(format!("  {}", &line[levels[i].len() + 1..]));
            }
            None => {
                return Err(PyErrKind::Value(format!(
                    "not a CGNAT statement: {}",
                    repr_str(line)
                )))
            }
        }
    }
    let mut out = Vec::new();
    for (lv, body) in levels.iter().zip(bodies) {
        if !body.is_empty() {
            out.push(format!(" {lv}"));
            out.extend(body);
            out.push("  exit".into());
        }
    }
    if out.is_empty() {
        return Ok(out);
    }
    let mut all = vec![NAT_HIERARCHY.to_string()];
    all.extend(out);
    all.push(" exit".into());
    Ok(all)
}

/// One level's statements out of the `nat` block nest_cgnat() wrote, at the
/// indent they are typed at when standing in it: what `show this` prints
/// under `nat` > `cgnat` or `nat` > `nat64` (#572).
pub fn nat_level_block(block: &[String], level: &str) -> Vec<String> {
    let (mut out, mut inside) = (Vec::new(), false);
    let head = format!(" {level}");
    for line in block {
        if *line == head {
            inside = true;
        } else if inside && line == "  exit" {
            inside = false;
        } else if inside {
            out.push(line.chars().skip(2).collect());
        }
    }
    out
}

fn is_exit(s: &str) -> bool {
    matches!(s, "exit" | "quit" | "end")
}

/// A numbered file line, `(lineno, line)`; the line number is the caller's
/// and comes back as it went in.
pub type Numbered<N> = Vec<(N, String)>;
/// What cannot be read: `(lineno, statement, why)`.
pub type Bad<N> = Vec<(N, String, String)>;

/// The `nat` > `cgnat` block of a file, as the flat statements the model
/// holds: `pool residencial` under `cgnat` becomes `cgnat pool residencial`,
/// and a pool's own lines keep their one-space indent.
///
/// `numbered` is [(lineno, line)]. Returns the same list with the block
/// rewritten, and [(lineno, statement, why)] for what cannot be read: the
/// one-line form (#446), and anything under `nat` that is not `cgnat`.
///
/// DONE BEFORE THE PARSE, not inside it, so that the parser - and every
/// check it makes on a pool, an attachment or a global - reads one form, the
/// one it has always read. Only the CGNAT section is rewritten: the routing
/// section is FRR's, and its words are not this file's to reinterpret.
pub fn denest_nat<N: Clone>(numbered: &[(N, String)]) -> (Numbered<N>, Bad<N>) {
    let (mut out, mut bad) = (Vec::new(), Vec::new());
    let mut depth = 0; // 0 top, 1 in nat, 2 in cgnat or nat64, 3 in a pool
    let mut level = CGNAT_LEVEL;
    let mut routing = false;
    for (n, raw) in numbered {
        let s = strip(raw);
        if routing || s == ROUTING_HEADER {
            routing = true;
            out.push((n.clone(), raw.clone()));
            continue;
        }
        if s.is_empty() || s.starts_with('!') {
            out.push((n.clone(), raw.clone()));
            continue;
        }
        let leveled = |level: &str, s: &str| match s.strip_prefix("no ") {
            Some(rest) => format!("no {level} {rest}"),
            None => format!("{level} {s}"),
        };
        match depth {
            0 => {
                if s == NAT_HIERARCHY {
                    depth = 1;
                } else if !raw.chars().next().is_some_and(is_space) && one_line_cgnat(&split_ws(s))
                {
                    // At column 0 only: indented, `cgnat inside` is a
                    // statement of the interface block it sits in (#465).
                    bad.push((n.clone(), s.to_string(), ONE_LINE_GONE.to_string()));
                } else {
                    out.push((n.clone(), raw.clone()));
                }
            }
            1 => {
                if s == CGNAT_LEVEL || s == NAT64_LEVEL {
                    depth = 2;
                    level = if s == CGNAT_LEVEL {
                        CGNAT_LEVEL
                    } else {
                        NAT64_LEVEL
                    };
                } else if is_exit(s) {
                    depth = 0;
                } else {
                    bad.push((n.clone(), s.to_string(), NAT_LEVELS_SAY.to_string()));
                }
            }
            2 => {
                if is_exit(s) {
                    depth = 1;
                    continue;
                }
                if level == NAT64_LEVEL && !(s.starts_with("pool ") || s.starts_with("no pool ")) {
                    // `nat64` holds pools and nothing else (#572).
                    bad.push((n.clone(), s.to_string(), NAT64_LEVEL_SAYS.to_string()));
                    continue;
                }
                if s.starts_with("pool ") {
                    depth = 3;
                }
                out.push((n.clone(), leveled(level, s)));
            }
            _ => {
                // A pool's own lines are indented under it. One that is not
                // ends the pool, and is read at the level it is indented for.
                if indent_of(raw) <= 2 {
                    depth = 2;
                    if is_exit(s) {
                        depth = 1;
                    } else if s.starts_with("no ") {
                        out.push((n.clone(), leveled(level, s)));
                    } else {
                        if s.starts_with("pool ") {
                            depth = 3;
                        }
                        out.push((n.clone(), format!("{level} {s}")));
                    }
                    continue;
                }
                out.push((n.clone(), format!(" {s}")));
                if s == "exit" {
                    depth = 2;
                }
            }
        }
    }
    (out, bad)
}

// --------------------------------------------------------------- system

pub const SYSTEM_HIERARCHY: &str = "system";
pub const DATAPLANE_LEVEL: &str = "dataplane";
pub const LOGGING_LEVEL: &str = "logging";
pub const SYSTEM_LEVELS_SAY: &str =
    "under 'system': dataplane, cpu, memory, hardware, logging, management";

/// The levels under `system` that are tune.env settings, and each one's
/// keys in the order the block is written in: SYSTEM_SETTINGS.
pub const SYSTEM_SETTINGS: [(&str, &[&str]); 4] = [
    (
        "cpu",
        &["control-plane", "main-thread", "workers", "cgnat-workers"],
    ),
    ("memory", &["control-plane", "buffers"]),
    ("hardware", &["unsupported-sfp"]),
    ("management", &["vrf"]),
];

/// `d[k]` for a dict from the Shell: KeyError(k) as Python raises it.
fn item<'a>(d: &'a Value, k: &str) -> PyResult<&'a Value> {
    match d {
        Value::Object(m) => m.get(k).ok_or_else(|| PyErrKind::Key(k.to_string())),
        _ => Err(PyErrKind::Type(format!(
            "'{}' object is not subscriptable by str",
            pyval::type_name(d)
        ))),
    }
}

/// `" ".join(words)`: TypeError for a word that is not a str.
fn join_strs(words: &[&Value]) -> PyResult<String> {
    let mut out = Vec::new();
    for (i, w) in words.iter().enumerate() {
        match w {
            Value::String(s) => out.push(s.as_str()),
            other => {
                return Err(PyErrKind::Type(format!(
                    "sequence item {i}: expected str instance, {} found",
                    pyval::type_name(other)
                )))
            }
        }
    }
    Ok(out.join(" "))
}

/// eventfwd.py's: a destination as the statement that makes it, `host
/// <address>` and only the options that are not the defaults: the shape the
/// file, `show running-config` and `show this` print.
fn host_words(d: &Value) -> PyResult<String> {
    let port_words = [Value::from("port"), Value::from("protocol")];
    let more = [
        Value::from("severity"),
        Value::from("source-address"),
        Value::from("vrf"),
    ];
    let mut w: Vec<&Value> = vec![item(d, "address")?];
    let port = item(d, "port")?;
    let protocol = item(d, "protocol")?;
    let default = match protocol.as_str() {
        Some("udp") => Value::from(514),
        Some("tcp") => Value::from(601),
        _ => return Err(PyErrKind::Key(str_value(protocol))),
    };
    let port_text = Value::from(str_value(port));
    if !py_eq(port, &default) {
        w.push(&port_words[0]);
        w.push(&port_text);
    }
    if protocol.as_str() != Some("udp") {
        w.push(&port_words[1]);
        w.push(protocol);
    }
    let severity = item(d, "severity")?;
    if severity.as_str() != Some("info") {
        w.push(&more[0]);
        w.push(severity);
    }
    let source = item(d, "source-address")?;
    if truthy(source) {
        w.push(&more[1]);
        w.push(source);
    }
    let vrf = item(d, "vrf")?;
    if truthy(vrf) {
        w.push(&more[2]);
        w.push(vrf);
    }
    Ok(format!("host {}", join_strs(&w)?))
}

/// The `system` block a file carries (#457): `dataplane` for the card, and
/// `cpu` for the cores by role (#466), each only when it says something -
/// and nothing at all when neither does. The one writer of the block: the
/// box saves, shows and reads back one shape. `logging` is the remote
/// syslog destinations (#588 phase 3), eventfwd's dicts.
pub fn nest_system(
    dataplane_if: &Value,
    cpu: &Value,
    memory: &Value,
    hardware: &Value,
    logging: &Value,
    management: &Value,
) -> PyResult<Vec<String>> {
    let mut body = Vec::new();
    if truthy(dataplane_if) {
        body.push(format!(" {DATAPLANE_LEVEL}"));
        body.push(format!("  interface {}", str_value(dataplane_if)));
        body.push("  exit".into());
    }
    for ((level, keys), held) in SYSTEM_SETTINGS
        .iter()
        .zip([cpu, memory, hardware, management])
    {
        if !truthy(held) {
            continue;
        }
        body.push(format!(" {level}"));
        for k in keys.iter() {
            if let Some(v) = held.as_object().and_then(|m| m.get(*k)) {
                body.push(format!("  {k} {}", str_value(v)));
            }
        }
        body.push("  exit".into());
    }
    if truthy(logging) {
        body.push(format!(" {LOGGING_LEVEL}"));
        if let Value::Array(hosts) = logging {
            for d in hosts {
                body.push(format!("  {}", host_words(d)?));
            }
        }
        body.push("  exit".into());
    }
    if body.is_empty() {
        return Ok(body);
    }
    let mut out = vec![SYSTEM_HIERARCHY.to_string()];
    out.extend(body);
    out.push(" exit".into());
    Ok(out)
}

/// The `system` > `dataplane` block of a file as the statement the model
/// holds (#457): `interface ens19` under `dataplane` is `dataplane interface
/// ens19`. Returns the rewritten list and [(lineno, statement, why)] for what
/// cannot be read.
///
/// THE OLD FLAT LINE IS STILL READ. Every box in service has a saved file and
/// up to twenty rollback revisions that say `dataplane interface <card>` at
/// the top, and prisma-routing.service replays the file at every boot on a
/// machine nobody is watching; the next `save` writes the block. Only the
/// prompt refuses the old spelling - where there is somebody to be told.
pub fn denest_system<N: Clone>(numbered: &[(N, String)]) -> (Numbered<N>, Bad<N>) {
    let (mut out, mut bad) = (Vec::new(), Vec::new());
    let mut depth = 0; // 0 top, 1 in system, 2 in dataplane or cpu
    let mut level = DATAPLANE_LEVEL.to_string();
    let mut routing = false;
    for (n, raw) in numbered {
        let s = strip(raw);
        if routing || s == ROUTING_HEADER {
            routing = true;
            out.push((n.clone(), raw.clone()));
            continue;
        }
        if s.is_empty() || s.starts_with('!') {
            out.push((n.clone(), raw.clone()));
            continue;
        }
        if depth == 0 {
            if s == SYSTEM_HIERARCHY {
                depth = 1;
            } else {
                out.push((n.clone(), raw.clone()));
            }
        } else if depth == 1 {
            if s == DATAPLANE_LEVEL
                || s == LOGGING_LEVEL
                || SYSTEM_SETTINGS.iter().any(|(l, _)| *l == s)
            {
                depth = 2;
                level = s.to_string();
            } else if is_exit(s) {
                depth = 0;
            } else {
                bad.push((n.clone(), s.to_string(), SYSTEM_LEVELS_SAY.to_string()));
            }
        } else if is_exit(s) {
            depth = 1;
        } else if let Some(rest) = s.strip_prefix("no ") {
            out.push((n.clone(), format!("no {level} {rest}")));
        } else {
            out.push((n.clone(), format!("{level} {s}")));
        }
    }
    (out, bad)
}

/// aaa.py's words: the hierarchy, its one level, and what another is told.
const AAA_HIERARCHY: &str = "aaa";
const RADIUS_LEVEL: &str = "radius";
const AAA_LEVELS_SAY: &str = "under 'aaa' there is 'radius'";
/// pppoe.py's hierarchy.
const PPPOE_HIERARCHY: &str = "pppoe";

/// The `aaa` > `radius` block of a file (#607) as the statements the model
/// holds: `server ...` under `radius` is `aaa radius server ...`. Returns
/// the rewritten list and [(lineno, statement, why)] for what cannot be
/// read at this depth - a level under `aaa` that is not `radius`; the
/// statements themselves are checked by aaa.stage(), the prompt's rule.
pub fn denest_aaa<N: Clone>(numbered: &[(N, String)]) -> (Numbered<N>, Bad<N>) {
    let (mut out, mut bad) = (Vec::new(), Vec::new());
    let mut depth = 0; // 0 top, 1 in aaa, 2 in radius
    let mut routing = false;
    for (n, raw) in numbered {
        let s = strip(raw);
        if routing || s == ROUTING_HEADER {
            routing = true;
            out.push((n.clone(), raw.clone()));
            continue;
        }
        if depth == 0 {
            if s == AAA_HIERARCHY {
                depth = 1;
            } else {
                out.push((n.clone(), raw.clone()));
            }
            continue;
        }
        if s.is_empty() || s.starts_with('!') {
            continue;
        }
        if depth == 1 {
            if s == RADIUS_LEVEL {
                depth = 2;
            } else if is_exit(s) {
                depth = 0;
            } else {
                bad.push((n.clone(), s.to_string(), AAA_LEVELS_SAY.to_string()));
            }
        } else if is_exit(s) {
            depth = 1;
        } else if let Some(rest) = s.strip_prefix("no ") {
            out.push((
                n.clone(),
                format!("no {AAA_HIERARCHY} {RADIUS_LEVEL} {rest}"),
            ));
        } else {
            out.push((n.clone(), format!("{AAA_HIERARCHY} {RADIUS_LEVEL} {s}")));
        }
    }
    (out, bad)
}

/// The `pppoe` block of a file (#597) as the statements the model holds:
/// `interface host-acc0` under `pppoe` is `pppoe interface host-acc0`.
/// Returns the rewritten list and [(lineno, statement, why)] for what cannot
/// be read - which is nothing at this depth: the statements themselves are
/// checked by pppoe.stage(), the prompt's rule.
pub fn denest_pppoe<N: Clone>(numbered: &[(N, String)]) -> (Numbered<N>, Bad<N>) {
    let mut out = Vec::new();
    let mut inside = false;
    let mut routing = false;
    for (n, raw) in numbered {
        let s = strip(raw);
        if routing || s == ROUTING_HEADER {
            routing = true;
            out.push((n.clone(), raw.clone()));
            continue;
        }
        if !inside {
            if s == PPPOE_HIERARCHY {
                inside = true;
            } else {
                out.push((n.clone(), raw.clone()));
            }
            continue;
        }
        if s.is_empty() || s.starts_with('!') {
            continue;
        }
        if is_exit(s) {
            inside = false;
        } else if let Some(rest) = s.strip_prefix("no ") {
            out.push((n.clone(), format!("no {PPPOE_HIERARCHY} {rest}")));
        } else {
            out.push((n.clone(), format!("{PPPOE_HIERARCHY} {s}")));
        }
    }
    (out, Vec::new())
}

// ----------------------------------------------------------- FRR blocks

/// The statements that OPEN an FRR block.
pub const FRR_BLOCK_OPENERS: [&str; 5] = [
    "router ",
    "interface ",
    "vrf ",
    "route-map ",
    "address-family ",
];
/// What ends one; each closes one level.
pub const FRR_BLOCK_CLOSERS: [&str; 5] = ["exit", "quit", "end", "exit-vrf", "exit-address-family"];
pub const BFD_BLOCK_WORD: &str = "bfd";
pub const BFD_SUBBLOCK_OPENERS: [&str; 2] = ["peer ", "profile "];
pub const STATIC_BLOCK: &str = "router static";

fn is_closer(s: &str) -> bool {
    FRR_BLOCK_CLOSERS.contains(&s)
}

fn starts_with_any(s: &str, prefixes: &[&str]) -> bool {
    prefixes.iter().any(|p| s.starts_with(p))
}

/// Is `line`, typed inside `block`, a BFD session taking a profile (#559)?
///
/// The same words open a profile at the `bfd` level and apply one inside a
/// `peer`, measured on FRR 10.7.1:
///
/// ```text
///     bfd
///      profile fast        <- a block: the profile itself
///      exit
///      peer 10.0.0.2
///       profile fast       <- a statement: this session uses it
/// ```
pub fn bfd_uses_profile(block: &str, line: &str) -> bool {
    strip(block).starts_with("peer ") && strip(line).starts_with("profile ")
}

/// Does this statement open a block? `rpki` and `bfd` take no name.
pub fn opens_frr_block(line: &str) -> bool {
    let s = strip(line);
    starts_with_any(s, &FRR_BLOCK_OPENERS)
        || s == "rpki"
        || s == BFD_BLOCK_WORD
        || starts_with_any(s, &BFD_SUBBLOCK_OPENERS)
}

/// The block path of every line of `routing`, index for index.
///
/// Entry i is the list of block headers enclosing `routing[i]`, outermost
/// first - so `[]` for a top-level statement, and for a block's own header
/// the path of its PARENT. It is `None` where the line is not a statement of
/// the configuration at all: a blank, one of FRR's `!` separators, or a
/// block's own `exit`. Index for index rather than a filtered list, because
/// the caller that writes the configuration file has to put the lines it did
/// not touch back where they were.
///
/// It exists because `routing` is a flat list of verbatim FRR statements
/// that carries no record of which block each one is in, and arrives in two
/// different shapes: read back from FRR it is INDENTED, and typed at the VTY
/// it is not - `Shell.feed` strips leading whitespace before dispatch.
/// Everything that has had to ask "which block is this line in" -
/// `route_map_findings`, `bgp_errors`, `ospf_state`, `show this` (#180) - has
/// answered it again, and by indentation alone it is answered wrongly for
/// every line typed in the current session.
///
/// Each shape is read by the evidence it actually carries:
///
/// * An INDENTED line states its level outright: it is inside whatever line
///   above it is less indented. Nothing has to be known about which
///   statements are blocks, which is what makes a `key chain` or a
///   `segment-routing` stanza this VTY does not model itself come out right.
/// * A line at column 0 is read by its statement, the way `do_config` reads
///   it: an opener starts a block, a closer leaves one, anything else belongs
///   to the block currently open.
///
/// A column-0 opener closes what FRR's own grammar says it closes:
/// `address-family` is the only one that nests, and it nests in the `router`
/// above it. `interface` and `route-map` are top-level contexts in FRR even
/// when the VTY let somebody walk into one from inside `router bgp`.
pub fn block_paths<S: AsRef<str>>(routing: &[S]) -> Vec<Option<Vec<String>>> {
    struct Frame {
        indent: usize,
        stmt: String,
        indented_children: bool,
    }
    let names = |stack: &[Frame]| stack.iter().map(|f| f.stmt.clone()).collect::<Vec<_>>();
    let mut out = Vec::with_capacity(routing.len());
    let mut stack: Vec<Frame> = Vec::new();
    for raw in routing {
        let raw = raw.as_ref();
        let stmt = strip(raw);
        let indent = indent_of(raw);
        if stmt.is_empty() {
            out.push(None);
            continue;
        }
        if stmt.starts_with('!') {
            // FRR's separator means "back to the top" only AT COLUMN 0; an
            // indented one sits inside a stanza (FRR 10.7.1).
            if indent == 0 {
                stack.clear();
            }
            out.push(None);
            continue;
        }
        if indent > 0 {
            // An indented CLOSER ends the block written at its own level; at
            // its own level only what is not a block.
            let closer = is_closer(stmt);
            while let Some(top) = stack.last() {
                if top.indent > indent
                    || (top.indent == indent && (!closer || !opens_frr_block(&top.stmt)))
                {
                    stack.pop();
                } else {
                    break;
                }
            }
            if let Some(top) = stack.last_mut() {
                top.indented_children = true;
            }
        } else {
            // A block whose statements arrived INDENTED is over at column 0;
            // one entered at this VTY stays open until its own `exit`. The
            // second loop takes back a line pushed as a POSSIBLE header.
            while stack
                .last()
                .is_some_and(|t| t.indent > 0 || t.indented_children)
            {
                stack.pop();
            }
            while stack.last().is_some_and(|t| !opens_frr_block(&t.stmt)) {
                stack.pop();
            }
        }
        if is_closer(stmt) {
            stack.pop();
            out.push(None);
            continue;
        }
        if indent == 0 && bfd_uses_profile(stack.last().map_or("", |t| t.stmt.as_str()), stmt) {
            // `profile <name>` INSIDE a session is a statement (#559).
            out.push(Some(names(&stack)));
            continue;
        }
        if indent == 0 && opens_frr_block(stmt) {
            if stmt.starts_with("address-family ") {
                while stack
                    .last()
                    .is_some_and(|t| t.stmt.starts_with("address-family "))
                {
                    stack.pop(); // a sibling family, not a parent
                }
            } else if starts_with_any(stmt, &BFD_SUBBLOCK_OPENERS) {
                // A session or a profile nests in `bfd` (#559), and a second
                // one is its sibling.
                while stack
                    .last()
                    .is_some_and(|t| starts_with_any(&t.stmt, &BFD_SUBBLOCK_OPENERS))
                {
                    stack.pop();
                }
            } else {
                stack.clear();
            }
        }
        out.push(Some(names(&stack)));
        stack.push(Frame {
            indent,
            stmt: stmt.to_string(),
            indented_children: false,
        });
    }
    out
}

/// One past the last line `routing[at]` owns (#570): itself when it is a
/// statement, and when it opens a block, its body and the closer that ends
/// it.
///
/// `no <header>` used to delete the header line alone. Measured on
/// 10.40.200.166 (0.150.8): `no bfd` left ` peer 10.40.200.1 interface
/// enp6s18` and its ` exit` at the top of the routing half, vtysh refused
/// the file (`% Unknown command:  peer ...`), and `commit check` failed with
/// frr-reload's diff of a file it had read as empty. `no peer X` inside
/// `bfd` left the session's own lines behind the same way; with a `profile`
/// in them, the orphan was read as a NEW profile block and passed.
///
/// The body is read by block_paths, in both shapes it handles: the lines
/// whose path runs through this header. The closer is the first FRR block
/// closer after them - this block's own `exit`, never the enclosing one's,
/// which comes after a closer of this block's.
///
/// `at` indexes as Python's list does, negative from the end; IndexError
/// past either end.
pub fn statement_extent(routing: &[String], at: i64) -> PyResult<i64> {
    let len = routing.len() as i64;
    let idx = |j: i64| -> PyResult<usize> {
        let k = if j < 0 { j + len } else { j };
        if k < 0 || k >= len {
            return Err(PyErrKind::Index("list index out of range".into()));
        }
        Ok(k as usize)
    };
    let paths = block_paths(routing);
    let a = idx(at)?;
    let header = strip(&routing[a]);
    let Some(own) = paths[a].as_ref().filter(|_| opens_frr_block(header)) else {
        return Ok(at + 1);
    };
    let depth = own.len();
    let (mut end, mut nested) = (at + 1, 0);
    let mut j = at + 1;
    while j < len {
        let k = idx(j)?;
        let s = strip(&routing[k]);
        match &paths[k] {
            None => {
                if is_closer(s) {
                    if nested == 0 {
                        return Ok(j + 1); // this block's own closer
                    }
                    nested -= 1; // a sub-block's - a profile in `bfd`
                }
                j += 1; // a `!` inside the block
            }
            Some(p) if p.len() > depth && p[depth] == header => {
                if opens_frr_block(s) && !bfd_uses_profile(&p[p.len() - 1], s) {
                    nested += 1;
                }
                end = j + 1;
                j += 1;
            }
            Some(_) => break,
        }
    }
    Ok(end)
}

/// The block path `routing` holds `stmt` in, outermost first.
///
/// `as_hierarchy` needs it and cannot derive it: a refusal is handed a
/// STRIPPED statement, because `routing_added` deduplicates the candidate
/// into bare words and `unreachable_next_hops` returns the same shape. The
/// position the statement was typed in is left behind there, and position is
/// the whole question for a static route.
///
/// The FIRST occurrence answers, and a configuration holding the same route
/// in the global table and in a VRF is therefore named by the global one. It
/// is the safe way round: the two are different routes, the operator is
/// looking at a prefix that really is in `router static`, and the alternative
/// is a message naming a VRF for a route that is also outside it.
pub fn block_of(routing: &[String], stmt: &str) -> Vec<String> {
    let want = strip(stmt);
    for (path, line) in block_paths(routing).into_iter().zip(routing) {
        if let Some(p) = path {
            if strip(line) == want {
                return p;
            }
        }
    }
    Vec::new()
}

fn is_route_words(w: &[&str]) -> bool {
    w.len() >= 2 && (w[0] == "ip" || w[0] == "ipv6") && w[1] == "route"
}

/// A canonical FRR statement, named in the words the VTY takes for it.
///
/// A refusal has to name something the operator can find. Typed inside
/// `router static`, a route is translated to FRR's `ip route ...` before any
/// check runs, so every refusal about one used to name a statement that
/// appears nowhere in what the operator typed and nowhere in `show
/// configuration` either - which now prints the block. Searching for `ip
/// route` after reading the error found nothing.
///
/// `ctx` is where the statement sits, as `block_paths` reports it, and it is
/// a parameter because `router static` is the GLOBAL table and a route is
/// only in it when nothing encloses it. MEASURED at FRR 10.7.1: a route typed
/// into `vrf red` is read back INSIDE that block, indented, still spelled `ip
/// route 10.9.0.0/16 10.0.0.9` - so `router static / route ...` names a table
/// the route is not in. An operator sent there finds nothing, and typing the
/// route where the message said it was puts it in the global table (#251).
pub fn as_hierarchy<S: AsRef<str>>(stmt: &str, ctx: &[S]) -> PyResult<String> {
    let s = strip(stmt);
    if is_route_words(&split_ws(s)) {
        // `router static` in the path IS the global table.
        let mut path: Vec<&str> = ctx
            .iter()
            .map(|c| strip(c.as_ref()))
            .filter(|c| *c != STATIC_BLOCK)
            .collect();
        if !path.is_empty() {
            path.push(s);
            return Ok(path.join(" / "));
        }
        return Ok(format!("{STATIC_BLOCK} / {}", static_route_words(s, None)?));
    }
    Ok(s.to_string())
}

/// A static route as FRR writes one - the statement, not the position.
///
/// Whether it is a TOP-LEVEL one is a separate question and belongs to
/// `block_paths`: FRR puts a VRF's static routes inside its `vrf red`
/// block, and hoisting one of those into a `router static` block would move
/// the route to another table. That used to be decided here by reading column
/// 0, which is right for a configuration read back from FRR and wrong for
/// every line typed at this VTY, where a route typed inside `vrf red` sits at
/// column 0 like everything else.
pub fn is_static_route(line: &str) -> bool {
    !line.is_empty() && is_route_words(&split_ws(line))
}

pub const STATIC_DROP_HOPS: [&str; 3] = ["blackhole", "Null0", "reject"];
pub const STATIC_BFD_WORDS: [&str; 3] = ["multi-hop", "source", "profile"];

/// A static route's parse: (frr_line, description, refusal).
pub type StaticRoute = (Option<String>, Option<String>, Option<Why>);

fn refused(verdict: impl Into<String>, prose: impl Into<String>) -> StaticRoute {
    (None, None, why(verdict, prose))
}

/// A statement typed inside `router static`, as (frr_line, description,
/// refusal). Exactly one of frr_line and refusal is None.
///
/// ONE PARSER FOR BOTH DOORS (#436): the prompt calls it from
/// `hierarchy_rewrite` and the file from `ungroup_static`, so a route the
/// prompt refuses is a route a saved file cannot carry either.
///
/// Two spellings. The one an operator types:
///
/// ```text
///     <prefix> next-hop <hop> [distance <1-255>] [tag <1-4294967295>]
///              [description <text>]
/// ```
///
/// and nothing else. The spelling before it, `route <prefix> <hop>`, is
/// REFUSED at both doors, by the maintainer's decision of 2026-09-24 not to
/// carry it (#436). A box whose saved file still has it refuses that file at
/// boot, and the upgrade page of the wiki says so before anybody upgrades.
///
/// distance and tag in either order; description last, because it takes
/// the rest of the line. Words between the hop and the first of those -
/// an interface after an address, `onlink` - are FRR's, handed over as
/// typed, and FRR's grammar checks them where they are typed (#431).
/// MEASURED on FRR 10.7.1: `ip route P NH tag T D` is the spelling FRR reads
/// back, whatever order it was given in, so that is the one produced here.
///
/// The refusal is (verdict, prose): the operator's words go in the prose,
/// for the width #363 gives.
pub fn static_route<S: AsRef<str>>(words: &[S]) -> StaticRoute {
    let words: Vec<&str> = words.iter().map(AsRef::as_ref).collect();
    if words.is_empty() {
        return refused(
            "an empty static route",
            "type '<prefix> next-hop <next-hop>'",
        );
    }
    if words[0] == "route" {
        return refused(
            "'route' is not a statement here any more",
            "a static route is '<prefix> next-hop <next-hop>', as in '192.168.0.0/24 next-hop \
             172.16.0.1'",
        );
    }
    let prefix = words[0];
    let net = match ip_network(prefix, false) {
        Ok(n) if prefix.contains('/') => n,
        _ => {
            return refused(
                "a static route starts with its prefix",
                format!(
                    "'{prefix}' is not one; type '<prefix> next-hop <next-hop>', as in \
                     '192.168.0.0/24 next-hop 172.16.0.1'"
                ),
            )
        }
    };
    if words.len() < 3 || words[1] != "next-hop" {
        return refused(
            "a static route needs 'next-hop <next-hop>'",
            format!(
                "after '{prefix}': an address, an interface, or {}",
                STATIC_DROP_HOPS.join(", ")
            ),
        );
    }
    let hop = words[2];
    if !STATIC_DROP_HOPS.contains(&hop) && hop.contains(['.', ':']) {
        let Ok(addr) = ip_address_text(hop) else {
            return refused(
                "the next hop is not an address",
                format!(
                    "'{hop}' is not one, nor an interface or {}",
                    STATIC_DROP_HOPS.join(", ")
                ),
            );
        };
        if addr.version() != net.version() {
            return refused(
                "the next hop is not in the prefix's family",
                format!(
                    "'{hop}' is IPv{} and '{prefix}' is IPv{}",
                    addr.version(),
                    net.version()
                ),
            );
        }
    }
    let mut extra: Vec<&str> = Vec::new();
    let (mut distance, mut tag): (Option<String>, Option<String>) = (None, None);
    let mut description: Option<String> = None;
    let mut bfd: Option<Vec<&str>> = None;
    let mut i = 3;
    while i < words.len() {
        let w = words[i];
        if w == "bfd" {
            // The route withdrawn while its BFD session is down (#559).
            if bfd.is_some() {
                return refused("bfd: given twice", "a route has one BFD session");
            }
            let mut b = vec!["bfd"];
            let mut seen: Vec<&str> = Vec::new();
            i += 1;
            while i < words.len()
                && STATIC_BFD_WORDS.contains(&words[i])
                && !seen.contains(&words[i])
            {
                let opt = words[i];
                seen.push(opt);
                if opt == "multi-hop" {
                    b.push(opt);
                    i += 1;
                    continue;
                }
                if i + 1 >= words.len() {
                    return refused(
                        format!("bfd {opt}: no value after it"),
                        "source takes an address, profile a profile's name",
                    );
                }
                let value = words[i + 1];
                if opt == "source" {
                    let Ok(src) = ip_address_text(value) else {
                        return refused(
                            "bfd source: not an address",
                            format!("'{value}' is not one"),
                        );
                    };
                    if src.version() != net.version() {
                        return refused(
                            "bfd source: not in the prefix's family",
                            format!(
                                "'{value}' is IPv{} and '{prefix}' is IPv{}",
                                src.version(),
                                net.version()
                            ),
                        );
                    }
                }
                b.push(opt);
                b.push(value);
                i += 2;
            }
            bfd = Some(b);
            continue;
        }
        if w == "description" {
            let text = words[i + 1..].join(" ");
            if text.is_empty() {
                return refused(
                    "description: no text after it",
                    "it takes the rest of the line",
                );
            }
            if let Some(r) = text_error_known("static route description", &text, true) {
                return (None, None, Some(r));
            }
            description = Some(text);
            break;
        }
        if w == "distance" || w == "tag" {
            if i + 1 >= words.len() {
                return refused(
                    format!("{w}: no value after it"),
                    "distance is 1-255, tag 1-4294967295",
                );
            }
            let value = words[i + 1];
            let top: u64 = if w == "distance" { 255 } else { 4294967295 };
            if !(is_number(value) && digits_in(value, 1, top)) {
                return refused(
                    format!("{w}: expected 1-{top}"),
                    format!("'{value}' is not in that range"),
                );
            }
            let slot = if w == "distance" {
                &mut distance
            } else {
                &mut tag
            };
            if slot.is_some() {
                return refused(format!("{w}: given twice"), "a route has one of each");
            }
            let t = value.trim_start_matches('0');
            *slot = Some(if t.is_empty() {
                "0".into()
            } else {
                t.to_string()
            });
            i += 2;
            continue;
        }
        if bfd.is_some() && distance.is_none() && tag.is_none() {
            return refused(
                "a static route: a word bfd does not take",
                format!(
                    "'{w}' is not one; after 'bfd' come 'multi-hop', 'source <address>' and \
                     'profile <name>'"
                ),
            );
        }
        if distance.is_some() || tag.is_some() {
            return refused(
                "a static route: words after distance or tag",
                format!(
                    "'{w}' comes after them; FRR's own words go straight after the next hop, and \
                     'description' last"
                ),
            );
        }
        extra.push(w);
        i += 1;
    }
    let family = if net.v6 { "ipv6" } else { "ip" };
    let mut line = format!("{family} route {prefix} {hop}");
    if !extra.is_empty() {
        line += &format!(" {}", extra.join(" "));
    }
    if let Some(t) = tag {
        line += &format!(" tag {t}");
    }
    if let Some(d) = distance {
        line += &format!(" {d}");
    }
    if let Some(b) = bfd {
        line += &format!(" {}", b.join(" "));
    }
    (Some(line), description, None)
}

/// Whether `w[i]` is a bare number FRR wrote as a distance: not the value of
/// a `table`, a `label` or a `color`.
fn is_distance(w: &[&str], i: usize) -> bool {
    is_number(w[i]) && !matches!(w[i - 1], "table" | "label" | "color")
}

/// A static route's identity: its FRR line without the tag and distance.
///
/// A route IS its prefix and next hop (and whatever else FRR keys it on - an
/// interface, a table). Its tag and distance are attributes: typing the
/// same pair again with a different tag changes that route, and `no <prefix>
/// next-hop <hop>` removes it whatever it carries (#436). A distance is the
/// bare number in FRR's spelling, so it is told apart from a `table <n>` or
/// a `label <n>` by the word in front of it.
pub fn static_route_key(line: &str) -> String {
    let all = split_ws(line);
    let (w, _) = _bfd_tail(&all);
    let mut keep: Vec<&str> = w.iter().take(4).copied().collect();
    let mut i = 4;
    while i < w.len() {
        if w[i] == "tag" && i + 1 < w.len() {
            i += 2;
            continue;
        }
        if is_distance(w, i) {
            i += 1;
            continue;
        }
        keep.push(w[i]);
        i += 1;
    }
    keep.join(" ")
}

/// An FRR static route, in the words `router static` takes (#436).
///
/// The inverse of static_route(): FRR's `ip route P NH [..] tag T D` becomes
/// `P next-hop NH [..] distance D tag T`, with the description this box
/// keeps for it on the end. What FRR carries that this spelling has no word
/// for stays where FRR put it, after the next hop, so it survives the trip.
///
/// IndexError, as Python's, for a line of fewer than four words.
pub fn static_route_words(line: &str, description: Option<&str>) -> PyResult<String> {
    let all = split_ws(line);
    let (w, bfd) = _bfd_tail(&all);
    let (mut extra, mut distance, mut tag) = (Vec::new(), None, None);
    let mut i = 4;
    while i < w.len() {
        if w[i] == "tag" && i + 1 < w.len() {
            tag = Some(w[i + 1]);
            i += 2;
            continue;
        }
        if is_distance(w, i) {
            distance = Some(w[i]);
            i += 1;
            continue;
        }
        extra.push(w[i]);
        i += 1;
    }
    if w.len() < 4 {
        return Err(PyErrKind::Index("list index out of range".into()));
    }
    let mut out = format!("{} next-hop {}", w[2], w[3]);
    if !extra.is_empty() {
        out += &format!(" {}", extra.join(" "));
    }
    if let Some(d) = distance {
        out += &format!(" distance {d}");
    }
    if let Some(t) = tag {
        out += &format!(" tag {t}");
    }
    if !bfd.is_empty() {
        out += &format!(" {}", bfd.join(" "));
    }
    if let Some(d) = description.filter(|d| !d.is_empty()) {
        out += &format!(" description {d}");
    }
    Ok(out)
}

/// An FRR static route's words split at its `bfd` (#559): (the route, the
/// BFD words). FRR writes them last, after the distance, so everything from
/// `bfd` on is the session's - and none of it is the route's identity: the
/// same prefix and next hop with BFD added is the same route, watched.
#[allow(non_snake_case)]
pub fn _bfd_tail<'a, 'b>(w: &'a [&'b str]) -> (&'a [&'b str], &'a [&'b str]) {
    match w.iter().skip(4).position(|x| *x == "bfd") {
        Some(p) => w.split_at(p + 4),
        None => (w, &[]),
    }
}

/// A static route's description, as `descriptions.get(key)` gives it: the
/// text when it is truthy.
fn description_of(descriptions: Option<&Map<String, Value>>, key: &str) -> Option<String> {
    descriptions
        .and_then(|d| d.get(key))
        .filter(|v| truthy(v))
        .map(str_value)
}

/// FRR's flat `ip route` lines, shown as the block this VTY takes.
///
/// Emitted where the FIRST static route was, so a configuration read back
/// from FRR and written out again keeps its order. FRR groups them anyway;
/// this does not depend on that.
pub fn group_static(
    routing: &[String],
    descriptions: Option<&Map<String, Value>>,
) -> PyResult<Vec<String>> {
    let paths = block_paths(routing);
    let top: Vec<bool> = paths
        .iter()
        .zip(routing)
        .map(|(p, l)| p.as_ref().is_some_and(|p| p.is_empty()) && is_static_route(l))
        .collect();
    let statics: Vec<&String> = routing
        .iter()
        .zip(&top)
        .filter(|(_, t)| **t)
        .map(|(l, _)| l)
        .collect();
    if statics.is_empty() {
        return Ok(routing.to_vec());
    }
    let (mut out, mut emitted) = (Vec::new(), false);
    for (line, t) in routing.iter().zip(&top) {
        if !t {
            out.push(line.clone());
            continue;
        }
        if emitted {
            continue; // already inside the block above
        }
        out.push(STATIC_BLOCK.to_string());
        for s in &statics {
            let d = description_of(descriptions, &static_route_key(s));
            out.push(format!(" {}", static_route_words(s, d.as_deref())?));
        }
        out.push(" exit".into());
        emitted = true;
    }
    Ok(out)
}

/// What the block at path `ctx` holds, in the words it was entered in.
///
/// Lines of blocks NESTED below `ctx` come too, indented one space per level:
/// an operator standing in `router bgp 65001` is asking what that router
/// holds, and its address-families are part of the answer.
///
/// `group_static` first, because `router static` is a block FRR does not have
/// \- its statements are top-level `ip route` lines - and an operator being
/// shown the hierarchy they are editing must be shown it in its own words.
/// That transform is the one the configuration file already goes through, so
/// what `show this` says a block holds is what a commit will write.
pub fn frr_block_lines<S: AsRef<str>>(
    routing: &[String],
    ctx: &[S],
    descriptions: Option<&Map<String, Value>>,
) -> PyResult<Vec<String>> {
    let want: Vec<&str> = ctx.iter().map(|c| strip(c.as_ref())).collect();
    let grouped = group_static(routing, descriptions)?;
    let mut out = Vec::new();
    for (path, line) in block_paths(&grouped).into_iter().zip(&grouped) {
        if let Some(p) = path {
            if p.len() >= want.len() && p[..want.len()] == want[..] {
                out.push(format!(
                    "{}{}",
                    " ".repeat(p.len() - want.len() + 1),
                    strip(line)
                ));
            }
        }
    }
    Ok(out)
}

// ---------------------------------------------------------- prefix-lists

/// One prefix-list entry: (seq, action, prefix, ge, le).
pub type ListEntry = (i64, String, String, Option<i64>, Option<i64>);
/// An inclusive range of IPv4 addresses, as integers.
pub type Span = (i64, i64);

/// The entries of `family prefix-list name` in the order FRR walks them:
/// [(seq, action, prefix, ge, le)], ge and le None when not stated. None
/// when the list has no entry at all (#589).
///
/// An entry typed with no `seq` is numbered as FRR numbers it - the highest
/// so far, rounded down to a multiple of 5, plus 5 - and a seq typed twice is
/// the later line, which is what FRR keeps. `any` is 0.0.0.0/0 with `le 32`,
/// FRR's own meaning.
pub fn prefix_list_entries(
    routing: &[String],
    name: &str,
    family: &str,
) -> PyResult<Option<Vec<ListEntry>>> {
    let mut entries: BTreeMap<i64, ListEntry> = BTreeMap::new();
    let mut top = 0i64;
    for raw in routing {
        let w = split_ws(raw);
        if w.len() < 5 || w[0] != family || w[1] != "prefix-list" || w[2] != name {
            continue;
        }
        let mut rest = &w[3..];
        let seq;
        if rest[0] == "seq" && rest.len() > 1 && is_number(rest[1]) {
            seq = digits(rest[1])?;
            rest = &rest[2..];
        } else if rest[0] == "permit" || rest[0] == "deny" {
            seq = top.div_euclid(5) * 5 + 5;
        } else {
            continue;
        }
        if rest.len() < 2 || !(rest[0] == "permit" || rest[0] == "deny") {
            continue;
        }
        top = top.max(seq);
        let (action, mut pfx, tail) = (rest[0], rest[1].to_string(), &rest[2..]);
        let (mut ge, mut le) = (None, None);
        if pfx == "any" {
            pfx = if family == "ip" { "0.0.0.0/0" } else { "::/0" }.to_string();
            le = Some(if family == "ip" { 32 } else { 128 });
        }
        if ip_network(&pfx, false).is_err() {
            // FRR's to refuse; nothing an address set can be read from.
            continue;
        }
        for k in ["ge", "le"] {
            if let Some(at) = tail.iter().position(|x| *x == k) {
                if at + 1 < tail.len() && is_number(tail[at + 1]) {
                    let n = digits(tail[at + 1])?;
                    if k == "ge" {
                        ge = Some(n);
                    } else {
                        le = Some(n);
                    }
                }
            }
        }
        entries.insert(seq, (seq, action.to_string(), pfx, ge, le));
    }
    if entries.is_empty() {
        return Ok(None);
    }
    Ok(Some(entries.into_values().collect()))
}

/// Does this entry match an ADDRESS (#589)? A CGNAT pool reads a list as a
/// set of addresses, and FRR's rule - a route matches when its length is in
/// the entry's window - asks about routes, under which `permit
/// 45.237.115.128/28` matches no single address at all and the issue's own
/// example would describe an empty pool. So: an entry with neither ge nor le
/// covers every address in its prefix; with either, an address is a /32 and
/// the entry covers its prefix when 32 is in the window (`ge` alone runs to
/// 32, FRR's rule). Decided with the operator on 2026-10-05. The list keeps
/// FRR's route rule wherever BGP or a route-map uses it: only this reader
/// reads it as addresses.
pub fn prefix_entry_covers_addresses(
    prefix: &str,
    ge: Option<i64>,
    le: Option<i64>,
) -> PyResult<bool> {
    if ge.is_none() && le.is_none() {
        return Ok(true);
    }
    let length = ip_network(prefix, false)?.prefixlen as i64;
    let lo = ge.unwrap_or(length);
    let hi = le.unwrap_or(32);
    Ok(lo <= 32 && 32 <= hi)
}

/// [lo, hi] less the sorted disjoint spans `taken`, as spans.
#[allow(non_snake_case)]
pub fn _span_minus(lo: i64, hi: i64, taken: &[Span]) -> Vec<Span> {
    let (mut lo, mut out) = (lo, Vec::new());
    for &(a, b) in taken {
        if b < lo || a > hi {
            continue;
        }
        if a > lo {
            out.push((lo, a - 1));
        }
        lo = b + 1;
        if lo > hi {
            return out;
        }
    }
    out.push((lo, hi));
    out
}

/// The sorted, merged union of spans: adjacent ones are one.
#[allow(non_snake_case)]
pub fn _span_union(spans: &[Span]) -> Vec<Span> {
    let mut sorted = spans.to_vec();
    sorted.sort();
    let mut out: Vec<Span> = Vec::new();
    for (a, b) in sorted {
        match out.last_mut() {
            Some(last) if a <= last.1 + 1 => last.1 = last.1.max(b),
            _ => out.push((a, b)),
        }
    }
    out
}

/// The spans as CIDR prefixes, in address order, each span in the fewest -
/// the decomposition format_bpa_range_as_prefixes() in bpa_cli.c gives a
/// merged range back in, so what the VTY sends is what `show bpa config`
/// reads back, line for line (#589).
pub fn spans_as_prefixes(spans: &[Span]) -> PyResult<Vec<String>> {
    let mut out = Vec::new();
    for (a, b) in _span_union(spans) {
        for n in pyval::summarize_v4(a as i128, b as i128)? {
            out.push(n.to_string());
        }
    }
    Ok(out)
}

/// What prefix_list_spans() finds: (permitted, denied, covering, inert),
/// inert as the indexes of those entries.
pub type ListSpans = (Vec<Span>, Vec<Span>, Vec<Span>, Vec<usize>);

/// (permitted, denied, covering, inert): the addresses whose FIRST matching
/// entry permits and denies, as merged spans; every address some permit
/// covers, matched first or not; and the entries that can match no address
/// (#589). First match wins, in seq order, as in a routing prefix-list; an
/// address no entry matches is in neither.
///
/// An entry is (action, prefix, ge, le); inert entries come back as their
/// indexes, for the caller to hand back as it holds them.
pub fn prefix_list_spans(
    entries: &[(String, String, Option<i64>, Option<i64>)],
) -> PyResult<ListSpans> {
    let (mut taken, mut permit, mut deny, mut covering, mut inert) =
        (Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new());
    for (i, (action, pfx, ge, le)) in entries.iter().enumerate() {
        if !prefix_entry_covers_addresses(pfx, *ge, *le)? {
            inert.push(i);
            continue;
        }
        let net = ipv4_network(pfx, false)?;
        let (lo, hi) = (net.addr as i64, net.broadcast() as i64);
        let fresh = _span_minus(lo, hi, &taken);
        if action == "permit" {
            permit.extend(fresh.iter().copied());
            covering.push((lo, hi));
        } else {
            deny.extend(fresh.iter().copied());
        }
        taken.extend(fresh);
        taken = _span_union(&taken);
    }
    Ok((
        _span_union(&permit),
        _span_union(&deny),
        _span_union(&covering),
        inert,
    ))
}

/// `ip L 10`: the family, the list and the seq that name one prefix-list
/// entry, or None for a line that is not a numbered entry (#589). The key a
/// description is kept under, since FRR keeps none on an entry.
pub fn list_entry_key(line: &str) -> Option<String> {
    let w = split_ws(line);
    if w.len() >= 6
        && (w[0] == "ip" || w[0] == "ipv6")
        && w[1] == "prefix-list"
        && w[3] == "seq"
        && is_number(w[4])
        && (w[5] == "permit" || w[5] == "deny")
    {
        return Some(format!("{} {} {}", w[0], w[2], w[4]));
    }
    None
}

/// (the entry as FRR takes it, its description or None, why or None) for a
/// prefix-list entry carrying `description "<text>"` after its prefix
/// (#589). FRR 10.7 has `ip prefix-list L description` for a whole list and
/// nothing for an entry, so the text comes off here and is kept by this box;
/// a list's own description - `ip prefix-list L description x` - is FRR's
/// and is left alone. The quotes are the operator's way of keeping spaces;
/// they are not part of the text.
pub fn split_list_description(line: &str) -> (String, Option<String>, Option<Why>) {
    let w = split_ws(line);
    let at = w
        .iter()
        .skip(4)
        .position(|x| *x == "description")
        .map(|p| p + 4);
    let Some(at) =
        at.filter(|_| w.len() >= 5 && (w[0] == "ip" || w[0] == "ipv6") && w[1] == "prefix-list")
    else {
        return (line.to_string(), None, None);
    };
    if !w[3..at].iter().any(|x| *x == "permit" || *x == "deny") {
        return (line.to_string(), None, None);
    }
    let mut text = w[at + 1..].join(" ");
    let chars: Vec<char> = text.chars().collect();
    if chars.len() >= 2 && chars[0] == '"' && chars[chars.len() - 1] == '"' {
        text = chars[1..chars.len() - 1].iter().collect();
    }
    let entry = w[..at].join(" ");
    if text.is_empty() {
        return (
            entry,
            None,
            why(
                "prefix-list description: no text",
                "e.g. description \"management range\"",
            ),
        );
    }
    if let Some(r) = text_error_known("prefix-list description", &text, true) {
        return (entry, None, Some(r));
    }
    if list_entry_key(&entry).is_none() {
        return (
            entry,
            None,
            why(
                "prefix-list description: the entry has no seq",
                "a description is kept by the entry's seq; type it as 'ip prefix-list <name> seq \
                 <n> ...'",
            ),
        );
    }
    (entry, Some(text), None)
}

/// The routing lines with each numbered prefix-list entry's description
/// put back on it (#589), as `show configuration` and a saved file read.
pub fn with_list_descriptions(
    routing: &[String],
    descriptions: &Map<String, Value>,
) -> Vec<String> {
    routing
        .iter()
        .map(|line| {
            let key = list_entry_key(line).unwrap_or_default();
            match descriptions.get(&key).filter(|t| truthy(t)) {
                Some(t) => format!("{line} description \"{}\"", str_value(t)),
                None => line.clone(),
            }
        })
        .collect()
}

/// The routing lines with every entry of `family prefix-list name` that was
/// typed with no seq given the seq FRR would give it (#589): an entry is
/// moved by its number, so before `insert` or `resequence` every entry has
/// to have one written down.
pub fn number_list_entries(routing: &[String], name: &str, family: &str) -> PyResult<Vec<String>> {
    let (mut out, mut top) = (Vec::new(), 0i64);
    for line in routing {
        let w = split_ws(line);
        let mut line = line.clone();
        if w.len() > 4 && w[0] == family && w[1] == "prefix-list" && w[2] == name {
            if w[3] == "seq" && is_number(w[4]) {
                top = top.max(digits(w[4])?);
            } else if w[3] == "permit" || w[3] == "deny" {
                top = top.div_euclid(5) * 5 + 5;
                let seq = top.to_string();
                let mut words: Vec<&str> = w[..3].to_vec();
                words.push("seq");
                words.push(&seq);
                words.extend(&w[3..]);
                line = words.join(" ");
            }
        }
        out.push(line);
    }
    Ok(out)
}

/// {old seq: new seq} that moves entry `n` just `where` ("before" or
/// "after") entry `m` of a list numbered `seqs`, Junos's `insert` (#589);
/// or a string saying why it cannot. Only `n` moves when there is a free
/// number between its new neighbours; when there is none the whole list is
/// renumbered by 10 in its new order, which is the one way to make room
/// without moving any other entry relative to the rest.
pub fn list_moves(seqs: &[i64], n: i64, r#where: &str, m: i64) -> Result<Vec<(i64, i64)>, String> {
    if !seqs.contains(&n) {
        return Err(format!("there is no entry seq {n}"));
    }
    if !seqs.contains(&m) {
        return Err(format!("there is no entry seq {m}"));
    }
    if n == m {
        return Err("an entry cannot move relative to itself".into());
    }
    let mut rest: Vec<i64> = seqs.iter().copied().filter(|s| *s != n).collect();
    rest.sort();
    let at = rest.iter().position(|s| *s == m).unwrap_or(0) + usize::from(r#where == "after");
    let lo = if at > 0 { rest[at - 1] } else { 0 };
    let Some(&hi) = rest.get(at) else {
        return Ok(vec![(n, lo.div_euclid(5) * 5 + 5)]);
    };
    if hi - lo >= 2 {
        return Ok(vec![(n, (lo + hi).div_euclid(2))]);
    }
    let mut order = rest[..at].to_vec();
    order.push(n);
    order.extend(&rest[at..]);
    Ok(order
        .into_iter()
        .enumerate()
        .map(|(i, old)| (old, 10 * (i as i64 + 1)))
        .collect())
}

/// (routing, descriptions) with the entries of one prefix-list renumbered by
/// `mapping`, {old seq: new seq}, every entry at once so no two collide on
/// the way; each description moves with its entry (#589).
///
/// `mapping`'s new seqs are text already, as `str()` writes them.
pub fn renumber_list(
    routing: &[String],
    descriptions: &Map<String, Value>,
    name: &str,
    mapping: &BTreeMap<i64, String>,
    family: &str,
) -> PyResult<(Vec<String>, Map<String, Value>)> {
    let mut out = Vec::new();
    for line in routing {
        let w = split_ws(line);
        if w.len() > 4
            && w[0] == family
            && w[1] == "prefix-list"
            && w[2] == name
            && w[3] == "seq"
            && is_number(w[4])
        {
            if let Some(new) = mapping.get(&digits(w[4])?) {
                let mut words: Vec<&str> = w[..4].to_vec();
                words.push(new);
                words.extend(&w[5..]);
                out.push(words.join(" "));
                continue;
            }
        }
        out.push(line.clone());
    }
    let mut descs = Map::new();
    let head = format!("{family} {name} ");
    for (key, text) in descriptions {
        let seq: String = key.chars().skip(head.chars().count()).collect();
        let mut key = key.clone();
        if key.starts_with(&head) && is_number(&seq) {
            if let Some(new) = mapping.get(&digits(&seq)?) {
                key = format!("{head}{new}");
            }
        }
        descs.insert(key, text.clone());
    }
    Ok((out, descs))
}

/// One entry as it is typed, for a refusal to name (#589).
pub fn prefix_entry_text(
    seq: &Value,
    action: &Value,
    pfx: &Value,
    ge: &Value,
    le: &Value,
) -> String {
    let mut s = format!(
        "seq {} {} {}",
        str_value(seq),
        str_value(action),
        str_value(pfx)
    );
    if !ge.is_null() {
        s += &format!(" ge {}", str_value(ge));
    }
    if !le.is_null() {
        s += &format!(" le {}", str_value(le));
    }
    s
}

// ------------------------------------------------------- value refusals

/// None if `value` is a MAC an interface can answer to, else why not.
///
/// Rows, like `prefix_error`, and joined by `mac_why` for the file.
///
/// THREE RULES, and none of them is pedantry:
///
///   * six octets of hexadecimal. The whole check until #414 was that the
///     word had six colon-separated parts, so `zz:zz:zz:zz:zz:zz` and
///     `1:2:3:4:5:6789` were staged, saved and handed to the dataplane, which
///     answers a bare retval - which is why `linux-name` is already refused in
///     this parser rather than at commit.
///   * not `ff:ff:ff:ff:ff:ff`. An interface that answers to the broadcast
///     address answers to every frame on the segment.
///   * the GROUP BIT clear - the low bit of the first octet. A multicast
///     source address is not a unicast interface identity, and a switch will
///     not learn it, so the box goes unreachable through a port that is up.
///
/// NOT a fourth rule: the locally-administered bit is neither required nor
/// encouraged. An operator matching a peer's filter or a licence may need a
/// globally-unique address, and refusing one would refuse a real
/// configuration. Written down so the next reader does not add it as the
/// obvious next rule.
///
/// ONE TO TWO digits per octet, not two, because VPP's own
/// `unformat_ethernet_address` takes `1:2:3:4:5:6` and this VTY refusing what
/// `vppctl` accepts is a disagreement with the box. `mac_normal` is what
/// makes that safe - see it for the diff this used to produce.
///
/// An empty `value` is Python's falsy one.
pub fn mac_error(value: &str, request: bool) -> Option<Why> {
    if value.is_empty() {
        return why("mac-address: expected an address", "");
    }
    let parts: Vec<&str> = value.split(':').collect();
    if parts.len() != 6 {
        return why(
            format!("mac-address '{value}': expected six octets"),
            "as in 02:00:00:00:00:01",
        );
    }
    for octet in &parts {
        let n = octet.chars().count();
        if !(1..=2).contains(&n) || !octet.chars().all(|c| c.is_ascii_hexdigit()) {
            return why(
                format!("mac-address '{value}': '{octet}' is not a hex octet"),
                "each octet is one or two hexadecimal digits",
            );
        }
    }
    if !request {
        // A FACT, and the shape is all that can be asked of it (#357, #419).
        return None;
    }
    let byte = |o: &str| u8::from_str_radix(o, 16).unwrap_or(0);
    if parts.iter().all(|o| byte(o) == 0xff) {
        return why(
            "mac-address ff:ff:ff:ff:ff:ff: that is the broadcast address",
            "an interface answering to it answers to every frame on the segment",
        );
    }
    if byte(parts[0]) & 1 == 1 {
        return why(
            format!("mac-address '{value}': the group bit is set"),
            "the low bit of the first octet marks a multicast address, which no switch will learn \
             as this port's",
        );
    }
    None
}

/// `verdict - prose`, or the verdict alone when there is no prose.
fn joined(verdict: &str, prose: &str) -> String {
    if prose.is_empty() {
        verdict.to_string()
    } else {
        format!("{verdict} - {prose}")
    }
}

/// `mac_error` as one sentence, for the file. See `vrrp_why`.
pub fn mac_why(verdict: &str, prose: &str) -> String {
    joined(verdict, prose)
}

/// AS_TRANS: the one AS number worth a sentence (AS_NOTABLE).
pub const AS_TRANS: (u64, &str, &str) = (
    23456,
    "AS_TRANS",
    "RFC 6793 reserves it for a 2-byte speaker to stand in with; it is not an AS to be",
);
pub const ASN_MIN: u64 = 1;
pub const ASN_MAX: u64 = 4294967295;

/// None if `value` is an AS number, else why not, in rows.
///
/// REFUSED is everything that is not a number and everything outside
/// 1-4294967295: neither is an AS under any reading, and until #415 nothing
/// in this VTY asked. `router bgp 0`, `router bgp 4294967296` and
/// `router bgp banana` were all staged, and FRR refused them at commit - one
/// step after the operator had built a candidate that probably changes
/// something else too. That is the argument #351, #360 and #361 already won
/// for the pool: a bound enforced only by the thing downstream is a bound the
/// operator meets one commit late.
///
/// SAID is AS_TRANS, through `asn_note`, because refusing it would refuse a
/// lab somebody built deliberately.
///
/// `internal`, `external` and `auto` are not handled here: they are real FRR
/// spellings of `remote-as` and the caller keeps them, because this function
/// answers about a NUMBER and those are not one.
pub fn asn_error(what: &str, value: &str) -> Option<Why> {
    if value.is_empty() {
        return why(format!("{what}: expected an AS number"), "");
    }
    if !is_number(value) {
        return why(
            format!("{what} '{value}': expected an AS number"),
            format!("an AS number is {ASN_MIN} to {ASN_MAX}"),
        );
    }
    if !digits_in(value, ASN_MIN, ASN_MAX) {
        return why(
            format!("{what} {value}: out of range"),
            format!("an AS number is {ASN_MIN} to {ASN_MAX}"),
        );
    }
    None
}

/// `asn_error` as one sentence, for the file. See `vrrp_why`.
pub fn asn_why(verdict: &str, prose: &str) -> String {
    joined(verdict, prose)
}

/// A MAC as the dataplane writes it: two lowercase digits per octet.
///
/// MEASURED, not tidiness. `sw_interface_dump` gives `01:02:03:04:05:06` and
/// the VTY stored whatever was typed, so `mac-address 1:2:3:4:5:6` left the
/// candidate and the running configuration permanently unequal: `delta_to`
/// reported `mac_set` on every commit, the box re-applied the MAC forever and
/// `show configuration compare` was never clean. Normalising here is what
/// makes accepting the short spelling safe.
pub fn mac_normal(value: &str) -> PyResult<String> {
    let mut out = Vec::new();
    for o in value.split(':') {
        out.push(format!("{:02x}", int_text_base16(o)?));
    }
    Ok(out.join(":"))
}

/// What is worth saying about an AS number that is legal, or None.
///
/// A FINDING and never a refusal - see AS_NOTABLE for why the private ranges
/// produce nothing at all.
pub fn asn_note(value: &str) -> Option<String> {
    if !is_number(value) || !digits_in(value, AS_TRANS.0, AS_TRANS.0) {
        return None;
    }
    Some(format!("AS {value} is {}: {}", AS_TRANS.1, AS_TRANS.2))
}

/// How many BYTES each name and each piece of free text may carry, and where
/// the number comes from: TEXT_LIMITS.
pub const TEXT_LIMITS: [(&str, usize, &str); 9] = [
    ("cgnat pool", 63, "bpa.api, bpa_pool_add_del name[64], which holds 63 characters and a terminator"),
    ("description", 63, "VPP's vnet/interface.api, sw_interface_tag_add_del tag[64], which keeps 63 characters and truncates the rest"),
    ("static route description", 63, "this box's own file; kept to what an interface description holds"),
    ("prefix-list", 63, "bpa.api, bpa_pool_lists_set inside_list[64], which holds 63 characters and a terminator"),
    ("prefix-list description", 63, "this box's own file; FRR keeps no description on an entry"),
    ("cgnat identity file", 255, "bpa.api, bpa_identity_source_set path[256], which holds 255 characters and a NUL"),
    ("cgnat identity dhcp-leases", 255, "bpa.api, bpa_identity_source_set path[256], which holds 255 characters and a NUL"),
    ("cgnat identity radius secret", 127, "bpa.api, bpa_identity_radius_set secret[128], which holds 127 characters and a terminator"),
    ("user", 32, "useradd(8): usernames may only be up to 32 characters long"),
];

/// text_error for a `what` TEXT_LIMITS holds.
fn text_error_known(what: &str, value: &str, request: bool) -> Option<Why> {
    text_error(what, value, request).unwrap_or(None)
}

/// None if `value` fits the field it travels in and carries no control
/// characters, else why not, in rows.
///
/// TWO QUESTIONS, and they are here together because they are the same
/// statement's - a name or a piece of free text an operator types.
///
/// THE LENGTH comes from `TEXT_LIMITS`, never from a number written beside a
/// handler. Nothing bounded any of these: a 200-character pool name and a
/// 4000-character description were staged, saved and handed to fields of 64
/// bytes. What the dataplane then does with them is NOT measured here - it
/// needs a running one, and #416 names the lab.
///
/// CONTROL CHARACTERS are refused rather than stripped. Stripped is how the
/// two doors came to disagree: the prompt silently removed a BEL from a
/// description and a saved file kept it, so one statement meant two things
/// depending on how it arrived. And a description is read back to an operator
/// by `show configuration` on the terminal they are sitting at, so what goes
/// in comes out at a console.
///
/// Accented text is NOT a control character and is not refused. The wiki is
/// in Portuguese and an operator names a port in their own language; the rule
/// is about what a terminal executes, not about what alphabet it is in.
///
/// KeyError, as the original raises it, for a `what` TEXT_LIMITS does not
/// hold.
pub fn text_error(what: &str, value: &str, request: bool) -> PyResult<Option<Why>> {
    let Some(&(_, limit, source)) = TEXT_LIMITS.iter().find(|(w, _, _)| *w == what) else {
        return Err(PyErrKind::Key(what.to_string()));
    };
    if request {
        if let Some(ch) = value.chars().find(|&c| is_control_category(c)) {
            return Ok(why(
                format!("{what}: a control character is not text"),
                format!(
                    "{} is read back to a console by 'show configuration'",
                    repr_str(&ch.to_string())
                ),
            ));
        }
    }
    let size = value.len();
    if size > limit {
        return Ok(why(
            format!("{what}: {size} bytes, and the limit is {limit}"),
            format!("the field it travels in is {source}"),
        ));
    }
    Ok(None)
}

/// `text_error` as one sentence, for the file. See `vrrp_why`.
pub fn text_why(verdict: &str, prose: &str) -> String {
    joined(verdict, prose)
}

/// None if `value` is an IPv4 network this dataplane can hold, else why not.
///
/// A TUPLE of rows, the way `vrrp_statement` answers and for the same reason
/// (#355): the prompt prints the first through `err` and the rest as prose,
/// and the file parser joins them with `prefix_why`, because an entry in
/// `unknown` is one line by construction. Composed as one sentence, the IPv6
/// refusal reaches a console at 132 columns.
///
/// Four questions, and every one of them is `bpa_cli.c`'s rather than this
/// file's opinion:
///
///   * IPv4. All four statements that reach here - `inside`, `outside`,
///     `bypass source`, `bypass destination` - are `unformat_ip4_address` in
///     the plugin, and the datapath nodes are `ip4`. An IPv6 prefix is a
///     statement the dataplane has no way to hold.
///   * A prefix length, and one of at most 32. The plugin refuses `len > 32`
///     with "inside prefix length %u invalid", one commit later than here.
///   * NO HOST BITS. This is the one that is a decision, and the refusal is
///     safe for the reason that decides every refusal in this parser: the
///     dataplane MASKS them on the way in - `base & ~(count - 1)` in
///     bpa_cli.c - and `show bpa config` renders from that masked base, so
///     the readback can only ever produce a network address and can never
///     reach this refusal. That is the #357 hazard, answered by measurement.
///
///     Refused rather than masked here, because masking is a configuration
///     whose text does not round-trip: the operator types 100.64.0.5/10,
///     `save` writes 100.64.0.0/10, and the file is not the file. The network
///     they meant is in the prose, so the fix is a copy and paste.
///   * It parses at all. `inside potato` was staged, saved and committed.
///
/// An empty `value` is Python's falsy one.
pub fn prefix_error(what: &str, value: &str) -> Option<Why> {
    if value.is_empty() {
        return why(format!("{what}: expected a prefix"), "");
    }
    if !value.contains('/') {
        return why(
            format!("{what} '{value}': expected a prefix"),
            "a prefix carries its length, as in 100.64.0.0/10",
        );
    }
    if value.contains(':') {
        return why(
            format!("{what} '{value}': expected an IPv4 prefix"),
            "this CGNAT translates IPv4, and the dataplane has no way to hold an IPv6 one",
        );
    }
    let net = match ipv4_network(value, true) {
        Ok(n) => n,
        Err(PyErrKind::AddressValue(_)) => {
            return why(format!("{what} '{value}': not an IPv4 prefix"), "")
        }
        Err(PyErrKind::NetmaskValue(_)) => {
            return why(
                format!("{what} '{value}': not a prefix length"),
                "a length is 1 to 32",
            )
        }
        Err(_) => {
            // strict refuses exactly one thing more: host bits.
            return match ipv4_network(value, false) {
                Ok(meant) => why(
                    format!("{what} '{value}': host bits are set"),
                    format!("the prefix this names is {meant}"),
                ),
                Err(_) => why(format!("{what} '{value}': not an IPv4 prefix"), ""),
            };
        }
    };
    // A /0 IS EVERY ADDRESS (#473).
    if net.prefixlen == 0 {
        return why(
            format!("{what} '{value}': a /0 is every address"),
            "a range here holds at most half the space, and a box meant to translate nothing has \
             no 'cgnat inside'",
        );
    }
    None
}

/// None if `value` is an IPv6 network a NAT64 pool's inside can hold, else
/// why not - prefix_error's tuple, for prefix_error's reasons (#485).
///
/// The bounds are bpa_set6_build()'s: a length of 1-128, no host bits.
/// Whether the length fits the pool's subscriber-length is asked of the
/// finished pool, Pool.nat64_fits(), because either may be typed first.
pub fn prefix6_error(what: &str, value: &str) -> Option<Why> {
    if !value.contains('/') {
        return why(
            format!("{what} '{value}': expected a prefix"),
            "a prefix carries its length, as in 2001:db8:1200::/40",
        );
    }
    let net = match ipv6_network(value, true) {
        Ok(n) => n,
        Err(PyErrKind::AddressValue(_)) => {
            return why(format!("{what} '{value}': not an IPv6 prefix"), "")
        }
        Err(PyErrKind::NetmaskValue(_)) => {
            return why(
                format!("{what} '{value}': not a prefix length"),
                "a length is 1 to 128",
            )
        }
        Err(_) => {
            return match ipv6_network(value, false) {
                Ok(meant) => why(
                    format!("{what} '{value}': host bits are set"),
                    format!("the prefix this names is {meant}"),
                ),
                Err(_) => why(format!("{what} '{value}': not an IPv6 prefix"), ""),
            };
        }
    };
    if net.prefixlen == 0 {
        return why(format!("{what} '{value}': a /0 is every address"), "");
    }
    None
}

/// RFC 6052 2.2's lengths; bpa_nat64_prefix_valid() is the dataplane's copy.
pub const NAT64_LENGTHS: [u32; 6] = [32, 40, 48, 56, 64, 96];

/// None if `value` is an RFC 6052 prefix, else why not (#485).
pub fn nat64_prefix_error(value: &str) -> Option<Why> {
    if let Some(r) = prefix6_error("nat64-prefix", value) {
        return Some(r);
    }
    let net = ipv6_network(value, true).ok()?;
    if !NAT64_LENGTHS.contains(&net.prefixlen) {
        return why(
            format!("nat64-prefix '{value}': not an RFC 6052 length"),
            "RFC 6052 takes /32, /40, /48, /56, /64 or /96",
        );
    }
    if (net.addr >> 56) & 0xff != 0 {
        return why(
            format!("nat64-prefix '{value}': bits 64-71 must be zero"),
            "RFC 6052 2.2 keeps them for the u octet",
        );
    }
    None
}

/// What FRR advertises for a bare `ipv6 nd nat64` (RFC 6052's well-known
/// prefix), and what it writes back for it - measured on FRR 10.7.1.
pub const PREF64_DEFAULT: &str = "64:ff9b::/96";

/// `ipv6 nd nat64 [<prefix>]`'s argument as (why, prefix): why is None and
/// prefix the RFC 5952 form when it is one RFC 8781's PLC can carry (the
/// RFC 6052 lengths), else why is the refusal. A bare statement is the
/// well-known prefix, which is what FRR writes back for it; `lifetime` is
/// not taken - FRR's own, three times the advertising interval, is what
/// RFC 8781 4.1 asks for.
pub fn pref64_value<S: AsRef<str>>(words: &[S]) -> (Option<Why>, String) {
    if words.len() > 1 {
        return (
            why(
                "ipv6 nd nat64 takes one prefix",
                "type the statement once per prefix to advertise several",
            ),
            String::new(),
        );
    }
    let value = words.first().map_or(PREF64_DEFAULT, AsRef::as_ref);
    if let Some(r) = prefix6_error("ipv6 nd nat64", value) {
        return (Some(r), String::new());
    }
    let Ok(net) = ipv6_network(value, true) else {
        return (None, String::new());
    };
    if !NAT64_LENGTHS.contains(&net.prefixlen) {
        return (
            why(
                format!("ipv6 nd nat64 '{value}': not a length PREF64 carries"),
                "RFC 8781 takes /32, /40, /48, /56, /64 or /96",
            ),
            String::new(),
        );
    }
    (None, net.to_string())
}

/// Prefixes in one order, by address then length, so the prompt's list
/// and FRR's read-back cannot differ by the order they were typed in.
pub fn pref64_sorted<S: AsRef<str>>(prefixes: &[S]) -> PyResult<Vec<String>> {
    let mut nets: Vec<pyval::IpNet> = Vec::new();
    for p in prefixes {
        let n = ipv6_network(p.as_ref(), true)?;
        if !nets.contains(&n) {
            nets.push(n);
        }
    }
    nets.sort_by_key(|n| (n.addr, n.prefixlen));
    Ok(nets.iter().map(ToString::to_string).collect())
}

/// The statements the box writes into FRR for PREF64 (#485, phase 6).
pub const PREF64_FRR: [&str; 3] = [
    "ipv6 nd nat64",
    "no ipv6 nd suppress-ra",
    "ipv6 nd suppress-ra",
];

/// Whether `stmt` is one of PREF64_FRR, with or without its argument.
#[allow(non_snake_case)]
pub fn _pref64_owned(stmt: &str) -> bool {
    PREF64_FRR
        .iter()
        .any(|k| stmt == *k || stmt.starts_with(&format!("{k} ")))
}

/// `routing` with what makes FRR advertise PREF64 on each interface that has
/// `ipv6 nd nat64` (#485, phase 6): `no ipv6 nd suppress-ra` and one
/// `ipv6 nd nat64 <prefix>` per prefix, in the stanza of the pair's Linux
/// end - the netdev FRR sees - opened if the routing has none.
///
/// FRR and not VPP because VPP 26.06's advertisement has no PREF64 option
/// (src/vnet/ip6-nd/ip6_ra.c writes the source address, the MTU and the
/// prefixes, nothing else); FRR 10.7's does, and its advertisement leaves
/// the box through the pair - measured, lab/pref64.sh. VPP's own is kept
/// suppressed on that interface (Config.ra_by_dataplane), so the subscriber
/// hears one router, not two.
///
/// `pref64` is `cfg.pref64`, sorted by interface as the original walks it;
/// `linux_name` is `cfg.linux_names.get(iface, iface)`.
pub fn with_pref64<E>(
    routing: &[String],
    pref64: &BTreeMap<String, Vec<String>>,
    linux_name: impl Fn(&str) -> Result<String, E>,
) -> Result<Vec<String>, E> {
    let mut out = routing.to_vec();
    for (iface, prefixes) in pref64 {
        let name = linux_name(iface)?;
        let mut body = vec![" no ipv6 nd suppress-ra".to_string()];
        body.extend(prefixes.iter().map(|p| format!(" ipv6 nd nat64 {p}")));
        let at = block_paths(&out)
            .into_iter()
            .zip(&out)
            .position(|(path, line)| {
                path.is_some_and(|p| p.is_empty()) && split_ws(line) == ["interface", name.as_str()]
            });
        match at {
            None => {
                out.push(format!("interface {name}"));
                out.extend(body);
                out.push("exit".into());
            }
            Some(at) => {
                out.splice(at + 1..at + 1, body);
            }
        }
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn v(s: &[&str]) -> Vec<String> {
        s.iter().map(|x| x.to_string()).collect()
    }

    fn map(v: Value) -> Map<String, Value> {
        v.as_object().cloned().unwrap_or_default()
    }

    #[test]
    fn helpers_read_as_python() {
        assert_eq!(indent_of("\u{3000} \tx "), 3);
        assert!(
            digits_in("0000000000000000000000001", 1, 1)
                && !digits_in("1".repeat(30).as_str(), 0, u64::MAX)
        );
        assert_eq!(digits("12").unwrap(), 12);
        assert!(matches!(
            digits("99999999999999999999"),
            Err(PyErrKind::Overflow(_))
        ));
        assert!(is_exit("quit") && is_closer("exit-vrf") && !is_closer("exit-x"));
        assert!(is_route_words(&["ipv6", "route"]) && !is_route_words(&["ip"]));
        assert!(is_distance(&["a", "5"], 1) && !is_distance(&["table", "5"], 1));
        assert_eq!(joined("a", ""), "a");
        assert_eq!(
            join_strs(&[&json!("a"), &json!(1)]).unwrap_err(),
            PyErrKind::Type("sequence item 1: expected str instance, int found".into())
        );
        assert_eq!(
            item(&json!({}), "k").unwrap_err(),
            PyErrKind::Key("k".into())
        );
        assert_eq!(description_of(Some(&map(json!({"k": 0}))), "k"), None);
        assert_eq!(text_error_known("nope", "x", true), None);
    }

    #[test]
    fn digest_hashes_the_joined_lines_and_keeps_sixteen() {
        let got = mapping_digest(&v(&["a", "b"]), |b| {
            assert_eq!(b, b"a\nb");
            "0123456789abcdef0123".into()
        });
        assert_eq!(got, "0123456789abcdef");
    }

    #[test]
    fn system_settings_refuse_out_of_range() {
        assert_eq!(cpu_error("workers", "4"), None);
        assert!(cpu_error("workers", "0").unwrap().contains("<1-1024>"));
        assert!(cpu_error("control-plane", "1025").is_some());
        assert!(cpu_error("cgnat-workers", "\u{663}").is_some());
        assert_eq!(cpu_error("main-thread", "shared"), None);
        assert!(cpu_error("x", "1").unwrap().starts_with("under 'cpu'"));
        assert_eq!(memory_error("buffers", "1024"), None);
        assert!(memory_error("buffers", "1023").is_some());
        assert!(memory_error("control-plane", "99999999999999999999999").is_some());
        assert!(memory_error("x", "1").is_some());
        assert_eq!(hardware_error("unsupported-sfp", "allow"), None);
        assert!(hardware_error("unsupported-sfp", "yes").is_some());
        assert!(hardware_error("x", "allow").is_some());
    }

    #[test]
    fn management_names_a_vrf() {
        assert_eq!(management_error("vrf", "mgmt"), None);
        for bad in [
            "",
            "default",
            "prisma-x",
            "-a",
            "a".repeat(16).as_str(),
            "ação",
        ] {
            assert!(management_error("vrf", bad).is_some(), "{bad}");
        }
        assert!(management_error("x", "mgmt").is_some());
        assert!(vrf_name_error("a.b_c-d").is_none());
        let devices = map(json!({"mgmt": "100", "other": 7}));
        assert_eq!(management_table(&json!("mgmt"), &devices).unwrap(), 100);
        assert_eq!(management_table(&json!("other"), &devices).unwrap(), 7);
        assert_eq!(management_table(&json!(""), &devices).unwrap(), 0);
        assert_eq!(management_table(&json!("none"), &devices).unwrap(), 0);
        assert!(management_vrf_error(&json!("mgmt"), &devices).is_none());
        assert!(management_vrf_error(&json!(""), &devices).is_none());
        let (verdict, _) = management_vrf_error(&json!("red"), &devices).unwrap();
        assert_eq!(verdict, "management vrf red: no such VRF here");
        let name = || Ok::<_, PyErrKind>("mgmt".to_string());
        assert!(management_members_error(100, &[json!(100)], name)
            .unwrap()
            .is_none());
        assert!(management_members_error(0, &[], name).unwrap().is_none());
        let (verdict, prose) = management_members_error(100, &[json!("100")], name)
            .unwrap()
            .unwrap();
        assert_eq!(verdict, "management vrf mgmt: no interface is in it");
        assert!(prose.contains("'vrf 100'"));
    }

    #[test]
    fn nat_nests_and_denests() {
        assert!(one_line_cgnat(&["no", "cgnat", "pool"]));
        assert!(one_line_cgnat(&["nat", "cgnat"]));
        assert!(!one_line_cgnat(&["nat"]));
        assert!(!one_line_cgnat::<&str>(&[]));
        let flat = v(&[
            "cgnat pool p",
            " inside 10.0.0.0/8",
            "nat64 pool q",
            "cgnat timeout tcp 5",
        ]);
        let block = nest_cgnat(&flat).unwrap();
        assert_eq!(
            block,
            v(&[
                "nat",
                " cgnat",
                "  pool p",
                "   inside 10.0.0.0/8",
                "  timeout tcp 5",
                "  exit",
                " nat64",
                "  pool q",
                "  exit",
                " exit"
            ])
        );
        assert_eq!(nest_cgnat(&[]).unwrap(), Vec::<String>::new());
        assert_eq!(
            nest_cgnat(&v(&["x"])).unwrap_err(),
            PyErrKind::Value("not a CGNAT statement: 'x'".into())
        );
        assert_eq!(nat_level_block(&block, "nat64"), v(&["pool q"]));
        assert_eq!(
            nat_level_block(&block, "cgnat"),
            v(&["pool p", " inside 10.0.0.0/8", "timeout tcp 5"])
        );
        let file: Vec<(u32, String)> = [
            "nat",
            " cgnat",
            "  pool p",
            "   inside 10.0.0.0/8",
            "   exit",
            "  no interface x",
            " exit",
            " nat64",
            "  timeout 5",
            " junk",
            "exit",
            "exit",
            "cgnat pool old",
            " cgnat inside",
            "! routing",
            "nat",
        ]
        .iter()
        .enumerate()
        .map(|(i, s)| (i as u32, s.to_string()))
        .collect();
        let (out, bad) = denest_nat(&file);
        let lines: Vec<&str> = out.iter().map(|(_, s)| s.as_str()).collect();
        // what python3 gives for the same file
        assert_eq!(
            lines,
            [
                "cgnat pool p",
                " inside 10.0.0.0/8",
                " exit",
                "no cgnat interface x",
                " cgnat inside",
                "! routing",
                "nat"
            ]
        );
        assert_eq!(bad.iter().map(|b| b.0).collect::<Vec<_>>(), [8, 9, 12]);
        assert_eq!(bad[0].2, NAT64_LEVEL_SAYS);
        assert_eq!(bad[2].2, ONE_LINE_GONE);
    }

    #[test]
    fn a_pool_closed_without_exit_is_read_at_its_level() {
        let file: Vec<(u8, String)> = [
            "nat",
            " cgnat",
            "  pool p",
            "   mode x",
            "  pool q",
            "  no pool r",
        ]
        .iter()
        .map(|s| (0, s.to_string()))
        .collect();
        let (out, _) = denest_nat(&file);
        let lines: Vec<&str> = out.iter().map(|(_, s)| s.as_str()).collect();
        assert_eq!(
            lines,
            ["cgnat pool p", " mode x", "cgnat pool q", "no cgnat pool r"]
        );
    }

    #[test]
    fn system_nests_and_denests() {
        let d = json!({"address": "192.0.2.1", "port": 601, "protocol": "tcp",
                       "severity": "info", "source-address": "", "vrf": "mgmt"});
        assert_eq!(
            host_words(&d).unwrap(),
            "host 192.0.2.1 protocol tcp vrf mgmt"
        );
        let u = json!({"address": "a", "port": 515, "protocol": "udp",
                       "severity": "err", "source-address": "b", "vrf": null});
        assert_eq!(
            host_words(&u).unwrap(),
            "host a port 515 severity err source-address b"
        );
        assert_eq!(
            host_words(&json!({"address": "a", "port": 1, "protocol": "x"})).unwrap_err(),
            PyErrKind::Key("x".into())
        );
        let none = json!(null);
        assert!(nest_system(&none, &none, &none, &none, &none, &none)
            .unwrap()
            .is_empty());
        let got = nest_system(
            &json!("ens19"),
            &json!({"workers": "4", "control-plane": 2}),
            &json!({}),
            &none,
            &json!([d]),
            &json!({"vrf": "mgmt"}),
        )
        .unwrap();
        assert_eq!(
            got,
            v(&[
                "system",
                " dataplane",
                "  interface ens19",
                "  exit",
                " cpu",
                "  control-plane 2",
                "  workers 4",
                "  exit",
                " management",
                "  vrf mgmt",
                "  exit",
                " logging",
                "  host 192.0.2.1 protocol tcp vrf mgmt",
                "  exit",
                " exit"
            ])
        );
        let file: Vec<(u8, String)> = [
            "system",
            " cpu",
            "  workers 4",
            "  no main-thread",
            " exit",
            " bogus",
            "exit",
            "hostname x",
        ]
        .iter()
        .map(|s| (0, s.to_string()))
        .collect();
        let (out, bad) = denest_system(&file);
        let lines: Vec<&str> = out.iter().map(|(_, s)| s.as_str()).collect();
        assert_eq!(lines, ["cpu workers 4", "no cpu main-thread", "hostname x"]);
        assert_eq!(bad[0].1, "bogus");
    }

    #[test]
    fn aaa_and_pppoe_denest() {
        let file: Vec<(u8, String)> = [
            "aaa",
            " ",
            " other",
            " radius",
            "  server 1",
            "  no server 2",
            "  exit",
            " exit",
            "x",
        ]
        .iter()
        .map(|s| (0, s.to_string()))
        .collect();
        let (out, bad) = denest_aaa(&file);
        let lines: Vec<&str> = out.iter().map(|(_, s)| s.as_str()).collect();
        assert_eq!(
            lines,
            ["aaa radius server 1", "no aaa radius server 2", "x"]
        );
        assert_eq!(bad.len(), 1);
        let file: Vec<(u8, String)> = [
            "pppoe",
            " interface a",
            " no interface b",
            " !",
            " exit",
            "! routing",
            "pppoe",
        ]
        .iter()
        .map(|s| (0, s.to_string()))
        .collect();
        let (out, bad) = denest_pppoe(&file);
        let lines: Vec<&str> = out.iter().map(|(_, s)| s.as_str()).collect();
        assert_eq!(
            lines,
            [
                "pppoe interface a",
                "no pppoe interface b",
                "! routing",
                "pppoe"
            ]
        );
        assert!(bad.is_empty());
    }

    #[test]
    fn frr_blocks_are_read_in_both_shapes() {
        assert!(bfd_uses_profile(" peer 1.2.3.4", "profile fast"));
        assert!(!bfd_uses_profile("bfd", "profile fast"));
        assert!(
            opens_frr_block("  router bgp 1") && opens_frr_block("bfd") && opens_frr_block("rpki")
        );
        assert!(!opens_frr_block("ip route x"));
        let indented = v(&[
            "router bgp 65000",
            " !",
            " address-family ipv4 unicast",
            "  network 1.0.0.0/8",
            " exit-address-family",
            "exit",
            "!",
            "ip route 0.0.0.0/0 1.1.1.1",
        ]);
        let p = block_paths(&indented);
        assert_eq!(p[0], Some(vec![]));
        assert_eq!(p[1], None);
        assert_eq!(
            p[3],
            Some(v(&["router bgp 65000", "address-family ipv4 unicast"]))
        );
        assert_eq!(p[4], None);
        assert_eq!(p[7], Some(vec![]));
        let typed = v(&[
            "vrf red",
            "ip route 10.0.0.0/8 1.1.1.1",
            "exit-vrf",
            "bfd",
            "peer 1.1.1.1",
            "profile x",
            "exit",
            "profile y",
            "exit",
            "exit",
        ]);
        let p = block_paths(&typed);
        assert_eq!(p[1], Some(v(&["vrf red"])));
        assert_eq!(p[3], Some(vec![]));
        assert_eq!(p[5], Some(v(&["bfd", "peer 1.1.1.1"])));
        assert_eq!(p[7], Some(v(&["bfd"])));
        assert_eq!(statement_extent(&typed, 3).unwrap(), 10);
        assert_eq!(statement_extent(&typed, 4).unwrap(), 7);
        assert_eq!(statement_extent(&typed, 1).unwrap(), 2);
        assert_eq!(statement_extent(&typed, -10).unwrap(), -7); // as Python's, from the end
        assert!(statement_extent(&typed, 10).is_err());
        assert_eq!(
            block_of(&typed, " ip route 10.0.0.0/8 1.1.1.1 "),
            v(&["vrf red"])
        );
        assert!(block_of(&typed, "nothing").is_empty());
    }

    #[test]
    fn static_routes_are_named_in_the_vtys_words() {
        assert_eq!(
            as_hierarchy("ip route 10.0.0.0/8 1.1.1.1 tag 5 20", &[STATIC_BLOCK]).unwrap(),
            "router static / 10.0.0.0/8 next-hop 1.1.1.1 distance 20 tag 5"
        );
        assert_eq!(
            as_hierarchy("ip route 10.0.0.0/8 1.1.1.1", &["vrf red"]).unwrap(),
            "vrf red / ip route 10.0.0.0/8 1.1.1.1"
        );
        assert_eq!(
            as_hierarchy(" neighbor x ", &[] as &[&str]).unwrap(),
            "neighbor x"
        );
        assert!(as_hierarchy("ip route", &[] as &[&str]).is_err());
        assert!(
            is_static_route("ipv6 route ::/0 ::1")
                && !is_static_route("")
                && !is_static_route("ip")
        );
        assert_eq!(
            static_route_key("ip route 1.0.0.0/8 2.2.2.2 table 5 tag 7 10 bfd multi-hop"),
            "ip route 1.0.0.0/8 2.2.2.2 table 5"
        );
        assert_eq!(
            static_route_words(
                "ip route 1.0.0.0/8 2.2.2.2 onlink tag 7 10 bfd profile p",
                Some("d e")
            )
            .unwrap(),
            "1.0.0.0/8 next-hop 2.2.2.2 onlink distance 10 tag 7 bfd profile p description d e"
        );
        let w = ["ip", "route", "p", "h", "bfd", "x"];
        assert_eq!(_bfd_tail(&w), (&w[..4], &w[4..]));
        assert_eq!(_bfd_tail(&w[..4]), (&w[..4], &[][..]));
    }

    #[test]
    fn static_route_parses_one_grammar() {
        let ok = |s: &str| static_route(&split_ws(s));
        assert_eq!(
            ok("10.0.0.0/8 next-hop 1.1.1.1 distance 010 tag 5 description a b"),
            (
                Some("ip route 10.0.0.0/8 1.1.1.1 tag 5 10".into()),
                Some("a b".into()),
                None
            )
        );
        assert_eq!(
            ok("2001:db8::/32 next-hop fe80::1%eth0 eth0 bfd multi-hop source 2001:db8::1").0,
            Some(
                "ipv6 route 2001:db8::/32 fe80::1%eth0 eth0 bfd multi-hop source 2001:db8::1"
                    .into()
            )
        );
        assert_eq!(
            ok("10.0.0.1/8 next-hop Null0").0,
            Some("ip route 10.0.0.1/8 Null0".into())
        );
        for (s, verdict) in [
            ("", "an empty static route"),
            (
                "route 1.0.0.0/8 1.1.1.1",
                "'route' is not a statement here any more",
            ),
            (
                "10.0.0.1 next-hop x",
                "a static route starts with its prefix",
            ),
            (
                "10.0.0.0/8 via x",
                "a static route needs 'next-hop <next-hop>'",
            ),
            (
                "10.0.0.0/8 next-hop 1.1.1",
                "the next hop is not an address",
            ),
            (
                "10.0.0.0/8 next-hop ::1",
                "the next hop is not in the prefix's family",
            ),
            ("10.0.0.0/8 next-hop x bfd bfd", "bfd: given twice"),
            (
                "10.0.0.0/8 next-hop x bfd source",
                "bfd source: no value after it",
            ),
            (
                "10.0.0.0/8 next-hop x bfd source y",
                "bfd source: not an address",
            ),
            (
                "10.0.0.0/8 next-hop x bfd source ::1",
                "bfd source: not in the prefix's family",
            ),
            (
                "10.0.0.0/8 next-hop x description",
                "description: no text after it",
            ),
            (
                "10.0.0.0/8 next-hop x description \u{7}",
                "static route description: a control character is not text",
            ),
            ("10.0.0.0/8 next-hop x tag", "tag: no value after it"),
            (
                "10.0.0.0/8 next-hop x distance 256",
                "distance: expected 1-255",
            ),
            ("10.0.0.0/8 next-hop x tag 1 tag 2", "tag: given twice"),
            (
                "10.0.0.0/8 next-hop x bfd onlink",
                "a static route: a word bfd does not take",
            ),
            (
                "10.0.0.0/8 next-hop x tag 1 onlink",
                "a static route: words after distance or tag",
            ),
        ] {
            let (line, _, r) = ok(s);
            assert!(line.is_none(), "{s}");
            assert_eq!(r.unwrap().0, verdict, "{s}");
        }
    }

    #[test]
    fn static_routes_group_into_their_block() {
        let routing = v(&[
            "ip route 1.0.0.0/8 2.2.2.2 tag 3",
            "router bgp 1",
            " neighbor x",
            "exit",
            "ip route 3.0.0.0/8 4.4.4.4",
            "vrf red",
            " ip route 5.0.0.0/8 6.6.6.6",
            "exit-vrf",
        ]);
        let d = map(json!({"ip route 3.0.0.0/8 4.4.4.4": "far", "ip route 1.0.0.0/8 2.2.2.2": ""}));
        let g = group_static(&routing, Some(&d)).unwrap();
        assert_eq!(
            &g[..4],
            &v(&[
                "router static",
                " 1.0.0.0/8 next-hop 2.2.2.2 tag 3",
                " 3.0.0.0/8 next-hop 4.4.4.4 description far",
                " exit"
            ])[..]
        );
        assert_eq!(g.len(), routing.len() + 2);
        assert_eq!(group_static(&v(&["a"]), None).unwrap(), v(&["a"]));
        assert_eq!(
            frr_block_lines(&routing, &["router static"], Some(&d)).unwrap()[1],
            " 3.0.0.0/8 next-hop 4.4.4.4 description far"
        );
        assert_eq!(
            frr_block_lines(&routing, &["vrf red"], None).unwrap(),
            v(&[" ip route 5.0.0.0/8 6.6.6.6"])
        );
    }

    #[test]
    fn prefix_lists_are_read_as_frr_numbers_them() {
        let routing = v(&[
            "ip prefix-list L permit 10.0.0.0/24",
            "ip prefix-list L seq 12 deny any",
            "ip prefix-list L permit 10.1.0.0/16 ge 24 le 32",
            "ip prefix-list L seq 12 deny 10.0.0.0/8",
            "ip prefix-list L permit potato",
            "ipv6 prefix-list L permit any",
            "ip prefix-list M permit any",
        ]);
        let e = prefix_list_entries(&routing, "L", "ip").unwrap().unwrap();
        assert_eq!(
            e,
            vec![
                (5, "permit".into(), "10.0.0.0/24".into(), None, None),
                (12, "deny".into(), "10.0.0.0/8".into(), None, None),
                (
                    15,
                    "permit".into(),
                    "10.1.0.0/16".into(),
                    Some(24),
                    Some(32)
                ),
            ]
        );
        assert_eq!(
            prefix_list_entries(&routing, "L", "ipv6").unwrap().unwrap()[0].3,
            None
        );
        assert!(prefix_list_entries(&routing, "Z", "ip").unwrap().is_none());
        assert!(prefix_entry_covers_addresses("x", None, None).unwrap());
        assert!(prefix_entry_covers_addresses("10.0.0.0/8", Some(24), None).unwrap());
        assert!(!prefix_entry_covers_addresses("10.0.0.0/8", None, Some(24)).unwrap());
        assert!(prefix_entry_covers_addresses("x", Some(1), None).is_err());
    }

    #[test]
    fn spans_are_address_sets() {
        assert_eq!(
            _span_minus(0, 10, &[(2, 3), (5, 5)]),
            vec![(0, 1), (4, 4), (6, 10)]
        );
        assert_eq!(_span_minus(0, 3, &[(0, 3)]), vec![]);
        assert_eq!(
            _span_union(&[(5, 6), (0, 3), (4, 4), (10, 12)]),
            vec![(0, 6), (10, 12)]
        );
        assert_eq!(
            spans_as_prefixes(&[(0x0a000000, 0x0a0000ff), (0x0a000100, 0x0a000100)]).unwrap(),
            v(&["10.0.0.0/24", "10.0.1.0/32"])
        );
        assert!(spans_as_prefixes(&[(-1, 0)]).is_err());
        let entries = vec![
            ("deny".to_string(), "10.0.0.0/30".to_string(), None, None),
            ("permit".to_string(), "10.0.0.0/29".to_string(), None, None),
            (
                "permit".to_string(),
                "10.0.0.0/8".to_string(),
                None,
                Some(24),
            ),
        ];
        let (permit, deny, cover, inert) = prefix_list_spans(&entries).unwrap();
        assert_eq!(permit, vec![(0x0a000004, 0x0a000007)]);
        assert_eq!(deny, vec![(0x0a000000, 0x0a000003)]);
        assert_eq!(cover, vec![(0x0a000000, 0x0a000007)]);
        assert_eq!(inert, vec![2]);
        assert!(prefix_list_spans(&[("permit".into(), "::/0".into(), None, None)]).is_err());
    }

    #[test]
    fn list_entries_keep_descriptions() {
        assert_eq!(
            list_entry_key(" ip prefix-list L seq 5 permit any").as_deref(),
            Some("ip L 5")
        );
        assert!(list_entry_key("ip prefix-list L permit any").is_none());
        let line = "ip prefix-list L seq 5 permit 10.0.0.0/8 description \"two words\"";
        assert_eq!(
            split_list_description(line),
            (
                "ip prefix-list L seq 5 permit 10.0.0.0/8".into(),
                Some("two words".into()),
                None
            )
        );
        assert_eq!(
            split_list_description("ip prefix-list L description x").0,
            "ip prefix-list L description x"
        );
        assert_eq!(
            split_list_description("ip prefix-list L seq 5 permit any description \"\"")
                .2
                .unwrap()
                .0,
            "prefix-list description: no text"
        );
        assert_eq!(
            split_list_description("ip prefix-list L permit any description x")
                .2
                .unwrap()
                .0,
            "prefix-list description: the entry has no seq"
        );
        assert!(split_list_description(&format!(
            "ip prefix-list L seq 5 permit any description {}",
            "x".repeat(64)
        ))
        .2
        .is_some());
        let d = map(json!({"ip L 5": "mgmt"}));
        assert_eq!(
            with_list_descriptions(&v(&["ip prefix-list L seq 5 permit any", "x"]), &d),
            v(&[
                "ip prefix-list L seq 5 permit any description \"mgmt\"",
                "x"
            ])
        );
        assert_eq!(
            number_list_entries(
                &v(&[
                    "ip prefix-list L seq 12 permit a",
                    "ip prefix-list L deny b",
                    "ip prefix-list M deny c"
                ]),
                "L",
                "ip"
            )
            .unwrap(),
            v(&[
                "ip prefix-list L seq 12 permit a",
                "ip prefix-list L seq 15 deny b",
                "ip prefix-list M deny c"
            ])
        );
    }

    #[test]
    fn entries_move_and_renumber() {
        assert_eq!(
            list_moves(&[5, 10], 7, "before", 5),
            Err("there is no entry seq 7".into())
        );
        assert_eq!(
            list_moves(&[5, 10], 5, "before", 7),
            Err("there is no entry seq 7".into())
        );
        assert!(list_moves(&[5], 5, "after", 5).is_err());
        assert_eq!(list_moves(&[5, 10, 20], 5, "after", 20), Ok(vec![(5, 25)]));
        assert_eq!(
            list_moves(&[5, 10, 20], 20, "before", 10),
            Ok(vec![(20, 7)])
        );
        assert_eq!(
            list_moves(&[5, 6, 20], 20, "after", 5),
            Ok(vec![(5, 10), (20, 20), (6, 30)])
        );
        let mapping: BTreeMap<i64, String> = [(5, "10".to_string()), (10, "5".to_string())].into();
        let d = map(json!({"ip L 5": "a", "ip L 10": "b", "ip M 5": "c"}));
        let (r, d2) = renumber_list(
            &v(&[
                "ip prefix-list L seq 5 permit x",
                "ip prefix-list L seq 10 deny y",
                "ip prefix-list M seq 5 deny z",
            ]),
            &d,
            "L",
            &mapping,
            "ip",
        )
        .unwrap();
        assert_eq!(
            r,
            v(&[
                "ip prefix-list L seq 10 permit x",
                "ip prefix-list L seq 5 deny y",
                "ip prefix-list M seq 5 deny z"
            ])
        );
        assert_eq!(
            Value::Object(d2),
            json!({"ip L 10": "a", "ip L 5": "b", "ip M 5": "c"})
        );
        assert_eq!(
            prefix_entry_text(
                &json!(5),
                &json!("permit"),
                &json!("x"),
                &json!(24),
                &json!(null)
            ),
            "seq 5 permit x ge 24"
        );
    }

    #[test]
    fn macs_and_asns() {
        assert_eq!(mac_error("02:00:00:00:00:01", true), None);
        assert_eq!(
            mac_error("", true).unwrap().0,
            "mac-address: expected an address"
        );
        assert!(mac_error("1:2:3:4:5", true)
            .unwrap()
            .0
            .contains("six octets"));
        assert!(mac_error("1:2:3:4:5:678", true)
            .unwrap()
            .0
            .contains("'678' is not a hex octet"));
        assert!(mac_error("ff:ff:ff:ff:ff:ff", true)
            .unwrap()
            .0
            .contains("broadcast"));
        assert!(mac_error("01:00:00:00:00:00", true)
            .unwrap()
            .0
            .contains("group bit"));
        assert_eq!(mac_error("01:00:00:00:00:00", false), None);
        assert_eq!(mac_why("v", "p"), "v - p");
        assert_eq!(mac_why("v", ""), "v");
        assert_eq!(asn_why("v", "p"), "v - p");
        assert_eq!(text_why("v", ""), "v");
        assert_eq!(mac_normal("1:2:a:B:0c:ff").unwrap(), "01:02:0a:0b:0c:ff");
        assert!(mac_normal("x:1").is_err());
        assert_eq!(asn_error("router bgp", "4294967295"), None);
        assert_eq!(
            asn_error("router bgp", "0").unwrap().0,
            "router bgp 0: out of range"
        );
        assert_eq!(
            asn_error("router bgp", "4294967296").unwrap().0,
            "router bgp 4294967296: out of range"
        );
        assert_eq!(
            asn_error("router bgp", "-1").unwrap().0,
            "router bgp '-1': expected an AS number"
        );
        assert_eq!(
            asn_error("router bgp", "").unwrap().0,
            "router bgp: expected an AS number"
        );
        assert!(asn_note("023456")
            .unwrap()
            .starts_with("AS 023456 is AS_TRANS"));
        assert_eq!(asn_note("64512"), None);
        assert_eq!(asn_note("x"), None);
    }

    #[test]
    fn text_is_bounded_in_bytes() {
        assert_eq!(
            text_error("description", &"ç".repeat(31), true).unwrap(),
            None
        );
        let (verdict, prose) = text_error("description", &"ç".repeat(32), true)
            .unwrap()
            .unwrap();
        assert_eq!(verdict, "description: 64 bytes, and the limit is 63");
        assert!(prose.starts_with("the field it travels in is VPP's"));
        let (_, prose) = text_error("user", "a\u{200b}", true).unwrap().unwrap();
        assert_eq!(
            prose,
            "'\\u200b' is read back to a console by 'show configuration'"
        );
        assert_eq!(text_error("user", "a\u{7}", false).unwrap(), None);
        assert_eq!(
            text_error("nope", "", true).unwrap_err(),
            PyErrKind::Key("nope".into())
        );
    }

    #[test]
    fn prefixes_are_refused_with_the_network_meant() {
        assert_eq!(prefix_error("inside", "100.64.0.0/10"), None);
        let r = |w: &str, s: &str| prefix_error(w, s).unwrap();
        assert_eq!(
            r("inside", ""),
            ("inside: expected a prefix".into(), "".into())
        );
        assert_eq!(
            r("inside", "1.2.3.4").0,
            "inside '1.2.3.4': expected a prefix"
        );
        assert_eq!(
            r("inside", "::/0").0,
            "inside '::/0': expected an IPv4 prefix"
        );
        assert_eq!(
            r("inside", "potato/8").0,
            "inside 'potato/8': not an IPv4 prefix"
        );
        assert_eq!(
            r("inside", "1.0.0.0/33").0,
            "inside '1.0.0.0/33': not a prefix length"
        );
        assert_eq!(
            r("inside", "100.64.0.5/10"),
            (
                "inside '100.64.0.5/10': host bits are set".into(),
                "the prefix this names is 100.64.0.0/10".into()
            )
        );
        assert_eq!(
            r("inside", "0.0.0.0/0").0,
            "inside '0.0.0.0/0': a /0 is every address"
        );
        assert_eq!(prefix6_error("inside", "2001:db8::/32"), None);
        assert_eq!(
            prefix6_error("inside", "x").unwrap().0,
            "inside 'x': expected a prefix"
        );
        assert_eq!(
            prefix6_error("inside", "1.0.0.0/8").unwrap().0,
            "inside '1.0.0.0/8': not an IPv6 prefix"
        );
        assert_eq!(
            prefix6_error("inside", "::/129").unwrap().0,
            "inside '::/129': not a prefix length"
        );
        assert_eq!(
            prefix6_error("inside", "2001:db8::1/32").unwrap().1,
            "the prefix this names is 2001:db8::/32"
        );
        assert_eq!(
            prefix6_error("inside", "::/0").unwrap(),
            ("inside '::/0': a /0 is every address".into(), "".into())
        );
        assert_eq!(nat64_prefix_error("64:ff9b::/96"), None);
        assert!(nat64_prefix_error("64:ff9b::/95")
            .unwrap()
            .0
            .contains("not an RFC 6052 length"));
        assert!(nat64_prefix_error("2001:db8:0:0:ff00::/96")
            .unwrap()
            .0
            .contains("bits 64-71"));
        assert!(nat64_prefix_error("x").is_some());
    }

    #[test]
    fn pref64_is_one_prefix_in_one_order() {
        assert_eq!(pref64_value::<&str>(&[]), (None, "64:ff9b::/96".into()));
        assert_eq!(
            pref64_value(&["2001:DB8::/32"]),
            (None, "2001:db8::/32".into())
        );
        assert!(pref64_value(&["a", "b"]).0.is_some());
        assert!(pref64_value(&["2001:db8::/33"])
            .0
            .unwrap()
            .0
            .contains("not a length PREF64 carries"));
        assert!(pref64_value(&["x"]).0.is_some());
        assert_eq!(
            pref64_sorted(&[
                "64:ff9b::/96",
                "2001:db8::/32",
                "64:FF9B::/96",
                "2001:db8::/40"
            ])
            .unwrap(),
            v(&["64:ff9b::/96", "2001:db8::/32", "2001:db8::/40"])
        );
        assert!(pref64_sorted(&["2001:db8::1/32"]).is_err());
        assert!(
            _pref64_owned("ipv6 nd nat64 x")
                && _pref64_owned("ipv6 nd suppress-ra")
                && !_pref64_owned("ipv6 nd nat64x")
        );
        let mut p = BTreeMap::new();
        p.insert("b".to_string(), v(&["64:ff9b::/96"]));
        p.insert("a".to_string(), v(&[]));
        let out = with_pref64(&v(&["interface tap-a", " ipv6 x", "exit"]), &p, |i| {
            Ok::<_, ()>(format!("tap-{i}"))
        })
        .unwrap();
        assert_eq!(
            out,
            v(&[
                "interface tap-a",
                " no ipv6 nd suppress-ra",
                " ipv6 x",
                "exit",
                "interface tap-b",
                " no ipv6 nd suppress-ra",
                " ipv6 nd nat64 64:ff9b::/96",
                "exit"
            ])
        );
    }
}
