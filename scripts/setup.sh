#!/usr/bin/env bash
# setup.sh : clone TinyOMS, check the pinned commit, warm the Maven cache, and install the OpenCode plugin template.
# Needs git, JDK 21 and Maven on PATH (and npm for the OpenCode template).
set -euo pipefail
source "$(dirname "$0")/common.sh"
if [ ! -d "$TINYOMS_DIR/.git" ]; then
  mkdir -p "$(dirname "$TINYOMS_DIR")"
  git clone -q https://github.com/edyavno/tinyoms.git "$TINYOMS_DIR"
fi
git -C "$TINYOMS_DIR" cat-file -e "$TINYOMS_COMMIT^{commit}"
T=$(mktemp -d); tinyoms_export "$T"
# One online build so every later build (and every agent run) can work offline with mvn -o.
( cd "$T" && mvn -q test >/dev/null )
rm -rf "$T"
if command -v npm >/dev/null; then
  ( cd "$ROOT/scripts/opencode-plugin-template" && npm ci --silent --no-audit --no-fund )
else
  echo "npm not found: skipping the OpenCode plugin template (needed only for the OpenCode arm)" >&2
fi
echo "setup done: TinyOMS $TINYOMS_COMMIT at $TINYOMS_DIR"
