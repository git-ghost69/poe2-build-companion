-- LuaJIT compatibility for PUC Lua 5.2 (shims taken from pob-web's boot.lua, MIT,
-- Copyright (c) 2024 Koji AGAWA, github.com/atty303/pob-web), then run the real script.
unpack = unpack or table.unpack
loadstring = loadstring or load
bit = {
  lshift = bit32.lshift, rshift = bit32.rshift, band = bit32.band, bor = bit32.bor,
  bxor = bit32.bxor, bnot = bit32.bnot,
  tobit = function(v) local n = v % 0x100000000; return n >= 0x80000000 and n - 0x100000000 or n end,
}
if not setfenv then
  local function findenv(f)
    local level = 1
    repeat
      local name, value = debug.getupvalue(f, level)
      if name == '(luajit-env)' then return level, value end
      level = level + 1
    until name == nil
  end
  getfenv = function(f) return (select(2, findenv(f)) or _G) end
  setfenv = function(f, t) local l = findenv(f); if l then debug.setupvalue(f, l, t) end; return f end
end
jit = jit or { opt = { start = function() end, stop = function() end } }

-- PoB's LuaJIT also accepts optional lookups: x?.name, x?.[key], x?.:method(). Rewrite them to plain
-- Lua as files load (PoB's files stay untouched): (x or EMPTY).name, (x or EMPTY)[key], x:method().
local EMPTY = setmetatable({}, { __newindex = function() error("write through ?.", 2) end })
_G.__OPT_EMPTY = EMPTY
local function codeRanges(src)  -- returns a function telling whether a position is code (not string/comment)
  local skip, i, n = {}, 1, #src
  while i <= n do
    local c = src:sub(i, i)
    if c == "-" and src:sub(i + 1, i + 1) == "-" then
      local eq = src:match("^%[(=*)%[", i + 2)
      local stop
      if eq then stop = select(2, src:find("]" .. eq .. "]", i + 4 + #eq, true)) or n
      else stop = (src:find("\n", i, true) or n + 1) - 1 end
      skip[#skip + 1] = { i, stop }; i = stop + 1
    elseif c == '"' or c == "'" then
      local j = i + 1
      while j <= n do
        local d = src:sub(j, j)
        if d == "\\" then j = j + 2 elseif d == c or d == "\n" then break else j = j + 1 end
      end
      skip[#skip + 1] = { i, j }; i = j + 1
    elseif c == "[" and src:match("^%[=*%[", i) then
      local eq = src:match("^%[(=*)%[", i)
      local stop = select(2, src:find("]" .. eq .. "]", i + 2 + #eq, true)) or n
      skip[#skip + 1] = { i, stop }; i = stop + 1
    else
      i = i + 1
    end
  end
  return function(pos)
    for _, r in ipairs(skip) do if pos >= r[1] and pos <= r[2] then return false end end
    return true
  end
end
local function prefixStart(src, q)  -- start of the expression that ends just before position q
  local i = q - 1
  while i >= 1 do
    local c = src:sub(i, i)
    if c == "]" or c == ")" then
      local open, close, depth = (c == "]") and "[" or "(", c, 0
      repeat
        local d = src:sub(i, i)
        if d == close then depth = depth + 1 elseif d == open then depth = depth - 1 end
        i = i - 1
      until depth == 0 or i < 1
    elseif c:match("[%w_]") then
      while i >= 1 and src:sub(i, i):match("[%w_]") do i = i - 1 end
    else
      return i + 1
    end
    local p = src:sub(i, i)
    if p == "." or p == ":" then i = i - 1
    elseif not (p == "]" or p == ")" or (c:match("[%])]") and p:match("[%w_]"))) then return i + 1 end
  end
  return 1
end
local function rewrite(src)
  if not src:find("[%w_%]%)]%?%.") then return src end
  local isCode = codeRanges(src)
  local pos = 1
  while true do
    local q = src:find("[%w_%]%)]%?%.", pos)
    if not q then break end
    q = q + 1  -- the '?'
    if isCode(q) then
      local start = prefixStart(src, q)
      local expr = src:sub(start, q - 1)
      local after = src:sub(q + 2, q + 2)
      local repl
      if after == ":" then repl = expr                               -- x?.:m()  ->  x:m()
      elseif after == "[" then repl = "(" .. expr .. " or __OPT_EMPTY)"  -- x?.[k]  ->  (x or E)[k]
      else repl = "(" .. expr .. " or __OPT_EMPTY)." end                -- x?.k    ->  (x or E).k
      src = src:sub(1, start - 1) .. repl .. src:sub(q + 2)
      isCode = codeRanges(src)
      pos = start + #repl
    else
      pos = q + 1
    end
  end
  return src
end
_G.__OPT_REWRITE = rewrite
local rawLoadfile = loadfile
loadfile = function(name, ...)
  local f = io.open(name, "rb")
  if not f then return rawLoadfile(name, ...) end
  local src = f:read("*a"); f:close()
  if src:sub(1, 1) == "#" then src = "--" .. src end  -- skip a #! line, as loadfile does
  return load(rewrite(src), "@" .. name, "t", ...)
end
dofile = function(name)
  local fn = assert(loadfile(name))
  return fn()
end
package.searchers[2] = function(name)  -- require() goes through the same rewrite
  local path, err = package.searchpath(name, package.path)
  if not path then return err end
  return assert(loadfile(path)), path
end
local script = table.remove(arg, 1)
arg[0] = script
assert(loadfile(script))(table.unpack(arg))  -- the script gets its arguments as ... too
