-- Run Path of Building's real calculation engine headless on one or more build XML files.
-- Usage (run.sh sets paths):  luajit calc.lua <a.xml> [b.xml ...]  -> JSON array on stdout, one result per file.
-- Each result: all numeric player/minion outputs, plus "companion": hits, EHP and damage summed over every
-- skill the build runs (see common.lua).
local paths = { ... }
local C = dofile(os.getenv("ENGINE_DIR") .. "/common.lua")

local function numbers(t)
	local r = {}
	for k, v in pairs(t or {}) do
		if type(v) == "number" and v == v and v ~= math.huge and v ~= -math.huge then r[k] = v end
	end
	return r
end

local results = {}
for i, path in ipairs(paths) do
	C.load(path)
	local out = build.calcsTab.mainOutput
	results[i] = { player = numbers(out), minion = numbers(out.Minion), companion = C.snapshot(out) }
end
C.write(results)
