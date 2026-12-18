# The Rust port: where it stands

The running state of [#675](https://github.com/andrediashexa/prismarouting/issues/675).
The issue and its children are the record: what was decided, measured and
refused is written there, as `CONTRIBUTING.md` section 2 requires. This file
is only the index a session starts from.

## Rules this work keeps

* **Beside, not instead.** No original is changed or removed by a port. The
  cutover is its own child (#689), and approving it is the maintainer's call.
* **Everything stays on `issue/675-rust-evaluation`** (the maintainer, 2026-12-17).
* **No merge into `master`, no release.** Each child has a branch
  `issue/675-<child>-<slug>` cut from `issue/675-rust-evaluation` and merged
  back into it.
* **The original's tests are the specification.** A Python module passes its
  own unmodified `test/test_*.py` through the PyO3 bridge, and the plugin
  passes its own `test/test_bpa_*.c` harnesses and labs.
* **The baseline** is `make test` at `a9372da`: 204 of 204 suites on the
  build VM (207 with #677's and #678's Rust suites). A child is done when that run is still clean with the child's
  Rust in place.
* **Security findings** go to a private repository advisory, never to a
  public issue.
* **Review.** The maintainer decided on 2026-12-17 that Claude reviews the
  Rust (#675). Before a child merges here, a fresh agent reviews its diff
  and its findings are recorded on the child.

## Children, in the order they are taken

| # | child | state |
|---|---|---|
| [#676](https://github.com/andrediashexa/prismarouting/issues/676) | Experiment 0: fuzzing, 0a standalone parsers, 0b real node | **done**, merged here. 0a: 30 min each, only #690 found. 0b: kills the dataplane in batch 0 before #672's fix for 5 of 5 seeds, survives 256k-512k packets at the fix and at master's tip |
| [#677](https://github.com/andrediashexa/prismarouting/issues/677) | Pinned Rust toolchain, crates cached outside git, `cargo` in `make test` | **done**, merged here. 206/206 suites. Run `make rust-vendor` once per machine |
| [#678](https://github.com/andrediashexa/prismarouting/issues/678) | Python bridge and the screen parsers | **done**, merged here. 8 modules (wgkeys, dropshow, opshow, cgnatshow, loadview, cpuview, logstate, schedule); 14 original suites pass unmodified against them; 207/207 suites |
| [#679](https://github.com/andrediashexa/prismarouting/issues/679) | Configuration grammar | **in progress**, first part merged here: `policy` (54 of 66) and `config`'s functions (122 of 131) laid over the Python, golden files byte for byte, 39 suites. Left: `typedcfg`, the `Config` and `Pool` classes, and the fixtures' load-then-save differential |
| [#680](https://github.com/andrediashexa/prismarouting/issues/680) | Operational modules | open |
| [#681](https://github.com/andrediashexa/prismarouting/issues/681) | Process boundary and daemons | open |
| [#682](https://github.com/andrediashexa/prismarouting/issues/682) | gRPC API server (tonic) | open |
| [#683](https://github.com/andrediashexa/prismarouting/issues/683) | The VTY shell | open |
| [#684](https://github.com/andrediashexa/prismarouting/issues/684) | `test_every_function` reads Rust | open |
| [#685](https://github.com/andrediashexa/prismarouting/issues/685) | Spike: L4 core behind the C nodes, clocks per packet | open |
| [#686](https://github.com/andrediashexa/prismarouting/issues/686) | Plugin protocol parsers | open |
| [#687](https://github.com/andrediashexa/prismarouting/issues/687) | Plugin pure core | open |
| [#688](https://github.com/andrediashexa/prismarouting/issues/688) | `prisma_logd` | open |
| [#689](https://github.com/andrediashexa/prismarouting/issues/689) | Cutover, the maintainer's | open |

## Found on the way

| # | what |
|---|---|
| [#690](https://github.com/andrediashexa/prismarouting/issues/690) | A TCP segment shorter than 20 bytes is read past its end (found by `fuzz_l4`) |
| [#691](https://github.com/andrediashexa/prismarouting/issues/691) | `make -j test` on a clean tree fails: no rule for the vector headers |
| [#692](https://github.com/andrediashexa/prismarouting/issues/692) | A call through the bridge costs up to 26x the Python's when it converts a dict; condition 2 of the decision rule is not met there |
| [#693](https://github.com/andrediashexa/prismarouting/issues/693) | `pyval`'s `int()` refuses non-ASCII digits and values past 64 bits, which Python's takes; no suite sees it |
| [#694](https://github.com/andrediashexa/prismarouting/issues/694) | The bridge carries Python values through JSON: NaN/inf, big ints, tuples, non-str keys, surrogates are lost |
| [#695](https://github.com/andrediashexa/prismarouting/issues/695) | The review of #676-#678: tests that could not fail, and port defects | **done**, merged (7008ae1e); `make test` 207/207 |
| [#696](https://github.com/andrediashexa/prismarouting/issues/696) | Three readings of Python's ipaddress in the port, to be one |
| private | One finding is filed as a private draft security advisory (2026-12-17). The fix and its release are the maintainer's |

## Starting a session

1. `make rust-vendor` once per machine (network), then `make vectors` before
   `make -j test` (#691).
2. Children are worked in their own worktree, `git worktree add ~/wt-<n>
   issue/675-<n>-<slug>`, so a lab running from one tree is never disturbed
   by a branch switch in another.
3. A Python suite runs against the port with
   `python3 rust/pyshim/run.py test/test_<module>.py`; the first stderr line
   names the modules Rust answered.
