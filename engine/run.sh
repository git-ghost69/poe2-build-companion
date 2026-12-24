#!/usr/bin/env bash
# Recalculate a build with PoB's engine. Usage: engine/run.sh <a.xml> [b.xml ...]  -> JSON array on stdout
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
POB="$HERE/../vendor/PathOfBuilding-PoE2"
ARGS=(); for a in "$@"; do ARGS+=("$(realpath "$a")"); done
eval "$(luarocks --local --lua-version=5.1 path)"
export LUA_PATH="$POB/runtime/lua/?.lua;$POB/runtime/lua/?/init.lua;${LUA_PATH:-;}"
export ENGINE_DIR="$HERE"
cd "$POB/src"
SCRIPT="${ENGINE_SCRIPT:-calc.lua}"
[[ "$SCRIPT" = /* ]] || SCRIPT="$HERE/$SCRIPT"
exec "$HOME/.local/bin/luajit" "$SCRIPT" "${ARGS[@]}"
