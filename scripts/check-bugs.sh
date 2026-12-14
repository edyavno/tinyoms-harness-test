#!/usr/bin/env bash
# check-bugs.sh : on the pinned TinyOMS commit, check that the public tests and all six hidden tests pass on the
# clean tree, and that each bug patch keeps the public tests green and fails its own hidden test.
set -euo pipefail
source "$(dirname "$0")/common.sh"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
tinyoms_export "$T"; cd "$T"; git init -q .
mvn -o -q test >/dev/null || { echo "clean tree: PUBLIC FAILED"; exit 1; }
cp "$ROOT"/hidden-tests/*.java src/test/java/com/tinyoms/
ALL=$(for b in $BUGS; do printf '%sHiddenTest,' "$b"; done)
mvn -o -q -Dtest="${ALL%,}" test >/dev/null || { echo "clean tree: HIDDEN FAILED"; exit 1; }
echo "clean: public pass, all 6 hidden pass"
rm src/test/java/com/tinyoms/*HiddenTest.java
for b in $BUGS; do
  git apply "$ROOT/bugs/$b.patch"
  mvn -o -q test >/dev/null || { echo "$b: PUBLIC FAILED"; exit 1; }
  cp "$ROOT"/hidden-tests/*.java src/test/java/com/tinyoms/
  res=""; for t in $BUGS; do
    if mvn -o -q -Dtest="${t}HiddenTest" test >/dev/null 2>&1; then res="$res $t=pass"; else res="$res $t=FAIL"; fi
  done
  rm src/test/java/com/tinyoms/*HiddenTest.java
  git apply -R "$ROOT/bugs/$b.patch"
  case "$res" in *" $b=FAIL"*) ;; *) echo "$b: its own hidden test did not fail"; exit 1;; esac
  echo "$b: public pass;$res"
done
