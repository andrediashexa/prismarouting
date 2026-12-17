# The Rust port: where it stands

The running state of [#675](https://github.com/andrediashexa/prismarouting/issues/675).
The issue and its children are the record: what was decided, measured and
refused is written there, as `CONTRIBUTING.md` section 2 requires. This file
is only the index a session starts from.

## Rules this work keeps

* **Beside, not instead.** No original is changed or removed by a port. The
  cutover is its own child (#689), and approving it is the maintainer's call.
* **No merge into `master`, no release.** Each child has a branch
  `issue/675-<child>-<slug>` cut from `issue/675-rust-evaluation` and merged
  back into it.
* **The original's tests are the specification.** A Python module passes its
  own unmodified `test/test_*.py` through the PyO3 bridge, and the plugin
  passes its own `test/test_bpa_*.c` harnesses and labs.
* **The baseline** is `make test` at `a9372da`: 204 of 204 suites on the
  build VM. A child is done when that run is still clean with the child's
  Rust in place.
* **Security findings** go to a private repository advisory, never to a
  public issue.

## Children, in the order they are taken

| # | child | state |
|---|---|---|
| [#676](https://github.com/andrediashexa/prismarouting/issues/676) | Experiment 0: fuzzing, 0a standalone parsers, 0b real node | 0a on its branch; 0b lab written, waiting for the dev image |
| [#677](https://github.com/andrediashexa/prismarouting/issues/677) | Pinned Rust toolchain, vendored crates, `cargo` in `make test` | next |
| [#678](https://github.com/andrediashexa/prismarouting/issues/678) | Python bridge and the screen parsers | four modules drafted locally, not compiled |
| [#679](https://github.com/andrediashexa/prismarouting/issues/679) | Configuration grammar | open |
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
| private | One finding is held for a private security advisory. The token in use cannot file advisories, so it waits for the maintainer |
