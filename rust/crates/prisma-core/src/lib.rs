//! Prisma Routing's management plane in Rust (#675).
//!
//! Each module is the port of the Python module of the same name in
//! src/prismash, function for function, so the original's suites can hold
//! the port to the same behaviour. `pyval` is the exception: it is the
//! semantics of Python's builtins that those modules rely on.

pub mod cgnatshow;
pub mod config_a;
pub mod config_b;
pub mod cpuview;
pub mod dropshow;
pub mod loadview;
pub mod logstate;
pub mod opshow;
pub mod policy;
pub mod pyval;
pub mod pyval_ipb;
pub mod schedule;
pub mod system;
pub mod tuneadvice;
pub mod wgkeys;
