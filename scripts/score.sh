#!/usr/bin/env bash
# score.sh BUG RUNDIR : put the agent's src/main on top of the pinned TinyOMS (original public tests, not the agent's),
# then run the public tests, the bug's hidden test, every other bug's hidden test, and the agent's own test suite.
set -uo pipefail
source "$(dirname "$0")/common.sh"
BUG=$1; RUN=$2
W="$RUN/work/tinyoms"; S="$RUN/score"; rm -rf "$S"; mkdir -p "$S"
tinyoms_export "$S"
rm -rf "$S/src/main"; cp -r "$W/src/main" "$S/src/main"
( cd "$W" && git add -A >/dev/null 2>&1; git diff --cached --stat HEAD > "$RUN/diff-stat.txt"; git diff --cached HEAD > "$RUN/agent.diff"; git diff --cached --numstat HEAD -- src/main > "$RUN/diff-main-numstat.txt"; git diff --cached --name-only HEAD > "$RUN/changed-files.txt" )
cd "$S"
mvn -o -q test > "$RUN/score-public.log" 2>&1; pub=$?
cp "$ROOT"/hidden-tests/*.java src/test/java/com/tinyoms/
mvn -o -q -Dtest=${BUG}HiddenTest test > "$RUN/score-hidden.log" 2>&1; hid=$?
others=""; for b in $BUGS; do [ "$b" = "$BUG" ] && continue; mvn -o -q -Dtest=${b}HiddenTest test > "$RUN/score-hidden-$b.log" 2>&1; others="$others $b=$?"; done
( cd "$W" && mvn -o -q test > "$RUN/score-agent-tests.log" 2>&1 ); agt=$?
echo "{\"public_rc\": $pub, \"hidden_rc\": $hid, \"other_hidden\": \"${others# }\", \"agent_suite_rc\": $agt}" > "$RUN/score.json"
cat "$RUN/score.json"
