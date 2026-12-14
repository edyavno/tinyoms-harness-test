#!/usr/bin/env bash
# prep.sh BUG RUNDIR : the agent's workspace. The pinned TinyOMS with one bug applied, fresh git history,
# no hidden tests, plus a copy of the local Maven cache so the agent can build offline.
set -euo pipefail
source "$(dirname "$0")/common.sh"
BUG=$1; RUN=$2
mkdir -p "$RUN/work" "$RUN/home"
W="$RUN/work/tinyoms"; rm -rf "$W"; mkdir -p "$W"
tinyoms_export "$W"
( cd "$W" && git apply "$ROOT/bugs/$BUG.patch" )
( cd "$W" && git init -q && git add -A && git -c user.name=tinyoms -c user.email=tinyoms@example.invalid commit -qm "TinyOMS" )
rm -rf "$RUN/home/.m2"; mkdir -p "$RUN/home/.m2"; cp -r "$HOME/.m2/repository" "$RUN/home/.m2/"
git -C "$W" rev-parse HEAD > "$RUN/base-commit.txt"
