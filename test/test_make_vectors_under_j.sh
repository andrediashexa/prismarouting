#!/bin/sh
# `make -jN test` on a tree that has none of the generated vector headers.
#
# WHY THIS FILE EXISTS (#691). The three headers the harnesses include
# (test/bpa_vectors.h, bpa_nat64_vectors.h, bpa_dyn_vectors.h) are written by
# ref/gen_*.py and are not in the repository. `vectors` was a phony target with
# no outputs, so the harness rules named the headers as prerequisites that no
# rule produced; make resolved them in parallel with `vectors` and stopped at
# once with "No rule to make target 'test/bpa_vectors.h'". Plain `make test`
# hid it, because `vectors` ran first, and so did every tree that had run the
# generators before - which is every tree anybody ran `make -j` in.
#
# THE TREE HERE IS A COPY of what git tracks, taken now, so it has none of the
# headers whatever the checkout has built, and the question is asked with -n:
# make reads the whole dependency graph and runs nothing, which is exactly
# where it said "No rule".
#
# IT WAS RED before the rule existed: the same command on the Makefile of
# 0.161.1 prints that message and exits 2.
set -u
REPO=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
fail=0
ok()  { echo "  [ ok ] $*"; }
bad() { echo "  FAIL: $*"; fail=$((fail + 1)); }

echo "=== make -j on a tree with no generated header ==="
(cd "$REPO" && git ls-files -z | xargs -0 -I{} cp --parents {} "$WORK" 2>/dev/null)
rm -f "$WORK"/test/bpa_vectors.h "$WORK"/test/bpa_nat64_vectors.h \
      "$WORK"/test/bpa_dyn_vectors.h

out=$(cd "$WORK" && make -n -j8 test 2>&1)
rc=$?
if [ "$rc" -eq 0 ]; then
    ok "make -n -j8 test reads the whole graph"
else
    bad "make -n -j8 test exited $rc: $(echo "$out" | tail -1)"
fi
if echo "$out" | grep -q "No rule to make target"; then
    bad "a prerequisite has no rule: $(echo "$out" | grep 'No rule' | head -1)"
else
    ok "every prerequisite has a rule or a file"
fi
for h in bpa_vectors bpa_nat64_vectors bpa_dyn_vectors; do
    if echo "$out" | grep -q "gen_${h#bpa_}.py\|gen_${h#bpa_}"; then
        ok "$h.h is made by its generator"
    else
        bad "the dry run never runs the generator of $h.h"
    fi
done

[ "$fail" -eq 0 ] && { echo; echo "ALL TESTS PASSED"; exit 0; }
echo; echo "$fail FAILURES"; exit 1
