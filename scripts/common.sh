# Shared settings for the shell scripts. Source it; don't run it.
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
TINYOMS_COMMIT=$(cat "$ROOT/TINYOMS_COMMIT")
# A clone of https://github.com/edyavno/tinyoms. setup.sh creates it under .work/ if TINYOMS_DIR isn't set.
TINYOMS_DIR=${TINYOMS_DIR:-$ROOT/.work/tinyoms}
BUGS="B1 B2 B3 A1 A2 A5"
# Extract the pinned TinyOMS commit into an empty directory.
tinyoms_export() { git -C "$TINYOMS_DIR" archive "$TINYOMS_COMMIT" | tar -x -C "$1"; }
