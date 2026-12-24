local add = |a, b| -> a + b
assert(add(2, 3) == 5)
local up = 10
local f = |x| -> x + up
up = 20
assert(f(1) == 21)
local mt = { __index = |_, key| -> key .. "!" }
local t = setmetatable({}, mt)
assert(t.hi == "hi!")
local multi = |...| -> select("#", ...)
assert(multi(1, 2, 3) == 3)
local passthru = |...| -> ...
assert(select(2, passthru(7, 8)) == 8)
local none = || -> 42
assert(none() == 42)
local tbl = { g = |x| -> x * 2, h = 3 }
assert(tbl.g(4) == 8 and tbl.h == 3)
const k = 7
const a, b = 1, 2
assert(k == 7 and a + b == 3)
local const = 1; const = const + 1; assert(const == 2)
local s = "a"; s ..= "b"; assert(s == "ab")
local n = 2; n *= 5; n -= 1; assert(n == 9)
print("short function and const tests pass")
