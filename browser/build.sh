#!/usr/bin/env bash
# Build PoB-compatible Lua for the browser (WebAssembly) and, for comparison, natively.
# Lua: pob-web's patched Lua 5.2 (MIT, github.com/atty303/lua; already has LuaJIT '+=' etc.)
#      + lparser.patch here: 'continue', 'const', short functions '|a| -> expr'.
# compat.lua adds the rest at load time: bit/setfenv/unpack shims and the '?.' rewrite.
# Usage: browser/build.sh [wasm|native]   (wasm needs: source ~/Applications/emsdk/emsdk_env.sh)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$HERE/.build"; mkdir -p "$WORK"; cd "$WORK"
LUA_REV=d5afcb12321451d78b8b224c5dbb8bc17f1a9f05
UTF8_REV=4b552412db35dd184b5b442ae751b2aa269daa63
fetch() { [ -d "$1" ] || { git clone -q "$2" "$1" && git -C "$1" checkout -q "$3"; }; }
fetch lua https://github.com/atty303/lua.git $LUA_REV
fetch luautf8 https://github.com/starwing/luautf8.git $UTF8_REV
if ! grep -q CONTINUE_LABEL lua/lparser.c; then (cd lua && patch -s -p1 < "$HERE/lparser.patch"); fi
# register lua-utf8 as a built-in module
sed 's|static const luaL_Reg preloadedlibs\[\] = {|LUALIB_API int luaopen_utf8(lua_State *L);\nstatic const luaL_Reg preloadedlibs[] = {\n  {"lua-utf8", luaopen_utf8},|' lua/linit.c > linit_utf8.c
SRCS=$(ls lua/*.c | grep -v -E "/(linit|ltests|luac)\.c$")
if [ "${1:-wasm}" = native ]; then
  mkdir -p stub native && cp "$HERE/emscripten-stub.h" stub/emscripten.h
  gcc -O2 -DLUA_COMPAT_ALL -DLUA_USE_POSIX -DLUA_USE_DLOPEN -Istub -Ilua -o native/lua $SRCS linit_utf8.c luautf8/lutf8lib.c -lm -ldl
  echo "built $WORK/native/lua"
else
  mkdir -p wasm
  echo 'Module.preRun = (Module.preRun || []).concat([function () { Object.assign(ENV, process.env); }]);' > wasm/pre.js
  emcc -O3 -DLUA_COMPAT_ALL -Ilua -o wasm/lua.js $SRCS linit_utf8.c luautf8/lutf8lib.c --pre-js wasm/pre.js \
    -sNODERAWFS=1 -sENVIRONMENT=node -sALLOW_MEMORY_GROWTH=1 -sMAXIMUM_MEMORY=4GB -sSTACK_SIZE=1MB -sEXIT_RUNTIME=1
  echo "built $WORK/wasm/lua.js (Node test build: reads files straight from disk)"
fi
