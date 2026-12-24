local out = {}
for i = 1, 6 do
  if i % 2 == 0 then continue end
  local sq = i * i
  out[#out+1] = sq
end
assert(table.concat(out, ",") == "1,9,25", table.concat(out, ","))
local fns = {}
for _, v in ipairs({1, 2, 3, 4}) do
  local captured = v
  if v == 2 then continue end
  fns[#fns+1] = function() return captured end
end
assert(#fns == 3 and fns[1]() == 1 and fns[2]() == 3 and fns[3]() == 4)
local i, w = 0, {}
while i < 5 do
  i = i + 1
  if i == 3 then continue end
  w[#w+1] = i
end
assert(table.concat(w, ",") == "1,2,4,5")
local n, r = 0, {}
repeat
  n = n + 1
  if n == 2 then continue end
  r[#r+1] = n
until n >= 4
assert(table.concat(r, ",") == "1,3,4")
local pairsOut = {}
for a = 1, 3 do
  for b = 1, 3 do
    if b == 2 then continue end
    if a == 2 then continue end
    pairsOut[#pairsOut+1] = a .. b
  end
  if a == 1 then continue end
  pairsOut[#pairsOut+1] = "x" .. a
end
assert(table.concat(pairsOut, ",") == "11,13,x2,31,33,x3", table.concat(pairsOut, ","))
local continue = 5; continue = continue + 1; local t = {continue = 1}; t.continue = 2
assert(continue == 6 and t.continue == 2)
for k = 1, 2 do
  if k == 1 then goto continue end
  ::continue::
end
local ok, err = load("if true then continue end")
assert(not ok and err:find("continue"), err)
print("all continue tests pass")
